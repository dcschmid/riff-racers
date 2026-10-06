-- Frost grip zones, rectangular/fire pads, conveyor belts, route wall penalties, drop-route airborne legs,
-- per-track overlays and route AI traits. Synthetic loops only; default behaviour must stay bit-identical.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local fixtures=require 'tests.fixtures'
local harness=require 'tests.lap_harness'
local controller=require 'game.core.kart.controller'
local tuning=require 'game.core.kart.tuning'
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local routes=require 'game.core.track.routes'
local zones=require 'game.core.track.zones'
local query=require 'game.core.track.query'
local overlay=require 'game.core.overlay'
local quality=require 'game.core.ai.quality'
local difficulty=require 'game.core.race.difficulty'
local world=require 'game.worlds.metal.world'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}

-- Controller: unset multipliers and explicit 1.0 are bit-identical; frost slides more and charges faster.
local function drive(scale)
    local k=controller.new({x=0,z=0,yaw=0})
    local env=fixtures.flat(0)
    for i=1,600 do
        k.grip_scale,k.yaw_scale,k.charge_scale=scale,scale,scale
        local input={throttle=1,brake=0,steer=i>200 and i<400 and .6 or 0,drift=i>250 and i<380,jump=false}
        controller.step(k,input,tuning,world.handling,env,1/60,function() end)
    end
    return k
end
local a,b=drive(nil),drive(1)
check(a.x==b.x and a.z==b.z and a.speed==b.speed and a.yaw==b.yaw,'default multipliers are bit-identical to none')
local function slip(grip,steer)
    local k=controller.new({x=0,z=0,yaw=0}); k.speed=20; k.vz=20
    local peak=0
    for i=1,90 do
        k.grip_scale,k.yaw_scale=grip,steer
        controller.step(k,{throttle=1,brake=0,steer=.7,drift=false,jump=false},tuning,world.handling,fixtures.flat(0),1/60,function() end)
        peak=math.max(peak,math.abs(k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw)))
    end
    return peak
end
check(slip(.4,1.15)>slip(nil,nil)*1.3,'frost grip makes the kart slide noticeably more')
local function charge(scale)
    local k=controller.new({x=0,z=0,yaw=0}); k.speed=20; k.vz=20
    for i=1,60 do k.charge_scale=scale; controller.step(k,{throttle=1,brake=0,steer=.5,drift=true,jump=false},tuning,world.handling,fixtures.flat(0),1/60,function() end) end
    return k.charge
end
check(charge(1.5)>charge(nil)*1.4,'frost zones charge drift boosts faster')

-- Zones in a session: span membership follows the nearest node and lateral window.
local frost={id='f',kind='frost',from=10,to=20,offset=0,width=10,grip=.5,steer=1.2,charge=1.5}
local pad={id='fire',node=30,offset=2,length=10,width=4,kind='fire',strength=12,duration=1.4}
local track=fixtures.loop{grip_zones={frost},boost_pads={pad}}
local s=runtime.new(world,track,harness.environment(track))
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]
local function place(node,along,lateral)
    local p=track.points[node]
    k.x=p.x+math.sin(p.yaw)*along+math.cos(p.yaw)*lateral; k.z=p.z+math.cos(p.yaw)*along-math.sin(p.yaw)*lateral; k.y=.28; k.grounded=true
end
local entered=0
events.on(s.bus,'zone_enter',function(d) if d.driver_id==1 then entered=entered+1 end end)
place(15,0,0); s.race.drivers[1].node=15; zones.grip(s,1)
check(k.grip_scale==.5 and k.yaw_scale==1.2 and k.charge_scale==1.5 and entered==1,'inside a frost zone the multipliers apply once on entry')
zones.grip(s,1); check(entered==1,'zone_enter fires once per entry')
place(15,0,6); zones.grip(s,1); check(k.grip_scale==nil,'beyond the zone width the kart is normal')
place(25,0,0); s.race.drivers[1].node=25; zones.grip(s,1); check(k.grip_scale==nil,'past the node span the kart is normal')

-- Rectangular and fire pads.
place(30,0,2); check(zones.pad_inside(track,pad,k),'rectangular pad contains its centre')
place(30,6,2); check(not zones.pad_inside(track,pad,k),'rectangular pad ends after half its length')
place(30,0,-2); check(not zones.pad_inside(track,pad,k),'pad is offset sideways')
local fired
events.on(s.bus,'boost_pad',function(d) if d.driver_id==1 then fired=d end end)
place(30,0,2); k.vx,k.vz=0,0
runtime.step(s,idle,1/60,false)
check(fired and fired.pad_id=='fire' and fired.kind=='fire' and k.boost_strength>=12,'a fire pad boosts strongly and reports its kind')

