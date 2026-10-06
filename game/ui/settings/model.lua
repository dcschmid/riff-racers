-- Settings view-model: the five audio sliders, the 10 % stepping rule, edge detection and the captions that depend
-- on whether Settings was opened from the main menu or from Pause. Pure Lua; persistence stays in
-- game.core.progression.profile / game.app.preferences (state.settings keys master/music/sfx/ambience/ui).
local M={}
M.SLIDERS={
    {id="master",label="MASTER",sub="Everything"},
    {id="music",label="MUSIC",sub="Soundtrack"},
    {id="sfx",label="SFX",sub="Kart and race effects"},
    {id="ambience",label="AMBIENCE",sub="Heard during races"},
    {id="ui",label="UI",sub="Menu sounds"},
}
M.COUNT=#M.SLIDERS
-- Focus order is part of the contract (probes and muscle memory): sliders 1-5, then these.
M.FOCUS={assists=M.COUNT+1,replay=M.COUNT+2,back=M.COUNT+3}
M.STEPS=10
local EPS=1e-9
local function clamp(v) return math.max(0,math.min(1,v)) end
-- Moves `value` one step towards dir (-1 / +1) on the 0.1 grid. Returns new value, changed, edge ("min"/"max" when the
-- press was blocked by a limit). Rounding to the grid removes the float drift of repeated +/-0.1.
function M.step(value,dir)
    value=clamp(value or 0)
    if dir>0 and value>=1-EPS then return 1,false,"max" end
    if dir<0 and value<=EPS then return 0,false,"min" end
    -- Next grid point strictly above / below, so an off-grid saved value snaps instead of drifting.
    local scaled=value*M.STEPS
    local to=dir>0 and math.floor(scaled+EPS)+1 or math.ceil(scaled-EPS)-1
    return math.max(0,math.min(M.STEPS,to))/M.STEPS,true,nil
end
function M.level(value) return math.floor(clamp(value or 0)*M.STEPS+.5) end
function M.percent(value) return math.floor(clamp(value or 0)*100+.5) end
-- The native controller deadzone is fixed engine configuration, so it is information, not a setting.
function M.deadzone_text(fraction) return string.format("%d%%",math.floor((fraction or 0)*100+.5)) end
M.DEADZONE_NOTE="Built in. Tiny stick drift is ignored."
function M.replay_enabled(paused) return not paused end
M.REPLAY_NOTE="NOT AVAILABLE DURING A RACE"
-- Assists are snapshotted when a race starts (and a co-op tour keeps its own), so say when a change applies.
function M.assists_caption(paused,locked)
    if paused and locked then return "THIS TOUR KEEPS ITS OWN ASSISTS" end
    if paused then return "APPLIES FROM YOUR NEXT RACE" end
    return "APPLIES TO EVERY RACE"
end
M.SLIDER_HELP={
    keyboard={{"ARROWS / WASD","MOVE"},{"LEFT / RIGHT","ADJUST"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"D-PAD L / R","ADJUST"},{"B","BACK"}},
    both={{"ARROWS / WASD / D-PAD","MOVE"},{"LEFT / RIGHT","ADJUST"},{"ESC / B","BACK"}},
}
function M.context(paused,track_name)
    if paused then return {"PAUSED RACE",string.upper(track_name or "")} end
    return {"SAVED AUTOMATICALLY","CHANGES APPLY INSTANTLY"}
end
return M
