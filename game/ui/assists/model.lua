-- Pure view-model for the Driving Assists screen: rows from the configured assists, the state-specific effect
-- copy, toggling and the origin-dependent kicker. No gui calls; unit-tested in tests/setup_model.lua.
-- Assists never touch progression, so the screen can promise it (guarded by a test over the track challenges).
local progression=require "game.content.foundation.progression"
local tuning=require "game.core.kart.tuning"
local M={}
-- What each assist does in each state, checked against main/runtime.lua (stuck reset after
-- tuning.recovery_timeout; falling out of the world and AI recovery always stay on) and the HUD guidance text.
local EFFECT={
    auto_recovery={
        on=string.format("Resets your kart after %g seconds stuck.",tuning.recovery_timeout),
        off="Recover manually when stuck. Falling out of the world still resets you.",
    },
    track_guidance={
        on="Shows the next checkpoint and route hints on screen.",
        off="No on-screen guidance. Read the road and checkpoints yourself.",
    },
}
function M.effect(id,on)
    local e=EFFECT[id]
    if e then return on and e.on or e.off end
    for _,a in ipairs(progression.assists) do
        if a.id==id then return on and a.description or "Turned off." end
    end
    return ""
end
local function value(settings,a)
    local v=settings and settings.assists and settings.assists[a.id]
    if type(v)~="boolean" then return a.default end
    return v
end
-- settings: state.settings (profile). o: {origin=state.assists_return,tour=state.tour_pending}
function M.build(settings,o)
    o=o or {}
    local rows={}
    for i,a in ipairs(progression.assists) do
        local on=value(settings,a)
        rows[i]={index=i,id=a.id,name=string.upper(a.name),on=on,default=a.default,description=a.description,
            effect=M.effect(a.id,on),alt_label=on and "IF YOU SWITCH IT OFF" or "IF YOU SWITCH IT ON",alt_effect=M.effect(a.id,not on),
            chip=a.default and "ON BY DEFAULT" or "OFF BY DEFAULT"}
    end
    return {rows=rows,count=#rows,from_setup=o.origin=="DIFFICULTY",tour=o.tour and true or false,
        paused=o.paused and true or false,locked=o.locked and true or false}
end
-- Top-right context outside the setup flow: says when a change applies (assists are snapshotted when a race starts).
function M.context(m)
    if m.paused and m.locked then return {"CO-OP TOUR","THIS TOUR KEEPS ITS OWN ASSISTS"} end
    if m.paused then return {"PAUSED RACE","APPLIES FROM YOUR NEXT RACE"} end
    return {"SETTINGS","APPLIES TO EVERY RACE"}
end
-- Returns true when the stored value changed (false for an unknown id).
function M.set(settings,id,on)
    if not settings or not settings.assists then return false end
    for _,a in ipairs(progression.assists) do
        if a.id==id then
            local previous=value(settings,a)
            settings.assists[id]=on and true or false
            return previous~=settings.assists[id]
        end
    end
    return false
end
function M.flip(settings,id)
    for _,a in ipairs(progression.assists) do
        if a.id==id then return M.set(settings,id,not value(settings,a)) end
    end
    return false
end
function M.kicker(origin)
    return origin=="DIFFICULTY" and "03 / SET YOUR STAGE  -  YOUR DRIVE" or "YOUR DRIVE"
end
M.PROMISE={"Keep normal progression on every setting.","Trophies, Fans and track unlocks always count."}
M.TOUR_NOTE="Locked in when the co-op tour starts."
-- Keycap words while an assist row has focus (BACK uses the widget's default CONFIRM words).
M.ROW_HELP={
    keyboard={{"ARROWS / WASD","MOVE"},{"ENTER / LEFT / RIGHT","TOGGLE"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"A","TOGGLE"},{"B","BACK"}},
    both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","TOGGLE"},{"ESC / B","BACK"}},
}
return M
