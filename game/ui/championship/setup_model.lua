-- One visible setup: installed world, canonical driver, difficulty and a direct Start action.
local worlds=require "game.core.championship.worlds"
local definitions=require "game.core.racers.definitions"
local difficulty=require "game.core.race.difficulty"
local rules=require "game.core.championship.rules"
local M={columns=4}
function M.build(state,profile)
    local available=worlds.available();local w=worlds.get(state.champ_world) or available[1]
    if not w then return {worlds=available,drivers={}} end
    local run=profile.championships.active[w.world_id]
    local selected=state.champ_driver or run and run.driver_id or require("game.core.racers.roster").default_player().driver
    local tier=state.champ_difficulty or run and run.difficulty or profile.difficulty
    if difficulty.index(tier)==0 then tier=difficulty.default_id end
    local m={world=w,worlds=available,drivers={},driver_id=selected,difficulty=tier,run=run,driver_index=1,
        tier_index=difficulty.index(tier),first_tier=13,last_tier=17,start=18,saved=run and 19 or nil}
    for i,id in ipairs(rules.grid()) do
        local d=definitions.driver(id)
        m.drivers[i]={id=id,name=d.display_name,number=d.roster_index,color=d.colors and d.colors.accent}
        if id==selected then m.driver_index=i end
    end
    m.driver_id=m.drivers[m.driver_index].id
    m.back=run and 20 or 19;m.world_button=#available>1 and m.back+1 or nil
    m.last_action=m.back
    if not m.world_button then m.info_button=m.back+1;m.last_action=m.info_button end
    return m
end
function M.driver_rect(i) return {x=60+(i-1)%4*166,y=449-math.floor((i-1)/4)*112,w=154,h=102} end
function M.tier_rect(i) return {x=60+(i-1)*232,y=140,w=222,h=44} end
function M.group(m,index)
    if index<=12 then return "driver" end
    if index<=m.last_tier then return "difficulty" end
    return (index==m.world_button or index==m.info_button) and "world" or "actions"
end
function M.move(m,index,name)
    local group=M.group(m,index)
    if name=="page_next" or name=="page_prev" then
        local groups=m.world_button and {m.world_button,m.driver_index,m.first_tier+m.tier_index-1,m.start}
            or {m.driver_index,m.first_tier+m.tier_index-1,m.start}
        local current=group=="world" and 1 or group=="driver" and (#groups==4 and 2 or 1)
            or group=="difficulty" and #groups-1 or #groups
        return groups[(current-1+(name=="page_next" and 1 or -1))%#groups+1]
    end
    local to
    if group=="driver" then
        local row,col=math.floor((index-1)/4),(index-1)%4
        if name=="left" or name=="right" then to=row*4+(col+(name=="left" and -1 or 1))%4+1
        elseif name=="up" then to=row==0 and (m.world_button or m.start) or index-4
        elseif name=="down" then to=row==2 and m.first_tier+m.tier_index-1 or index+4 end
    elseif group=="difficulty" then
        if name=="left" or name=="right" then to=m.first_tier+(index-m.first_tier+(name=="left" and -1 or 1))%5
        elseif name=="up" then to=m.driver_index elseif name=="down" then to=m.start end
    elseif group=="world" then
        if name=="down" then to=m.driver_index elseif name=="up" then to=m.start end
        if name=="left" then to=m.back elseif name=="right" then to=m.start end
    else
        if name=="left" or name=="right" then to=m.start+(index-m.start+(name=="left" and -1 or 1))%(m.last_action-m.start+1)
        elseif name=="up" then to=m.first_tier+m.tier_index-1 elseif name=="down" then to=m.driver_index end
    end
    return to
end
return M
