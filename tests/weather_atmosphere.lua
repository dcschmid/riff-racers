-- Independent atmosphere stream, shared simulation time, unchanged precipitation and surfaces.
local saved_atan2=math.atan2
math.atan2=math.atan2 or math.atan
local manager=require "game.core.weather.manager"
local atmosphere=require "game.core.weather.atmosphere"
local profile=require "game.core.weather.profile"
local timeline=require "game.core.weather.timeline"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local debug_weather=require "game.core.weather.debug"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b) return math.abs(a-b)<1e-8 end
local varied={}
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local p=profile.for_track(id)
    local track=require(catalog.track(id).runtime_module);query.prepare(track)
    for _,laps in ipairs({3,5,7,9,11}) do
        for seed=1,24 do
            local opts={seed=seed,laps=laps,lap_seconds=100}
            local a,b=manager.new(id,opts),manager.new(id,opts)
            local dry=manager.new(id,{seed=seed,laps=laps,lap_seconds=100,atmosphere="no_fog"})
            check(a.atmosphere.scenario==b.atmosphere.scenario,"same seed, same atmosphere")
            varied[a.atmosphere.scenario]=true
            check(a.scenario==dry.scenario and #a.timeline.keyframes==#dry.timeline.keyframes,"atmosphere never changes precipitation choice")
            for i,key in ipairs(a.timeline.keyframes) do
                local other=dry.timeline.keyframes[i]
                check(key.progress==other.progress and key.rung==other.rung and key.intensity==other.intensity,"precipitation stream unchanged")
            end
            for i=0,10 do
                atmosphere.sample(a.atmosphere,i*100)
                atmosphere.sample(b.atmosphere,i*100)
                check(a.atmosphere.fog_density==b.atmosphere.fog_density and a.atmosphere.wind_strength==b.atmosphere.wind_strength,"seeded fog/wind samples reproduce")
                check(near(a.atmosphere.wind_x^2+a.atmosphere.wind_z^2,1),"unit wind direction")
            end
        end
    end
    local a=manager.new(id,{seed=7,override={state=id=="frostfire_run" and "clear_cold" or "clear"},atmosphere="morning_mist"})
    atmosphere.bind(a.atmosphere,track)
    check(#a.atmosphere.zones==2,"safe local banks bound once")
    local start=a.atmosphere.fog_density
    for i=1,600 do manager.step(a,.1,.5) end
    check(a.rain_intensity==0 and a.snow_intensity==0 and a.road_wetness==0 and a.snow_amount==0 and a.gameplay.grip==1,"pure fog has no precipitation, water, snow or grip loss")
    atmosphere.sample(a.atmosphere,a.atmosphere.duration)
    check(start>0 and a.atmosphere.fog_density==0 and a.atmosphere.ground_fog_amount==0,"morning mist resolves to clear")
    local list=debug_weather.presets(a)
    for _,preset in ipairs(list) do
        if preset.atmosphere then check(atmosphere.allowed(p,preset.atmosphere),"debug offers allowed combinations only") end
    end
end
local count=0;for _ in pairs(varied) do count=count+1 end
check(count>=9,"different seeds create varied atmospheres including clear")
for _,case in ipairs({{"iron_chorus","rain","rain_with_fog"},{"frostfire_run","snow","snow_with_fog"}}) do
    local a=manager.new(case[1],{seed=9,override={state=case[2]},atmosphere=case[3]})
    local b=manager.new(case[1],{seed=9,override={state=case[2]},atmosphere="no_fog"})
    for i=1,200 do manager.step(a,.5,i/200);manager.step(b,.5,i/200) end
    check(a.precipitation>0 and a.atmosphere.fog_density>0,"precipitation and fog coexist")
    check(a.road_wetness==b.road_wetness and a.snow_amount==b.snow_amount and a.gameplay.grip==b.gameplay.grip,"fog never changes wet/snow road response")
end
-- Frame partition and spatial progression cannot alter this shared clock's values.
local p=profile.for_track("iron_chorus")
local t=timeline.generate(p,17,7)
local a=atmosphere.new(p,t,17,{atmosphere="fog_rolling_in"})
local b=atmosphere.new(p,t,17,{atmosphere="fog_rolling_in"})
for i=1,60*120 do atmosphere.sample(a,i/60) end
for i=1,30*120 do atmosphere.sample(b,i/30) end
check(a.fog_density==b.fog_density and a.wind_strength==b.wind_strength,"same time at different frame rates")
local w=manager.new("iron_chorus",{seed=12,atmosphere="morning_mist"})
manager.step(w,20,.1)
local seconds=w.atmosphere.elapsed
manager.set_override(w,"clear",nil,nil,nil,"dense_fog")
check(w.atmosphere.elapsed==seconds,"developer overrides preserve atmosphere time")
local rejected=manager.new("frostfire_run",{seed=1,atmosphere="rain_with_fog"})
check(rejected.atmosphere.scenario~="rain_with_fog","normal override cannot force incompatible weather")
local forced=manager.new("frostfire_run",{seed=1,atmosphere="dense_fog",force_atmosphere=true})
check(forced.atmosphere.scenario=="dense_fog","separate technical force override")
require "tests.weather_atmosphere_render"
math.atan2=saved_atan2
print("WEATHER ATMOSPHERE PASS: "..checks.." seed, timing, combination, override and surface-isolation assertions")
