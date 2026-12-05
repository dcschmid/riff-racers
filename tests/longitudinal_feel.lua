-- Longitudinal feel of the shared kart controller (Sprint 5 S5-05): both pedals at once, the approach to the top speed, worn rubber on the brake, and the pedals the
-- development telemetry records. Analytic (no engine), fixed 60 Hz, flat ground. The numbers are measured by tools/validation/longitudinal_probe.lua.
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local tyres=require "game.core.pit.tyres"
local data=require "game.content.foundation.pitstop"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local DT=1/60
local WORLD={grip_multiplier=1,speed_multiplier=1}
local ENV={ground=function() return 0,0 end,surface=function() return "road" end}
local function emit() end
local function kart(speed) local k=controller.new({x=0,z=0,yaw=0}); k.vx,k.vz,k.speed=0,speed or 0,speed or 0; return k end
local function forward(k) return k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
local function step(k,input,t) controller.step(k,{steer=0,throttle=input.throttle or 0,brake=input.brake or 0,drift=false,jump=false},t or tuning,WORLD,ENV,DT,emit) end
local function copy(t) local c={} for key,v in pairs(t) do c[key]=v end return c end

-- 1. Both pedals: the brake holds the kart, it never drives it backwards; the brake alone still reverses (the AI's recovery depends on it).
local k=kart(0)
for _=1,180 do step(k,{throttle=1,brake=1}) end
check(math.abs(forward(k))<1e-9,"both pedals at a standstill: the kart stays")
k=kart(20)
for _=1,240 do step(k,{throttle=1,brake=1}) end
check(forward(k)>=0 and forward(k)<1e-9,"both pedals from speed: the kart stops and stays, it does not reverse")
k=kart(-5)
local previous=forward(k)
for _=1,60 do step(k,{throttle=1,brake=1}); check(forward(k)<=0 and forward(k)>=previous-1e-9,"both pedals while rolling backwards: the speed moves toward zero, never beyond"); previous=forward(k) end
k=kart(0)
for _=1,120 do step(k,{brake=1}) end
check(math.abs(forward(k)+tuning.reverse_speed)<1e-6,"the brake alone still reverses up to the reverse speed")
k=kart(10)
local before=forward(k); step(k,{throttle=1,brake=0.5})
check(math.abs((forward(k)-before)/DT-(tuning.acceleration*(1-tuning.acceleration_falloff*10/tuning.maximum_speed)-tuning.braking_force*0.5))<1e-6,"both pedals with the speed still positive: the old sum of the two")

-- 2. The approach to the top speed: far from the cap nothing changes, near the cap the acceleration eases out, the cap is never exceeded, the speed does not stick before it.
local hard=copy(tuning); hard.top_speed_taper=0
local a,b=kart(5),kart(5)
step(a,{throttle=1},tuning); step(b,{throttle=1},hard)
check(math.abs(forward(a)-forward(b))<1e-12,"far from the cap the taper factor is exactly 1")
k=kart(0)
local worst_drop,last,top=0,nil,0
for _=1,60*8 do
    local v0=forward(k); step(k,{throttle=1}); local acc=(forward(k)-v0)/DT
    if last then worst_drop=math.max(worst_drop,last-acc) end
    last=acc; top=math.max(top,forward(k))
end
check(top<=tuning.maximum_speed+1e-9,"the top speed is never exceeded")
check(forward(k)>tuning.maximum_speed-0.01,"the speed settles on the cap")
check(worst_drop<2.5,"the acceleration never drops by more than 2.5 m/s^2 in one step (the old hard edge fell 13.3 -> 7 -> 0 within two steps)")
local old=kart(0); local old_drop,old_last=0,nil
for _=1,60*8 do local v0=forward(old); step(old,{throttle=1},hard); local acc=(forward(old)-v0)/DT; if old_last then old_drop=math.max(old_drop,old_last-acc) end; old_last=acc end
check(old_drop>5,"top_speed_taper = 0 keeps the old hard edge (a drop of more than 5 m/s^2 in one step)")
k=kart(0); local t95
for n=1,60*10 do step(k,{throttle=1}); if not t95 and forward(k)>=0.95*tuning.maximum_speed then t95=n*DT end end
check(t95 and t95<1.7,"95 % of the top speed is still reached within 1.7 s (the taper costs the last metres, not the start)")
-- the same ease-out under a boost and for a kart whose own cap is lower (worn rubber, grass)
k=kart(25); controller.boost(k,8,3)
local boost_top=0
for _=1,60*2 do step(k,{throttle=1}); boost_top=math.max(boost_top,forward(k)) end
check(boost_top<=tuning.maximum_speed+8+1e-9 and boost_top>tuning.maximum_speed+7.5,"under a boost the speed approaches the boosted cap and does not pass it")
k=kart(10); k.speed_scale=0.8
for _=1,60*8 do step(k,{throttle=1}) end
check(forward(k)<=tuning.maximum_speed*0.8+1e-9 and forward(k)>tuning.maximum_speed*0.8-0.02,"a lower cap (speed_scale) is approached the same way")

-- 3. The rubber on the brake: a fresh set stops a kart sooner, a worn one later, one formula from the data for every driver (the road's own brake_scale is separate).
check(data.tyres.pace_brake and data.tyres.pace_brake>0 and data.tyres.pace_brake<=1,"pitstop.json tyres.pace_brake exists and is 0..1")
check(data.tyres.fresh_brake and data.tyres.fresh_brake>0 and data.tyres.fresh_brake<=.3,"pitstop.json tyres.fresh_brake exists and is 0..0.3")
local road={dry=true,term=0,snow_share=0}
local function brake_of(condition) local s=tyres.new("dry"); s.condition=condition; local _,_,b=tyres.pace(s,road); return b end
local fresh_set=tyres.new("dry")
local sp,tr,fresh=tyres.pace(fresh_set,road)
check(sp==1 and tr==1,"a fresh set costs no speed and no traction")
check(math.abs(fresh-(1+data.tyres.fresh_brake))<1e-12,"a fresh set brakes harder: 1 + fresh_brake")
check(math.abs(brake_of(0.7)-1)<1e-12 and math.abs(brake_of(0.85)-(1+data.tyres.fresh_brake/2))<1e-12,"the bonus fades linearly over the first 30 % of wear, and is gone at the grip curve's first breakpoint")
local worn=tyres.new("dry"); worn.condition=0.3
local _,traction,stopping=tyres.pace(worn,road)
check(stopping<1 and stopping>1-data.tyres.pace_brake*data.tyres.pace_loss_cap-1e-9,"a worn set brakes worse, and never worse than the capped loss allows")
check(math.abs((1-stopping)-(1-traction)*data.tyres.pace_brake/data.tyres.pace_traction)<1e-9,"the brake loss is the same share of the pace loss as the traction loss (one formula)")
local previous=brake_of(1)
for c=0.99,0,-0.01 do local b=brake_of(c); check(b<=previous+1e-12,"the brake factor never rises as the rubber wears (condition "..string.format("%.2f",c)..")"); previous=b end
local function stop_distance(tyre_brake)
    local x=kart(20); x.tyre_brake=tyre_brake
    local x0,z0=x.x,x.z
    for _=1,60*10 do step(x,{brake=1}); if forward(x)<=0.1 then break end end
    return math.sqrt((x.x-x0)^2+(x.z-z0)^2)
end
local reference,fresh_distance,worn_distance,spent_distance=stop_distance(nil),stop_distance(fresh),stop_distance(stopping),stop_distance(brake_of(0))
check(fresh_distance<reference and reference<worn_distance and worn_distance<spent_distance,"from 20 m/s: a fresh set stops shorter than no tyre model, a worn set longer, a spent one longest")
check(spent_distance/fresh_distance<1.35,"and it stays arcade-mild: a spent set needs at most 35 % more than a fresh one")
local weather_scaled=kart(20); weather_scaled.brake_scale=0.5; weather_scaled.tyre_brake=2
step(weather_scaled,{brake=1})
check(math.abs((20-forward(weather_scaled))/DT-tuning.braking_force)<1e-9,"the road's brake_scale and the rubber's tyre_brake multiply (0.5 x 2 = the plain force)")

-- 4. Nothing else moved: a dry, fresh kart's acceleration and braking far from the cap are the old numbers.
k=kart(0); step(k,{throttle=1})
check(math.abs(forward(k)/DT-tuning.acceleration)<1e-9,"the first step of the start is the acceleration of the tuning")
k=kart(15); step(k,{brake=1})
check(math.abs((15-forward(k))/DT-tuning.braking_force)<1e-9,"a dry full brake is the braking force of the tuning")
k=kart(15); step(k,{})
check(math.abs((15-forward(k))/DT-tuning.coast_drag)<1e-9,"coasting is the coast drag of the tuning")
-- 5. S5-06 follow-up (O-20): above its own cap a kart eases down at most the braking force, and a brake that is already acting does not stack a second deceleration on top.
-- Before, worn rubber (a lower cap) braked SHORTER from the top speed than a fresh set, and a full brake off the road or after a boost slowed at twice the force.
local function stop_from(speed,setup)
    local x=kart(speed); setup(x)
    local x0,z0=x.x,x.z
    for _=1,60*10 do
        x.speed_scale,x.traction_scale,x.tyre_brake=nil,nil,nil
        if x.tyre_set then local fast,traction,stop=tyres.pace(x.tyre_set,{wetness=0}); x.speed_scale,x.traction_scale,x.tyre_brake=fast,traction,stop end
        step(x,{brake=1}); if forward(x)<=0.1 then break end
    end
    return math.sqrt((x.x-x0)^2+(x.z-z0)^2)
end
local function with_set(condition) return function(x) local set=tyres.new("dry");set.condition=condition;x.tyre_set=set end end
local top=tuning.maximum_speed
local d_fresh,d_plain,d_half,d_spent=stop_from(top,with_set(1)),stop_from(top,function() end),stop_from(top,with_set(0.5)),stop_from(top,with_set(0))
check(d_fresh<d_plain and d_plain<d_half and d_half<d_spent,string.format("from the top speed: fresh %.2f < no tyre model %.2f < half worn %.2f < spent %.2f m (a worn set no longer brakes shorter)",d_fresh,d_plain,d_half,d_spent))
k=kart(top+8); k.boost_time=0
local before=forward(k); step(k,{brake=1})
check(math.abs((before-forward(k))/DT-tuning.braking_force)<1e-9,"a full brake above the cap (after a boost) slows by the braking force once, not twice")
k=kart(top+8); before=forward(k); step(k,{})
check((before-forward(k))/DT<=tuning.braking_force+1e-9 and (before-forward(k))/DT>=tuning.coast_drag-1e-9,"coasting above the cap eases down by the braking force at most")
k=kart(top+8); before=forward(k); k.brake_scale=0.5; step(k,{brake=1})
check(math.abs((before-forward(k))/DT-tuning.braking_force)<1e-9,"a weak brake above the cap is still eased down by the braking force (the ease-down is not a pedal), never more")
k=kart(10); before=forward(k); step(k,{brake=1})
check(math.abs((before-forward(k))/DT-tuning.braking_force)<1e-9,"below the cap nothing changed")

print(string.format("LONGITUDINAL FEEL PASS: %d pedal, cap-approach, tyre-brake, above-cap and unchanged-start assertions",count))
