-- Native visual animations; one owner, no per-prop scripts or timer registry.
-- The visual child sits under a stationary yaw/position pivot, so Euler axes are local.
local M={}
M.types={rotate=true,pulse=true,blink=true,sweep=true}
local function start(item)
    local a=item.native; local c=item.config.environment_animation
    local gain=1+(c.music_gain or 0)*a.energy
    -- A negative `speed` turns a rotation the other way (counter-rotating gears); it used to clamp to .001 and the gear stood still.
    local speed=math.max(.001,math.abs(c.speed or 1)*(c.bpm_sync and a.bpm/60 or 1))
    a.generation=(a.generation or 0)+1
    local generation=a.generation
    local function pingpong(low,high,duration)
        -- Resume from the frozen pose, then restore the full range; repeated
        -- music changes must never narrow the animation around its current value.
        go.animate(a.target,a.property,go.PLAYBACK_ONCE_FORWARD,low,go.EASING_INOUTSINE,duration,0,
            function()
                if a.running and a.generation==generation then
                    go.animate(a.target,a.property,go.PLAYBACK_LOOP_PINGPONG,high,go.EASING_INOUTSINE,duration)
                end
            end)
    end
    local phase=(c.phase or 0)%1
    local axis=c.axis or "y"
    if c.type=="rotate" then
        a.target=item.id; a.property="euler."..axis
        local from=go.get(a.target,a.property)%360
        go.set(a.target,a.property,from)
        go.animate(a.target,a.property,go.PLAYBACK_LOOP_FORWARD,from+((c.speed or 1)<0 and -360 or 360),go.EASING_LINEAR,math.pi*2/(speed*gain))
    elseif c.type=="sweep" then
        a.target=item.id; a.property="euler."..axis
        local extent=(c.amplitude or .4)*gain*180/math.pi
        if not a.resuming then go.set(a.target,a.property,-extent+2*extent*phase) end
        pingpong(-extent,extent,.5/speed)
    else
        a.target=item.model; a.property="tint"
        local tint=item.config.tint or {1,1,1}
        local function color(n) return vmath.vector4(tint[1]*n,tint[2]*n,tint[3]*n,1) end
        local low=(c.min or .5)*(c.type=="pulse" and gain or 1)
        local high=(c.max or 1)*(c.type=="pulse" and gain or 1)
        -- (Sprint 3, AP-20) REDUCED STAGE FLASHES: a decorative `blink` (the lightning bolts) keeps `dim` of its peak, a decorative `pulse` (the beat-pulsing flames) keeps `dim` of its swing, so it breathes
        -- instead of throbbing; 1 = as designed (and for every entry that is not decoration: warning lamps and beacons are never handed a dim)
        local dim=a.dim or 1
        if c.type=="blink" then high=low+(high-low)*dim
        elseif c.type=="pulse" then low=high-(high-low)*dim end
        if not a.resuming then go.set(a.target,a.property,color(low+(high-low)*phase)) end
        if c.type=="pulse" then
            pingpong(color(low),color(high),.5/speed)
        else
            -- A custom native square-wave easing preserves the configured duty cycle.
            local samples={}; local duty=c.duty or .5
            for i=0,127 do samples[#samples+1]=(i/127+phase)%1<duty and 1 or 0 end
            go.set(a.target,a.property,color(low))
            go.animate(a.target,a.property,go.PLAYBACK_LOOP_FORWARD,color(high),vmath.vector(samples),1/speed)
        end
    end
    a.resuming=false; a.running=true
end
function M.step(item,paused,energy,bpm,dim)
    local a=item.native
    if not a then return false end
    -- Quantize event strength; don't cancel/restart native animations on every beat.
    local level=math.floor(energy*4+.5)/4
    -- (Sprint 3, AP-18) An entry without `music_gain` ignores the energy (start() reads it only through the gain): a change of the energy level must not cancel and restart it. A restart resumes from the frozen pose
    -- towards the LOW end, so a banner on its way up reversed at every step of the arena's swell (seen in the engine with the CAPSWAY probe: a 3 degree step, then a near stop).
    local follows_energy=(item.config.environment_animation.music_gain or 0)~=0
    dim=dim or 1
    local changed=(follows_energy and a.energy~=level) or a.bpm~=bpm or (a.dim or 1)~=dim
    if paused then
        if a.running then go.cancel_animations(a.target,a.property);a.running=false;a.resuming=true end
    elseif not a.running or changed then
        if a.running then go.cancel_animations(a.target,a.property);a.resuming=true end
        a.energy=level;a.bpm=bpm;a.dim=dim;start(item)
    end
    return true
end
function M.reset(item)
    local a=item.native
    if a then
        if a.running then go.cancel_animations(a.target,a.property) end
        a.running=false;a.resuming=false;a.energy=nil;a.dim=nil
        local c=item.config.environment_animation
        if c.type=="rotate" or c.type=="sweep" then go.set_rotation(vmath.quat(),item.id) end
    end
end
return M
