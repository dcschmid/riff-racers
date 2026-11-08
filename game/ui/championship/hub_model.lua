-- Pure view-model of the championship hub (the "Meisterschaftszentrale"): world, chosen driver, difficulty, the five-race route with
-- real results, series standing and the one primary action. Navigation rows are plain data so tests can walk every focus path.
local worlds=require "game.core.championship.worlds"
local rules=require "game.core.championship.rules"
local manager=require "game.core.championship.manager"
local difficulty=require "game.core.race.difficulty"
local catalog=require "game.content.catalog"
local driver_info=require "game.ui.championship.driver_info"
local select_model=require "game.ui.track_select.model"
local M={}
local function upper(s) return string.upper(s or "") end
function M.build(state,profile)
    local available=worlds.available();local w=worlds.get(state.champ_world) or available[1]
    if not w then return {worlds=available,drivers={}} end
    local run=profile.championships.active[w.world_id]
    local active=run~=nil and not run.completed
    local selected=active and run.driver_id or state.champ_driver or run and run.driver_id or require("game.core.racers.roster").default_player().driver
    local tier=active and run.difficulty or state.champ_difficulty or run and run.difficulty or profile.difficulty
    if difficulty.index(tier)==0 then tier=difficulty.default_id end
    local m={world=w,worlds=available,run=run,active=active,completed=run~=nil and run.completed==true,locked=active,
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
    for i,id in ipairs(w.track_ids) do
        local track=catalog.track(id)
        local state_="later"
        if run and i<=#run.results then state_="done" elseif (run==nil or not run.completed) and i==(run and #run.results or 0)+1 then state_="next" end
        local r=own[i]
        m.route[i]={index=i,track_id=id,name=upper(track and track.name or id),texture=track and track.texture,state=state_,
            position=r and r.status=="finished" and r.position or nil,points=r and r.points or nil,status=r and r.status or nil,
            ordinal=r and r.status=="finished" and select_model.ordinal(r.position) or nil}
    end
    if run then
        local table_=rules.table(run);local mine
        for _,row in ipairs(table_) do if row.driver_id==run.driver_id then mine=row end end
        m.series={position=mine.position,points=mine.points,races=#run.results,leader=table_[1].driver_id,leader_points=table_[1].points}
    end
    local next_route=m.route[(run and #run.results or 0)+1]
    if active then
        m.primary={label="CONTINUE CHAMPIONSHIP",command="champ_resume:"..w.world_id,sub="RACE "..(#run.results+1).." OF "..m.total.." / "..(next_route and next_route.name or "")}
        m.secondary={{label="STANDINGS",command="champ_table"},{label="NEW CHAMPIONSHIP",command="champ_start"}}
    elseif m.completed then
        m.primary={label="START NEW CHAMPIONSHIP",command="champ_start",sub=m.total.." RACES / "..upper(m.tier.name).." / "..m.tier.laps.." LAPS"}
        m.secondary={{label="WATCH THE FINALE",command="champ_ceremony"},{label="FINAL STANDINGS",command="champ_table"}}
    else
        m.primary={label="START CHAMPIONSHIP",command="champ_start",sub="RACE 1 OF "..m.total.." / "..(next_route and next_route.name or "")}
        m.secondary={}
    end
    if #available>1 then m.secondary[#m.secondary+1]={label="WORLDS",command="champ_worlds"} end
    m.secondary[#m.secondary+1]={label="BACK",command="champ_back"}
    return m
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
-- Driver grid: 12 cards in 4 columns x 3 rows (indices 1..12) plus the Select button (13). Left/right wrap inside a row, up from the first
-- row and down from the last row reach Select, up from Select returns to the grid.
function M.grid_move(i,name)
    local c,r=(i-1)%4,math.floor((i-1)/4)
    if i==13 then return name=="up" and 12 or 13 end
    if name=="left" then return r*4+(c-1)%4+1 elseif name=="right" then return r*4+(c+1)%4+1
    elseif name=="up" then return r>0 and i-4 or 13 elseif name=="down" then return r<2 and i+4 or 13 end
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
