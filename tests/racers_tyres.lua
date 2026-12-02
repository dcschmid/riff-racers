-- game/core/racers/tyres.lua: the cosmetic lock, smoke and brake heat of a kart (pure Lua, no engine API).
local tyres=require "game.core.racers.tyres"
local DT=1/60
local function kart(over)
    local k={speed=20,vx=0,vz=20,yaw=0,grounded=true,surface="road",brake=0,drifting=false}
    for key,value in pairs(over or {}) do k[key]=value end
    return k
end
local function run(t,k,seconds,dry,decel)
    for _=1,math.floor(seconds/DT) do
        if decel then k.speed=math.max(0,k.speed-decel*DT);k.vz=k.speed end
        tyres.step(t,k,DT,dry or 1)
    end
end

-- steady driving: nothing locks, nothing smokes, the discs stay cold
local t,k=tyres.new(),kart()
run(t,k,3)
assert(t.lock_front==0 and t.lock_rear==0 and t.smoke_front==0 and t.smoke_rear==0,"steady driving locks nothing and smokes nothing")
assert(t.heat_front==0 and tyres.glow(t.heat_front)==0,"cruising leaves the discs cold")

-- a hard stop from 25 m/s on a dry road: all four wheels lock, smoke, the front discs take more heat than the rear
t,k=tyres.new(),kart({speed=25,vz=25,brake=1})
run(t,k,.3,1,26)
assert(t.lock_front>.95 and t.lock_rear>.95,"a hard brake locks all four wheels within a third of a second")
assert(t.smoke_front>.5 and t.smoke_rear>.5,"locked wheels at speed smoke")
run(t,k,.6,1,26)
assert(t.heat_front>.3 and t.heat_front>t.heat_rear,"the front discs take the most heat: "..t.heat_front.."/"..t.heat_rear)
assert(t.heat_front<.9,"one stop does not white-heat the discs: "..t.heat_front)

-- the wheels turn again below the release speed (hysteresis: no flicker around the lock speed)
t,k=tyres.new(),kart({speed=20,vz=20,brake=1})
run(t,k,.2)
assert(t.hard,"locked at speed")
k.speed,k.vz=5,5;run(t,k,.05)
assert(t.hard,"still locked between the release and the lock speed")
k.speed,k.vz=3,3;run(t,k,.6)
assert(not t.hard and t.lock_front<.05 and t.lock_rear<.05,"a nearly stopped kart rolls its wheels again")

-- the AI brakes in pulses of .03-.13 s: a pulse still locks for the hold time, and the wheels spin up again slowly (inertia)
t,k=tyres.new(),kart({speed=30,vz=30,brake=1})
run(t,k,.05)
k.brake=0;run(t,k,.1)
assert(t.hard,"a pulse of .05 s keeps the wheels locked into the hold time")
assert(t.lock_front>.9,"the wheel has not spun up yet: "..t.lock_front)
run(t,k,.15)
assert(not t.hard,"the hold ends after "..tyres.LOCK_HOLD.." s")
assert(t.lock_front>.1 and t.lock_front<.9,"the wheel spins up gradually: "..t.lock_front)
run(t,k,.8)
assert(t.lock_front<.02,"and rolls freely again after about a second")
assert(t.smoke_front>0 and t.smoke_front<.9,"the smoke of a pulse thins out over a few tenths of a second: "..t.smoke_front)

-- a gentle brake locks nothing but does heat the discs a little
t,k=tyres.new(),kart({brake=.4})
run(t,k,1)
assert(t.lock_front==0 and t.heat_front>0,"a light brake heats without locking")

-- the hand brake (drift) locks the rear pair only, with a thinner smoke than a locked brake
t,k=tyres.new(),kart({drifting=true,vx=2.4,vz=19.86})      -- a drift slides: 12 % of its speed goes across the nose
run(t,k,.5)
assert(t.lock_rear>.95 and t.lock_front==0,"the hand brake locks the rear wheels only")
assert(t.smoke_rear>.3 and t.smoke_rear<=tyres.HAND_SMOKE+1e-6 and t.smoke_front==0,"the hand brake smokes at the rear")
run(t,k,6)
assert(t.heat_rear>0 and tyres.glow(t.heat_rear)==0,"a long drift alone does not make the discs glow: "..t.heat_rear)

