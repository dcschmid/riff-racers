-- Weather as shader constants: neutral without a weather system, the race's values with one, no allocation per frame, and the data
-- (foundation/weather.json "visual") reaches the constants. The shaders themselves are compiled by the engine build.
-- `python3 tools/validation/run_lua.py tests/weather_look.lua`
local saved=vmath
local created=0
vmath={vector4=function(x,y,z,w) created=created+1;return {x=x,y=y,z=z,w=w} end}
package.loaded["game.render.weather_look"]=nil
local look=require "game.render.weather_look"
local weather=require "game.core.weather.manager"
local data=require "game.content.foundation.weather"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

local state=look.new()
check(state.c.x==data.visual.dry_sheen and state.c.y==data.visual.wet_sheen and state.c.z==data.visual.wet_darken and state.c.w==data.visual.ripple,"the sheen and darkening come from the weather data")
check(state.d.x==data.visual.snow_cover_road and state.e.x==data.visual.snow_color[1] and state.e.w==data.visual.puddle_scale and state.f.x==data.visual.sky_dim,"snow, puddles and sky come from the weather data")
-- No session, or a race without the weather system: every dynamic term is zero, the system flag is off.
look.sample(state,nil)
check(state.b.x==0 and state.a.x==0 and state.a.y==0 and state.a.z==0 and state.a.w==0,"no session: the shader sees no weather")
look.sample(state,{weather=weather.disabled(),clock={time=12}})
check(state.b.x==0 and state.b.y==0 and state.a.x==0,"a race without weather: the shader sees no weather")
-- A real weather: the shader gets the race's wetness, snow, darkness, haze, cloud and precipitation.
local w=weather.new("machine_reign",{seed=7,laps=5,lap_seconds=90,override={state="heavy_rain"}})
local session={weather=w,clock={time=1234.5}}
look.sample(state,session)
check(state.b.x==1,"the weather system is on")
check(state.a.x==w.road_wetness and state.a.y==w.snow_amount and state.a.z==w.ambient_darkness and state.a.w==w.haze,"wetness, snow, darkness and haze are the race's")
check(state.b.y==w.cloud_amount and state.b.z==w.precipitation and math.abs(state.b.w-234.5)<1e-9,"cloud, precipitation and a bounded time are the race's")
check(w.road_wetness>.9 and w.precipitation>.9 and w.ambient_darkness>.3,"heavy rain is wet, heavy and dark")
-- Frames allocate nothing: the vectors are written in place.
local before=created
for i=1,5000 do session.clock.time=i*.016;look.sample(state,session) end
check(created==before,"sampling the weather allocates no vectors")
-- apply copies the six vectors into a constant buffer
local buffer={}
look.apply(state,buffer)
check(buffer.weather==state.a and buffer.weather_b==state.b and buffer.weather_c==state.c and buffer.weather_d==state.d and buffer.weather_e==state.e and buffer.weather_f==state.f,"all six weather constants reach the buffer")
vmath=saved
package.loaded["game.render.weather_look"]=nil
print("WEATHER LOOK PASS: "..checks.." shader-constant assertions")
