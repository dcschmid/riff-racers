-- Weather distribution sample: many race seeds per track profile, each played through the real weather manager to the finish line.
-- One CSV row per seed on stdout (prefix WXROW), consumed by tools/validation/weather_distribution.py, which tabulates the scenarios against the
-- configured weights. Pure Lua, no engine. Isolated on purpose: it asserts that math.random is untouched and that a seed repeats exactly.
--   python3 tools/validation/run_lua.py tests/weather_distribution.lua <seeds per track> [track ...]
local manager=require "game.core.weather.manager"
local profile=require "game.core.weather.profile"
local data=require "game.content.foundation.weather"
local args=ARGS or {}
local N=tonumber(args[1]) or 400
local LAPS={3,5,7,9,11}
local DT=1
local PRECIP_MIN=.05                      -- what counts as "it is raining / snowing" for the duration column
local tracks={}
for i=2,#args do tracks[#tracks+1]=args[i] end
if #tracks==0 then for id in pairs(data.profiles) do tracks[#tracks+1]=id end end
table.sort(tracks)

local function sample(track,race_seed,laps)
    local w=manager.new(track,{race_seed=race_seed,laps=laps,lap_seconds=manager.lap_seconds({id=track})})
    local t=w.timeline
    local seconds=math.max(1,math.floor(t.race_seconds))
    local row={track=track,race_seed=race_seed,seed=w.seed,laps=laps,scenario=t.scenario,group=data.scenarios[t.scenario].group,
        start=w.current_state,events=#t.events,seconds=seconds,precip_seconds=0,peak_level=w.level,peak_state=w.current_state,peak_precip=0}
    for second=1,seconds do
        manager.step(w,DT,math.min(1,second/seconds))
        if w.precipitation>PRECIP_MIN then row.precip_seconds=row.precip_seconds+DT end
        if w.level>row.peak_level then row.peak_level=w.level;row.peak_state=w.current_state end
        if w.precipitation>row.peak_precip then row.peak_precip=w.precipitation end
    end
    row.final_state=w.current_state;row.final_wetness=w.road_wetness;row.final_snow=w.snow_amount
    row.peak_wetness=w.peak_wetness;row.peak_snow=w.peak_snow
    return row
end

-- The sample must not disturb the gameplay random stream, and the same seed must give the same weather.
math.randomseed(20261018)
local expected={math.random(),math.random(),math.random()}
math.randomseed(20261018)
local rows={}
for _,track in ipairs(tracks) do
    for i=1,N do
        local race_seed=math.floor((i*2654435761+7919*#track)%2147483646)         -- spread like the game's time-based race seeds
        rows[#rows+1]=sample(track,race_seed,LAPS[i%#LAPS+1])
    end
end
local got={math.random(),math.random(),math.random()}
for i=1,3 do assert(got[i]==expected[i],"the weather sample changed math.random") end
for i=1,math.min(50,#rows) do
    local again=sample(rows[i].track,rows[i].race_seed,rows[i].laps)
    for _,key in ipairs({"seed","scenario","start","events","precip_seconds","peak_state","final_state","final_wetness","final_snow"}) do
        assert(again[key]==rows[i][key],"the same race seed must give the same weather ("..key..")")
    end
end

print("WXHEADER,track,race_seed,weather_seed,laps,scenario,group,starting_weather,peak_weather,events,precip_seconds,race_seconds,final_wetness,final_snow,peak_precipitation")
for _,r in ipairs(rows) do
    print(string.format("WXROW,%s,%d,%d,%d,%s,%s,%s,%s,%d,%d,%d,%.3f,%.3f,%.3f",r.track,r.race_seed,r.seed,r.laps,r.scenario,r.group,r.start,r.peak_state,
        r.events,r.precip_seconds,r.seconds,r.final_wetness,r.final_snow,r.peak_precip))
end
