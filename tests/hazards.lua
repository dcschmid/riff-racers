-- Timed hazard kinds (gate, doom, press, legacy piston): shared phase function, footprints, collision
-- and AI lane choice. Fairness (a free lane at all times) is asserted on synthetic loops.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local fixtures=require 'tests.fixtures'
local harness=require 'tests.lap_harness'
local gimmicks=require 'game.core.track.gimmicks'
local landings=require 'game.core.track.landings'
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local function bots()
    local c={}; for k,v in pairs(world.ai) do c[k]=v end
    local p={speed=1.2}; c.personalities={p,p,p,p,p}; return c
end
local function hazard(id,node,side,over)
    local h={id=id,node=node,side=side,reach=8,length=3,period=4,offset=0,telegraph=1.2,strike=.35,extended=1.1,retract=.5,creep=.8}
    for k,v in pairs(over or {}) do h[k]=v end
    return h
end

-- Phase: idle, telegraph creep (harmless), strike, hold, retract; extents follow the kind.
local gate=hazard('g',20,1,{kind='gate'})
local idle=gate.period-gate.telegraph-gate.strike-gate.extended-gate.retract
check(gimmicks.extent(gate,0)==0 and gimmicks.extent(gate,idle+.3)==0,'idle and telegraph are harmless')
local hold=idle+gate.telegraph+gate.strike+.4
check(math.abs(gimmicks.extent(gate,hold)-gate.reach)<1e-9,'a held gate reaches its full footprint')
local press=hazard('p',20,1,{kind='press',reach=5})
local seen_partial=false
for i=0,400 do
    local t=i*.01; local e=gimmicks.extent(press,t)
    check(e==0 or e==press.reach,'a press is either up (0) or down (full footprint)')
    local ph=gimmicks.piston(press,t); if ph>0.1 and ph<.7 then seen_partial=seen_partial or e==0 end
end
check(seen_partial,'a press that is still travelling is harmless')
-- Legacy pistons (no kind) keep the original threshold exactly.
local legacy=hazard('l',20,1,{reach=7.5,length=3.2,telegraph=.9,strike=.2,extended=1.5,retract=.4})
for i=0,400 do
    local t=i*.01
    check((gimmicks.extent(legacy,t)>0)==(gimmicks.piston(legacy,t)>legacy.creep/legacy.reach+.02),'legacy piston threshold unchanged')
end

-- Collision: the lane under a held gate is solid, the far lane is free.
local track=fixtures.loop{hazards={gate}}
local s=runtime.new(world,track,harness.environment(track))
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]; s.clock.time=hold
local p=track.points[20]
local wall=track.width/2+track.shoulder-.25
local function put(lateral)
    k.x=p.x+math.cos(p.yaw)*lateral; k.z=p.z-math.sin(p.yaw)*lateral; k.y=.28
    k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20
end
local hits=0
events.on(s.bus,'hazard_hit',function() hits=hits+1 end)
put(wall-gate.reach/2); gimmicks.collide(s,1)
check(hits==1 and math.abs(k.x-(p.x+math.cos(p.yaw)*(wall-gate.reach/2)))>.01 or math.abs(k.z-p.z)>.01,'a kart inside a held gate is pushed out')
put(-3); local before=k.x; gimmicks.collide(s,1)
check(k.x==before,'the free lane is not affected')

-- AI: one blocked side sends it to the other lane; both sides closing (doom pair) sends it to the centre.
local function run_row(hazards,label,max_hits)
    local t=fixtures.loop{hazards=hazards}
    local r=harness.run{world=world,track=t,ai=bots(),laps=2,max_time=240}
    check(r.finished and r.events.recovery==0,label..': bot finishes without recovery')
    check(r.events.hazard_hit<=(max_hits or 2),label..': bot dodges predictable hazards ('..r.events.hazard_hit..' hits)')
    return r
end
run_row({hazard('a',12,1,{kind='gate'}),hazard('b',12,-1,{kind='gate',offset=2}),
         hazard('c',18,1,{kind='gate',offset=2}),hazard('d',18,-1,{kind='gate'})},'alternating gate rows')
-- Doom pair: both leaves close together; only the centre gap stays open. These phases catch an AI that
-- picks a side lane instead of the centre (offsets 3 and 9 put the closing leaves on the racing line).
for _,offset in ipairs({3,9}) do
    local leaf=function(id,side) return hazard(id,14,side,{kind='doom',period=14,telegraph=4,strike=3,extended=2.5,retract=3,creep=1.2,offset=offset}) end
    run_row({leaf('l',1),leaf('r',-1)},'doom pair offset '..offset,0)
end
run_row({hazard('pr',16,1,{kind='press',reach=5,length=4,period=4,telegraph=1.0,strike=.4,extended=.8,retract=.6})},'press')
print(string.format('HAZARDS PASS: %d phase, footprint, collision and AI-dodge assertions',checks))
return checks
