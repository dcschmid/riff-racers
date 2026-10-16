-- Weather as shader constants. One small set of vectors per race, written in place every frame (no allocation) and handed to every
-- view's constant buffer: the world, the karts and the sky all read the same values, so nothing is updated per object or per road tile.
--   weather    x road wetness   y snow on the road   z ambient darkness   w haze                       (changes with the weather)
--   weather_b  x on (0 = the weather system is off: every term is neutral)  y cloud  z precipitation  w time (ripples)
--   weather_c  x dry sheen  y wet sheen  z wet darkening  w ripple strength      (look tuning, foundation/weather.json "visual")
--   weather_d  x snow cover on the road  y cloud shadow fade  z haze pull  w haze gain
--   weather_e  rgb snow colour  w puddle noise scale
--   weather_f  x sky dimming  y sky grey  z overcast desaturation
-- A race without the weather system (menus, probes, old callers) leaves weather_b.x at 0 and renders exactly as it did before.
local data=require "game.content.foundation.weather"
local V=data.visual
local M={}
function M.new()
    return {
        a=vmath.vector4(0,0,0,0),b=vmath.vector4(0,0,0,0),
        c=vmath.vector4(V.dry_sheen,V.wet_sheen,V.wet_darken,V.ripple),
        d=vmath.vector4(V.snow_cover_road,V.cloud_shadow,V.haze_pull,V.haze_gain),
        e=vmath.vector4(V.snow_color[1],V.snow_color[2],V.snow_color[3],V.puddle_scale),
        f=vmath.vector4(V.sky_dim,V.sky_grey,V.overcast_desaturate,0)}
end
-- Fills the dynamic vectors from the race's weather (nil or a disabled weather: everything off).
function M.sample(state,session)
    local w=session and session.weather
    local a,b=state.a,state.b
    if w and w.enabled then
        a.x,a.y,a.z,a.w=w.road_wetness,w.snow_amount,w.ambient_darkness,w.haze
        b.x,b.y,b.z,b.w=1,w.cloud_amount,w.precipitation,(session.clock and session.clock.time or 0)%1000
    else
        a.x,a.y,a.z,a.w=0,0,0,0
        b.x,b.y,b.z,b.w=0,0,0,0
    end
    return state
end
-- Hands the vectors to a constant buffer (a copy is taken at assignment).
function M.apply(state,constants)
    constants.weather=state.a;constants.weather_b=state.b
    constants.weather_c=state.c;constants.weather_d=state.d;constants.weather_e=state.e;constants.weather_f=state.f
end
return M