-- repeated hard stops (a track with two hairpins close together) take the discs into the glow
t,k=tyres.new(),kart({speed=25,vz=25,brake=1})
for _=1,3 do
    k.speed,k.vz,k.brake=25,25,1;run(t,k,.9,1,28)
    k.brake=0;k.speed,k.vz=18,18;run(t,k,.6)
end
assert(tyres.glow(t.heat_front)>.2,"three stops in a row make the front discs glow: "..t.heat_front)

-- the discs cool while the kart rolls, and slower at a standstill
local hot=tyres.new();hot.heat_front=.9;hot.heat_rear=.9
local fast,still=kart({speed=25,vz=25}),kart({speed=0,vx=0,vz=0})
local a,b=tyres.new(),tyres.new()
a.heat_front,b.heat_front=.9,.9
run(a,fast,3);run(b,still,3)
assert(a.heat_front<b.heat_front and a.heat_front<.5,"airflow cools faster than standing: "..a.heat_front.." / "..b.heat_front)
assert(b.heat_front>.45,"a kart that stands keeps its discs hot for seconds")

-- wet or snowy roads, grass and the air: no lock, no smoke (the discs still heat on the grass)
for name,over in pairs({wet={},offroad={surface="offroad"},air={grounded=false}}) do
    local dry=name=="wet" and 0 or 1
    local k2=kart({speed=25,vz=25,brake=1})
    for key,value in pairs(over) do k2[key]=value end
    local t2=tyres.new();run(t2,k2,.3,dry)
    assert(t2.lock_front==0 and t2.lock_rear==0 and t2.smoke_front==0 and t2.smoke_rear==0,name..": nothing locks and nothing smokes")
    if name=="offroad" then assert(t2.heat_front>0,"the discs heat on grass too") end
    if name=="air" then assert(t2.heat_front==0,"nothing brakes in the air") end
end

-- reversing is not a lock
t,k=tyres.new(),kart({speed=6,vx=0,vz=-6,brake=1})
run(t,k,.3)
assert(t.lock_front==0 and t.smoke_front==0,"reversing does not lock the wheels")

-- how dry the road is, from the weather state
assert(tyres.dry(nil)==1 and tyres.dry({})==1 and tyres.dry({weather={enabled=false,road_wetness=1}})==1,"no weather system, dry road")
assert(tyres.dry({weather={enabled=true,road_wetness=0,snow_amount=0}})==1,"a dry road is dry")
assert(tyres.dry({weather={enabled=true,road_wetness=.5,snow_amount=0}})==0,"a wet road is not")
-- S5-13: with a kart, the road under that kart (k.road_local): dry on the racing line while the sky's road is still wet, wet beside it
local sky={weather={enabled=true,road_wetness=.33,snow_amount=0}}
assert(tyres.dry(sky,{road_local={road_wetness=.01,snow_amount=0}})>.95 and tyres.dry(sky,{road_local={road_wetness=.33,snow_amount=0}})==0 and tyres.dry(sky,{})==tyres.dry(sky),"the dry check reads the road under the kart")
assert(tyres.dry({weather={enabled=false}},{road_local={road_wetness=1,snow_amount=0}})==1,"no weather system, dry road, whatever a stale local road says")
assert(tyres.dry({weather={enabled=true,road_wetness=0,snow_amount=.2}})==0,"a snowy road is not")
local damp=tyres.dry({weather={enabled=true,road_wetness=.15,snow_amount=0}})
assert(damp>0 and damp<1,"a damp road is in between: "..damp)

