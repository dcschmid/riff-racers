-- The weather ladder: every state of a profile is a rung, and the weather is a continuous position on the ladder.
-- Moving along it passes every rung in between (clear -> partly cloudy -> cloudy -> light rain ...), so no property
-- can ever jump, whatever the target does. All visible and physical channels are interpolated between two rungs.
local data=require "game.content.foundation.weather"
local M={}
local TIMING=data.timing
local function clamp(v,low,high) return v<low and low or v>high and high or v end
-- Interpolates the channels of the two rungs around w.level into w (cloud, precipitation, darkness, haze, caps).
function M.channels(w)
    local rungs=w.rungs
    local level=clamp(w.level,1,#rungs)
    local lo=math.floor(level)
    local hi=math.min(#rungs,lo+1)
    local f=level-lo
    local a,b=rungs[lo].state,rungs[hi].state
    local precip=(a.precip+(b.precip-a.precip)*f)*w.intensity
    local kind=b.kind~="dry" and b.kind or a.kind
    w.precipitation=clamp(precip,0,1)
    w.precip_kind=precip>.001 and kind or "none"
    w.rain_intensity=w.precip_kind=="rain" and w.precipitation or 0
    w.snow_intensity=w.precip_kind=="snow" and w.precipitation or 0
    w.cloud_amount=clamp(a.cloud+(b.cloud-a.cloud)*f+w.cloud_bias*(1-w.precipitation),0,1)
    w.ambient_darkness=a.darkness+(b.darkness-a.darkness)*f
    w.haze=a.haze+(b.haze-a.haze)*f
    w.wet_cap=a.wet_cap+(b.wet_cap-a.wet_cap)*f
    w.snow_cap=a.snow_cap+(b.snow_cap-a.snow_cap)*f
    local near=rungs[math.floor(level+.5)]
    w.current_state=near.id
end
-- Moves the ladder position toward the target rung at a limited speed (rungs per second), eased near the target.
function M.advance(w,dt,target,speed)
    local limit=TIMING.level_speed*speed
    local velocity=clamp((target-w.level)*TIMING.level_smoothing,-limit,limit)
    w.level=w.level+velocity*dt
    if math.abs(target-w.level)<.002 then w.level=target end         -- settle exactly: no endless tail of a vanishing drizzle
    w.target_state=w.rungs[target].id
end
return M
