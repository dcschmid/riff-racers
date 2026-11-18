-- Development-only, isolated native journey. Autoplay drives ordinary controls through the real Bullet race.
-- No finish injection, gate teleportation, shortened laps or synthetic classifications.
local state=require "game.app.state"
local manager=require "game.core.championship.manager"
local M={}
-- The classification of the race that just finished, cross-checked against the real session once (no synthetic result is accepted).
local function cross_check(self,run)
    local r=state.result
    self.champ_result_for=r.race_id
    assert(r.finalized and not r.championship_error and not r.save_pending and #r.standings==12)
    local session=require("game.core.session").current
    assert(session,"the race session must still exist when the finished race is cross-checked")
    for _,row in ipairs(r.standings) do
        for i,e in ipairs(session.entries) do if row.driver_id==e.driver then
            local d=session.race.drivers[i]
            assert(row.position==d.position and (row.status~="finished" or row.total_time==d.finish_time and d.finished))
        end end
    end
    local rows={}
    for i,row in ipairs(r.standings) do
        rows[i]={driver_id=row.driver_id,position=row.position,status=row.status,points=row.championship_points,total_time=row.total_time}
    end
    print("CHAMP_NATIVE_RESULT "..json.encode({index=#run.results,track=r.track_id,rows=rows}))
end
function M.update(self,flow)
    local config=require("game.core.build_info").dev_config
    if config("racing.championship_probe","0")~="1" then return end
    assert(config("racing.preferences",""):match("^championship%-probe%-"),"Championship probe requires an isolated profile")
    local current=state.current
    local run=manager.active(state.settings,"metal")
    if current=="INTRO" then flow.command(self,"intro_done")
    elseif current=="TITLE" then flow.command(self,"title_done")
    elseif current=="MAIN_MENU" then
        if run then state.champ_world="metal";flow.command(self,"champ_continue") else flow.command(self,"championship") end
    elseif current=="CHAMPIONSHIP_SETUP" and self.state_time>1 then
        if state.champ_step=="world" then flow.command(self,"champ_world:metal")

        else state.champ_driver=config("racing.championship_driver","imani_reed");state.champ_difficulty=config("racing.championship_difficulty","warm_up");flow.command(self,"champ_start") end
    elseif current=="RACE" and self.champ_probe_track~=state.launch.track_id then
        local session=require("game.core.session").current
        assert(#session.karts==12 and session.track.laps==require("game.core.race.difficulty").get(run.difficulty).lap_count)
        self.champ_probe_track=state.launch.track_id
        print(string.format("CHAMP_NATIVE_START index=%d track=%s grid=12 laps=%d difficulty=%s",#run.results+1,state.launch.track_id,session.track.laps,run.difficulty))
        -- Accelerate the entire native collection, retaining its fixed simulation/physics steps.
        msg.post(self.loader.loaded.proxy,"set_time_step",{factor=4,mode=0})
    elseif current=="REWIND_OFFER" and state.results_final and state.result and self.champ_result_for~=state.result.race_id then
        -- Riff Rewind (2026-11-09) shows its highlights offer between the finish and RESULTS, and the race session is already gone when RESULTS opens: the
        -- classification is cross-checked against the real session here, on the first frame of the offer (the result is final, the race proxy still alive).
        cross_check(self,run)
    elseif current=="REWIND_OFFER" and self.state_time>1 then
        -- This journey is about the championship, so the player takes SKIP (the offer's own command, as tools/validation/menu_finish_probe.py does with Esc).
        -- Without it the probe waited here forever.
        flow.command(self,"rewind_skip")
    elseif current=="RESULTS" and state.results_final then
        local r=state.result
        if self.champ_result_for~=r.race_id then
            cross_check(self,run)       -- a race without highlights goes straight to RESULTS: the race proxy is still alive on this first frame
        elseif self.state_time>4 then
            -- The player's one press on the podium screen: NEXT RACE, or the FINALE after race five.
            assert(run and #require("game.core.championship.rules").table(run)==12)
            local stop=tonumber(config("racing.championship_stop_after","0"))
            if stop==#run.results then print("CHAMP_NATIVE_CHECKPOINT races="..#run.results);sys.exit(0)
            elseif run.completed then flow.command(self,"champ_ceremony") else flow.command(self,"champ_next") end
        end
    elseif current=="CHAMPIONSHIP_STANDINGS" and self.state_time>3 then
        -- Reached from the hub (a completed series reopened after a restart) or from Continue: the series table is intact.
        assert(run and #require("game.core.championship.rules").table(run)==12)
        if run.completed then flow.command(self,"champ_ceremony") else flow.command(self,"champ_continue") end
    elseif current=="CHAMPIONSHIP_CEREMONY" and self.state_time>(run.ceremony_seen and 3 or 12) then
        print("CHAMP_NATIVE_CHAMPION "..run.champion_id);flow.command(self,"champ_finish")
    elseif current=="CAREER" and self.state_time>3 then
        local s=require("game.core.progression.career").overview(state.settings)
        assert(s.completed==1 and s.races==5 and s.attempts==1 and run.ceremony_seen)
        print("CHAMP_NATIVE_PASS "..json.encode(s));sys.exit(0)
    end
end
return M
