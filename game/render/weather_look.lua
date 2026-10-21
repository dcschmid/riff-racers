-- Weather as shader constants. One small set of vectors per race, written in place every frame (no allocation) and handed to every
-- view's constant buffer: the world, the karts and the sky all read the same values, so nothing is updated per object or per road tile.
--   weather    x road wetness   y snow on the road   z ambient darkness   w haze                       (changes with the weather)
--   weather_b  x on (0 = the weather system is off: every term is neutral)  y cloud  z precipitation  w time (ripples)
--   weather_c  x dry sheen  y wet sheen  z wet darkening  w ripple strength      (look tuning, foundation/weather.json "visual")
--   weather_d  x snow cover on the road  y cloud shadow fade  z haze pull  w haze gain
--   weather_e  rgb snow colour  w puddle noise scale
--   weather_f  x sky dimming  y sky grey  z overcast desaturation  w snow packed (dynamic: how flat the snow on the road is driven)
-- A race without the weather system (menus, probes, old callers) leaves weather_b.x at 0 and renders exactly as it did before.
local data=require "game.content.foundation.weather"
local puddles=require "game.core.weather.puddles"
local V=data.visual
local M={}
function M.new()
    local state={
        a=vmath.vector4(0,0,0,0),b=vmath.vector4(0,0,0,0),
        c=vmath.vector4(V.dry_sheen,V.wet_sheen,V.wet_darken,V.ripple),
        d=vmath.vector4(V.snow_cover_road,V.cloud_shadow,V.haze_pull,V.haze_gain),
        e=vmath.vector4(V.snow_color[1],V.snow_color[2],V.snow_color[3],V.puddle_scale),
        f=vmath.vector4(V.sky_dim,V.sky_grey,V.overcast_desaturate,0),
        pa={},pb={}}
    for i=1,8 do state.pa[i]=vmath.vector4(0,0,0,1);state.pb[i]=vmath.vector4(0,1,0,1) end
    return state
end
-- Fills the dynamic vectors from the race's weather (nil or a disabled weather: everything off).
function M.sample(state,session,time)
    local w=session and session.weather
    local a,b=state.a,state.b
    if w and w.enabled then
        state.f.w=(w.snow_packed or 0)
        local dry=1-.65*(w.shelter or 0)             -- under a roof the road is drier (and the snow is not)
        a.x,a.y,a.z,a.w=w.road_wetness*dry,w.snow_amount*dry,w.ambient_darkness,w.haze
        b.x,b.y,b.z,b.w=1,w.cloud_amount,w.precipitation,(time or (session.clock and session.clock.time) or 0)%1000
    else
        a.x,a.y,a.z,a.w=0,0,0,0
        b.x,b.y,b.z,b.w=0,0,0,0
        state.f.w=0
    end
    return state
end
-- Hands the vectors to a constant buffer (a copy is taken at assignment).
-- `kart` is the kart the view follows: the nearest eight puddles are chosen around it.
function M.apply(state,constants,session,kart)
    local list=session and session.puddles
    if list and #list>0 and kart then puddles.shader(list,kart.x,kart.z,state.pa,state.pb) else for i=1,8 do state.pb[i].x=0 end end
    constants.wx_puddle_a=state.pa;constants.wx_puddle_b=state.pb
    constants.weather=state.a;constants.weather_b=state.b
    constants.weather_c=state.c;constants.weather_d=state.d;constants.weather_e=state.e;constants.weather_f=state.f
end
return M