-- reset clears everything
t.heat_front,t.lock_front,t.smoke_rear,t.hard=.8,1,1,true
tyres.reset(t)
assert(t.heat_front==0 and t.lock_front==0 and t.smoke_rear==0 and not t.hard,"reset clears the state")
print("RACERS TYRES PASS: lock, smoke, release, hold of short pulses, hand brake, heat and glow, cooling, wet and off-road, reverse, dryness")

-- ---- AP-07: the drift smoke follows the slide and the boost tier, starts thin, runs out on its own, and leaves a trail for the renderer ----
local function slide_kart(over)       -- a kart at 25 m/s, nose along +z, sliding sideways by `slide` of its speed
    local k=kart({speed=25,vx=0,vz=25,drifting=true,drift_tier=0,x=0,z=0})
    for key,value in pairs(over or {}) do k[key]=value end
    return k
end
local function set_slide(k,slide) k.vx=25*slide;k.vz=25*math.sqrt(1-slide*slide) end
-- a real drift (the census of 182 AI drifts): the slide grows from .03 to .14 over .8 s, the tiers arrive at .65, 1.5 and 2.5 s
local function drift_series(seconds)
    local t,k=tyres.new(),slide_kart()
    local out,prev,worst_rise={}, 0,0
    for i=1,math.floor(seconds/DT) do
        local time=i*DT
        set_slide(k,math.min(.14,.03+.11*time/.8))
        k.drift_tier=time>=2.5 and 3 or time>=1.5 and 2 or time>=.65 and 1 or 0
        k.x=k.x+k.vx*DT;k.z=k.z+k.vz*DT
        tyres.step(t,k,DT,1)
        out[i]=t.smoke_rear
        worst_rise=math.max(worst_rise,t.smoke_rear-prev);prev=t.smoke_rear
    end
    return t,k,out,worst_rise
