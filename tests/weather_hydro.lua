-- Aquaplaning through the real kart controller: a kart that is too fast in deep water loses steering, grip and brakes, and with one side in the water and the
-- other out of it it is pulled toward the wetter side. Below the threshold speed nothing of this happens; the same physics is under every kart (the player and
-- every driver); there is no dice. `python3 tools/validation/run_lua.py tests/weather_hydro.lua [report]`
local controller=require "game.core.kart.controller"
local gameplay=require "game.core.weather.gameplay"
local puddles=require "game.core.weather.puddles"
local tuning=require "game.core.kart.tuning"
local data=require "game.content.foundation.weather"
local H=data.puddle.hydro
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local DT=1/60
local WORLD={grip_multiplier=1,speed_multiplier=1}
local ENV={ground=function() return 0,0 end,surface=function() return "road" end}
local function emit() end

local function wet_road()
    local w={road_wetness=1,snow_amount=0,rain_intensity=.5,snow_intensity=0,snow_packed=0,wet_cap=1,snow_cap=0,cloud_amount=.9,gameplay=gameplay.new()}
    gameplay.update(w)
    return w.gameplay
end
-- One puddle across the road at z = 60 (6 m wide in x, 10 m long), full of water.
local function water()
    return {{x=0,z=60,y=0,radius=3.5,aspect=1.5,sin=0,cos=1,fill=1,id=1}}
end
-- A kart at (x0, 0) heading +z at `speed` (held by a cruise control), driven straight through; returns what the water did to it.
local function run(speed,x0,opts)
    opts=opts or {}
    local g=wet_road()
    local list=opts.list or water()
    local k=controller.new({x=x0,z=0,yaw=0})
    k.vz,k.speed=speed,speed
    local state={depth=0,hydro=0}
    local worst_slip,peak_hydro,kicked,min_grip=0,0,0,1
    local yaw0
    local brake_scale_min=1
    for i=1,60*6 do
        k.grip_scale,k.yaw_scale,k.brake_scale,k.slide_scale=nil,nil,nil,nil
        gameplay.apply(k,g)
        puddles.apply(k,list,state)
        local forward=k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw)
        local error=speed-forward
        controller.step(k,{throttle=math.max(0,math.min(1,error*.6)),brake=0,steer=opts.steer or 0,drift=false},tuning,WORLD,ENV,DT,emit)
        local heading=math.atan(k.vx,k.vz)
        local slip=math.abs(math.atan(math.sin(heading-k.yaw),math.cos(heading-k.yaw)))
        if slip>worst_slip then worst_slip=slip end
        if state.hydro>peak_hydro then peak_hydro=state.hydro end
        if k.yaw_kick then kicked=kicked+k.yaw_kick*DT end
        if k.grip_scale and k.grip_scale<min_grip then min_grip=k.grip_scale end
        if k.brake_scale and k.brake_scale<brake_scale_min then brake_scale_min=k.brake_scale end
        if k.z>85 then break end
    end
    return {slip=worst_slip,turned=k.yaw,x=k.x,hydro=peak_hydro,kick=kicked,grip=min_grip,brake=brake_scale_min,speed=k.speed}
end

-- A: below the threshold speed a puddle is the little grip loss it always was: no aquaplaning, no kick, no turning.
do
    for _,speed in ipairs({8,12,H.speed_from-1}) do
        local edge=run(speed,3.2)
        check(edge.hydro==0 and edge.kick==0,"at "..speed.." m/s the water does not lift the kart")
        check(math.abs(edge.turned)<.02 and edge.slip<.12,"and it runs straight through the edge of it ("..string.format("%.3f / %.3f",edge.turned,edge.slip)..")")
    end
end
-- B: faster, the deep middle of a puddle takes steering, grip and brakes (and nothing sideways: the kart floats straight).
do
    local slow,mid,fast=run(14,0),run(24,0),run(29,0)
    check(fast.hydro>mid.hydro and mid.hydro>slow.hydro and slow.hydro==0,"more speed, more aquaplaning ("..string.format("%.2f %.2f %.2f",slow.hydro,mid.hydro,fast.hydro)..")")
    check(fast.grip<mid.grip and mid.grip<slow.grip,"and less grip ("..string.format("%.2f < %.2f < %.2f",fast.grip,mid.grip,slow.grip)..")")
    check(fast.brake<.55 and mid.brake<slow.brake,"and worse brakes ("..fast.brake..")")
    check(math.abs(fast.turned)<.05 and math.abs(fast.x)<.3,"through the middle of the water there is nothing sideways: the kart floats straight on ("..string.format("%.3f rad, %.2f m",fast.turned,fast.x)..")")
