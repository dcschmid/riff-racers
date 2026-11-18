local state=require "game.app.state"
local bridge=require "game.core.session"
local recorder=require "game.core.rewind.recorder"
local storage=require "game.core.rewind.storage"
local M={}
local states={REWIND_OFFER=true,REWIND_PLAY=true,REWIND_SAVE=true,REWIND_LIBRARY=true}
function M.pending() return state.rewind_pending end
local function discard()
    local s=bridge.current
    if s and s.rewind then recorder.discard(s.rewind) end
    state.rewind_pending=nil;state.rewind_library_return=nil
end
function M.leaving(self,name)
    if state.pause_ui and require("game.app.pause_flow").keeps(true,name) then return end
    if states[name] or name=="RECONNECT" or name=="PAUSE" then return end
    if state.rewind_pending then
        self.rewind_resume=nil;state.rewind_library_play=nil;state.rewind_loaded=nil
        if bridge.current and bridge.current.rewind_player then msg.post(self.race_url,"shell_control",{command="rewind_stop"}) end
        discard()
    end
end
function M.finish(self,s,enter)
    local clips=recorder.finish(s.rewind,s)
    if #clips==0 then return end
    state.rewind_pending=true;state.rewind_error=nil
    enter(self,"REWIND_OFFER")
end
local function done(self,flow)
    self.rewind_resume=nil
    if self.loader.loaded then msg.post(self.loader.loaded.proxy,"set_time_step",{factor=1,mode=0}) end
    msg.post(self.race_url,"shell_control",{command="rewind_stop"})
    flow.enter(self,"REWIND_SAVE")
end
-- QA trace (racing.menu_probe=1 only): what the Rewind flow still holds, printed whenever it changes, so a probe can prove that nothing leaks between races.
local probe
local function trace(self)
    if probe==nil then probe=require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
    if not probe then return end
    local s=bridge.current
    local line=string.format("state=%s pending=%s clips=%d player=%s library_play=%s library_return=%s resume=%s error=%s",state.current,tostring(state.rewind_pending==true),
        s and s.rewind and #s.rewind.clips or -1,tostring(s~=nil and s.rewind_player~=nil),tostring(state.rewind_library_play==true),tostring(state.rewind_library_return),
        tostring(self.rewind_resume==true),tostring(state.rewind_error))
    if line~=self.rewind_trace then self.rewind_trace=line;print("SHELL_REWIND_STATE "..line) end
end
function M.update(self,flow)
    trace(self)
    local s=bridge.current
    if state.current=="REWIND_PLAY" and s and s.rewind_player and s.rewind_player.done then
        if state.rewind_library_play then
            discard();state.rewind_library_play=nil;flow.showcase(self,"TRACK_SELECT")
        else done(self,flow) end
    end
end
function M.loaded(self,flow)
    local s=bridge.current;local d=state.rewind_loaded;state.rewind_loaded=nil
    local matching=#s.entries==#d.entries
    for i,e in ipairs(d.entries) do if not s.entries[i] or s.entries[i].driver~=e.driver or s.entries[i].kart~=e.kart then matching=false end end
    if not matching then
        state.rewind_library_play=nil
        state.rewind_error="This replay roster is incompatible.";flow.showcase(self,"REWIND_LIBRARY");return
    end
    s.rewind.clips=d.clips;s.rewind.closed=true;s.race.paused=true
    state.rewind_library_play=true;state.rewind_pending=true
    flow.enter(self,"REWIND_PLAY")
    msg.post(self.race_url,"shell_control",{command="rewind_start"})
