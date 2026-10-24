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
t,k=tyres.new(),kart({drifting=true})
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
assert(tyres.dry({weather={enabled=true,road_wetness=0,snow_amount=.2}})==0,"a snowy road is not")
local damp=tyres.dry({weather={enabled=true,road_wetness=.15,snow_amount=0}})
assert(damp>0 and damp<1,"a damp road is in between: "..damp)

-- reset clears everything
t.heat_front,t.lock_front,t.smoke_rear,t.hard=.8,1,1,true
tyres.reset(t)
assert(t.heat_front==0 and t.lock_front==0 and t.smoke_rear==0 and not t.hard,"reset clears the state")
print("RACERS TYRES PASS: lock, smoke, release, hold of short pulses, hand brake, heat and glow, cooling, wet and off-road, reverse, dryness")
