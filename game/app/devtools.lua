-- Development tools of the persistent app controller (Sprint 6). EXISTS ONLY IN DEVELOPMENT ENGINES: new() returns nil unless the build is a
-- debug engine of the dev channel (build_info.is_development) AND the engine was started with --config=racing.devtools=1; the controller
-- then holds no state and does no work per frame (the same pattern as game.app.automation). Release engines have neither the `recorder`
-- nor the `debugger` module, so every call degrades to a logged "unavailable".
--   End key  : start / stop a native MP4 recording (profile racing.devtools_profile = bug (default) | trailer)
--   Delete   : numbered bug-report marker (+ RR_CTX snapshot of the race)
--   racing.devtools_dap=<port> : start the Lua DAP listener from Lua (debugger.start, loopback only) instead of at engine start
--   racing.devtools_dir=<dir>  : directory for Lua recordings (default: sys.get_save_file("riff_racers_dev", ...))
--   racing.devtools_scenario=<text> : scenario word that becomes part of the recording file name
--   racing.devtools_perf=1     : RR_PERF frame-time statistics every 5 s (game.app.devtools_perf)
-- Recording is never automatic: only a key press or the tool (HTTP) starts one. Riff Rewind (game/core/rewind) is not involved.
local build=require "game.core.build_info"
local recorder_sm=require "game.app.devtools_recorder"
local markers=require "game.app.devtools_events"
local session_bridge=require "game.core.session"
local M={}
local function directory()
    local custom=build.dev_config("racing.devtools_dir","")
    if custom~="" then return custom end
    return (sys.get_save_file("riff_racers_dev","x"):gsub("[/\\][^/\\]*$",""))
end
local function writable(path)
    local file,err=io.open(path,"wb")
    if not file then return false,err end
    file:close();os.remove(path)
    return true
end
local function exists(path) local f=io.open(path,"rb");if f then f:close();return true end;return false end
function M.new()
    if not build.is_development() or build.dev_config("racing.devtools","0")~="1" then return nil end
    local env={log=print,time=socket.gettime,date=function() return os.date("%Y-%m-%d") end,directory=directory,writable=writable,exists=exists}
    local d={rec=recorder_sm.new(rawget(_G,"recorder"),env),events=markers.new(print,socket.gettime),
        profile=build.dev_config("racing.devtools_profile","bug"),scenario=build.dev_config("racing.devtools_scenario",""),
        dap_port=tonumber(build.dev_config("racing.devtools_dap",""))}
    if build.dev_config("racing.devtools_perf","0")=="1" then
        d.perf=require("game.app.devtools_perf").new(socket.gettime,print,function() return string.format('"rec":"%s"',d.rec.state) end)
    end
    print(string.format('RR_DEVTOOLS {"event":"ready","recorder":%s,"debugger":%s,"profile":"%s","perf":%s}',
        tostring(recorder_sm.available(d.rec)),tostring(rawget(_G,"debugger")~=nil),d.profile,tostring(d.perf~=nil)))
    return d
end
local function context(d)
    local c=markers.context(session_bridge.current)
    return {track=c.track~="unknown" and c.track or nil,driver=c.driver,scenario=d.scenario}
end
function M.toggle_recording(d)
    if d.rec.state=="RECORDING" then return recorder_sm.stop(d.rec,"key") end
    local ok,err=recorder_sm.start(d.rec,d.profile,context(d))
    if ok then markers.marker(d.events,session_bridge.current,"recording "..d.profile.." requested") end
    return ok,err
end
function M.update(d,dt)
    if d.perf then require("game.app.devtools_perf").step(d.perf) end
    recorder_sm.update(d.rec)
    markers.step(d.events,session_bridge.current)
    if d.dap_port and not d.dap_started and rawget(_G,"debugger") then
        d.dap_started=true
        local ok,port=pcall(debugger.start,d.dap_port,"127.0.0.1")      -- loopback only; returns at once, does not wait for a client
        if ok then print('RR_DAP {"event":"listening","port":'..tostring(port)..'}')
        else print('RR_DAP {"event":"error","message":"'..tostring(port):gsub('[%c"\\]','?')..'"}') end
    end
end
function M.input(d,id,action)
    if not action.pressed then return false end
    if id==hash("dev_record") then M.toggle_recording(d);return true end
    if id==hash("dev_marker") then markers.marker(d.events,session_bridge.current,"key");return true end
    return false
end
function M.final(d)
    recorder_sm.detach(d.rec)
    print('RR_DEVTOOLS {"event":"final"}')
end
return M