end
local t7,k7,series,rise=drift_series(3)
assert(series[3]<.12,"the first 50 ms of a drift make a thin veil at most: "..series[3])
assert(series[12]>series[3] and series[12]<.35,"after .2 s it has thickened but is far from full: "..series[12])
assert(series[48]>.45,"after .8 s the slide has built and the smoke is dense: "..series[48])
for i=2,#series do assert(series[i]>=series[i-1]-1e-9,"the smoke never thins while the drift builds (frame "..i..")") end
assert(rise<.03,"no frame adds more than 3 % of the full smoke (the old logic added up to 20 % in one frame), the start is a ramp and not a pop: "..rise)
assert(series[#series]<=tyres.HAND_SMOKE+1e-6,"the drift never smokes thicker than HAND_SMOKE: "..series[#series])
assert(series[#series]>series[48]+.05,"the top tier is thicker than the first seconds: "..series[#series].." / "..series[48])

-- the boost tier is the intensity: the same slide smokes thicker at tier 3 than at tier 0
local thin,thick=tyres.new(),tyres.new()
local kt0,kt3=slide_kart({drift_tier=0}),slide_kart({drift_tier=3})
set_slide(kt0,.12);set_slide(kt3,.12)
for _=1,90 do tyres.step(thin,kt0,DT,1);tyres.step(thick,kt3,DT,1) end
assert(thick.smoke_rear>thin.smoke_rear*1.3 and thin.smoke_rear>.2,"tier 3 smokes clearly thicker than tier 0: "..thick.smoke_rear.." / "..thin.smoke_rear)
-- and so is the slide: no slide, only the thin veil of the locked rear pair
local flat=tyres.new();local kf=slide_kart({drift_tier=3});set_slide(kf,0)
for _=1,90 do tyres.step(flat,kf,DT,1) end
assert(flat.smoke_rear>thick.smoke_rear*.35 and flat.smoke_rear<thick.smoke_rear*.55,"a drift that does not slide only veils: "..flat.smoke_rear.." / "..thick.smoke_rear)

-- from tier 2 on, with a slide of .08, the drift smoke is exactly as dense as it was before AP-07 (a flat .85 of the speed amount): it never gets denser than the owner has seen
local dense,kd=tyres.new(),slide_kart({drift_tier=2});set_slide(kd,.08)
for _=1,180 do tyres.step(dense,kd,DT,1) end
assert(math.abs(dense.smoke_rear-tyres.HAND_SMOKE)<.01,"tier 2 with a real slide smokes as thick as the hand brake always did: "..dense.smoke_rear)

-- the run-out: the button is released, the slide collapses in .05 s and the smoke thins out over about a second, never the other way round
local t8,k8=tyres.new(),slide_kart({drift_tier=3});set_slide(k8,.14)
for _=1,120 do tyres.step(t8,k8,DT,1) end
local full=t8.smoke_rear
k8.drifting,k8.drift_tier=false,0;set_slide(k8,.01)
local fall,prev,after={},full,{}
local worst_fall=0
for i=1,90 do
    tyres.step(t8,k8,DT,1)
    after[i]=t8.smoke_rear
    assert(t8.smoke_rear<=prev+1e-9,"the smoke only thins out after the release (frame "..i..")")
    worst_fall=math.max(worst_fall,prev-t8.smoke_rear);prev=t8.smoke_rear
end
assert(after[6]>full*.6,"a tenth of a second after the release most of the smoke is still there: "..after[6].." / "..full)
assert(after[30]>full*.1 and after[30]<full*.5,"half a second after it is thin: "..after[30].." / "..full)
assert(after[90]<full*.03,"one and a half seconds after it is gone: "..after[90].." / "..full)
assert(worst_fall<.05,"no frame takes more than 5 % of the full smoke away (the old logic took 7 %): "..worst_fall)

-- a drift that flickers (the census saw gaps of .1 s between the end of one drift and the start of the next) keeps its smoke: no second trigger, no dip
local t9,k9=tyres.new(),slide_kart({drift_tier=2});set_slide(k9,.12)
for _=1,90 do tyres.step(t9,k9,DT,1) end
local before,lowest=t9.smoke_rear,1
k9.drifting=false
for _=1,6 do tyres.step(t9,k9,DT,1);lowest=math.min(lowest,t9.smoke_rear) end     -- .1 s without the button
k9.drifting=true
for _=1,30 do tyres.step(t9,k9,DT,1);lowest=math.min(lowest,t9.smoke_rear) end
assert(lowest>before*.8,"a .1 s gap in a drift does not dip the smoke by more than a fifth: "..lowest.." / "..before)

-- no emission at a standstill, however the flags stand; none at crawling speed
for _,speed in ipairs({0,1.5,3.4}) do
    local ts,ks=tyres.new(),slide_kart({speed=speed,vz=speed,drifting=true,drift_tier=3})
    for _=1,120 do tyres.step(ts,ks,DT,1) end
    assert(ts.smoke_rear==0 and ts.smoke_front==0 and ts.trail_peak==0,"a kart at "..speed.." m/s makes no smoke and no trail")
end
-- no emission in the air, on grass, on a wet or snowy road
for name,change in pairs({air={grounded=false},grass={surface="grass"}}) do
    local ts,ks=tyres.new(),slide_kart(change);set_slide(ks,.14)
    for _=1,120 do tyres.step(ts,ks,DT,1) end
    assert(ts.smoke_rear==0,name..": a drift there makes no tyre smoke")
end
local tw,kw=tyres.new(),slide_kart();set_slide(kw,.14)
for _=1,120 do tyres.step(tw,kw,DT,.2) end
assert(tw.smoke_rear==0,"a wet road makes no tyre smoke (the spray takes over)")

-- the trail: sample j is the smoke of (j-1)*TRAIL_STEP seconds ago; here a 1 s drift, then nothing
local tt,kt=tyres.new(),slide_kart({drift_tier=3});set_slide(kt,.14)
local history={}
for i=1,60 do tyres.step(tt,kt,DT,1);history[i]=tt.smoke_rear end
kt.drifting=false;set_slide(kt,.01)
for i=61,150 do tyres.step(tt,kt,DT,1);history[i]=tt.smoke_rear end
for j=1,tyres.TRAIL_N do
    local frame=150-math.floor((j-1)*tyres.TRAIL_STEP*60+.5)
    -- within one frame of that moment (the steepest part of the run-out changes .04 per frame)
    if frame>=1 then
        local near=math.min(math.abs(tt.trail_rear[j]-history[frame]),math.abs(tt.trail_rear[j]-history[math.max(1,frame-1)]),math.abs(tt.trail_rear[j]-history[math.min(150,frame+1)]))
        assert(near<.012,string.format("trail sample %d (%.2f s ago) matches the smoke of that moment: %.3f / %.3f",j,(j-1)*tyres.TRAIL_STEP,tt.trail_rear[j],history[frame]))
    end
end
assert(tt.trail_rear[1]==tt.smoke_rear and tt.trail_front[1]==tt.smoke_front,"sample 0 is the smoke now")
assert(tt.trail_peak>=tt.trail_rear[7],"the peak covers the whole trail")
-- the trail is empty once the smoke is gone for longer than it reaches back
for _=1,150 do tyres.step(tt,kt,DT,1) end
assert(tt.trail_peak<.004,"the trail runs dry after 1.75 s without smoke: "..tt.trail_peak)

-- a frame rate of 30 or 144 Hz gives the same trail as 60 (the history is time based)
local function trail_at(dt)
    local ts,ks=tyres.new(),slide_kart({drift_tier=3});set_slide(ks,.14)
    for _=1,math.floor(1/dt) do tyres.step(ts,ks,dt,1) end
    ks.drifting=false;set_slide(ks,.01)
    for _=1,math.floor(.5/dt) do tyres.step(ts,ks,dt,1) end
    return ts
end
local a60,a30,a144=trail_at(1/60),trail_at(1/30),trail_at(1/144)
for j=1,tyres.TRAIL_N do
    assert(math.abs(a60.trail_rear[j]-a30.trail_rear[j])<.06 and math.abs(a60.trail_rear[j]-a144.trail_rear[j])<.06,"trail sample "..j.." does not depend on the frame rate: "..a30.trail_rear[j].." / "..a60.trail_rear[j].." / "..a144.trail_rear[j])
end

-- a restart or a respawn leaves no smoke trailing behind the kart where it now is
local tr,kr=tyres.new(),slide_kart({drift_tier=3});set_slide(kr,.14)
for _=1,90 do tyres.step(tr,kr,DT,1);kr.x=kr.x+kr.vx*DT;kr.z=kr.z+kr.vz*DT end
assert(tr.trail_peak>.4,"a drift fills the trail")
kr.x,kr.z,kr.drifting=kr.x+120,kr.z-60,false                   -- respawn 130 m away, no button
tyres.step(tr,kr,DT,1)
assert(tr.trail_peak==0 and tr.smoke_rear==0 and tr.trail_rear[3]==0 and tr.trail_rear[8]==0,"a respawn clears the smoke and its trail: the kart has not smoked where it is now")
local tz=tyres.new();local kz=slide_kart({drift_tier=3});set_slide(kz,.14)
for _=1,90 do tyres.step(tz,kz,DT,1) end
tyres.reset(tz)
assert(tz.trail_peak==0 and tz.smoke_rear==0 and tz.drift_smoke==0 and tz.trail_rear[2]==0 and tz.trail_rear[8]==0,"a restart clears the smoke and its trail")
kz.drifting=false;tyres.step(tz,kz,DT,1)
assert(tz.trail_peak==0,"nothing trails behind a kart that has not smoked since the restart")

-- twelve karts, same rules: player and AI use the same fields (here only the kart table differs), and a quiet kart costs nothing
local fleet={}
for i=1,12 do fleet[i]={t=tyres.new(),k=slide_kart({drifting=i<=6,drift_tier=i%4})} set_slide(fleet[i].k,.12) end
for _=1,120 do for i=1,12 do tyres.step(fleet[i].t,fleet[i].k,DT,1) end end
for i=1,12 do
    local own=fleet[i].t
    if i<=6 then assert(own.smoke_rear>.2,"kart "..i.." drifts and smokes") else assert(own.smoke_rear==0 and own.trail_peak==0,"kart "..i.." rolls and makes nothing") end
end
print("RACERS TYRES DRIFT PASS: soft start, tier and slide intensity, run-out, flicker, standstill, air/grass/wet, trail time base and frame rate, respawn and restart, twelve karts")

-- ---- AP-08: dust beside the road (the one ground the game tells apart from the road is "offroad"), and the ground height of the trail ----
local function ground_kart(over)       -- 20 m/s straight, on the ground, beside the road
    local k=kart({speed=20,vx=0,vz=20,surface="offroad",x=0,y=.28,z=0})
    for key,value in pairs(over or {}) do k[key]=value end
    return k
end
local function step_n(t,k,seconds,dry)
    for _=1,math.floor(seconds/DT) do k.z=k.z+k.vz*DT;tyres.step(t,k,DT,dry or 1) end
end
-- a kart beside the road throws dust, no smoke; the dust grows over a few tenths of a second and thins out again after the road is back
local td,kd2=tyres.new(),ground_kart()
local rise,prev=0,0
for _=1,60 do
    kd2.z=kd2.z+kd2.vz*DT;tyres.step(td,kd2,DT,1)
    rise=math.max(rise,td.dust-prev);prev=td.dust
end
assert(td.dust>.45 and td.dust<=tyres.DUST_PEAK+1e-6,"a kart at 20 m/s beside the road throws a dust of its own: "..td.dust)
assert(td.smoke_front==0 and td.smoke_rear==0 and td.lock_front==0,"dust is no tyre smoke and locks nothing")
assert(rise<.06,"the dust starts as a ramp, no frame adds more than 8 % of the full dust (the old smoke added 25 %): "..rise)
assert(td.trail_peak>.3 and td.trail_dust[1]==td.dust,"the trail of the renderer carries the dust")
kd2.surface="road"
local full=td.dust
local worst_fall=0
prev=td.dust
for _=1,90 do kd2.z=kd2.z+kd2.vz*DT;tyres.step(td,kd2,DT,1);worst_fall=math.max(worst_fall,prev-td.dust);prev=td.dust end
assert(td.dust<full*.05,"back on the road the dust settles within about a second: "..td.dust)
assert(worst_fall<.05,"no frame takes more than 5 % of the full dust away: "..worst_fall)
-- not at a standstill or crawling, not in the air, not on the road, not on a wet or snowy ground, not backwards
for name,change in pairs({slow={speed=3.5,vz=3.5},still={speed=0,vz=0},air={grounded=false},road={surface="road"},reverse={vz=-20,vx=0,speed=20}}) do
    local ts,ks=tyres.new(),ground_kart(change)
    step_n(ts,ks,2)
    assert(ts.dust==0 and ts.trail_peak==0,name..": no dust")
end
local tw2,kw2=tyres.new(),ground_kart()
step_n(tw2,kw2,2,.2)
assert(tw2.dust==0,"beside a wet or snowy road the game has no mud and no dust: the spray takes over only on the road")
-- slide on loose ground: a little more dust
local straight,sliding=tyres.new(),tyres.new()
local ks1,ks2=ground_kart(),ground_kart({vx=20*.08,vz=20*math.sqrt(1-.08*.08)})
step_n(straight,ks1,2);step_n(sliding,ks2,2)
assert(sliding.dust>straight.dust*1.15 and sliding.dust<=tyres.DUST_PEAK+1e-6,"a sliding kart throws more dust: "..sliding.dust.." / "..straight.dust)
-- a respawn clears the dust and its trail; a restart too
local tr2,kr2=tyres.new(),ground_kart()
step_n(tr2,kr2,1.5)
assert(tr2.trail_dust[3]>.2,"dust of half a second ago is in the trail")
kr2.x,kr2.z=kr2.x+90,kr2.z+90;tyres.step(tr2,kr2,DT,1)
assert(tr2.dust==0 and tr2.trail_peak==0 and tr2.trail_dust[3]==0,"a respawn leaves no dust behind")
step_n(tr2,kr2,1);tyres.reset(tr2)
assert(tr2.dust==0 and tr2.trail_peak==0,"a restart clears the dust")

-- the ground height of the trail: a puff of the past stands on the ground of its time (a ramp or a hill), not at the height under the kart now
local tg,kg=tyres.new(),kart({speed=20,vx=0,vz=20,x=0,z=0,y=.28,ride=.28,surface="road"})
local heights={}
for i=1,150 do
    kg.z=kg.z+kg.vz*DT
    kg.y=.28+math.min(2.4,i/60)*1.0       -- 1 m rise per second for 2.4 s, then level
    heights[i]=kg.y-.28
    tyres.step(tg,kg,DT,1)
end
for j=1,tyres.TRAIL_N do
    local frame=150-math.floor((j-1)*tyres.TRAIL_STEP*60+.5)
    if frame>=1 then assert(math.abs(tg.trail_ground[j]-heights[frame])<.04,string.format("ground sample %d (%.2f s ago) is the ground of that moment: %.3f / %.3f",j,(j-1)*tyres.TRAIL_STEP,tg.trail_ground[j],heights[frame])) end
end
assert(tg.trail_ground[1]==kg.y-.28,"ground sample 0 is the ground now")
-- a new kart (or after a restart) starts with one ground, not with a hole at zero
local tn=tyres.new();local kn=kart({y=3.1,ride=.28,x=5,z=5})
tyres.step(tn,kn,DT,1)
for j=1,tyres.TRAIL_N do assert(math.abs(tn.trail_ground[j]-2.82)<1e-9,"the first ground height fills the whole past: sample "..j) end
tyres.reset(tn)
assert(tn.trail_ground[4]==0,"a reset forgets the ground")
tyres.step(tn,kn,DT,1)
assert(math.abs(tn.trail_ground[8]-2.82)<1e-9,"and fills it again from the first value")
print("RACERS TYRES DUST PASS: dust beside the road, ramps, no dust standing, flying, reversing, on road or wet, slide, respawn, restart, ground height of the trail")

-- the material decides how much dust is thrown (vfx.json dust.share): the ground all of it, the shoulder deck a light grit, the kerb, asphalt, pit and metal none; without a material the generic default holds
local function dust_on(material)
    local tm,km=tyres.new(),ground_kart()
    for _=1,120 do km.z=km.z+km.vz*DT;tyres.step(tm,km,DT,1,material) end
    return tm.dust
end
local full=dust_on("ground")
local grit=dust_on("deck")
assert(full>.55 and full<=tyres.DUST_PEAK+1e-6,"the ground throws the full dust (at 20 m/s, not slid): "..full)
assert(grit>.15*full and grit<.6*full,"the shoulder deck throws a lighter grit, about the deck share of the ground: "..grit.." / "..full)
for _,material in ipairs({"kerb","asphalt","pit","metal","route"}) do assert(dust_on(material)==0,material..": hard, no dust") end
assert(math.abs(dust_on(nil)-full)<1e-9,"without a material an off-road kart counts as ground (the generic default)")
local tg2,kg2=tyres.new(),ground_kart({surface="road"})
for _=1,120 do kg2.z=kg2.z+kg2.vz*DT;tyres.step(tg2,kg2,DT,1,"ground") end
assert(tg2.dust>.3,"a material of ground is trusted even when the handling's surface says road (the material is the finer source)")
print("RACERS TYRES MATERIAL PASS: full dust on the ground, a light grit on the shoulder deck, none on kerb, asphalt, pit, metal, route; the generic default without a material")
