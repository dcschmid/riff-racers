-- Weather audio without an engine: the loops follow the weather and fade instead of switching, the tyres hiss on a wet road with speed, snow swishes, a splash
-- sounds where a kart drives into a puddle (the player's own full, the others by distance), and the wind rises in a snowfall. The audio service is a recording stub.
-- `python3 tools/validation/run_lua.py tests/weather_audio.lua`
local saved_service=package.loaded["game.core.audio.service"]
local saved_ambience=package.loaded["game.core.audio.ambience"]
local log={loops={},plays={}}
package.loaded["game.core.audio.service"]={
    start_loop=function(id,owner) owner.sound=id;log.loops[id]=log.loops[id] or {gain=0,pitch=1,on=true};log.loops[id].on=true;return log.loops[id] end,
    set_loop_gain=function(h,v) h.gain=v end,
    set_loop_pitch=function(h,v) h.pitch=v end,
    stop_loop=function(h) if h then h.on=false;h.gain=0 end end,
    play_sfx=function(id,o) log.plays[#log.plays+1]={id=id,gain=o.gain,pan=o.pan,pitch=o.pitch} end,
    play_world=function(id,o) log.plays[#log.plays+1]={id=id,gain=o.gain,pan=o.pan,pitch=o.pitch,world=true} end}
package.loaded["game.core.audio.ambience"]=nil
package.loaded["game.core.audio.weather"]=nil
package.loaded["game.core.track.gimmicks"]=package.loaded["game.core.track.gimmicks"] or {}
local events=require "game.core.audio.events"
local weather_audio=require "game.core.audio.weather"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function session_of(w,k)
    return {weather=w,karts={k or {x=0,y=.28,z=0,yaw=0,speed=24,grounded=true,surface="road",drifting=false}},bus=events.new()}
end
local function weather(o)
    o=o or {}
    return {enabled=true,rain_intensity=o.rain or 0,snow_intensity=o.snow or 0,road_wetness=o.wet or 0,snow_amount=o.snowy or 0,shelter=o.shelter or 0}
end
local function run(state,session,seconds)
    for _=1,math.floor(seconds*60) do weather_audio.step(state,session,1/60) end
end
local function gain(id) return log.loops[id] and log.loops[id].on and log.loops[id].gain or 0 end

-- Dry: nothing plays.
do
    local s=session_of(weather())
    local state=weather_audio.new(s)
    run(state,s,3)
    for id in pairs(log.loops) do check(not log.loops[id].on,"a dry road starts no weather loop ("..id..")") end
    check(weather_audio.wind(s)==0,"no extra wind in the dry")
end
-- Rain: the light loop fades in, the heavy one takes over, never a jump.
do
    log.loops={}
    local s=session_of(weather({rain=.2,wet=.4}))
    local state=weather_audio.new(s)
    local last,biggest=0,0
    for _=1,60*4 do
        weather_audio.step(state,s,1/60)
        local g=gain("wx_rain_light")
        biggest=math.max(biggest,math.abs(g-last));last=g
    end
    check(gain("wx_rain_light")>.3 and biggest<.02,"light rain fades in, step by step ("..biggest..")")
    check(gain("wx_rain_heavy")<.05,"and is not the heavy loop")
    s.weather=weather({rain=1,wet=1})
    run(state,s,6)
    check(gain("wx_rain_heavy")>.8 and gain("wx_rain_light")<.1,"heavy rain is the heavy loop, the light one has faded out")
    check(weather_audio.wind(s)>.5,"a storm raises the wind")
    s.weather=weather({rain=0,wet=.8})
    run(state,s,12)
    check(gain("wx_rain_heavy")==0 and gain("wx_rain_light")==0 and not log.loops["wx_rain_heavy"].on,"the rain stops when it stopped raining: no permanent loop")
    s.weather=weather({rain=1,wet=1,shelter=1})
    local roofed_state=weather_audio.new(s)
    run(roofed_state,s,8)
    check(gain("wx_rain_heavy")<.5,"under a roof the rain is quieter ("..gain("wx_rain_heavy")..")")
end
-- Tyres: only on a wet road, only at speed, higher in pitch the faster, louder in a drift; snow has its own swish.
do
    log.loops={}
    local fast={x=0,y=.28,z=0,yaw=0,speed=26,grounded=true,surface="road",drifting=false}
    local s=session_of(weather({wet=.8}),fast)
    local state=weather_audio.new(s)
    run(state,s,3)
    local straight=gain("wx_tire_wet")
    check(straight>.4,"a fast kart on a wet road hisses ("..straight..")")
    local pitch_fast=log.loops["wx_tire_wet"].pitch
    fast.speed=8
    run(state,s,3)
    check(gain("wx_tire_wet")<straight and log.loops["wx_tire_wet"].pitch<pitch_fast,"slower: quieter and lower")
    fast.speed=26;fast.drifting=true
    run(state,s,3)
    check(gain("wx_tire_wet")>straight,"a drift is louder")
    fast.drifting=false;fast.surface="offroad"
    run(state,s,4)
    check(gain("wx_tire_wet")<.02,"off the road there is no wet-tyre hiss")
    s.weather=weather({wet=0})
    fast.surface="road"
    run(state,s,3)
    check(gain("wx_tire_wet")<.02,"a dry road: none")
    s.weather=weather({snowy=.8})
    run(state,s,3)
    check(gain("wx_snow_swish")>.4 and gain("wx_tire_wet")<.02,"snow: the swish, not the hiss")
    fast.grounded=false
    run(state,s,3)
    check(gain("wx_snow_swish")<.05,"nothing in the air")
end
-- Splashes: the player's own at full strength, another kart by distance and side, a far one not at all.
do
    log.plays={}
    local s=session_of(weather({wet=1,rain=.5}))
    local state=weather_audio.new(s)
    events.emit(s.bus,"puddle_splash",{driver_id=1,x=0,y=.28,z=0,vx=0,vz=26,speed=26,depth=1})
    check(#log.plays==1 and log.plays[1].id=="wx_splash" and not log.plays[1].world and log.plays[1].gain>.7,"the player's own splash is full")
    log.plays={}
    events.emit(s.bus,"puddle_splash",{driver_id=1,x=0,y=.28,z=0,vx=0,vz=9,speed=9,depth=.25})
    check(log.plays[1].gain<.45,"a slow, shallow splash is softer ("..log.plays[1].gain..")")
    log.plays={}
    events.emit(s.bus,"puddle_splash",{driver_id=4,x=20,y=.28,z=10,vx=0,vz=26,speed=26,depth=1})
    check(#log.plays==1 and log.plays[1].world and log.plays[1].gain>0 and log.plays[1].gain<.7,"a kart ahead splashes quieter, with a position")
    log.plays={}
    events.emit(s.bus,"puddle_splash",{driver_id=4,x=300,y=.28,z=300,vx=0,vz=26,speed=26,depth=1})
    check(#log.plays==0,"a splash far away is not heard")
    s.weather={enabled=false}
    events.emit(s.bus,"puddle_splash",{driver_id=1,x=0,y=.28,z=0,vx=0,vz=26,speed=26,depth=1})
    check(#log.plays==0,"no weather system: no splash sound")
end
-- Wind: grows with the snowfall and the storm.
do
    local snow=weather_audio.wind(session_of(weather({snow=.9,snowy=.5})))
    local rain=weather_audio.wind(session_of(weather({rain=.9,wet=.5})))
    local drizzle=weather_audio.wind(session_of(weather({rain=.12,wet=.2})))
    check(snow>rain and rain>drizzle and drizzle>0 and snow<=1.4,"the wind rises: drizzle "..drizzle.." < storm "..rain.." < blizzard "..snow)
end
package.loaded["game.core.audio.service"]=saved_service
package.loaded["game.core.audio.ambience"]=saved_ambience
package.loaded["game.core.audio.weather"]=nil
print("WEATHER AUDIO PASS: "..checks.." loop, splash and wind assertions")
