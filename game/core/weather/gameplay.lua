-- Gameplay response of the weather: how much grip, slide, braking and traction the road surface takes from every kart.
-- Computed once per step from the road surface (wetness / snow on the road, with a small share of the current precipitation)
-- and applied identically to the player and every AI driver through the existing per-tick kart multipliers
-- (kart.grip_scale and friends, see kart/controller.lua). There is no per-driver value in here and no AI-only bonus:
-- drivers differ in what they decide, never in what the road gives them.
local data=require "game.content.foundation.weather"
local ai=require "game.content.foundation.ai"
local tuning=require "game.core.kart.tuning"
local G=data.grip
-- Development switch: racing.lat_cap=0 turns the surface's cornering limit off (an A/B of the same race in a development build).
local ok,build=pcall(require,"game.core.build_info")
local NO_CAP=ok and build.dev_config("racing.lat_cap","1")=="0"
local M={}
-- What a dry kart can pull in a bend at its top speed with the steering at full lock (m/s^2): its steering strength x its high-speed steering x its top speed.
local DRY_LATERAL=tuning.steering_strength*tuning.steering_high_speed*tuning.maximum_speed
local function smooth(low,high,x)
    local t=(x-low)/(high-low)
    t=t<0 and 0 or t>1 and 1 or t
    return t*t*(3-2*t)
end
-- One number of the snow table, as it is on this road: loose snow, packed snow (pk 0..1) or slush (fs 0..1: snow and water together). With neither the
-- result is the loose snow's number exactly.
local function blend(key,pk,fs)
    local v=G.snow[key]
    if pk>0 then v=v+(G.packed[key]-v)*pk end
    if fs>0 then v=v+(G.slush[key]-v)*fs end
    return v
end
local function unity(g)
    g.grip,g.severity,g.slide,g.exit,g.exit_time,g.brake,g.traction,g.steer,g.drift_steer,g.term=1,0,1,1,1,1,1,1,1,0
    g.speed=1
    g.snow_share=0
    g.lat_limit=nil
    g.dry=true
end
function M.new()
    local g={}
    unity(g)
    return g
end
-- w: weather state (road_wetness, snow_amount, rain_intensity, snow_intensity); writes w.gameplay in place (no allocation).
function M.update(w)
    local g=w.gameplay
    local rain,snow=G.rain,G.snow
    local rt=w.road_wetness>0 and w.road_wetness^rain.surface_curve or 0
    rt=rt+rain.direct_loss/rain.surface_loss*w.rain_intensity
    local st=w.snow_amount>0 and w.snow_amount^snow.surface_curve or 0
    st=st+snow.direct_loss/snow.surface_loss*w.snow_intensity
    -- Snow that is wet is slush, snow that has been driven on is packed (the two do not add up: slush is not packed). The water of slush is part of it.
    local fs,pk=0,0
    local rt0=rt
    if w.snow_amount>0 then
        fs=smooth(G.wet_snow.from,G.wet_snow.to,w.road_wetness)
        pk=(w.snow_packed or 0)*(1-fs)
        if fs>0 then rt=rt*(1-fs*math.min(1,w.snow_amount/G.wet_snow.cover)) end
    end
    if rt+st<1e-4 then
        if not g.dry then unity(g) end
        w.grip_modifier=1
        return
    end
    g.dry=false
    g.grip=1-(rain.surface_loss*rt+blend("surface_loss",pk,fs)*st)
    g.severity=math.min(1,(1-g.grip)/G.severity_span)
    g.slide=1-(rain.slide_loss*rt+blend("slide_loss",pk,fs)*st)
    g.exit=1-(rain.exit_loss*rt+blend("exit_loss",pk,fs)*st)
    g.exit_time=1+rain.exit_time_gain*rt+blend("exit_time_gain",pk,fs)*st
    g.brake=1-(rain.brake_loss*rt+blend("brake_loss",pk,fs)*st)
    g.traction=1-(rain.traction_loss*rt+blend("traction_loss",pk,fs)*st)
    g.steer=1-(rain.steer_loss*rt+blend("steer_loss",pk,fs)*st)
    g.drift_steer=1-(rain.drift_steer_gain*rt+blend("drift_steer_gain",pk,fs)*st)
    g.speed=1-(rain.speed_loss*rt+blend("speed_loss",pk,fs)*st)           -- the road's drag on the top speed (slush)
    -- Snow on a wet road is never better than the wet road alone (a thin cover must not buy back the water it replaces).
    if fs>0 and rt0>0 then
        g.grip=math.min(g.grip,1-rain.surface_loss*rt0)
        g.slide=math.min(g.slide,1-rain.slide_loss*rt0)
        g.exit=math.min(g.exit,1-rain.exit_loss*rt0)
        g.exit_time=math.max(g.exit_time,1+rain.exit_time_gain*rt0)
        g.brake=math.min(g.brake,1-rain.brake_loss*rt0)
        g.traction=math.min(g.traction,1-rain.traction_loss*rt0)
        g.steer=math.min(g.steer,1-rain.steer_loss*rt0)
        g.drift_steer=math.min(g.drift_steer,1-rain.drift_steer_gain*rt0)
        g.speed=math.min(g.speed,1-rain.speed_loss*rt0)
        g.severity=math.min(1,(1-g.grip)/G.severity_span)
    end
    g.term=rt+st
    local rain_part,snow_part=rain.surface_loss*rt,blend("surface_loss",pk,fs)*st
    g.snow_share=(rain_part+snow_part)>0 and snow_part/(rain_part+snow_part)*(1-.4*fs) or 0        -- what share of the road's loss is snow: which kind of weather skill matters now (slush is water too: 60 % snow, 40 % rain)
    -- The lateral acceleration the surface allows: what the AI believes a kart can pull on this road (ai.json corner_lateral_acceleration x the grip), with a little
    -- headroom, blended in from the dry kart's own capability so that the first drops of rain do not take a quarter of it at once.
    local C=G.cornering
    local blend=smooth(0,C.blend,1-g.grip)
    g.lat_limit=not NO_CAP and (DRY_LATERAL*(1-blend)+ai.corner_lateral_acceleration*C.headroom*g.grip*blend) or nil
    w.grip_modifier=g.grip
end
-- Sets the weather multipliers on a kart for this tick (call after zones.grip, before controller.step).
-- A dry road leaves the kart untouched, so dry handling stays exactly what it was.
function M.apply(k,g)
    if g.dry then
        -- Every slot is cleared every tick: the tyre set (pit/tyres.lua) multiplies traction and speed after this call, so a slot that was
        -- only cleared "when the weather had set it" would accumulate the tyre's factor tick after tick.
        k.slide_scale,k.exit_scale,k.exit_time_scale,k.brake_scale,k.traction_scale,k.drift_steer_scale=nil,nil,nil,nil,nil,nil
        k.lat_limit,k.speed_scale=nil,nil
        return
    end
    k.grip_scale=(k.grip_scale or 1)*g.grip
    k.yaw_scale=(k.yaw_scale or 1)*g.steer
    k.slide_scale,k.exit_scale,k.exit_time_scale=g.slide,g.exit,g.exit_time
    k.brake_scale,k.traction_scale,k.drift_steer_scale=g.brake,g.traction,g.drift_steer
    k.lat_limit=g.lat_limit
    k.speed_scale=g.speed
end
return M
