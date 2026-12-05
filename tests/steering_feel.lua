-- Steering feel of the shared kart controller and the input chain in front of it (Sprint 5 S5-06). Analytic (no engine), fixed 60 Hz, flat ground. The numbers are measured by
-- tools/validation/steering_probe.lua. It pins what the controller does today: a steering change acts in the same tick (no filter, no delay), neutral holds the heading, a
-- reversal is immediate, the analog chain is stick -> dead zone -> response -> sensitivity (the travel past the dead zone is rescaled onto 0..1, see docs/engineering/gameplay-sprint-5/02-driving-feel.md
-- section 10), the air and the standstill limit the steering, and nothing between the input and the controller turns a human's kart (game/main/runtime.lua).
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local input=require "game.core.kart.input"
local prefs=require "game.core.preferences.runtime"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local fixtures=require "tests.fixtures"
local world_data=require "game.worlds.metal.world"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local WORLD={grip_multiplier=1,speed_multiplier=1}
local ENV={ground=function() return 0,0 end,surface=function() return "road" end}
local function emit() end
local function kart(speed) local k=controller.new({x=0,z=0,yaw=0});k.vx,k.vz,k.speed=0,speed or 0,speed or 0;return k end
local function forward(k) return k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
local function lateral(k) return k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw) end
local function heading(k) return math.atan2(k.vx,k.vz) end
local function step(k,steer,hold,env)
    local before=k.yaw
    controller.step(k,{steer=steer,throttle=forward(k)<hold and 1 or 0,brake=0,drift=false,jump=false},tuning,WORLD,env or ENV,DT,emit)
    return (k.yaw-before)/DT
end
local function formula(v)
    local curve=tuning.steering_low_speed+(tuning.steering_high_speed-tuning.steering_low_speed)*math.min(1,v/tuning.maximum_speed)
    return tuning.steering_strength*curve*math.min(1,v/3)
end

-- 1. No delay, no filter: the yaw rate of the very first tick after a stick change is the steady one (to the speed the tick itself changes), at every speed and every stick value.
for _,v in ipairs({4,8,12,18,24}) do
    for _,s in ipairs({0.25,0.5,1,-1}) do
        local k=kart(v);for _=1,30 do step(k,0,v) end
        local first=step(k,s,v);local rate=first
        for _=1,120 do rate=step(k,s,v) end
        check(math.abs(first/rate-1)<0.01,string.format("tick 1 already carries the steady yaw rate (%.1f m/s, steer %.2f): %.4f",v,s,first/rate))
        check(near(rate/s,formula(k.speed),0.01),string.format("the yaw rate is steer x the formula (%.1f m/s, steer %.2f)",v,s))
    end
end
-- A neutral stick turns nothing, and a straight line stays straight.
local k=kart(20);local yaw0=k.yaw
for _=1,600 do step(k,0,20) end
check(k.yaw==yaw0 and near(lateral(k),0,1e-12),"neutral steering: no drift of the heading, no lateral velocity")
-- The steering is proportional to the stick (analog), and symmetric left/right.
local a,b,c=kart(12),kart(12),kart(12)
for _=1,30 do step(a,0,12);step(b,0,12);step(c,0,12) end
local r1,r2,r3=step(a,0.25,12),step(b,0.5,12),step(c,-0.5,12)
check(near(r2/r1,2,0.01) and near(r3,-r2,1e-9),"the yaw rate is linear in the stick value and symmetric")

