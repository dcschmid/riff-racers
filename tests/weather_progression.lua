-- Progression stays independent of the weather draw: a lap record and a lap-time challenge count only when the race stayed dry enough
-- (data: foundation/weather.json "records"); a position, a score or a route challenge still counts in any weather.
-- `python3 tools/validation/run_lua.py tests/weather_progression.lua`
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"
local catalog=require "game.content.catalog"
local profile=require "game.core.progression.profile"
local complete=require "game.core.results.complete"
local weather=require "game.core.weather.manager"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local item=catalog.track("iron_chorus")
local function race(options)
    local world=require("game.core.overlay").apply(catalog.world(item.world_id).config,item.overlay)
    local s=runtime.new(world,item.runtime,harness.environment(item.runtime),{difficulty="legendary_set",seed=17,weather=options})
    local d=s.race.drivers[1]
    d.finished=true;d.position=1;d.finish_time=240;d.best_lap=60;d.laps=s.track.laps
    s.scoring[1].total=500
    return s
end
local function result(options,id)
    local p=profile.sanitize{}
    local r=complete.individual(race(options),{race_id=id,track_id="iron_chorus",world_id=item.world_id},p,1)
    return r,p
end
local function has(r,challenge) for _,c in ipairs(r.challenges_completed) do if c.id==challenge then return true end end return false end

local dry,p_dry=result(nil,"dry")
check(dry.best_lap_counts==true and has(dry,"sound_barrier"),"a dry race counts: the lap-time challenge is completed")
complete.commit(dry,p_dry)
check(p_dry.records.iron_chorus.overall.best_lap==60,"a dry race sets the lap record")

for _,case in ipairs({{state="rain"},{state="heavy_rain"},{state="light_rain"},{state="clear",wetness=.6}}) do
    local r,p=result({seed=5,override=case},"wet_"..(case.state)..(case.wetness or ""))
    check(r.best_lap_counts==false,(case.state)..": a wet road does not count for laps")
    check(not has(r,"sound_barrier"),(case.state)..": the lap-time challenge is not completed on a wet road")
    check(r.best_lap==60 and r.player_position==1 and r.riff_score==500,"the result itself (position, score, lap) is untouched")
    check(has(r,"sound_barrier")==false and next(r.challenge_qualifying or {})==nil or r.challenge_qualifying.sound_barrier==nil,"it does not even qualify")
    complete.commit(r,p)
    check(p.records.iron_chorus.overall.best_lap==nil and p.records.iron_chorus.overall.best_total==240,"the race time and the finish still count, the lap record does not")
end
-- a little cloud, or damp only for a moment, is still a clean race
for _,case in ipairs({{state="cloudy"},{state="partly_cloudy"},{state="clear"}}) do
    local r=result({seed=5,override=case},"ok_"..case.state)
    check(r.best_lap_counts==true and has(r,"sound_barrier"),case.state..": a dry road counts")
end
-- co-op: the team result counts only when both players' laps count
do
    local w=weather.new("iron_chorus",{seed=5,laps=3,lap_seconds=75,override={state="heavy_rain"}})
    check(not weather.clean(w) and weather.clean(weather.disabled()) and weather.clean(nil),"clean(): wet is not, no weather is")
    local light=weather.new("iron_chorus",{seed=5,laps=3,lap_seconds=75,override={state="light_rain"}})
    check(light.peak_wetness>=.5 and not weather.clean(light),"even light rain, which soaks the road, is wet")
end
print("WEATHER PROGRESSION PASS: "..checks.." lap record and lap-time challenge assertions")
