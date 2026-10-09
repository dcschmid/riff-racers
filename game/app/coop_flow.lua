local state=require "game.app.state"
local devices=require "game.core.input.devices"
local content=require "game.content.catalog"
local tour=require "game.core.coop.tour"
local M={}
local function select_track(id)
    local track=content.track(id)
    for i,w in ipairs(content.worlds) do if w.id==track.world_id then state.world_index=i end end
    for i,t in ipairs(content.for_world(track.world_id)) do if t.id==id then state.track_index=i end end
end
function M.humans()
    local out={}
    for i=1,2 do local e=require("game.content.racers").entries[i];out[i]={player_slot=i,driver_id=e.driver,kart_id=e.kart} end
    return out
end
function M.command(self,command,flow)
    -- coop_back is the same trip as coop_lobby, named separately only so it makes the Back sound (ui/common/commands.lua).
    if command=="coop_lobby" or command=="coop_back" then
        if state.mode~="coop" or state.current=="MAIN_MENU" then devices.lobby();state.lobby_input_kind=nil end
        state.mode="coop";state.tour_pending=nil;state.tour_run=nil;state.lobby_notice=nil;flow.showcase(self,"COOP_LOBBY")
    elseif command=="coop_select" then
        -- Back from a co-op Single Race setup: the joined devices stay as they are.
        state.mode="coop";state.tour_pending=nil;state.tour_run=nil;flow.showcase(self,"COOP_SELECT")
    elseif command=="coop_single" then
        state.tour_pending=nil;state.tour_run=nil;state.track_stage="world";flow.showcase(self,"TRACK_SELECT")
    elseif command=="coop_tour" then
        state.tour_pending=true;state.tour_run=nil;select_track(tour.tracks("metal_world_1")[1]);flow.enter(self,"DIFFICULTY")
    elseif command=="coop_resume" or command=="tour_next" then
        local run=state.settings.coop_tours.active
        if run and tour.next(run) and devices.ready() then
            state.mode="coop";state.tour_pending=nil;state.tour_run=run;select_track(tour.next(run));flow.launch(self,false)
        else flow.enter(self,"COOP_LOBBY") end
    else return false end
    return true
end
function M.launch()
    if state.mode~="coop" then return end
    if state.tour_pending then
        state.tour_run=tour.start(state.settings,"metal_world_1",state.settings.difficulty,state.settings.assists,M.humans())
        state.tour_pending=nil;require("game.app.preferences").save(state.settings)
    end
    if state.tour_run then
        state.launch.humans=state.tour_run.humans
        state.launch.difficulty=state.tour_run.difficulty;state.launch.assists=state.tour_run.assists
        state.launch.tour={run_id=state.tour_run.run_id,leg=#state.tour_run.legs+1};state.launch.locked=true
    end
end
return M