-- 2. Reversal and release at high speed: the nose answers in the same tick; releasing stops the turn in the same tick; no overshoot, no speed cost.
k=kart(20);for _=1,30 do step(k,0,20) end;for _=1,90 do step(k,1,20) end
local flip=step(k,-1,20)
check(flip<0,"a left/right reversal turns the nose in the first tick")
local peak=0;for _=1,30 do step(k,-1,20);peak=math.max(peak,math.abs(lateral(k))) end
check(peak<1.5,"the reversal slides at most 1.5 m/s sideways: "..peak)
k=kart(20);for _=1,30 do step(k,0,20) end;for _=1,90 do step(k,1,20) end
local release=step(k,0,20)
check(release==0,"releasing the stick stops the turn in the first tick (the controller does not centre by itself)")
local nose=k.yaw
for _=1,120 do step(k,0,20) end
check(k.yaw==nose and math.abs(lateral(k))<1e-3,"after the release the nose stays and the path settles onto it")
k=kart(20);for _=1,30 do step(k,0,20) end;local before=k.speed
for _=1,180 do step(k,1,20) end
check(math.abs(k.speed-before)<0.05,"a held full-lock turn does not scrub the speed")
k=kart(0);for _=1,60 do step(k,1,0) end
check(k.yaw==0,"no steering at a standstill (nothing spins on the spot)")

-- 3. The limits: the air (tuning.air_steering), a respawn at a standstill, the multiplier slot of the damaged set and the weather.
k=kart(20);for _=1,30 do step(k,0,20) end
local ground=step(k,1,20)
local air=kart(20);for _=1,30 do step(air,0,20) end
local gone={ground=function() return -50,0 end,surface=function() return "road" end}
air.grounded=false
local air_rate=step(air,1,20,gone)
check(not air.grounded and near(air_rate/ground,tuning.air_steering,0.02),"in the air the steering is the data value air_steering ("..tostring(tuning.air_steering).."): "..air_rate/ground)
local reset=kart(20);controller.reset(reset,{x=0,z=0,yaw=1})
check(step(reset,1,0)==0,"a respawn leaves the kart at a standstill: a held stick turns nothing until it moves")
k=kart(15);for _=1,30 do step(k,0,15) end;k.yaw_scale=0.9
local full=kart(15);for _=1,30 do step(full,0,15) end
check(near(step(k,1,15)/step(full,1,15),0.9,0.005),"k.yaw_scale (damaged set, wet road, zones) scales the yaw rate, nothing else")

-- 4. The analog chain (game/core/kart/input.lua + input_preferences.lua), default preferences: stick -> dead zone 0.20 (no rescale) -> response curve -> sensitivity.
local function steer_of(x,controls)
    prefs.use({preferences={controls=controls}})
    local state=input.new(true)
    input.event(state,hash("pad_left"),{value=x,gamepad=0})
    local out=input.read(state,false).steer
    prefs.use(nil)
    return out
end
local base={steering_deadzone=0.2,throttle_deadzone=0,brake_deadzone=0,sensitivity=1,response="LINEAR"}
local function with(change) local c={};for key,v in pairs(base) do c[key]=v end;for key,v in pairs(change) do c[key]=v end;return c end
check(steer_of(0.2,base)==0 and steer_of(0.1,base)==0 and steer_of(0,base)==0,"inside the dead zone the stick steers nothing")
check(near(steer_of(0.21,base),0.01/0.8,1e-9),"S5-06: the travel past the dead zone is rescaled, just past the edge the steering is near zero (0.21 -> 0.0125), no jump")
check(near(steer_of(0.5,base),0.375,1e-9) and near(steer_of(1,base),1,1e-9),"LINEAR: mid travel gives 0.375 (0.3/0.8), full travel 1.0")
check(near(steer_of(0.5,with({response="SMOOTH"})),0.375^1.6,1e-9) and near(steer_of(0.5,with({response="QUICK"})),0.375^0.7,1e-9),"SMOOTH is the power 1.6, QUICK the power 0.7 of the rescaled travel")
check(steer_of(1,with({response="SMOOTH"}))==1 and steer_of(1,with({response="QUICK"}))==1,"every response reaches full lock")
check(near(steer_of(1,with({sensitivity=0.5})),0.5,1e-9) and steer_of(1,with({sensitivity=1.5}))==1,"sensitivity scales after the dead zone and the curve, full input is clamped")
local previous=0
for i=0,100 do
    local value=steer_of(i/100,with({response="SMOOTH"}))
    check(value>=previous-1e-12,"the response is monotonic (SMOOTH, stick "..i.."%)");previous=value
