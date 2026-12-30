-- Opt-in native launch matrix: every difficulty, unmodified distance/grid, aborted before any classification.
local state=require "game.app.state"
local M={}
function M.update(self,flow)
    local cfg=require("game.core.build_info").dev_config
    if cfg("racing.championship_format_probe","0")~="1" then return end
    assert(cfg("racing.preferences",""):match("^championship%-probe%-"),"Format probe requires isolated profile")
    local i=self.champ_format_index or 1
    local tier=require("game.core.race.difficulty").data[i]
    if state.current=="INTRO" then flow.command(self,"intro_done")
    elseif state.current=="TITLE" then flow.command(self,"title_done")
    elseif state.current=="MAIN_MENU" then
        if not tier then
            local summary=require("game.core.progression.career").overview(state.settings)
            assert(summary.points==0 and summary.completed==0 and summary.attempts==5)
            require("game.app.championship_save_probe").check()
            print("CHAMP_FORMAT_PASS five native formats; aborted races award no championship or career points");sys.exit(0)
        else
            state.settings.assists.auto_recovery=false;state.settings.assists.track_guidance=false
            flow.command(self,"championship")
        end
    elseif state.current=="CHAMPIONSHIP_SETUP" then
        if state.champ_step=="world" then flow.command(self,"champ_world:metal")

        elseif state.champ_step=="setup" then state.champ_driver="daniel_stormforge";state.champ_difficulty=tier.id;flow.command(self,"champ_start")
        elseif state.champ_step=="confirm" then flow.command(self,"champ_restart") end
    elseif state.current=="RACE" and self.state_time>.3 then
        local session=require("game.core.session").current
        assert(#session.race.drivers==12 and session.track.laps==tier.lap_count and session.entries[1].driver=="daniel_stormforge")
        assert(not session.assists.auto_recovery and not session.assists.track_guidance,"Championship preserves configured assists")
        assert(session.difficulty.id==tier.id and #state.settings.championships.active.metal.results==0)
        print(string.format("CHAMP_FORMAT difficulty=%s laps=%d grid=12 driver=daniel_stormforge",tier.id,session.track.laps))
        self.champ_format_index=i+1;flow.command(self,"main_menu")
    end
end
return M
