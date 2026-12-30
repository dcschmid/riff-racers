-- Pure view-model of the championship hub (the "Meisterschaftszentrale", UI sprint 2 package 08): world, chosen driver, difficulty, the five-race
-- route with real results, the series standing (place, points, leader, gap), what is wrong with a saved series, and the one primary action.
-- Navigation rows are plain data so tests can walk every focus path. Nothing here awards, scores or saves: places and points come from
-- core/championship/rules.lua exactly as the standings page reads them.
local worlds=require "game.core.championship.worlds"
local rules=require "game.core.championship.rules"
local manager=require "game.core.championship.manager"
local difficulty=require "game.core.race.difficulty"
local catalog=require "game.content.catalog"
local definitions=require "game.core.racers.definitions"
local driver_info=require "game.ui.championship.driver_info"
local select_model=require "game.ui.track_select.model"
local main_menu=require "game.ui.main_menu.model"
local M={}
local function upper(s) return string.upper(s or "") end
-- A driver's display name for the standing; a driver that left the roster (a save from before a roster change) is named by its id, never a nil.
local function name_of(id)
    local d=definitions.driver(id)
    return upper(d and definitions.short_name(id) or tostring(id):gsub("_"," "))
end
-- What the player reads for a result already driven: the place, or DNF / DSQ, and the points that race gave.
local function result_label(r)
    local what=r.status=="finished" and select_model.ordinal(r.position) or r.status=="dnf" and "DNF" or "DSQ"
    return what.."  /  +"..(r.points or 0).." PTS"
