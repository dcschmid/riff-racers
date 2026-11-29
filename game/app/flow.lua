local state=require "game.app.state"
local content=require "game.content.catalog"
local loader=require "game.app.loader"
local preferences=require "game.app.preferences"
local audio=require "game.ui.common.audio"
local devices=require "game.core.input.devices"
local coop=require "game.app.coop_flow"
local pause_flow=require "game.app.pause_flow"
local M={future={DRIVER_SELECT=true,KART_SELECT=true,TIME_TRIAL=true}}
-- Solo detail pages are optional and cycle; each carries the same exits. Co-op retains its existing chain.
local PAGES={solo={standings="podium",podium="results",results="performance",performance="next",next="podium"},
    coop={standings="performance",performance="rewards",rewards="actions"}}
local LEAVING={track_select=true,main_menu=true,next_track=true,results_tracks=true,results_world=true,results_difficulty=true}
function M.enter(self,name)
    require("game.app.rewind_flow").leaving(self,name)
    if name~="RECONNECT" then state.reconnect_exit_confirm=nil end
    -- Pause, Controls, Settings and Assists opened from Pause form one stack: the race music stays as it is.
    -- Every other destination (main menu, track select, results, the race itself) ends the stack and its state.
    local keep=pause_flow.keeps(state.pause_ui,name)
    if state.current~=name then
        state.entered_at=devices.clock()
        local service=require "game.core.audio.service"
        service.play_ui("screen_transition",{gain=.4})
        local menus={TITLE=true,MAIN_MENU=true,TRACK_SELECT=true,DIFFICULTY=true,SETTINGS=true,CREDITS=true,COOP_LOBBY=true,COOP_SELECT=true,ASSISTS=true,CHAMPIONSHIP_SETUP=true,CHAMPIONSHIP_STANDINGS=true,CHAMPIONSHIP_CEREMONY=true,CAREER=true}
        if state.current=="TRACK_SELECT" and name~="TRACK_SELECT" then audio.stop_preview() end
        if menus[name] and not keep then
            if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_MUSIC_HOOK menu "..name) end
            service.music_hook("menu",{world_id=content.worlds[state.world_index].id,scene=name,step=state.champ_step})
        end
        -- (S4-31) The co-op result pages after a Riff Rewind detour: the replay's own music (scene `rewind`) was never ended by anything and kept looping under the table. A solo finish needs nothing here:
        -- its 3D finish screen hooks the podium scene itself.
        if name=="RESULTS" and tostring(state.current):match("^REWIND_") and state.result and state.result.mode=="coop" then service.music_hook("results") end
    end
    if state.current==name and name=="CHAMPIONSHIP_SETUP" and not keep then
        require("game.core.audio.service").music_hook("menu",{world_id=content.worlds[state.world_index].id,scene=name,step=state.champ_step})
    end
    if not keep then pause_flow.clear(self) end
    if name~="RESULTS" and not name:match("^REWIND_") then state.podium=nil end
    state.title_leaving=false
    state.current=name;state.revision=state.revision+1;require("game.ui.common.navigation").clear(self.nav);self.state_time=0;self.state_started=socket.gettime()
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        print("SHELL_STATE "..name)
        if state.pause_ui then
            local session=require("game.core.session").current
            print(string.format("SHELL_PAUSE %s paused=%s return=%s owner=%s",name,tostring(session and session.race.paused),tostring(state.settings_return),tostring(self.pause_owner)))
        end
    end
end
function M.showcase(self,name)
    local w=content.showcase(state.world_index)
    M.enter(self,name)
    state.scene_ready=false
    local show=name=="CHAMPIONSHIP_CEREMONY" or name=="RESULTS" and state.podium or name=="CHAMPIONSHIP_SETUP" and (state.champ_step=="setup" or state.champ_step=="driver") or name=="CAREER" and state.career_trophy
    if show then
        if loader.request(self.loader,{proxy="#presentation",camera="presentation:/camera#camera",kind="presentation"})=="ready" then state.scene_ready=true end
        return
    end
    -- "ready" means the proxy was already resident; otherwise controller.script flags it on load.
    if not w then loader.request(self.loader,nil);state.scene_ready=true;return end
    if loader.request(self.loader,{proxy=w.proxy,camera=w.showcase_camera,kind="showcase"})=="ready" then state.scene_ready=true end
end
-- Swap the finished race proxy for the 3D podium (championship races have no in-place retry, so the race is not needed any more).
function M.podium(self,data)
    state.podium=data;state.scene_ready=false;state.ceremony_skip=false;state.podium_hush=false
    if loader.request(self.loader,{proxy="#presentation",camera="presentation:/camera#camera",kind="presentation"})=="ready" then state.scene_ready=true end
