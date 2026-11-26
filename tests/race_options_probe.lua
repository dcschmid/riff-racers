-- S4-E6 (S4-25/S4-26): a probe that asks for weather gets a race seed, and the game starts with it.
-- Until then `race_options.runtime(true)` returned only the weather: `session.seed` was nil, and the tyre choice of the grid (game/core/pit/choice.lua -> forecast.lua:40) stopped every lap, race and pit
-- probe with weather at its start with "table index is nil". The REAL runtime on the REAL track of Frostfire Run reproduces it.
--   python3 tools/validation/run_lua.py tests/race_options_probe.lua
-- 1. a probe without weather: nothing changes (`{}`, as before: the recorded baselines of every probe stay what they were);
-- 2. a probe with weather: the options carry the weather and a seed (racing.race_seed, else 1);
-- 3. the real runtime starts with those options on a track with a pit lane; with the options of before (no seed) it still stops at forecast.lua:40: the test sees the fault, not only the fix;
-- 4. a real race (probe false) is untouched: it does not read this path.
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local real=require "game.core.build_info"
local config={}
package.loaded["game.core.build_info"]=setmetatable({dev_config=function(key,default) if config[key]~=nil then return config[key] end return real.dev_config(key,default) end},{__index=real})
local race_options=require "game.app.race_options"
local function set(values) for k in pairs(config) do config[k]=nil end for k,v in pairs(values) do config[k]=v end end

set({["racing.lap_probe"]="normal"})
local dry=race_options.runtime(true)
check(next(dry)==nil,"a probe without weather has no options at all (the recorded baselines do not move)")

set({["racing.lap_probe"]="normal",["racing.weather"]="on",["racing.weather_preset"]="heavy_rain",["racing.race_seed"]="731"})
local wet=race_options.runtime(true)
check(wet.weather and wet.weather.override and wet.weather.override.state=="heavy_rain","the weather of the preset")
check(wet.seed==731,"the race seed of the probe: "..tostring(wet.seed))
set({["racing.lap_probe"]="normal",["racing.weather"]="on",["racing.weather_preset"]="heavy_snow"})
local fallback=race_options.runtime(true)
check(fallback.seed==1 and fallback.weather.override.state=="heavy_snow","no racing.race_seed: seed 1 ("..tostring(fallback.seed)..")")
set({["racing.smoke"]="1",["racing.weather_state"]="snow"})
check(race_options.runtime(true).seed==1,"a weather state asks for weather as well")

-- the real runtime
local runtime=require "game.main.runtime"
local fixtures=require "tests.fixtures"
local catalog=require "game.content.catalog"
local world=require "game.worlds.metal.world"
local frost
for _,t in ipairs(catalog.tracks) do if t.id=="frostfire_run" then frost=t.runtime end end
check(frost and frost.pitlane,"Frostfire Run has a pit lane (the forecast is only asked for with one)")
set({["racing.lap_probe"]="normal",["racing.weather"]="on",["racing.weather_preset"]="heavy_snow",["racing.race_seed"]="731"})
local options=race_options.runtime(true)
local session=runtime.new(world,frost,fixtures.flat(),options)
check(session and session.seed==731 and session.weather and session.weather.enabled,"the probe with weather starts: seed "..tostring(session and session.seed))
check(session.tyre_panel~=nil,"and the pit forecast of the grid is made")
local without={weather=options.weather}                                  -- the options of before the fix
local ok,err=pcall(runtime.new,world,frost,fixtures.flat(),without)
check(not ok and tostring(err):find("forecast.lua:40",1,true),"without a seed it stops where it stopped: "..tostring(err):sub(1,100))

-- a dry probe on the same track still starts as it did
set({["racing.lap_probe"]="normal"})
local dry_session=runtime.new(world,frost,fixtures.flat(),race_options.runtime(true))
check(dry_session and not (dry_session.weather and dry_session.weather.enabled),"a dry probe has no running weather and starts")

print("RACE OPTIONS PROBE PASS: "..checks.." checks")
