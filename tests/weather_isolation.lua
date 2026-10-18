-- The weather has its own random stream and shares nothing with the rest of the game: changing only the weather seed (under the
-- same conditions) must not change the grid, the roster, the AI's personality rolls or one frame of the race, and generating
-- or playing weather must not consume math.random or any gameplay stream. Pure Lua:
-- `python3 tools/validation/run_lua.py tests/weather_isolation.lua`.
local weather=require "game.core.weather.manager"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

-- Test I (1/3): the weather never touches math.random.
do
    math.randomseed(42)
    local before={}
    for i=1,32 do before[i]=math.random() end
    math.randomseed(42)
    for seed=1,120 do
        local w=weather.new("machine_reign",{seed=seed*7919,laps=7,lap_seconds=100})
        for tick=1,600 do weather.step(w,1/60,tick/600) end
    end
    for i=1,32 do check(math.random()==before[i],"generating and playing weather leaves math.random alone") end
end

-- Test I (2/3): the same race under different weather seeds, with the same conditions forced, is the same race frame for frame.
local function play(weather_options,seconds)
    local track=fixtures.loop();track.laps=2
    local session=runtime.new(world,track,fixtures.flat(),{difficulty="headliner",seed=731,weather=weather_options})
    manager.start(session.race)
    for _=1,seconds*60 do runtime.step(session,nil,1/60,true) end
    return session
end
do
    local plain=play(nil,25)
    local a=play({seed=111111,override={state="clear"}},25)
    local b=play({seed=999999,override={state="clear"}},25)
    check(a.weather.seed~=b.weather.seed and a.weather.enabled,"the two sessions have different weather seeds")
    for i,entry in ipairs(plain.entries) do
        for _,other in ipairs({a,b}) do
            local e=other.entries[i]
            check(e.driver==entry.driver and e.kart==entry.kart and e.grid_slot==entry.grid_slot,
                "the roster and the grid do not depend on the weather seed")
        end
    end
    for i,p in ipairs(plain.ai_config.personalities) do
        for _,other in ipairs({a,b}) do
            local q=other.ai_config.personalities[i]
            for _,key in ipairs({"identity","precision","consistency","aggression","mistake_rate","severe","raw_skill","cornering","braking","risk","reaction"}) do
                check(p[key]==q[key],"AI personality "..key.." does not depend on the weather seed")
            end
        end
    end
    for i,k in ipairs(plain.karts) do
        for _,other in ipairs({a,b}) do
            local o=other.karts[i]
            check(k.x==o.x and k.z==o.z and k.yaw==o.yaw and k.speed==o.speed and k.vx==o.vx and k.vz==o.vz,"a clear race is the same race under any weather seed")
            local ps,os=plain.ai[i].random.state,other.ai[i].random.state       -- a SplitMix64 stream is a table: identical state = identical consumption
            check(ps[1]==os[1] and ps[2]==os[2] and ps[3]==os[3] and ps[4]==os[4],"AI random streams are consumed identically (the weather rolls none)")
            check(plain.ai[i].mistake==other.ai[i].mistake and (plain.ai[i].stats.mistakes or 0)==(other.ai[i].stats.mistakes or 0),"AI mistakes do not depend on the weather seed")
        end
    end
    check(plain.race.elapsed==a.race.elapsed and a.race.elapsed==b.race.elapsed,"the race clock is untouched")
end

-- Test I (3/3): weather conditions, not the weather seed, are what change a race: the same wet weather from two seeds
-- (forced rain) is the same race too, and a different condition is a different one.
do
    local rain_a=play({seed=111111,override={state="rain"},profile={ladder="rain",allowed_weather={"clear","partly_cloudy","cloudy","light_rain","rain","heavy_rain"},scenarios={stable_clear=1}}},25)
    local rain_b=play({seed=555555,override={state="rain"},profile={ladder="rain",allowed_weather={"clear","partly_cloudy","cloudy","light_rain","rain","heavy_rain"},scenarios={stable_clear=1}}},25)
    local dry=play(nil,25)
    local same,moved=true,false
    for i,k in ipairs(rain_a.karts) do
        local o=rain_b.karts[i]
        if k.x~=o.x or k.z~=o.z or k.speed~=o.speed then same=false end
        if k.x~=dry.karts[i].x or k.z~=dry.karts[i].z then moved=true end
    end
    check(same,"forced rain from two weather seeds is the same race")
    check(moved,"rain really changes the race (the check above is not vacuous)")
end

-- A race without weather options is dry, clear and inert (probes, menus and old callers keep their behaviour).
do
    local session=play(nil,3)
    local w=session.weather
    check(not w.enabled and w.road_wetness==0 and w.snow_amount==0 and w.gameplay.dry and w.gameplay.grip==1,"no weather options: a dry road")
    for _,k in ipairs(session.karts) do check(k.slide_scale==nil and k.brake_scale==nil and k.traction_scale==nil,"no weather multipliers on a dry kart") end
end
print("WEATHER ISOLATION PASS: "..checks.." isolation assertions")
