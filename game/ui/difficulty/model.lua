-- One active difficulty for both presentation and launch. `committed` remains the public selected index
-- used by Driving Assists; focus never creates a second preview value.
-- Tier data (grid, laps, AI, Fans, character) stays in difficulties.json; only presentation tone lives here and an
-- unknown or new tier falls back to a rank-derived tone, so adding a tier never breaks the screen.
local difficulty=require "game.core.race.difficulty"
local progression=require "game.content.foundation.progression"
local M={}
M.PRESENT={
    warm_up={tone="soft"},
    opening_act={tone="standard"},
    headliner={tone="core"},
    encore={tone="hard"},
    legendary_set={tone="elite"},
}
M.TONES={soft=true,standard=true,core=true,hard=true,elite=true}
local SHORT={auto_recovery="RECOVERY",track_guidance="GUIDANCE"}
local function fallback_tone(rank,count,recommended)
    if recommended then return "core" end
    if rank==count then return "elite" end
    if rank==1 then return "soft" end
    return rank>count/2 and "hard" or "standard"
end
-- "+25% FANS EARNED" / "-25% FANS EARNED" / "BASE FANS EARNED": the reward side of the risk, from the multiplier.
function M.reward_note(multiplier)
    local pct=math.floor((multiplier-1)*100+.5)
    if pct==0 then return "BASE FANS EARNED" end
    return (pct>0 and "+" or "")..pct.."% FANS EARNED"
end
-- o: {track=<track runtime>,mode="solo"|"coop",committed=<difficulty id>,tour=<co-op tour pending>}
function M.build(o)
    local data=difficulty.data
    local count=#data
    local rows,max_fans,max_racers={},0,0
    for i,d in ipairs(data) do
        local racers,requested=difficulty.grid(o.track,d.id,o.mode)
        local present=M.PRESENT[d.id] or {}
        local recommended=d.id==difficulty.default_id
        rows[i]={index=i,id=d.id,name=string.upper(d.name),rank=i,count=count,recommended=recommended,
            tone=present.tone or fallback_tone(i,count,recommended),feel=d.character or "",
            racers=racers,laps=d.lap_count,requested=requested,capped=racers<requested,
            note=racers<requested and "TRACK LIMIT" or (o.tour and "LEG 1" or nil),
            fans=string.format("×%.2f",d.reward_multiplier),multiplier=d.reward_multiplier,reward_note=M.reward_note(d.reward_multiplier),
            skill=d.ai_skill,description=d.description}
        max_fans=math.max(max_fans,d.reward_multiplier);max_racers=math.max(max_racers,racers)
    end
    for _,row in ipairs(rows) do row.fans_frac=row.multiplier/max_fans;row.racers_frac=row.racers/max_racers end
    -- difficulty.get() resolves an unknown id to the default tier, so the index is never 0.
    local committed=difficulty.index(difficulty.get(o.committed).id)
    return {rows=rows,count=count,committed=committed,default=difficulty.index(difficulty.default_id),tour=o.tour and true or false}
end
function M.preview(m) return m.committed end
-- Horizontal selection stops at the ends; Down goes straight to Start. The action row is visually
-- BACK, ASSISTS, START (indices count+3, count+2, count+1). Only tier movement changes the selection.
function M.move(m,focus,name)
    local delta=(name=="left" and -1 or name=="right" and 1)
    if focus<=m.count then
        if delta then local i=math.max(1,math.min(m.count,m.committed+delta));return i,i end
        if name=="down" then return m.count+1 end
        if name=="up" then return m.count+3 end
    else
        if name=="up" or name=="down" then return m.committed end
        if delta then return math.max(m.count+1,math.min(m.count+3,focus-delta)) end
    end
end
function M.confirm_word(kind)
    return kind=="gamepad" and "A" or kind=="both" and "ENTER / A" or "ENTER"
end
function M.state_label(m,index) return index==m.committed and "SELECTED" or "" end
-- Keycap words while a tier row has focus (action buttons use the widget's default CONFIRM words).
M.TIER_HELP={
    keyboard={{"LEFT / RIGHT","DIFFICULTY"},{"ENTER","START RACE"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","DIFFICULTY"},{"A","START RACE"},{"B","BACK"}},
    both={{"LEFT / RIGHT / D-PAD","DIFFICULTY"},{"ENTER / A","START RACE"},{"ESC / B","BACK"}},
}
M.START_HELP={
    keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","START RACE"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"A","START RACE"},{"B","BACK"}},
    both={{"ARROWS / D-PAD","MOVE"},{"ENTER / A","START RACE"},{"ESC / B","BACK"}},
}
-- "RECOVERY ON  -  GUIDANCE OFF" for the committed summary; `assists` is state.settings.assists.
function M.assists_line(assists)
    local parts={}
    for _,a in ipairs(progression.assists) do
        local value=assists and assists[a.id]
        if type(value)~="boolean" then value=a.default end
        parts[#parts+1]=(SHORT[a.id] or string.upper(a.name)).." "..(value and "ON" or "OFF")
    end
    return table.concat(parts,"  -  ")
end
-- Top-right context lines (kept short: the block sits right-aligned under the title row).
-- o: {track_name,world_name,laps,tour}
function M.context(o)
    if o.tour then return {"CO-OP TOUR","DIFFICULTY AND ASSISTS LOCK WHEN IT STARTS"} end
    return {string.upper(o.track_name or ""),string.upper(o.world_name or "").."  -  "..(o.laps or 0).." LAPS"}
end
return M
