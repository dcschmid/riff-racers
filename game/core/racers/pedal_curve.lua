-- Angle of a kart's pedal for the driver clip that is playing. Pure logic (no engine calls) so it is unit-tested.
-- A kart with optional pedals (`pedals` in racers.json) carries, per driver clip, the pedal angles in degrees per frame of that clip
-- (sampled from the Blender action at `fps`): the brake and the gas pedal tip forward while the driver's foot presses them, so the sole never
-- sinks into a pedal plate that would otherwise stand still. `loop` marks the clips the game plays in a loop (driver_motion.LOOPING).
local M={}
-- `curves[clip]` = {brake={deg,...},gas={deg,...},loop=bool}; `pedal` is "brake" or "gas"; `time` is the seconds since the clip (re)started.
-- A clip, a pedal or a kart without a curve keeps the pedal at rest (0). `wrap` repeats a curve of a one-shot clip (the opt-in review loop).
-- A curve that is not looping holds its last value when the clip is over, so a pedal never jumps back before the clip hands over.
function M.angle(curves,clip,pedal,time,fps,wrap)
    local entry=clip and curves and curves[clip]
    local curve=entry and entry[pedal]
    if not curve or #curve==0 then return 0 end
    local frame=math.floor(math.max(time or 0,0)*(fps or 30))+1
    if entry.loop or wrap then frame=(frame-1)%#curve+1 else frame=math.min(frame,#curve) end
    return curve[frame]
end
return M
