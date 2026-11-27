local state=require "game.app.state"
local bridge=require "game.core.session"
local config=require "game.content.foundation.results"
local complete=require "game.core.results.complete"
local preferences=require "game.app.preferences"
local participants=require "game.core.race.participants"
local M={}
-- A finalized championship race trades its race proxy for the 3D podium once the RESULTS screen is up (never during the coast).
local function podium(self)
    if require("game.app.rewind_flow").pending() then return end
    local r=state.result
    if state.current=="RESULTS" and state.results_final and state.podium and r and not r.championship_error
        and r.mode~="coop" and self.podium_for~=r.race_id then
        self.podium_for=r.race_id
        require("game.app.flow").podium(self,state.podium)
    end
end
function M.update(self,enter)
    if state.rewind_library_play or state.rewind_loaded then return end
    podium(self)
    local session=bridge.current;if not session then return end
    local d=session.race.drivers[1]
    if state.current=="RACE" and participants.finished(session) then
        state.result=nil;state.result_page="standings";state.results_final=false
        msg.post(self.race_url,"shell_control",{command="clear_input"});enter(self,"RACE_FINISH")
    elseif state.current=="RACE_FINISH" and self.state_time>=config.coast_seconds then enter(self,"RESULTS") end
    if (state.current=="RACE_FINISH" or state.current=="RESULTS") and not state.results_final then
          if session.race.phase=="finished" or session.race.elapsed-participants.last_finish(session)>=config.classification_timeout then
            state.result=require("game.app.result").snapshot(session,state.launch,state.settings)
            local r=state.result
            r.finalized=true
            local source=r.mode=="coop" and state.settings.coop_records.teams or state.settings.records
            local old_total,old_lap=require("game.core.progression.records").times((source[r.track_id] or {}).overall,r.track_id,r.lap_count)
            local pb=old_total and r.total_time<old_total or old_lap and r.best_lap and r.best_lap<old_lap
            r.record_broken=pb and true or false
            if complete.commit(r,state.settings,preferences.save) then
                local audio=require "game.core.audio.service"
                -- Solo plays its sounds from the staged reveal; co-op keeps its original pages and scheduled cues.
                if r.mode=="coop" then require("game.ui.results.cues").classified(r) end
                -- (S4-31) co-op: the classified table IS the visible moment. Solo: the stinger belongs to the moment the winner steps up on the podium (ui/championship/finish.lua), not to the classification
                if r.mode=="coop" and r.player_position==1 then audio.music_hook("victory",{result=r.race_id}) end
                local cp=r.campaign
                if cp then
                    state.new_unlock=cp.unlocked_id
                    if self.probe then
                        print(string.format("SHELL_CAMPAIGN track=%s position=%d trophy=%s improved=%s unlocked=%s world_complete=%s world_perfect=%s",cp.track_id,cp.position,
                            tostring(cp.trophy),tostring(cp.improved),tostring(cp.unlocked_id),tostring(cp.world_complete),tostring(cp.world_perfect)))
                    end
                end
            end
            if session.debug_scoring then
                print("RIFF_PROGRESSION awarded="..state.result.progression_earned)
                for _,c in ipairs(state.result.challenges_completed) do print("RIFF_CHALLENGE completed="..c.id) end
            end
            -- Solo opens on the RESULTS page; the live table above was only the waiting room for the field.
            -- A Quick Race ends on the podium; a championship race keeps its own classification page.
            if r.mode~="coop" and state.result_page=="standings" then state.result_page=r.championship and "results" or "podium" end
            -- Solo races (championship or Quick Race) end on the 3D podium; the occupants are the finalized top three.
            if r.mode~="coop" and not r.championship_error then state.podium=require("game.ui.championship.stage_data").race(r,r.driver_id) end
            state.results_final=true;state.revision=state.revision+1
            require("game.app.rewind_flow").finish(self,session,enter)
              msg.post(self.race_url,"shell_control",{command="pause"})
              if self.loader.loaded then msg.post(self.loader.loaded.proxy,"set_time_step",{factor=0,mode=0}) end
              require("game.core.audio.session").pause(true)
            if self.probe then print("SHELL_RESULTS_FINAL fans="..state.result.progression_earned.." rows="..#state.result.standings) end
        end
    end
end
return M
