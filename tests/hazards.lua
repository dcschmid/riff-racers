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

-- Stages: the named cycle that the visuals (falling blocks, growing shadows) read follows the same clock as the phase function.
do
    local h=hazard('st',20,1,{kind='press',reach=5})
    local order,seen={},{}
    for i=0,math.floor(h.period*100) do
        local name=gimmicks.stage(h,i*.01)
        if not seen[name] then seen[name]=true;order[#order+1]=name end
    end
    check(table.concat(order,',')=='idle,telegraph,strike,extended,retract','a cycle runs idle, telegraph, strike, extended, retract')
    local _,u=gimmicks.stage(h,h.period-h.telegraph-h.strike-h.extended-h.retract+h.telegraph*.5)
    check(math.abs(u-.5)<1e-9,'stage progress runs 0..1 inside its stage')
    check(gimmicks.stage(h,.3)==gimmicks.stage(h,.3+h.period),'stages repeat every period')
end
-- A penalty slows a kart once per episode on top of the push of the contact.
do
    local pen=hazard('pen',20,1,{kind='press',reach=6,length=5,penalty=.7})
    local t=fixtures.loop{hazards={pen}}
    local sess=runtime.new(world,t,harness.environment(t))
    manager.start(sess.race);manager.step(sess.race,3.1)
    local kk=sess.karts[1]
    local pp=t.points[20];local w=t.width/2+t.shoulder-.25
    local idle=pen.period-pen.telegraph-pen.strike-pen.extended-pen.retract
    sess.clock.time=idle+pen.telegraph+pen.strike+.3
    local function place() kk.x=pp.x+math.cos(pp.yaw)*(w-2);kk.z=pp.z-math.sin(pp.yaw)*(w-2);kk.y=.28;kk.vx,kk.vz,kk.speed=math.sin(pp.yaw)*20,math.cos(pp.yaw)*20,20 end
    place();gimmicks.collide(sess,1)
    local after=math.sqrt(kk.vx*kk.vx+kk.vz*kk.vz)
    check(after<=20*.7+.01,'the first contact applies the penalty factor ('..after..')')
    check(sess.hazard_hits[1].pen==true,'the episode stays flagged while the kart is inside the footprint')
    kk.vx,kk.vz,kk.speed=math.sin(pp.yaw)*20,math.cos(pp.yaw)*20,20
    gimmicks.collide(sess,1)
    check(math.sqrt(kk.vx*kk.vx+kk.vz*kk.vz)>19.9,'a second tick of the same contact does not apply the penalty again')
end
-- Pendulum (kind swing): a bell on a chain over one lane. Only the middle of the arc is low; elsewhere a kart passes beneath.
local function bell(id,node,side,over)
    local h={id=id,node=node,side=side,kind='swing',lateral=side*4,radius=1.7,arm=8,pivot=9.6,drop=1.4,amplitude=math.rad(50),period=3.24,offset=0,
        reach=8.45,length=13,clear=1.4,penalty=.75}
    for k,v in pairs(over or {}) do h[k]=v end
    return h
end
do
    local b=bell('b',20,1)
    local along0,bottom0=gimmicks.swing_state(b,0)
    check(math.abs(along0)<1e-9 and bottom0<b.clear and math.abs(bottom0-.2)<1e-9,'the pendulum is lowest at the middle of the arc, 0.2 m above the road')
    local alongQ,bottomQ=gimmicks.swing_state(b,b.period/4)
    check(alongQ>b.arm*math.sin(b.amplitude)-1e-9 and bottomQ>b.clear+1,'at the end of the arc the bell is far ahead and high above the kart')
    check(gimmicks.extent(b,0)==b.reach and gimmicks.extent(b,b.period/4)==0,'extent reports the lane as blocked only while the bell hangs low')
    local low=0;for i=0,399 do if gimmicks.extent(b,b.period*i/400)>0 then low=low+1 end end
    check(low/400>.1 and low/400<.5,'the bell hangs low between 10 and 50 percent of the time ('..low/400 ..')')
    local t=fixtures.loop{hazards={b}}
    local sess=runtime.new(world,t,harness.environment(t))
    manager.start(sess.race);manager.step(sess.race,3.1)
    local kk=sess.karts[1];local pp=t.points[20]
    local function at(forward,lateral,y)
        kk.x=pp.x+math.sin(pp.yaw)*forward+math.cos(pp.yaw)*lateral;kk.z=pp.z+math.cos(pp.yaw)*forward-math.sin(pp.yaw)*lateral;kk.y=y or .28
        kk.vx,kk.vz,kk.speed=math.sin(pp.yaw)*20,math.cos(pp.yaw)*20,20
    end
    local hits=0
    events.on(sess.bus,'hazard_hit',function() hits=hits+1 end)
    sess.clock.time=0
    at(0,b.lateral);gimmicks.collide(sess,1)
    check(hits==1,'a kart under the low bell is hit')
    check(math.sqrt(kk.vx*kk.vx+kk.vz*kk.vz)<=20*.75+.01,'the hit slows the kart by the penalty')
    local f,l=landings.frame(t,20,kk.x,kk.z)
    check(math.sqrt(f*f+(l-b.lateral)^2)>=.1,'the kart is pushed out of the bell axis')
    at(0,b.lateral);hits=0;sess.clock.time=b.period/4;gimmicks.collide(sess,1)
    check(hits==0,'a kart passes under the bell while it hangs high')
    sess.clock.time=0;at(0,-b.lateral);hits=0;gimmicks.collide(sess,1)
    check(hits==0,'the lane on the other side of the road is free')
    at(0,b.lateral,.28+6);gimmicks.collide(sess,1)
    check(hits==0,'a kart that flies over the low bell is not hit')
    at(7,b.lateral);gimmicks.collide(sess,1)
    check(hits==0,'a kart 7 m ahead of the pivot line is clear of the low bell (axis at 0 m, radius 1.7)')
end
run_row({bell('bb',16,1)},'pendulum',2)
run_row({bell('bl',16,-1,{offset=1.1}),bell('br',30,1)},'two pendulums',2)

-- Burst (kind burst: a steam vent or an electric arc): live like a press, but not solid. A hit costs speed once and kicks the kart toward the middle of the road; nothing stops it.
do
    local v=hazard('v',20,1,{kind='burst',reach=5,length=4,period=6,telegraph=1.4,strike=.4,extended=1.0,retract=.6,creep=.6,penalty=.8,push=3,cue='steam'})
    local idle=v.period-v.telegraph-v.strike-v.extended-v.retract
    local seen_puff,live=false,0
    for i=0,599 do
        local t=i*.01;local e=gimmicks.extent(v,t)
        check(e==0 or e==v.reach,'a burst is either quiet (0) or live over its full footprint')
        if gimmicks.piston(v,t)>0 and e==0 then seen_puff=true end
        if e>0 then live=live+1 end
    end
    check(seen_puff,'the hiss (the creep of the telegraph) is harmless')
    check(live/100>.6 and live/100<2.0,'a burst is live between 0.6 and 2 s of its cycle ('..live/100 ..' s)')
    local t=fixtures.loop{hazards={v}}
    local sess=runtime.new(world,t,harness.environment(t))
    manager.start(sess.race);manager.step(sess.race,3.1)
    local kk=sess.karts[1];local pp=t.points[20];local w=t.width/2+t.shoulder-.25
    local function at(lateral,forward,grounded)
        kk.x=pp.x+math.sin(pp.yaw)*(forward or 0)+math.cos(pp.yaw)*lateral;kk.z=pp.z+math.cos(pp.yaw)*(forward or 0)-math.sin(pp.yaw)*lateral;kk.y=.28
        kk.vx,kk.vz,kk.speed=math.sin(pp.yaw)*20,math.cos(pp.yaw)*20,20;kk.grounded=grounded~=false
    end
    local hits=0
    events.on(sess.bus,'hazard_hit',function() hits=hits+1 end)
    sess.clock.time=idle+v.telegraph+v.strike+.3
    at(w-2);local x0,z0=kk.x,kk.z;gimmicks.collide(sess,1)
    check(hits==1,'a kart in a live burst is hit')
    check(kk.x==x0 and kk.z==z0,'a burst is not solid: the kart is not moved')
    check(math.sqrt(kk.vx*kk.vx+kk.vz*kk.vz)<20*.85,'the hit costs speed')
    local lateral=kk.vx*math.cos(pp.yaw)-kk.vz*math.sin(pp.yaw)
    check(lateral<-2.5,'the hit kicks the kart toward the middle of the road ('..lateral..' m/s)')
    check(math.abs(kk.vx*math.sin(pp.yaw)+kk.vz*math.cos(pp.yaw))>12,'the kart keeps most of its forward speed (a hit is never a stop)')
    local after=math.sqrt(kk.vx*kk.vx+kk.vz*kk.vz)
    gimmicks.collide(sess,1)
    check(hits==1 and math.abs(math.sqrt(kk.vx*kk.vx+kk.vz*kk.vz)-after)<1e-9,'a second tick of the same episode costs nothing')
    at(w-2,0,false);hits=0;sess.hazard_hits[1].v=nil;gimmicks.collide(sess,1)
    check(hits==0,'a kart in the air above a burst is not hit')
    at(-3);hits=0;gimmicks.collide(sess,1)
    check(hits==0,'the lane away from the vent is free')
    at(w-2,9);gimmicks.collide(sess,1)
    check(hits==0,'a kart past the end of the footprint is not hit')
    sess.clock.time=idle+v.telegraph*.5
    at(w-2);gimmicks.collide(sess,1)
    check(hits==0,'a kart over a vent that is still telegraphing is not hit (the hiss is a warning)')
end
run_row({hazard('vb',16,1,{kind='burst',reach=5,length=4,period=6,telegraph=1.4,strike=.4,extended=1.0,retract=.6,creep=.6,penalty=.8,push=3})},'burst',2)
print(string.format('HAZARDS PASS: %d phase, footprint, collision and AI-dodge assertions',checks))
return checks