end
-- Why a saved series cannot be resumed (main_menu.resumable is the same check the flow's continue() makes) and what the hub tells the player.
M.BLOCKED={
    tracks={title="THIS SERIES CAN'T BE CONTINUED",line="THE WORLD'S TRACK LIST CHANGED SINCE IT WAS SAVED.",sub="REPLACES THE SAVED SERIES AFTER A QUESTION"},
    roster={title="THIS SERIES CAN'T BE CONTINUED",line="A DRIVER OF THIS SERIES IS NO LONGER IN THE GAME.",sub="REPLACES THE SAVED SERIES AFTER A QUESTION"},
    world={title="THIS SERIES CAN'T BE CONTINUED",line="ITS WORLD IS NOT INSTALLED.",sub="REPLACES THE SAVED SERIES AFTER A QUESTION"},
}
M.DAMAGED={title="THE SAVED SERIES CAN'T BE READ",line="YOUR CAREER AND TROPHIES ARE SAFE.",line2="A NEW CHAMPIONSHIP REPLACES THE DAMAGED SERIES.",
    sub="ASKS BEFORE IT REPLACES THE DAMAGED SERIES"}
-- The series standing as the hub's card shows it: {kicker, place, points, line, kept}. `m.series` holds the numbers (rules.table); nothing is recomputed here.
--   kicker  what the card is, with how far the series is; place the player's place ("3RD", "-" before the first race); points "33 PTS"
--   line    who leads and how far behind (or that the player leads); kept the sentence for a series that cannot be continued but is kept
function M.standing(m)
    local s,run=m.series,m.run
    local complete=run and run.completed==true
    local out={place="-",points="0 PTS"}
    if s.races==0 then
        out.kicker="SERIES STANDING  /  NO RACE FINISHED YET"
        out.line="THE FIRST RACE STARTS THE POINT COUNT"
        out.kept="YOUR SERIES: NO RACE FINISHED YET"
        return out
    end
    out.place=s.ordinal;out.points=s.points.." PTS"
    out.kicker=complete and "FINAL STANDING  /  "..m.total.." RACES" or "SERIES STANDING  /  "..s.races.." OF "..m.total.." RACES DONE"
    if s.position==1 then
        if complete then out.line="YOU ARE THE CHAMPION"
        elseif (s.ahead or 0)>0 then out.line="YOU LEAD  /  "..s.ahead.." AHEAD OF "..(s.second_name or "")
        else out.line="YOU LEAD  /  LEVEL WITH "..(s.second_name or "").." ON POINTS" end
    elseif complete then out.line="CHAMPION  "..s.leader_name.."  /  "..s.leader_points.." PTS"
    elseif s.gap>0 then out.line="LEADER  "..s.leader_name.."  /  "..s.leader_points.." PTS  /  "..s.gap.." BEHIND"
    else out.line="LEVEL WITH LEADER "..s.leader_name.." ON POINTS" end
    out.kept="YOUR SERIES: "..s.ordinal.." / "..s.points.." PTS AFTER "..s.races.." OF "..m.total.." RACES"
    return out
end
function M.build(state,profile)
    local available=worlds.available();local w=worlds.get(state.champ_world) or available[1]
    if not w then return {worlds=available,drivers={}} end
    local run=profile.championships.active[w.world_id]
    local active=run~=nil and not run.completed
    -- A running series the flow would refuse (changed track list, a driver gone) is shown with its results but cannot be continued: driver and difficulty
    -- are free again for the series that replaces it. A damaged save (kept by the loader under championships.recovery) is no series at all.
    local blocked=active and select(2,main_menu.resumable(run,w,definitions.available)) or nil
    local running=active and not blocked
    local recovery=(profile.championships.recovery or {})[w.world_id]~=nil and run==nil
    local selected=running and run.driver_id or state.champ_driver or run and run.driver_id or require("game.core.racers.roster").default_player().driver
    local tier=running and run.difficulty or state.champ_difficulty or run and run.difficulty or profile.difficulty
    if difficulty.index(tier)==0 then tier=difficulty.default_id end
    local m={world=w,worlds=available,run=run,active=active,completed=run~=nil and run.completed==true,locked=running,blocked=blocked,recovery=recovery,
        driver=driver_info.info(selected),driver_id=selected,difficulty=tier,tier_index=difficulty.index(tier),
        drivers={},total=#w.track_ids,points_max=rules.maximum(#w.track_ids)}
    local data=difficulty.get(tier);m.tier={id=tier,name=data.name,laps=data.lap_count,index=m.tier_index,count=#difficulty.data}
    for i,id in ipairs(rules.grid()) do m.drivers[i]=driver_info.info(id) end
    -- Route: every race with its real result once driven; the next one is highlighted.
    m.route={}
    local own={}
    if run then
        for i,race in ipairs(run.results) do
            for _,r in ipairs(race.rows) do if r.driver_id==run.driver_id then own[i]=r end end
        end
    end
    -- A series keeps its own track list (a saved one may differ from the world's now: then it is shown as it was driven and put on hold).
    for i,id in ipairs(run and run.track_ids or w.track_ids) do
        local track=catalog.track(id)
        local state_="later"
        if run and i<=#run.results then state_="done" elseif (run==nil or not run.completed) and i==(run and #run.results or 0)+1 then state_="next" end
        if blocked and state_=="next" then state_="later" end
        local r=own[i]
        m.route[i]={index=i,track_id=id,name=upper(track and track.name or id),texture=track and track.texture,state=state_,
            position=r and r.status=="finished" and r.position or nil,points=r and r.points or nil,status=r and r.status or nil,
            ordinal=r and r.status=="finished" and select_model.ordinal(r.position) or nil,
            -- the line under the name and the small state word in the card's corner
            label=state_=="done" and (r and result_label(r) or "DONE") or state_=="next" and "NEXT RACE" or blocked and "ON HOLD" or "LATER",
            chip=state_=="done" and "DONE" or nil}
    end
    if run then
        local table_=rules.table(run);local mine
        for _,row in ipairs(table_) do if row.driver_id==run.driver_id then mine=row end end
        local second=table_[2]
        m.series={position=mine.position,points=mine.points,races=#run.results,leader=table_[1].driver_id,leader_points=table_[1].points,
            count=#table_,ordinal=select_model.ordinal(mine.position),gap=table_[1].points-mine.points,leader_name=name_of(table_[1].driver_id),
            second_name=second and name_of(second.driver_id) or nil,ahead=second and mine.position==1 and mine.points-second.points or nil}
        m.standing=M.standing(m)
    end
    local next_route=m.route[(run and #run.results or 0)+1]
    if running then
        m.primary={label="CONTINUE CHAMPIONSHIP",command="champ_resume:"..w.world_id,sub="RACE "..(#run.results+1).." OF "..m.total.." / "..(next_route and next_route.name or "")}
        m.secondary={{label="STANDINGS",command="champ_table"},{label="NEW CHAMPIONSHIP",command="champ_start"}}
    elseif blocked then
        -- Continue would be refused; the one honest primary action is the new series, which still asks before it replaces the saved one (champ_start).
        m.primary={label="START NEW CHAMPIONSHIP",command="champ_start",sub=(M.BLOCKED[blocked] or M.BLOCKED.world).sub}
        m.secondary={{label="STANDINGS",command="champ_table"}}
        m.notice={kind=blocked,title=(M.BLOCKED[blocked] or M.BLOCKED.world).title,line=(M.BLOCKED[blocked] or M.BLOCKED.world).line,
            line2=m.standing and m.standing.kept or nil}
    elseif m.completed then
        local sub=m.total.." RACES / "..upper(m.tier.name).." / "..m.tier.laps.." LAPS"
        if run.ceremony_seen then
            m.primary={label="START NEW CHAMPIONSHIP",command="champ_start",sub=sub}
            m.secondary={{label="WATCH THE FINALE",command="champ_ceremony"},{label="FINAL STANDINGS",command="champ_table"}}
        else
            -- The finale of a finished series was never watched: it is the next thing to do, and a new series must not be one stray Enter away from skipping it.
            m.primary={label="WATCH THE FINALE",command="champ_ceremony",sub=m.standing.line}
            m.secondary={{label="FINAL STANDINGS",command="champ_table"},{label="NEW CHAMPIONSHIP",command="champ_start"}}
        end
    else
        m.primary={label="START CHAMPIONSHIP",command="champ_start",sub="RACE 1 OF "..m.total.." / "..(next_route and next_route.name or "")}
        m.secondary={}
        if recovery then
            m.primary.sub=M.DAMAGED.sub
            m.notice={kind="damaged",title=M.DAMAGED.title,line=M.DAMAGED.line,line2=M.DAMAGED.line2}
        end
    end
    if #available>1 then m.secondary[#m.secondary+1]={label="WORLDS",command="champ_worlds"} end
    m.secondary[#m.secondary+1]={label="BACK",command="champ_back"}
    return m
end
-- Widths of the secondary buttons and the gap between them: hub.lua draws them in one row of `width` units; the test pins that no state squeezes them together.
function M.secondary_layout(secondary,width)
    local widths,total={},0
    for i,s in ipairs(secondary) do widths[i]=math.max(100,#s.label*11+44);total=total+widths[i] end
    return widths,(#secondary>1) and math.min(14,(width-total)/(#secondary-1)) or 0
end
-- Focus rows of the hub (top to bottom). Row 1 may be absent while a series locks driver and difficulty.
function M.rows(m)
    local rows={}
    if not m.locked then rows[#rows+1]={kind="driver"};rows[#rows+1]={kind="difficulty"} end
    rows[#rows+1]={kind="primary"}
    rows[#rows+1]={kind="secondary",count=#m.secondary}
    return rows
end
-- (row, column) after a direction key; returns the new row, column. Left/right only act on the difficulty and the secondary row.
function M.move(m,row,col,name)
    local rows=M.rows(m);local r=rows[row]
    if name=="up" then row=math.max(1,row-1);col=1
    elseif name=="down" then row=math.min(#rows,row+1);col=1
    elseif r.kind=="secondary" and (name=="left" or name=="right") then col=(col-1+(name=="left" and -1 or 1))%r.count+1 end
    return row,col
end
-- Driver grid: 12 cards in 4 columns x 3 rows (indices 1..12), the Select button (13, under the stage) and the Back button (14, under the grid).
-- Left/right wrap inside a row; up from the first row and down from the last row reach Back (left half of the grid) or Select (right half);
-- from Select up returns to the grid, left reaches Back; from Back up returns to the grid, right reaches Select.
function M.grid_move(i,name)
    local c,r=(i-1)%4,math.floor((i-1)/4)
    if i==13 then return name=="up" and 12 or name=="left" and 14 or 13 end
    if i==14 then return name=="up" and 9 or name=="right" and 13 or 14 end
    local edge=c<2 and 14 or 13
    if name=="left" then return r*4+(c-1)%4+1 elseif name=="right" then return r*4+(c+1)%4+1
    elseif name=="up" then return r>0 and i-4 or edge elseif name=="down" then return r<2 and i+4 or edge end
    return i
end
-- Difficulty cycles with left/right while its row is focused and the series is not locked.
function M.cycle_tier(m,name)
    if m.locked then return m.difficulty end
    local step=name=="left" and -1 or 1
    local index=(m.tier_index-1+step)%#difficulty.data+1
    return difficulty.data[index].id
end
return M
