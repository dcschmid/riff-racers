-- Gameplay response of the weather: how much grip, slide, braking and traction the road surface takes from every kart.
-- Computed once per step from the road surface (wetness / snow on the road, with a small share of the current precipitation)
-- and applied identically to the player and every AI driver through the existing per-tick kart multipliers
-- (kart.grip_scale and friends, see kart/controller.lua). There is no per-driver value in here and no AI-only bonus:
-- drivers differ in what they decide, never in what the road gives them.
local data=require "game.content.foundation.weather"
local G=data.grip
local M={}
local function unity(g)
    g.grip,g.severity,g.slide,g.exit,g.exit_time,g.brake,g.traction,g.steer,g.drift_steer,g.term=1,0,1,1,1,1,1,1,1,0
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
    if rt+st<1e-4 then
        if not g.dry then unity(g) end
        w.grip_modifier=1
        return
    end
    g.dry=false
    g.grip=1-(rain.surface_loss*rt+snow.surface_loss*st)
    g.severity=math.min(1,(1-g.grip)/G.severity_span)
    g.slide=1-(rain.slide_loss*rt+snow.slide_loss*st)
    g.exit=1-(rain.exit_loss*rt+snow.exit_loss*st)
    g.exit_time=1+rain.exit_time_gain*rt+snow.exit_time_gain*st
    g.brake=1-(rain.brake_loss*rt+snow.brake_loss*st)
    g.traction=1-(rain.traction_loss*rt+snow.traction_loss*st)
    g.steer=1-(rain.steer_loss*rt+snow.steer_loss*st)
    g.drift_steer=1-(rain.drift_steer_gain*rt+snow.drift_steer_gain*st)
    g.term=rt+st
    w.grip_modifier=g.grip
end
-- Sets the weather multipliers on a kart for this tick (call after zones.grip, before controller.step).
-- A dry road leaves the kart untouched, so dry handling stays exactly what it was.
function M.apply(k,g)
    if g.dry then
        if k.slide_scale then k.slide_scale,k.exit_scale,k.exit_time_scale,k.brake_scale,k.traction_scale,k.drift_steer_scale=nil,nil,nil,nil,nil,nil end
        return
    end
    k.grip_scale=(k.grip_scale or 1)*g.grip
    k.yaw_scale=(k.yaw_scale or 1)*g.steer
    k.slide_scale,k.exit_scale,k.exit_time_scale=g.slide,g.exit,g.exit_time
    k.brake_scale,k.traction_scale,k.drift_steer_scale=g.brake,g.traction,g.drift_steer
end
return M