end
for _,dz in ipairs({0,0.1,0.2,0.3,0.4}) do
    local zone=with({steering_deadzone=dz})
    check(steer_of(dz-0.0001,zone)==0 and steer_of(dz+0.01,zone)>0,"dead zone edge at "..dz)
    check(near(steer_of(dz+0.01,zone),0.01/(1-dz),1e-9) and steer_of(dz+0.01,zone)<0.02,"no jump past the edge of the dead zone "..dz..": "..steer_of(dz+0.01,zone))
    check(near(steer_of(1,zone),1,1e-9),"full travel is full lock at dead zone "..dz)
end
-- Digital input: one key is full lock at once (no ramp), both keys cancel, a release is zero at once.
local kb=input.new(true)
input.event(kb,hash("key_a"),{pressed=true,value=1})
check(input.read(kb,false).steer==1,"keyboard: one key is full lock in the first read")
input.event(kb,hash("key_d"),{pressed=true,value=1})
check(input.read(kb,false).steer==0,"keyboard: both keys cancel")
input.event(kb,hash("key_a"),{released=true,value=0});input.event(kb,hash("key_d"),{released=true,value=0})
check(input.read(kb,false).steer==0,"keyboard: released keys give zero in the first read")
-- The read happens in the same fixed step as the event: no frame of delay in the chain (event -> read -> controller -> yaw).
local state=input.new(true);local ride=kart(15);for _=1,20 do step(ride,0,15) end
input.event(state,hash("pad_left"),{value=1,gamepad=0})
local controls=input.read(state,true)
local nose0=ride.yaw
controller.step(ride,{steer=controls.steer,throttle=1,brake=0,drift=false,jump=false},tuning,WORLD,ENV,DT,emit)
check(controls.steer==1 and ride.yaw~=nose0,"event, read and step of one tick already turn the nose")

-- 5. Nothing between the input and the controller turns a human's kart: a human session driven through game/main/runtime.lua keeps the heading of the bare controller to the last bit.
local session=runtime.new(world_data,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=731,humans={{player_slot=1}}})
for i=2,#session.karts do session.race.drivers[i].finished=true;session.karts[i].x=2000+i*20;session.karts[i].z=2000 end
manager.start(session.race)
local idle={steer=0,throttle=0,brake=0,drift=false,jump=false}
for _=1,60*8 do runtime.step(session,idle,DT,false);if session.race.phase=="racing" then break end end
check(session.race.phase=="racing","the human session reached the race")
local human=session.karts[1]
local ref={};for key,v in pairs(human) do ref[key]=v end
local profile=session.profiles[1]
local worst=0
for n=1,600 do
    local steer=n<120 and 0 or n<300 and 0.3 or n<420 and -1 or 0
    local controls={steer=steer,throttle=1,brake=0,drift=false,jump=false}
    runtime.step(session,controls,DT,false)
    ref.grip_scale,ref.yaw_scale,ref.speed_scale,ref.traction_scale,ref.tyre_brake=nil,nil,nil,nil,nil
    controller.step(ref,controls,profile.tuning,profile.handling,session.env,DT,emit)
    worst=math.max(worst,math.abs(human.yaw-ref.yaw))
end
check(worst==0,"runtime.step adds no steering to a human kart (worst heading difference "..worst..")")
-- A stopped racer at its bay is held by the lane (kart.pit_halt zeroes the controls, game/main/runtime.lua; the lane test in tests/pitstop.lua pins that the flag is set), and
-- no pit, respawn or tyre code writes a kart's heading: only controller.step and controller.reset do.
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
for _,path in ipairs({"game/main/runtime.lua","game/core/pit/manager.lua","game/core/pit/tyres.lua","game/core/pit/damage.lua","game/core/pit/choice.lua","game/core/racers/pit_service.lua"}) do
    local source=read(path)
    check(not source:find("kart%.yaw%s*=[^=]") and not source:find("k%.yaw%s*=[^=]"),path.." does not write a kart's heading")
end
check(read("game/main/runtime.lua"):find("if kart.pit_halt then controls=idle end",1,true),"the held bay still idles the controls")
print("STEERING FEEL PASS: "..count.." assertions")
