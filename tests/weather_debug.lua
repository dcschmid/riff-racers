-- The developer controls: cycle the forced state through AUTO and the states the track allows, lock the wetness or the snow, roll another seed,
-- and the overlay rows that show it all. Overrides rebuild the weather in place (the objects karts and drivers hold stay valid).
-- `python3 tools/validation/run_lua.py tests/weather_debug.lua`
local manager=require "game.core.weather.manager"
local debug_weather=require "game.core.weather.debug"
local profile=require "game.core.weather.profile"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function session_for(track,options)
    options=options or {}
    options.laps=options.laps or 5;options.lap_seconds=options.lap_seconds or 90
    return {weather=manager.new(track,options)}
end

-- State cycling: AUTO -> every allowed state in ladder order -> AUTO; only the track's own states, never one of the other ladder.
do
    local s=session_for("machine_reign",{seed=483927})
    local w=s.weather
    local gameplay=w.gameplay
    local seen,order={},{}
    for _=1,12 do
        local text=debug_weather.command(s,"state")
        check(text~=nil and text:find("^WEATHER"),"the state command answers with the new mode")
        local mode=text:match("^WEATHER (.+)$")
        order[#order+1]=mode
        if mode~="AUTO" then check(profile.allows(w.profile,string.lower(mode)),"only states this track allows ("..mode..")") end
        seen[mode]=true
        check(s.weather==w and w.gameplay==gameplay,"the weather and its gameplay table stay the same objects")
    end
    check(order[1]=="CLEAR" and order[2]=="PARTLY_CLOUDY" and order[7]=="HEAVY_RAIN" and order[8]=="AUTO" and order[9]=="CLEAR","AUTO, then the ladder from clear to heavy rain, then AUTO again ("..table.concat(order," ")..")")
    local snow=session_for("frostfire_run",{seed=5})
    local modes={}
    for _=1,7 do modes[#modes+1]=debug_weather.command(snow,"state"):match("^WEATHER (.+)$") end
    check(table.concat(modes," ")=="CLEAR_COLD CLOUDY FLURRIES LIGHT_SNOW SNOW HEAVY_SNOW AUTO","a snow track offers its own states ("..table.concat(modes," ")..")")
end

-- A forced state takes effect at once: the road is what the state would have made it.
do
    local s=session_for("machine_reign",{seed=7})
    for _=1,7 do debug_weather.command(s,"state") end             -- CLEAR .. HEAVY_RAIN
    local w=s.weather
    check(w.override.state=="heavy_rain" and w.current_state=="heavy_rain" and w.road_wetness>=.99 and w.gameplay.grip<.86,"heavy rain is forced: a wet road and less grip at once")
    check(w.enabled and w.scenario=="forced","a forced weather says so")
    debug_weather.command(s,"state")                                 -- back to AUTO
    check(w.override.state==nil and w.scenario~="forced","AUTO returns to the seeded timeline")
end

-- Wetness and snow locks: rain = 0, wetness = 1 is a wet road without rain.
do
    local s=session_for("machine_reign",{seed=9})
    local w=s.weather
    debug_weather.command(s,"state")                                 -- CLEAR
    local text=debug_weather.command(s,"wetness")
    check(text=="WETNESS 0.0" and w.road_wetness==0,"the first lock is a dry road")
    check(debug_weather.command(s,"wetness")=="WETNESS 0.5" and w.road_wetness==.5,"then half wet")
    check(debug_weather.command(s,"wetness")=="WETNESS 1.0" and w.road_wetness==1 and w.rain_intensity==0 and w.gameplay.grip<1,"then fully wet without any rain: the grip follows the road")
    for _=1,3000 do manager.step(w,1/60,.3) end
    check(w.road_wetness==1,"a locked road does not dry")
    check(debug_weather.command(s,"wetness")=="WETNESS FREE","the lock is released")
    for _=1,60*600 do manager.step(w,1/60,.3) end
    check(w.road_wetness<1,"a free road dries again")
    local snow=session_for("frostfire_run",{seed=9})
    check(debug_weather.command(snow,"snow")=="SNOW 0.0","the snow lock cycles too")
    check(debug_weather.command(snow,"snow")=="SNOW 0.5" and snow.weather.snow_amount==.5 and snow.weather.gameplay.grip<1,"half a road of snow costs grip")
end

-- A new seed: a different timeline for the same race; the override is kept.
do
    local s=session_for("machine_reign",{seed=100001})
    local w=s.weather
    local before=w.seed
    local text=debug_weather.command(s,"seed")
    check(w.seed==before%999999+1 and text=="WEATHER SEED "..w.seed,"the next seed")
    local a,b=manager.new("machine_reign",{seed=100002,laps=5,lap_seconds=90}),w
    check(a.scenario==b.scenario and #a.timeline.keyframes==#b.timeline.keyframes,"the same seed gives the same timeline whether rolled by hand or made at the start")
    debug_weather.command(s,"state")
    debug_weather.command(s,"seed")
    check(w.override.state=="clear","a new seed keeps the forced state")
end

-- Mid race an override snaps to what the timeline says at that progress; the keyframe index and the race progress carry on.
do
    local s=session_for("machine_reign",{seed=483927,scenario="rain_front"})
    local w=s.weather
    for n=1,60*400 do manager.step(w,1/60,math.min(.6,n/(60*400)*.6)) end
    local progress=w.race_progress
    local key=w.key
    manager.set_override(w,"heavy_rain")
    check(w.race_progress==progress,"the race progress carries over an override")
    manager.set_override(w,nil)
    check(w.race_progress==progress and w.key>=1 and w.scenario=="rain_front","back on AUTO at the same progress, same scenario")
    check(w.timeline.keyframes[w.key].progress<=progress,"the keyframe is the one the timeline has at this progress")
end

-- The overlay rows.
do
    local s=session_for("machine_reign",{seed=483927,scenario="rain_front"})
    local a,b,c=debug_weather.lines(s)
    check(a:find("seed 483927",1,true) and a:find("RAIN_FRONT",1,true),"the first row names the seed and the scenario")
    check(b:find("cloud",1,true) and b:find("rain",1,true) and b:find("snowfall",1,true) and b:find("step",1,true),"the second row has the sky and the transition step")
    check(c:find("wet",1,true) and c:find("snow",1,true) and c:find("grip",1,true) and c:find("override AUTO",1,true) and c:find("next",1,true),"the third row has the road, the grip, the override and the next event")
    local off=debug_weather.lines({weather=manager.disabled()})
    check(off:find("off",1,true),"no weather: the overlay says so")
end
print("WEATHER DEBUG PASS: "..checks.." override, lock, seed and overlay assertions")
