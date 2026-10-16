local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local remix=require 'game.core.remix.interface'
local routes=require 'game.core.track.routes'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local env={surface=function() return 'road' end,ground=function() return 0,0 end}
local function session()
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    return s
end
local s=session(); local k=s.karts[1]
events.emit(s.bus,'drift_charge',{driver_id=1,tier=1})
events.emit(s.bus,'drift_charge',{driver_id=1,tier=2})
events.emit(s.bus,'drift_boost',{driver_id=1,tier=2})
check(k.groove==15,'drift tiers and release earn configured Groove')
events.emit(s.bus,'land',{driver_id=1,airtime=.1})
check(k.groove==15,'tiny ground hops cannot farm Groove')
events.emit(s.bus,'land',{driver_id=1,airtime=.8})
check(k.groove==15,'airtime without a launch ramp (falls, hops) cannot farm Groove')
events.emit(s.bus,'land',{driver_id=1,airtime=.8,ramp_id='speaker_normal'})
check(k.groove==23 and s.feedback.time>0,'ramp airtime earns visible Groove')
events.emit(s.bus,'land',{driver_id=1,airtime=.8,ramp_id='speaker_normal'})
check(k.groove==23,'repeating the same jump in one lap cannot farm Groove')
remix.request(s.bus,k,1,world.id)
check(k.remix_time==0 and k.groove==23,'insufficient Groove rejects Remix')
k.groove=100; s.race.paused=true
remix.request(s.bus,k,1,world.id)
check(k.groove==100 and k.remix_time==0,'paused Remix rejected')
s.race.paused=false
remix.request(s.bus,k,1,'other-world')
check(k.groove==100 and k.remix_time==0,'wrong world request rejected')
remix.request(s.bus,k,1,world.id)
check(k.groove==40 and k.remix_time==world.remix.duration,'Remix spends Groove once')
remix.request(s.bus,k,1,world.id)
check(k.groove==40,'active Remix cannot stack or spend again')
remix.step(s,1,.1)
check(k.boost_time>0 and k.boost_strength==world.remix.strength,'Remix applies configured boost')
local before=k.remix_time; s.race.paused=true
runtime.step(s,{throttle=0,brake=0,steer=0,drift=false},1,false)
check(k.remix_time==before,'pause freezes Remix duration')
s.race.paused=false
local ended=0; events.on(s.bus,'remix_ended',function() ended=ended+1 end)
remix.step(s,1,10); remix.step(s,1,10)
check(k.remix_time==0 and ended==1,'Remix ends once')
k.groove=98; events.emit(s.bus,'land',{driver_id=1,airtime=.8,ramp_id='speaker_risk'})
check(k.groove==100,'Groove caps at configured maximum')
s.race.drivers[1].finished=true
remix.request(s.bus,k,1,world.id)
check(k.remix_time==0,'finished drivers cannot Remix')
s=runtime.new(world,track,env); s.karts[1].groove=90
remix.request(s.bus,s.karts[1],1,world.id)
check(s.karts[1].groove==90,'ready phase cannot Remix')
s=session(); k=s.karts[1]; local r; for _,q in ipairs(track.shortcuts) do if q.id=='backstage_cut' then r=q end end; local completed=0
s.race.drivers[1].next_gate=r.entry_gate
local passed=s.race.drivers[1].passed
 events.on(s.bus,'special_route_complete',function() completed=completed+1 end)
local function crossing(index,reverse)
    local g=r.gates[index]; local sign=reverse and -1 or 1
    local p=r.points[math.max(1,index)]
    k.x,k.z,k.y=g.x+g.nx*.2*sign,g.z+g.nz*.2*sign,p.y+.28
    routes.step(s,1,g.x-g.nx*.2*sign,g.z-g.nz*.2*sign,.1)
end
crossing(1,true)
check(not s.routes[1].active,'reverse Backstage Cut entry rejected')
crossing(1)
  check(s.routes[1].pending and not s.routes[1].active and s.routes[1].next==2,'forward flared mouth awaits route confirmation')
  for i=2,r.confirm_gate do crossing(i) end
  check(s.routes[1].active,'narrow route gates confirm Backstage Cut traversal')
crossing(#r.gates)
check(completed==0,'skipping route gates cannot complete the Backstage Cut')
  s.routes[1].active,s.routes[1].pending=nil,nil
crossing(1)
for i=2,#r.gates do crossing(i) end
check(completed==1 and k.groove==world.groove.routes.backstage and k.boost_time>0,'ordered on-route Backstage Cut rewards Groove and exit boost')
check(s.race.drivers[1].passed==passed and s.race.drivers[1].next_gate==r.entry_gate,'the Backstage Cut never grants race checkpoint credit')
crossing(1)
check(not s.routes[1].active,'same lap Backstage Cut reward cannot be farmed')
s.routes[1].done.backstage_cut=nil
crossing(1); k.y=-1
routes.step(s,1,k.x,k.z,.1)
check(not s.routes[1].active and completed==1,'leaving the corridor floor fails the Backstage Cut')
crossing(1); routes.step(s,1,k.x,k.z,r.timeout+1)
check(not s.routes[1].active,'Backstage Cut timeout fails without reward')
local midpoint=r.points[3]
check(query.surface(track,midpoint.x,midpoint.z,midpoint.y+.28)=='road','corridor floor is driveable')
-- The elevated Guitar Bridge deck is road; the terrain under its neck is not.
local neck=track.points[track.marks.headstock]
check(query.surface(track,neck.x,neck.z,neck.y+.28)=='road','elevated guitar deck is driveable')
check(query.surface(track,neck.x,neck.z,0)=='offroad','terrain under the guitar neck penalizes falls')
local fresh=runtime.new(world,track,env)
check(fresh.karts[1].groove==0 and fresh.karts[1].remix_time==0 and not fresh.routes[1].active,'restart clears resource and route state')
-- A cancelled drift cannot pay out when Space is released off-road or airborne.
local controller=require 'game.core.kart.controller'
local tuning=require 'game.core.kart.tuning'
local cancelled=controller.new({x=0,z=0,yaw=0})
cancelled.vz=18; cancelled.drifting=true; cancelled.charge=2
local released={throttle=1,brake=0,steer=.3,drift=false,jump=false}
local dirt={surface=function() return 'offroad' end,ground=env.ground}
controller.step(cancelled,released,tuning,world.handling,dirt,1/60,function() end)
check(cancelled.boost_time==0 and cancelled.charge==0,'off-road cancellation cannot release drift boost')
cancelled.drifting=true; cancelled.charge=2; cancelled.grounded=false; cancelled.y=3
controller.step(cancelled,released,tuning,world.handling,env,1/60,function() end)
check(cancelled.boost_time==0,'airborne cancellation cannot release drift boost')
print('POLISH PASS: '..checks..' Groove, Remix and shortcut assertions')
return checks
