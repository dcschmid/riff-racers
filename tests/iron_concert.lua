-- Iron-only concert hazards: warning, bounded contact, actual moving footprint and recovery.
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local gimmicks=require 'game.core.track.gimmicks'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local s=runtime.new(world,track,require('tests.lap_harness').environment(track))
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]
local function place(h,lateral)
    local p=track.points[h.node]
    k.x,k.z=p.x+math.cos(p.yaw)*lateral,p.z-math.sin(p.yaw)*lateral
    k.y=(p.y or 0)+.28
    k.vx,k.vz=20,0
end
local h=track.timed_hazards[1]
local hits=0
events.on(s.bus,'hazard_hit',function(d) if d.driver_id==1 then hits=hits+1 end end)
place(h,7); s.clock.time=3.4
gimmicks.collide(s,1)
check(k.vx==20 and hits==0,'amber warning is harmless')
s.clock.time=4.8; gimmicks.collide(s,1)
check(k.vx==17 and hits==1,'speaker pulse gently reduces speed by 15 percent')
gimmicks.collide(s,1)
check(k.vx==17 and hits==1,'speaker contact pays only once per encounter')
place(h,0); gimmicks.collide(s,1)
check(k.vx==20 and hits==1,'centre lane remains safe during the pulse')
place(h,7); k.y=4; gimmicks.collide(s,1)
check(k.vx==20 and hits==1,'pulse has no invisible contact above its zone')
local cart=track.timed_hazards[3]
local p=track.points[cart.node]
local wall=p.width/2+track.shoulder-.25
local function sample(t)
    s.clock.time=t
    return select(4,gimmicks.sample(cart,t,wall))
end
local parked=sample(cart.offset)
place(cart,parked); local x,z=k.x,k.z
gimmicks.collide(s,1)
check(hits==2 and math.sqrt((k.x-x)^2+(k.z-z)^2)<=.201,'parked case has bounded actual contact')
local extended=sample(cart.offset+6.5)
place(cart,parked); gimmicks.collide(s,1)
check(hits==2 and k.vx==20,'empty part of the swept envelope has no invisible wall')
place(cart,extended); gimmicks.collide(s,1)
check(hits==3,'moving case collides at its visible position')
place(cart,0); gimmicks.collide(s,1)
check(k.vx==20 and hits==3,'case always leaves the centre lane open')
-- Every authored recovery stays inside the validated interval and on a driving surface.
for _,r in ipairs(track.respawns) do
    local gate=1
    for i,g in ipairs(track.checkpoints) do if g.node<=r.node then gate=i end end
    local d=s.race.drivers[1]
    d.last_gate,d.next_gate,d.passed=gate,gate%#track.checkpoints+1,gate-1
    local n=track.points[r.node]
    k.x,k.z,k.y=n.x,n.z,(n.y or 0)+.28
    local passed,next_gate=d.passed,d.next_gate
    runtime.respawn(s,1)
    check(d.passed==passed and d.next_gate==next_gate,'recovery never validates a gate')
    check(query.surface(track,k.x,k.z,k.y)=='road','recovery returns to a valid road surface')
    local node,along=query.nearest(track,k.x,k.z)
    check(k.y>=query.height(track,node,along),'recovery is above its selected deck')
end
-- Warning colours must survive the generic lamp path (the old path overwrote them).
local life=require 'game.core.environment.life'
local old_go,old_vmath=go,vmath
local tint
go={set=function(_,key,value) if key=='tint' then tint=value end end}
vmath={vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
local state={time=0,objects={{id='test',model='lamp',config={position={0,0,0},
    environment_animation={type='timed',hazard=h.id,lamp=true,fixed=true}}}}}
s.clock.time=3.4;life.step(state,s,0)
check(tint.x==1 and tint.y==.65,'speaker warning is amber')
s.clock.time=4.8;life.step(state,s,0)
check(tint.x==1 and tint.y==.18,'active speaker zone is red')
state.objects[1].config.tint={5,1.111,1}
life.step(state,s,0)
check(tint.x==5 and math.abs(tint.y-.18*1.111)<.00001,'floor lamp compensates its baked cyan colour')
go,vmath=old_go,old_vmath
print('IRON CONCERT PASS: '..checks..' hazard, lamp and recovery checks')
return checks
