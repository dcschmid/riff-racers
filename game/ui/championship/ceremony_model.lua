-- Pure view-model of the championship finale. The champion is the first row of the SERIES table (rules.table); the winner of
-- the last race is never consulted, so a race winner can never be shown as champion (tests/championship_finish.lua).
local rules=require "game.core.championship.rules"
local definitions=require "game.core.racers.definitions"
local select_model=require "game.ui.track_select.model"
local M={}
local function name(id) local d=definitions.driver(id);return d and d.display_name or id end
function M.build(run,world)
    local rows=rules.table(run)
    local champion=rows[1]
    local m={rows=rows,slots={},champion={driver_id=champion.driver_id,name=string.upper(name(champion.driver_id)),points=champion.points,wins=champion.wins}}
    m.kicker=string.upper(world and world.name or "CHAMPIONSHIP").." / FINAL SHOW"
    for i=1,math.min(3,#rows) do
        local r=rows[i];m.slots[i]={place=i,driver_id=r.driver_id,name=string.upper(name(r.driver_id)),points=r.points,wins=r.wins,filled=true}
    end
    for _,r in ipairs(rows) do
        if r.driver_id==run.driver_id then
            m.you={place=r.position,points=r.points,wins=r.wins,ordinal=select_model.ordinal(r.position),behind=champion.points-r.points}
        end
    end
    m.player_is_champion=m.you~=nil and m.you.place==1
    m.title="WORLD CHAMPION"
    m.sub=(m.player_is_champion and "YOU WON THE TITLE / " or "")..m.champion.points.." POINTS / "..m.champion.wins.." WINS"
    if m.player_is_champion then m.verdict="TITLE WON"
    else m.verdict=m.you and (m.you.behind>0 and (m.you.behind.." PTS BEHIND") or "LEVEL ON POINTS") or "" end
    m.reveal="AND THE WORLD CHAMPION IS..."
    return m
end
return M
