math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local kart=require 'game.core.kart.controller'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local manager=require 'game.core.race.manager'
local runtime=require 'game.main.runtime'
local world=require 'game.worlds.metal.world'
local track=query.prepare(require 'game.worlds.metal.track')
local events=require 'game.core.audio.events'
local remix=require 'game.core.remix.interface'
local clock=require 'game.core.audio.clock'
local checks=0
local function check(value,message) assert(value,message); checks=checks+1 end
local flat={surface=function() return 'road' end,ground=function() return 0,0 end}
local input={throttle=1,brake=0,steer=0,drift=false,jump=false}
local k=kart.new({x=0,z=0,yaw=0})
for i=1,240 do kart.step(k,input,tuning,world.handling,flat,1/60,function() end) end
check(k.speed>24 and k.speed<=25.5,'acceleration and maximum speed')
input.steer=.6; input.drift=true
for i=1,110 do kart.step(k,input,tuning,world.handling,flat,1/60,function() end) end
check(k.charge>1.5 and k.drifting,'drift charges with steer and speed')
input.drift=false
kart.step(k,input,tuning,world.handling,flat,1/60,function() end)
check(k.boost_time>0 and k.charge==0,'charged drift release boosts')
input.jump=true
kart.step(k,input,tuning,world.handling,flat,1/60,function() end)
check(not k.grounded and k.vy>0,'jump impulse')
input.jump=false
for i=1,120 do kart.step(k,input,tuning,world.handling,flat,1/60,function() end) end
check(k.grounded,'gravity lands jump')
input.throttle=0; input.brake=1; input.steer=0
for i=1,240 do kart.step(k,input,tuning,world.handling,flat,1/60,function() end) end
check(k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw)<-6.5,'brake transitions to capped reverse')
local offroad={surface=function() return 'offroad' end,ground=flat.ground}
input.throttle=1; input.brake=0
for i=1,360 do kart.step(k,input,tuning,world.handling,offroad,1/60,function() end) end
check(k.speed<16,'offroad slows vehicle')
k.vx=-10; k.vz=4; kart.contact(k,1,0,.5,tuning)
check(k.vx==0 and k.vz<4,'collision removes inward velocity')
local race=manager.new(track,5); manager.start(race); manager.step(race,3.1)
check(race.phase=='racing','countdown enters racing')
local function cross(index,reverse)
    local g=track.checkpoints[index]; local sign=reverse and -1 or 1
    manager.progress(race,1,g.x-g.nx*sign,g.z-g.nz*sign,g.x+g.nx*sign,g.z+g.nz*sign)
end
cross(1); check(race.drivers[1].laps==0,'finish without checkpoints cannot count')
cross(3); check(race.drivers[1].next_gate==2,'out of order gate cannot count')
cross(2,true); check(race.drivers[1].next_gate==2,'reverse gate cannot count')
local g=track.checkpoints[2]
manager.progress(race,1,g.x-g.nx+g.nz*40,g.z-g.nz-g.nx*40,g.x+g.nx+g.nz*40,g.z+g.nz-g.nx*40)
check(race.drivers[1].next_gate==2,'crossing outside gate bounds cannot count')
for lap=1,3 do
    for gate=2,#track.checkpoints do cross(gate) end
    cross(1)
    check(race.drivers[1].laps==lap,'all checkpoints count one valid lap')
end
check(race.drivers[1].finished and race.drivers[1].position==1,'three laps finish player')
check(not race.drivers[2].finished,'AI finish is independent')
local next_gate=race.drivers[1].next_gate
manager.recovery_spawn(race,1)
check(race.drivers[1].next_gate==next_gate,'recovery does not grant gate progress')
local bus=events.new(); local requested=false
local timer=clock.new(world.music); local sections=0
 events.on(bus,'music_section',function() sections=sections+1 end)
 events.on(bus,'remix_requested',function(data) requested=data.groove==k.groove end)
clock.step(timer,0.1,bus); clock.step(timer,7,bus); remix.request(bus,k,1,'test-world')
check(sections==2 and requested,'section and remix hooks dispatch')
local session=runtime.new(world,track,require('tests.lap_harness').environment(track)); manager.start(session.race)
local boost_events,jump_events=0,0
 events.on(session.bus,'boost_pad',function() boost_events=boost_events+1 end)
 events.on(session.bus,'jump',function() jump_events=jump_events+1 end)
-- Pure simulation deliberately uses simple analytic test ground; engine smoke covers Bullet.
for tick=1,30000 do
    runtime.step(session,input,1/60,true)
    if session.race.phase=='finished' then break end
end
for i,d in ipairs(session.race.drivers) do
    check(d.finished and d.laps==3,'AI '..i..' completes three ordered laps')
end
check(boost_events>0,'AI traverses boost pads')
local elapsed=session.race.elapsed; session.race.paused=true
runtime.step(session,input,1,true); check(session.race.elapsed==elapsed,'pause freezes race')
local fresh=runtime.new(world,track,flat)
check(fresh.race.phase=='ready' and fresh.race.drivers[1].laps==0,'restart clears race')
-- Input adapter uses Defold hashes; plain tests use deterministic string hashes.
hash=function(value) return value end
local controls=require 'game.core.kart.input'
local state=controls.new()
controls.event(state,'throttle',{value=1,pressed=true})
controls.event(state,'left',{value=1,pressed=true})
controls.event(state,'drift',{value=1,pressed=true})
local read=controls.read(state)
check(read.throttle==1 and read.steer==1 and read.drift,'keyboard adapter')
controls.event(state,'left',{released=true})
controls.event(state,'pad_right',{value=.1})
check(controls.read(state).steer==-.1,'native-filtered analog values preserved')
controls.event(state,'pad_right',{value=.7})
controls.event(state,'pad_brake',{value=.5})
read=controls.read(state)
check(read.steer==-.7 and read.brake==.5,'analog gamepad adapter')
controls.event(state,'pad_throttle',{value=1,gamepad=1})
check(state.pad_throttle==1,'adapter accepts devices routed by registry')
controls.event(state,'pad_throttle',{value=1,gamepad=0})
controls.event(state,'pad_disconnected',{gamepad=0})
read=controls.read(state)
check(read.steer==0 and read.brake==0 and read.throttle==1,'disconnect clears pad state and preserves held keyboard throttle')
check(controls.accept({gamepad=1}) and not controls.accept({gamepad=0,gamepad_unknown=true}),'unmapped controller ignored')
print(string.format('GAMEPLAY PASS: %d assertions; five AI drivers finish in %.2fs',checks,elapsed))