end
function M.command(self,command,flow)
    if type(command)~="string" then return false end
    local current=state.current
    if command=="rewind_service_probe" and require("game.core.build_info").dev_config("racing.rewind_service_probe","0")=="1" then
        local s=bridge.current
        assert(s and s.qa_observation and s.qa_observation.status=="PASSED","Pit replay needs a completed physical service fixture")
        local clips=recorder.finish(s.rewind,s);local found=false
        for _,c in ipairs(clips) do if c.kind=="pit" and c.driver==1 then found=true end end
        assert(found,"Physical service did not qualify for a pit highlight")
        s.race.paused=true;state.rewind_pending=true;state.rewind_library_play=true
        flow.enter(self,"REWIND_PLAY");msg.post(self.race_url,"shell_control",{command="rewind_start"})
        return true
    end
    -- The finish of a Quick Race offers the library too (package 12): Back returns to the finish. A championship race and a co-op race do not (no track select to land on
    -- after a watched highlight, and a series' next race must not be started from there); a pending offer always comes first.
    local r=state.result
    local from_results=current=="RESULTS" and r and not r.championship and r.mode~="coop" and not state.rewind_pending
    if command=="rewind_library" and (current=="TRACK_SELECT" or current=="REWIND_SAVE" or from_results) then
        state.rewind_library_return=current=="REWIND_SAVE" and "REWIND_SAVE" or from_results and "RESULTS" or nil
        state.rewind_error=nil;flow.enter(self,"REWIND_LIBRARY");return true
    end
    local slot=command:match("^rewind_load_(%d+)$")
    if slot and current=="REWIND_LIBRARY" and not state.rewind_pending then
        local d=storage.load(tonumber(slot));local content=require "game.content.catalog"
        local track=d and content.track(d.track_id)
        if not track or d.fingerprint~=storage.fingerprint(track.runtime) then state.rewind_error="Replay is damaged or its track is unavailable.";state.revision=state.revision+1;return true end
        local humans={{player_slot=1,driver_id=d.entries[1].driver,kart_id=d.entries[1].kart}}
        -- Native co-op replays retain their two human identities and models without requiring two devices to view.
        if d.mode=="coop" then humans[2]={player_slot=2,driver_id=d.entries[2].driver,kart_id=d.entries[2].kart} end
        state.rewind_loaded=d
        state.launch={track_id=d.track_id,world_id=track.world_id,difficulty=d.difficulty,seed=d.seed,mode=d.mode or "solo",humans=humans,
            driver_id=d.entries[1].driver,kart_id=d.entries[1].kart,locked=true,race_id="saved_rewind"}
        state.result=nil;state.podium=nil;state.rewind_library_play=true;state.rewind_library_return=nil
        flow.enter(self,"RACE_LOADING")
        require("game.app.loader").request(self.loader,{proxy=track.proxy,camera=track.camera,kind="race"})
        return true
    end
    local remove=command:match("^rewind_delete_(%d+)$")
    if remove and current=="REWIND_LIBRARY" then storage.delete(tonumber(remove));state.revision=state.revision+1;return true end
    local paused_replay=current=="PAUSE" and bridge.current and bridge.current.rewind_player
    if not states[current] and not paused_replay then return false end
    -- Playback controls (package 14): NEXT HIGHLIGHT moves the presentation to the next clip (the last one ends the edit), PAUSE opens the replay pause screen.
    -- Both belong to the running replay only; a press that arrives after it ended is consumed here and starts nothing else.
    if command=="rewind_next" or command=="rewind_pause" then
        if current=="REWIND_PLAY" then
            if command=="rewind_next" then msg.post(self.race_url,"shell_control",{command="rewind_next"}) else flow.pause(self) end
        end
        return true
    end
    if command=="rewind_watch" and current=="REWIND_OFFER" then
        flow.enter(self,"REWIND_PLAY")
        if self.loader.loaded then msg.post(self.loader.loaded.proxy,"set_time_step",{factor=1,mode=0}) end
        msg.post(self.race_url,"shell_control",{command="rewind_start"})
    elseif command=="rewind_skip" then
        if state.rewind_library_play then
            state.rewind_library_play=nil;flow.showcase(self,"TRACK_SELECT")
        elseif current=="REWIND_PLAY" or paused_replay then done(self,flow)
        else discard();flow.enter(self,"RESULTS") end
    elseif command=="rewind_save" and current=="REWIND_SAVE" then
        local ok,err=storage.save(bridge.current)
        if ok then discard();flow.enter(self,"RESULTS") else state.rewind_error=err;state.revision=state.revision+1 end
    elseif command=="rewind_discard" then discard();flow.enter(self,"RESULTS")
    elseif command=="rewind_back" then
        if state.rewind_library_return then
            local destination=state.rewind_library_return;state.rewind_library_return=nil;flow.enter(self,destination)
        else flow.showcase(self,"TRACK_SELECT") end
    else return false end
    return true
end
return M