-- Conveyor belt: explicit frame, carries a grounded kart along its heading, once-per-entry event.
local belt={id='belt',x=0,z=60,yaw=0,length=30,width=6,push=10}
local bt=fixtures.loop{conveyors={belt}}
local bs=runtime.new(world,bt,harness.environment(bt))
manager.start(bs.race); manager.step(bs.race,3.1)
local bk=bs.karts[1]; bk.x,bk.z,bk.y,bk.vx,bk.vz,bk.grounded=0,50,.28,0,0,true
local entries=0
events.on(bs.bus,'belt_enter',function(d) if d.driver_id==1 then entries=entries+1 end end)
for _=1,60 do bk.grounded=true; zones.belts(bs,1,1/60) end
check(math.abs(bk.z-60)<.2 and bk.belt==10 and entries==1,'a belt carries the kart 10 m per second along its heading')
bk.x=20; zones.belts(bs,1,1/60); check(bk.belt==nil,'leaving the belt clears its speed')

-- Route wall penalty (Pit Dive): a hard hit costs speed and forfeits the route; soft hits do nothing.
local corridor={id='dive',name='PIT DIVE',label='PIT DIVE',node=3,exit_node=9,width=5.4,kind='corridor',entry_gate=2,timeout=8,
    wall_penalty={min_severity=6,speed_factor=.45,cooldown=1},
    points={{x=0,z=18,y=0,speed=20},{x=0,z=36,y=0,speed=20},{x=0,z=54,y=0,speed=20}}}
local rt=fixtures.loop{shortcuts={corridor}}
local rs=runtime.new(world,rt,harness.environment(rt))
manager.start(rs.race); manager.step(rs.race,3.1)
local rk=rs.karts[1]; rk.vx,rk.vz=0,20
local failed
events.on(rs.bus,'special_route_failed',function(d) if d.driver_id==1 then failed=d end end)
rs.routes[1].active=corridor; rs.routes[1].time=0
events.emit(rs.bus,'wall_contact',{driver_id=1,impact_speed=3})
check(rs.routes[1].active==corridor and rk.vz==20,'a soft scrape is free')
events.emit(rs.bus,'wall_contact',{driver_id=1,impact_speed=9})
check(rs.routes[1].active==nil and math.abs(rk.vz-9)<1e-9 and failed and failed.reason=='wall','a hard hit slows the kart and fails the route')

-- Drop route: no deck on airborne legs, so the kart may be high above the line but must stay near it.
local drop={id='drop',name='CRYPT DROP',node=3,exit_node=9,width=6,kind='drop',entry_gate=2,timeout=9,
    points={{x=0,z=18,y=6,speed=20},{x=0,z=30,y=6,speed=22,air=true},{x=0,z=42,y=0,speed=22,air=true},{x=0,z=54,y=0,speed=20}}}
local dt=fixtures.loop{shortcuts={drop}}
local ds=runtime.new(world,dt,harness.environment(dt))
manager.start(ds.race); manager.step(ds.race,3.1)
local dk=ds.karts[1]; dk.x,dk.z,dk.y=0,36,4; dk.grounded=false
ds.routes[1].active=drop; ds.routes[1].time=0; ds.routes[1].next=3
routes.step(ds,1,0,35,1/60)
check(ds.routes[1].active==drop,'an airborne kart on an air leg stays on the route')
dk.x=12; routes.step(ds,1,0,35,1/60)
check(ds.routes[1].active==nil,'wandering sideways off the air leg fails the route')

-- Overlay: maps merge, arrays and replace{} swap wholesale, the shared world is never mutated.
local base={music={bpm=148,sections={'a','b'}},audio={bank='x',zones={q=1}},camera={distance=7,height=3}}
local over={music={bpm=176,sections={'z'}},audio=overlay.replace({bank='y'}),camera={height=5}}
local merged=overlay.apply(base,over)
check(merged.music.bpm==176 and #merged.music.sections==1 and merged.music.sections[1]=='z','arrays replace, scalars override')
check(merged.audio.bank=='y' and merged.audio.zones==nil and merged.audio.__replace==nil,'replace{} swaps a whole table')
check(merged.camera.distance==7 and merged.camera.height==5,'maps merge key by key')
check(base.music.bpm==148 and #base.music.sections==2 and base.audio.bank=='x','the base world keeps its values')
check(overlay.apply(base,nil)==base,'no overlay returns the world itself')

-- Route AI traits: explicit ai_trait, legacy ids keep theirs, no track keeps the old table.
local entries_list={{driver='kira_volt'},{driver='jax_riot'}}
local cfg=quality.config(world.ai,difficulty.get('headliner'),entries_list,1,{shortcuts={{id='pit_dive',ai_trait='aggression'},{id='solo_bridge'},{id='unknown'}}})
local p=cfg.personalities[2]
check(p.routes.pit_dive and p.routes.solo_bridge and p.routes.unknown==nil,'routes without a trait are not offered to the AI')
local legacy=quality.config(world.ai,difficulty.get('headliner'),entries_list,1)
check(legacy.personalities[1].routes.solo_bridge and legacy.personalities[1].routes.maintenance_corridor,'legacy call keeps both Iron Chorus routes')
print(string.format('ZONES PASS: %d frost, pad, belt, wall-penalty, drop, overlay and AI-trait assertions',checks))
return checks
