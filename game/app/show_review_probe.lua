-- Development-only visual fixture. Isolated memory profile; synthetic data is never a race-completion claim.
local state=require "game.app.state"
local manager=require "game.core.championship.manager"
local rules=require "game.core.championship.rules"
local M={}
function M.boot(self,flow,mode)
    local config=require("game.core.build_info").dev_config
    assert(config("racing.preferences",""):match("^show%-review%-"),"Show review requires an isolated profile")
    require("game.core.progression.profile").read_only=config("racing.show_write","0")~="1"
    self.show_review=true
    state.settings=require("game.core.progression.profile").sanitize({})
    state.champ_world="metal";state.world_index=1
    local champion=config("racing.show_champion","mika_blaze")
    local player=config("racing.show_player","mika_blaze")
    local run=assert(manager.start(state.settings,"metal",player,"headliner"))
    local order={champion};for _,id in ipairs(rules.grid()) do if id~=champion then order[#order+1]=id end end
    local last
    for race=1,(mode=="standings" or mode=="hubrun") and 2 or mode=="results" and 3 or (mode=="selection" or mode=="pick" or mode=="world" or mode=="quick") and 0 or 5 do
        local r=require("game.app.results_probe").result({grid="12",difficulty=run.difficulty},state.settings)
        r.driver_id=player;r.track_id=manager.next(run);r.world_id=run.world_id;r.lap_count=7;r.finalized=true
        r.race_id=manager.race_id(run);r.championship={instance_id=run.instance_id,race_index=race}
        for i,id in ipairs(order) do
            local position=i
            if race==2 and i<=3 then position=i%3+1 end
            local d=require("game.core.racers.definitions").driver(id)
            local status=i==12 and "dnf" or i==11 and "dsq" or "finished"
            r.standings[i]={driver_id=id,driver_name=d.display_name,position=position,status=status,is_player=id==player,
                total_time=222.8+position*1.7,best_lap=32.8+position*.1,championship_points=rules.score(position,status)}
            if id==player then r.player_position=position end
        end
        table.sort(r.standings,function(a,b) return a.position<b.position end)
        assert(manager.accept(state.settings,r));last=r
    end
    last=last or {track_id=manager.next(run),standings={}}
    -- Fresh hub / driver select: no series exists yet.
    if mode=="selection" or mode=="pick" or mode=="world" or mode=="quick" then state.settings.championships.active.metal=nil end
    state.result=last;state.result_page="results";state.results_final=true
    state.launch={world_id=run.world_id,track_id=last.track_id,driver_id=player,mode="solo"}
    state.champ_driver=player;state.champ_difficulty="headliner";state.champ_step="setup"
    if mode=="ceremony" then state.ceremony_skip=false;flow.showcase(self,"CHAMPIONSHIP_CEREMONY")
    elseif mode=="standings" then flow.showcase(self,"CHAMPIONSHIP_STANDINGS")
    elseif mode=="results" then
        state.podium=require("game.ui.championship.stage_data").race(last,player);state.ceremony_skip=false
        flow.showcase(self,"RESULTS")
    elseif mode=="career" then state.career_world=nil;flow.showcase(self,"CAREER")
    elseif mode=="trophy" then state.career_trophy="headliner";flow.showcase(self,"CAREER")
    elseif mode=="world" then state.champ_step="world";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif mode=="quick" then
        -- A Quick Race finish: a synthetic committed solo result (real campaign rules) shown on the real 3D podium.
        local r=require("game.app.results_probe").result({track="iron_chorus",grid="12",difficulty="headliner",pos=config("racing.show_pos","2"),fans="1250",record="1"},state.settings)
        require("game.core.results.complete").commit(r,state.settings,function() return true end)
        state.result,state.result_page,state.results_final=r,"podium",true
        state.launch={world_id=r.world_id,track_id=r.track_id,driver_id=r.driver_id,kart_id=r.kart_id,mode="solo",race_id=r.race_id}
        state.podium=require("game.ui.championship.stage_data").race(r,r.driver_id);state.ceremony_skip=false
        flow.showcase(self,"RESULTS")
    elseif mode=="pick" then state.champ_step="driver";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    elseif mode=="hubrun" then state.champ_step="setup";flow.showcase(self,"CHAMPIONSHIP_SETUP")
    else flow.showcase(self,"CHAMPIONSHIP_SETUP") end
    print("SHOW_REVIEW_FIXTURE "..mode.." champion="..tostring(run.champion_id))
end
function M.update(self)
    if self.show_revision==state.revision then return end
    self.show_revision=state.revision
    local run=manager.active(state.settings,"metal")
    if not run then print("SHOW_DATA "..json.encode({screen=state.current,races=0}));return end
    local s=require("game.core.progression.career").overview(state.settings)
    print("SHOW_DATA "..json.encode({screen=state.current,races=#run.results,points=s.points,titles=s.titles,completed=s.completed,
        seen=run.ceremony_seen,table=rules.table(run),next_track=manager.next(run)}))
end
return M