end
-- C: with one side in the water the kart is pulled toward the wetter side, and the pull grows with speed. It is symmetrical, and the same for everyone.
do
    local results={}
    for _,speed in ipairs({17,21,25,29}) do results[#results+1]=run(speed,3.2) end
    for i=2,#results do check(math.abs(results[i].turned)>=math.abs(results[i-1].turned)-1e-6,"the pull grows with the speed ("..i..")") end
    local right_in=run(27,3.2)             -- the kart's left wheels in the water, the right ones out: toward the left (negative yaw)
    local left_in=run(27,-3.2)             -- and the mirror image
    check(right_in.turned<-.25 and left_in.turned>.25,"it is pulled toward the wetter side ("..string.format("%.2f / %.2f",right_in.turned,left_in.turned)..")")
    check(math.abs(right_in.turned+left_in.turned)<1e-6,"mirrored entries are mirrored in every digit")
    check(math.abs(right_in.turned)<1.1 and math.abs(right_in.turned)>.3,"a kick of about half a radian, not a spin of its own: it takes a second mistake to spin ("..string.format("%.2f rad",right_in.turned)..")")
    check(right_in.slip>.1,"the kart slides ("..string.format("%.2f rad",right_in.slip)..")")
    local again=run(27,3.2)
    check(again.turned==right_in.turned and again.slip==right_in.slip,"the same entry, the same result: no dice")
end
-- D: steering into it is worse: a kart that turns in at speed (a corner through the water) runs wide.
do
    local calm=run(26,0,{steer=0})
    local hard=run(26,0,{steer=.8})
    local dry_turn=0
    do
        local k=controller.new({x=0,z=0,yaw=0});k.vz,k.speed=26,26
        for _=1,60*2 do controller.step(k,{throttle=.3,brake=0,steer=.8,drift=false},tuning,WORLD,ENV,DT,emit) end
        dry_turn=math.abs(k.yaw)
    end
    check(math.abs(hard.turned)<dry_turn*.8,"a kart that steers in the middle of the water turns much less than on dry road ("..string.format("%.2f vs %.2f rad",math.abs(hard.turned),dry_turn)..")")
end
-- E: the events: one per entry into deep, fast water; none below the threshold.
do
    local events=require "game.core.audio.events"
    local session={puddles=water(),puddle_state={},bus=events.new()}
    local log={}
    events.on(session.bus,"hydroplane",function(data) log[#log+1]=data end)
    local g=wet_road()
    local k=controller.new({x=0,z=40,yaw=0});k.vz,k.speed=28,28
    for _=1,90 do
        k.grip_scale,k.yaw_scale,k.brake_scale=nil,nil,nil
        gameplay.apply(k,g)
        puddles.kart(session,1,k,DT)
        controller.step(k,{throttle=1,brake=0,steer=0,drift=false},tuning,WORLD,ENV,DT,emit)
    end
    check(#log==1 and log[1].driver_id==1 and log[1].speed>20 and log[1].hydro>H.event,"one hydroplane event for one entry, with its speed and strength")
    local slow_session={puddles=water(),puddle_state={},bus=events.new()}
    local slow_log={}
    events.on(slow_session.bus,"hydroplane",function(data) slow_log[#slow_log+1]=data end)
    local s=controller.new({x=0,z=40,yaw=0});s.vz,s.speed=12,12
    for _=1,120 do
        s.grip_scale,s.yaw_scale,s.brake_scale=nil,nil,nil
        gameplay.apply(s,g)
        puddles.kart(slow_session,1,s,DT)
        controller.step(s,{throttle=.5,brake=0,steer=0,drift=false},tuning,WORLD,ENV,DT,emit)
    end
    check(#slow_log==0,"and none at a speed a driver can keep its car")
end
-- F: nothing on a dry road, nothing in the air, nothing without water.
do
    local list=water()
    local air=controller.new({x=3.2,z=60,yaw=0});air.vz,air.speed=28,28;air.grounded=false
    puddles.apply(air,list,{})
    check(air.yaw_kick==nil and air.grip_scale==nil,"a kart in the air is not touched by the water under it")
    local empty=controller.new({x=3.2,z=60,yaw=0});empty.vz,empty.speed=28,28
    puddles.apply(empty,{},{})
    check(empty.yaw_kick==nil and empty.grip_scale==nil,"no puddles, no change")
    local dried=water();dried[1].fill=0
    local d=controller.new({x=3.2,z=60,yaw=0});d.vz,d.speed=28,28
    puddles.apply(d,dried,{})
    check(d.yaw_kick==nil and d.grip_scale==nil,"a puddle that has dried is a road")
end
if ARGS and ARGS[1] then
    print("speed | middle: hydro grip brake turned | edge (left wheels in): hydro turned slip")
    for _,speed in ipairs({12,17,20,23,26,29}) do
        local m,e=run(speed,0),run(speed,3.2)
        print(string.format("%4d  | %.2f %.2f %.2f %6.3f | %.2f %6.3f %.2f",speed,m.hydro,m.grip,m.brake,m.turned,e.hydro,e.turned,e.slip))
    end
end
print("WEATHER HYDRO PASS: "..checks.." aquaplaning, symmetry, determinism and event assertions")