end
function M.selected()
    local world=content.worlds[state.world_index]
    local tracks=content.for_world(world.id)
    return world,tracks[state.track_index] or tracks[1]
end
function M.launch(self,direct)
    state.rewind_library_play=nil;state.rewind_loaded=nil
    local world,track=M.selected()
    local entry=require("game.core.racers.roster").default_player()
    if state.mode=="coop" and not devices.ready() then M.enter(self,"COOP_LOBBY");return end
    if state.mode~="coop" then devices.solo(self.last_device) end
    state.launch={world_id=world.id,track_id=track.id,driver_id=entry.driver,kart_id=entry.kart,mode=state.mode or "solo",
        humans=state.mode=="coop" and coop.humans() or {{player_slot=1,driver_id=entry.driver,kart_id=entry.kart}}}
    if state.mode=="championship" then
        local run=state.championship_run
        local chosen=require("game.core.racers.roster").resolve(12,{{driver_id=run.driver_id}})[1]
        state.launch.driver_id=chosen.driver;state.launch.kart_id=chosen.kart
        state.launch.mode="solo";state.launch.humans={{player_slot=1,driver_id=chosen.driver,kart_id=chosen.kart}}
        state.launch.difficulty=run.difficulty;state.launch.locked=true
        state.launch.assists={auto_recovery=state.settings.assists.auto_recovery,track_guidance=state.settings.assists.track_guidance}
        state.launch.championship={instance_id=run.instance_id,race_index=#run.results+1}
    end
    coop.launch()
    require("game.app.race_options").refresh()
    audio.stop_preview();state.error=nil;state.result=nil;self.direct=direct
    M.enter(self,"RACE_LOADING")
    loader.request(self.loader,{proxy=track.proxy,camera=track.camera,kind="race"})
end
function M.pause(self)
    if state.current=="REWIND_PLAY" then self.rewind_resume=true end
    devices.clear()
    if require("game.core.session").current then require("game.core.session").current.race.paused=true end
    msg.post(self.race_url,"shell_control",{command="pause"})
    if self.loader.loaded and self.loader.loaded.kind=="race" then msg.post(self.loader.loaded.proxy,"set_time_step",{factor=0,mode=0}) end
    require("game.core.audio.session").pause(true)
    state.pause_ui=true;state.pause_focus=nil
    M.enter(self,"PAUSE")
end
function M.resume(self,name)
    if self.rewind_resume then name="REWIND_PLAY";self.rewind_resume=nil end
    if devices.missing() then M.enter(self,"RECONNECT");return end
    devices.clear();self.pause_owner=nil
    msg.post(self.race_url,"shell_control",{command="resume"})
    if self.loader.loaded then msg.post(self.loader.loaded.proxy,"set_time_step",{factor=1,mode=0}) end
    require("game.core.audio.session").pause(false);M.enter(self,name or "RACE")
end
function M.command(self,command)
    if command=="check_updates" then
        state.error=require("game.core.launcher").check() and "Launcher opened. Close the game to install updates." or "Update launcher is unavailable."
        state.revision=state.revision+1;return
    end
    local current=state.current
    if require("game.app.rewind_flow").command(self,command,M) then return end
    if require("game.app.championship_flow").command(self,command,M) then return end
    if coop.command(self,command,M) then return end
    if pause_flow.command(self,command,M) then return end
    if current=="RESULTS" and LEAVING[command] and require("game.core.progression.profile").pending then preferences.save(state.settings) end
    if command=="intro_done" then
        -- Skip and natural end can both fire; only the first one counts.
        if current~="INTRO" then return end
        state.settings.intro_seen=true;preferences.save(state.settings)
        M.showcase(self,self.replay and "SETTINGS" or "TITLE");self.replay=false
    elseif command=="title" then M.enter(self,"TITLE")
    elseif command=="title_done" then if current=="TITLE" then M.enter(self,"MAIN_MENU") end
    elseif command=="play" or command=="track_select" then
        if state.mode=="championship" then state.mode="solo";state.championship_run=nil end
        state.tour_run=nil;state.tour_pending=nil
        if command=="play" then state.mode="solo";state.tour_run=nil;state.tour_pending=nil end
        state.error=nil
        local model=require "game.ui.track_select.model"
        local m=model.build(state,state.settings,content,model.unlock_all())
        state.track_index=model.entry_index(m,state.track_memory and state.track_memory[m.world.id])
        state.track_stage="track";M.showcase(self,"TRACK_SELECT")
    elseif command=="world_showcase" and current=="TRACK_SELECT" then M.showcase(self,"TRACK_SELECT")
    elseif command=="settings" then M.enter(self,"SETTINGS")
    elseif command=="credits" or command=="settings_credits" then self.credits_return=current;M.enter(self,"CREDITS")
    elseif command=="credits_back" then M.enter(self,self.credits_return or "MAIN_MENU")
    elseif command=="main_menu" or command=="back" then
        if state.mode=="championship" then state.mode="solo";state.championship_run=nil end
        state.error=nil;state.tour_run=nil;state.tour_pending=nil;M.showcase(self,"MAIN_MENU")
    elseif command=="quit" then sys.exit(0)
    elseif command=="start_race" then
        -- Second guard: the screen already disables RACE SETUP on a locked track.
        if current=="TRACK_SELECT" and require("game.ui.track_select.model").selected_locked(state,state.settings,content) then
            require("game.core.audio.service").play_ui("disabled");return
        end
        M.enter(self,"DIFFICULTY")
    elseif command=="launch_race" then M.launch(self,false)
    elseif command=="setup_back" then M.enter(self,state.tour_pending and "COOP_SELECT" or "TRACK_SELECT")
    elseif command=="assists" then self.assists_return=current;state.assists_return=current;M.enter(self,"ASSISTS")
    elseif command=="assists_back" then M.enter(self,self.assists_return or "SETTINGS")
    elseif command=="results_next" and state.results_final then
        local coop_result=state.result and state.result.mode=="coop"
        if state.result and state.result.championship then
            state.result_page=state.result_page=="performance" and "results" or "performance"
        else state.result_page=PAGES[coop_result and "coop" or "solo"][state.result_page] or (coop_result and "actions" or state.result_page) end
        M.enter(self,"RESULTS")
    elseif (command=="next_track" or command=="results_tracks" or command=="results_world" or command=="results_difficulty") and current=="RESULTS" and state.results_final and state.result then
        local nav=require "game.app.results_nav"
        if command=="next_track" then nav.next_track(self,M)
        elseif command=="results_difficulty" then nav.difficulty(self,M)
        else nav.select(self,M,command=="results_world" and "world" or "track") end
    elseif command=="skip_reveal" then
        if current~="RACE_INTRO" then return end
        msg.post(self.race_url,"shell_control",{command="start"})
    elseif command=="grid_start" then
        -- the grid waits for the person (pit/choice.lua hold_seconds): Enter / A / Start or a click on START RACE ends the wait
        if current~="RACE" then return end
        msg.post(self.race_url,"shell_control",{command="release_grid"})
    elseif command=="resume" then
          M.resume(self)
    elseif command=="retry" then
        if state.launch.championship and state.results_final and current=="RESULTS" then return end
        if state.launch.tour and state.results_final then return end
        if require("game.core.progression.profile").pending then preferences.save(state.settings) end
        if current=="RESULTS" and state.results_final and self.loader.loaded and self.loader.loaded.kind=="presentation" then
            -- The race proxy was released for the 3D podium: Race Again loads the same track again through the normal launch.
            local track=state.result and content.track(state.result.track_id)
            if not track then return end
            require("game.app.results_nav").point_at(track);state.mode="solo";M.launch(self,false);return
        end
        require("game.app.race_options").remember_tyres(require("game.core.session").current)      -- the grid pick survives a retry of the same race
        require("game.app.race_options").refresh(true);state.result=nil
          if self.loader.loaded then msg.post(self.loader.loaded.proxy,"set_time_step",{factor=1,mode=0}) end
          require("game.core.audio.session").pause(false)
          devices.clear();msg.post(self.race_url,"shell_control",{command="retry"});M.enter(self,require("game.app.race_options").intro_mode()=="show" and "RACE_INTRO" or "RACE")
    elseif command=="help" then M.enter(self,"HELP")
    elseif command=="help_back" then M.enter(self,"PAUSE")
    elseif command=="replay_intro" then
        self.replay=true;M.enter(self,"INTRO");msg.post("@render:","active_camera",{clear=true});sound.play("#pulse")
    elseif command=="save_settings" then
        if state.settings_controls_changed then devices.clear();state.settings_controls_changed=nil end
        preferences.apply(state.settings)
        local old_error=state.error
        state.error=not preferences.save(state.settings) and "Settings apply now; saving is unavailable." or nil
        require("game.app.settings_probe").report(state.settings)
        if old_error~=state.error then state.revision=state.revision+1 end
    end
end
return M
