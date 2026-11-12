-- Development only (Sprint 6): state machine around the engine's native `recorder` module (Defold 1.14.1, desktop DEBUG engines).
-- IDLE -> STARTING -> RECORDING -> STOPPING -> COMPLETED, and ERROR from anywhere. The module is pure: the recorder API, the clock, the file
-- system and the logger are injected (tests/devtools.lua drives it with a fake recorder), so every transition is testable without an engine.
--   * recorder.start() only means "request accepted"; the capture runs after EVENT_STARTED and the MP4 is readable after EVENT_STOPPED.
--   * recorder.stop() is never sent while a start is still pending: a stop asked in STARTING is held and sent on EVENT_STARTED.
--   * A callback from an older recording (serial) is ignored, so a late event can never turn a newer state into a false success.
--   * Engine shutdown runs no Lua callback (Defold manual): the last state is then "unconfirmed", never a claimed success.
-- Riff Rewind has its own, independent buffer (game/core/rewind); nothing here touches it.
local M={}
M.PROFILES={
    bug={fps=30,audio=false,label="bugreport"},          -- 30 fps, native window size, no audio (Linux cannot capture application audio)
    trailer={fps=60,audio=false,label="gameplay"},       -- 60 fps requested; the real frame rate is measured from the MP4, not assumed
}
M.TIMEOUT={starting=15,stopping=60}                      -- seconds without an event before the request is reported as failed (never as success)
local function quote(text) return '"'..tostring(text):gsub('[%c"\\]',function(c) return string.format("\\u%04x",c:byte()) end)..'"' end
local function emit(r,event,extra)
    local fields={string.format('"event":"%s"',event),string.format('"state":"%s"',r.state),string.format('"serial":%d',r.serial)}
    for _,key in ipairs({"path","profile","fps","width","height","error","reason","stopped_by"}) do
        local v=(extra and extra[key]) or (key=="path" and r.path) or (key=="profile" and r.profile) or nil
        if v~=nil then fields[#fields+1]=string.format('"%s":%s',key,type(v)=="number" and tostring(v) or quote(v)) end
    end
    r.env.log("RR_REC {"..table.concat(fields,",").."}")
end
local function set_state(r,state,extra)
    r.previous=r.state;r.state=state;r.since=r.env.time()
    emit(r,"state",extra)
end
local function failed(r,message)
    r.error=message;r.completed=nil;r.pending_stop=nil
    set_state(r,"ERROR",{error=message})
end
function M.new(api,env)
    return {api=api,env=env,state="IDLE",serial=0,since=env.time(),history={}}
end
function M.available(r) return r.api~=nil and type(r.api.start)=="function" and type(r.api.stop)=="function" end
function M.busy(r) return r.state=="STARTING" or r.state=="RECORDING" or r.state=="STOPPING" end
-- A name from real data (track, driver, scenario, date) and the first free counter: an existing file is never overwritten.
function M.file_name(r,context)
    local parts={"RR",r.env.date()}
    for _,key in ipairs({"track","driver","scenario"}) do
        local v=context and context[key]
        if v and v~="" then parts[#parts+1]=(tostring(v):gsub("[^%w]+","")) end
    end
    local label=r.profile_label or "capture"
    parts[#parts+1]=label
    local base=table.concat(parts,"_")
    for n=1,999 do
        local path=r.env.directory().."/"..string.format("%s_%03d.mp4",base,n)
        if not r.env.exists(path) then return path end
    end
    return nil
end
local function callback(r,serial)
    return function(_,event,result)
        if serial~=r.serial then
            r.env.log(string.format('RR_REC {"event":"stale_callback","serial":%d,"current":%d}',serial,r.serial));return
        end
        result=result or {}
        if event==r.api.EVENT_STARTED then
            if r.state~="STARTING" then return end
            r.width,r.height,r.fps=result.width,result.height,result.fps
            set_state(r,"RECORDING",{width=result.width,height=result.height,fps=result.fps})
            if r.pending_stop then r.pending_stop=nil;M.stop(r,"deferred") end
        elseif event==r.api.EVENT_STOPPED then
            if r.state=="IDLE" or r.state=="COMPLETED" then return end
            local external=r.state~="STOPPING"      -- a window resize, an HTTP client or the engine ended it
            r.completed={path=result.path or r.path,width=result.width,height=result.height,fps=result.fps,external=external}
            r.history[#r.history+1]=r.completed
            set_state(r,"COMPLETED",{path=r.completed.path,stopped_by=external and "external" or "request"})
        elseif event==r.api.EVENT_ERROR then
            failed(r,tostring(result.error or "recorder error"))
        end
    end
end
-- profile: "bug" or "trailer"; context: {track=,driver=,scenario=} read from the running game, never invented.
function M.start(r,profile,context)
    if not M.available(r) then r.error="Recorder unavailable (release engine or excluded by the app manifest)";emit(r,"rejected",{reason=r.error});return false,r.error end
    if M.busy(r) then emit(r,"rejected",{reason="busy in "..r.state});return false,"busy: "..r.state end
    local p=M.PROFILES[profile or "bug"]
    if not p then return false,"unknown profile "..tostring(profile) end
    r.profile,r.profile_label,r.error,r.completed,r.pending_stop=profile or "bug",p.label,nil,nil,nil
    local path=M.file_name(r,context)
    if not path then failed(r,"no free file name");return false,r.error end
    local writable,why=r.env.writable(path)
    if not writable then failed(r,"not writable: "..tostring(why));return false,r.error end
    r.serial=r.serial+1;r.path=path
    local ok,err=r.api.start({path=path,fps=p.fps,audio=p.audio},callback(r,r.serial))
    if not ok then failed(r,tostring(err or "start rejected"));return false,r.error end
    set_state(r,"STARTING",{fps=p.fps})
    return true
end
function M.stop(r,reason)
    if r.state=="STARTING" then r.pending_stop=true;emit(r,"stop_deferred",{reason="start still pending"});return true,"deferred"
    elseif r.state~="RECORDING" then emit(r,"rejected",{reason="stop in "..r.state});return false,"not recording: "..r.state end
    local ok,err=r.api.stop()
    if not ok then emit(r,"rejected",{reason="stop refused: "..tostring(err)});return false,tostring(err) end
    set_state(r,"STOPPING",{reason=reason or "request"})
    return true
end
-- Time-outs turn a silent engine into a visible ERROR; a pending request is never reported as done.
function M.update(r)
    local waited=r.env.time()-r.since
    if r.state=="STARTING" and waited>M.TIMEOUT.starting then failed(r,"no EVENT_STARTED within "..M.TIMEOUT.starting.." s")
    elseif r.state=="STOPPING" and waited>M.TIMEOUT.stopping then failed(r,"no EVENT_STOPPED within "..M.TIMEOUT.stopping.." s (file not confirmed)") end
end
-- The owning script is being destroyed (engine shutdown or reload): no further callback will arrive.
function M.detach(r)
    if M.busy(r) then r.serial=r.serial+1;emit(r,"unconfirmed",{reason="owner destroyed while "..r.state}) end
    r.state="IDLE"
end
function M.status(r)
    return {state=r.state,profile=r.profile,path=r.path,error=r.error,completed=r.completed,count=#r.history}
end
return M
