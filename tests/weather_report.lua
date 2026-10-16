-- Weather race report: one full 12-driver race under a chosen weather in the analytic stand-in, with the numbers that matter for wet racing.
-- Run: python3 tools/validation/run_lua.py tests/weather_report.lua <track> <difficulty> <race_seed> <laps> [spec]
--   spec = comma list of  seed=N (weather seed)  scenario=id  peak=state  state=state (forced)  wetness=0..1  snow=0..1  dry (no weather)  telemetry=1 (contact map)
--   e.g.  machine_reign headliner 731 3 scenario=rain_front,seed=483927      machine_reign headliner 731 3 state=heavy_rain
-- tools/validation/weather_matrix.py runs many of these in parallel and tabulates them.
local field=require "tests.weather_field"
local weather=require "game.core.weather.manager"
local timeline=require "game.core.weather.timeline"
local catalog=require "game.content.catalog"
local args=ARGS or {}
local id,mode,race_seed,laps=args[1] or "machine_reign",args[2] or "headliner",tonumber(args[3]) or 731,tonumber(args[4]) or 3
local spec={}
for part in string.gmatch(args[5] or "","[^,]+") do
    local key,value=part:match("^([%w_]+)=(.+)$")
    if key then spec[key]=tonumber(value) or value else spec[part]=true end
end
local item=catalog.track(id)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)
local options
if not spec.dry then
    options={race_seed=race_seed,seed=spec.seed,scenario=spec.scenario,peak=spec.peak}
    if spec.state or spec.wetness or spec.snow then options.override={state=spec.state,wetness=spec.wetness,snow=spec.snow} end
end
local began=os.clock()
local samples={}
local result=field.run{world=world,track=track,difficulty=mode,seed=race_seed,weather=options,laps=laps,
    on_tick=function(session,tick)
        if tick%(60*10)==0 and session.weather.enabled then
            local w=session.weather
            samples[#samples+1]=string.format("WEATHER_SAMPLE t=%d progress=%.2f state=%s target=%s cloud=%.2f precip=%.2f wet=%.2f snow=%.2f grip=%.3f",
                tick/60,w.race_progress,w.current_state,w.target_state,w.cloud_amount,w.precipitation,w.road_wetness,w.snow_amount,w.gameplay.grip)
        end
    end}
local w=result.weather
local s=field.summary(result)
print(string.format("WEATHER_FIELD track=%s difficulty=%s race_seed=%d weather_seed=%s scenario=%s laps=%d finished=%d/%d elapsed=%.2f mean=%.2f best=%.2f worst=%.2f spread=%.2f gap12=%.2f gap13=%.2f walls=%d spins=%d recoveries=%d mistakes=%d contacts=%d flips=%.1f slip=%.3f stuck=%.1f cpu=%.1f",
    id,mode,race_seed,w.enabled and tostring(w.seed) or "none",w.enabled and w.scenario or "dry",laps,s.finished,s.n,result.elapsed,s.mean,s.best,s.worst,s.spread,s.gap12,s.gap13,
    s.walls,s.spins,s.recoveries,s.mistakes,s.contacts,s.flips,s.slip,s.stuck,os.clock()-began))
if w.enabled then print("WEATHER_TIMELINE "..timeline.describe(w.timeline)) end
for _,line in ipairs(samples) do print(line) end
for _,d in ipairs(result.drivers) do
    print(string.format("WEATHER_DRIVER id=%d profile=%s position=%d time=%.2f best=%.2f walls=%d spins=%d recoveries=%d mistakes=%d severe=%d contacts=%d flips=%.1f slip=%.3f max_slip=%.2f drift=%.1f stuck=%.1f",
        d.id,d.profile or d.driver,d.position,d.finish_time,d.best_lap or 0,d.walls,d.spins,d.recoveries,d.mistakes,d.severe,d.contacts,d.flips_per_minute,d.slip,d.max_slip,d.drift_time,d.stuck))
end
if spec.telemetry then require("game.core.race.telemetry").report(result.session) end       -- contact map, wall objects, incidents (spec telemetry=1)
assert(result.finished,"field failed to finish")
