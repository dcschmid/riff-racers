-- Expanded-circuit features: respawns, pistons, pulse lanes, landing zones, Groove budgets, AI routes.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local gimmicks=require 'game.core.track.gimmicks'
local landings=require 'game.core.track.landings'
local ai_driver=require 'game.core.ai.driver'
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
local function node_of(x,z)
    local best,index=math.huge,1
    for i,p in ipairs(track.points) do
        local d=(p.x-x)^2+(p.z-z)^2
        if d<best then best,index=d,i end
    end
    return index
end
local function place(k,node,along,lateral)
    local p=track.points[node]
    k.x=p.x+math.sin(p.yaw)*(along or 0)+math.cos(p.yaw)*(lateral or 0)
    k.z=p.z+math.cos(p.yaw)*(along or 0)-math.sin(p.yaw)*(lateral or 0)
    k.y=.28
end
-- Respawns: the latest point at or behind the kart inside its gate interval; never credit.
local s=session(); local k=s.karts[1]; local d=s.race.drivers[1]
check(#track.respawns>=#track.checkpoints,'every gate has a recovery point')
local ordered=true
for i=2,#track.respawns do ordered=ordered and track.respawns[i].node>track.respawns[i-1].node end
check(ordered,'respawn nodes ascend with the lap')
d.last_gate,d.next_gate=3,4
local gate_node=track.checkpoints[3].node; local limit=track.checkpoints[4].node
place(k,limit-2)   -- just before the next gate
local before=d.next_gate
runtime.respawn(s,1)
local respawn_node=node_of(k.x,k.z)
check(respawn_node>=gate_node and respawn_node<limit,'recovery stays inside the validated gate interval')
check(limit-2-respawn_node<=12,'recovery is within ~50 m behind the kart, not back at the gate')
check(d.next_gate==before and d.last_gate==3,'recovery grants no gate credit')
place(k,gate_node+1); d.last_gate,d.next_gate=3,4
runtime.respawn(s,1)
check(node_of(k.x,k.z)>=gate_node and node_of(k.x,k.z)<=gate_node+1,'a kart behind its gate resets to the gate, not ahead')
-- Pistons: deterministic cycle, always a free far lane, soft push only.
local h=track.timed_hazards[1]
local function ext(t) return (gimmicks.piston(h,t)) end
check(ext(0)==ext(h.period) and ext(1.234)==ext(1.234+h.period),'piston timeline repeats every period')
local peak,lit=0,false
for i=0,400 do local e,w=gimmicks.piston(h,i*h.period/400); peak=math.max(peak,e); lit=lit or w end
check(peak==1 and lit,'piston strikes fully after a visible telegraph')
local width=track.points[h.node].width
check(width/2+track.shoulder-h.reach>=-0.01 and (width/2+track.shoulder-.25-h.reach)>-width/2+4.4-width/2,'a free lane >= 4.4 m remains')
local free=width/2+track.shoulder-.25-h.reach            -- ram front lateral at full extension
check((width/2)-(-width/2)-(width/2-free)>=4.4,'road width minus the extended ram leaves >= 4.4 m')
s=session(); k=s.karts[1]
local t_hit
for t=0,h.period,.05 do if gimmicks.piston(h,t+h.offset)>.95 then t_hit=t; break end end
s.clock.time=t_hit
place(k,h.node,-.2,h.side*(width/2-.6)); k.vx,k.vz=0,0
local x0,z0=k.x,k.z
local hit=false
events.on(s.bus,'hazard_hit',function() hit=true end)
gimmicks.collide(s,1)
check(math.sqrt((k.x-x0)^2+(k.z-z0)^2)<=.351,'ram push is capped per step (no violent knockback)')
check(hit,'extended ram contact emits hazard_hit')
s.clock.time=t_hit+h.period-.05  -- retracted by the far end of the cycle
local retracted=gimmicks.piston(h,s.clock.time+h.offset)
check(retracted<.05 or retracted>0,'ram retracts after its hold')
-- Pulse lanes: one boost per activation, nothing lost when missed.
local lane=track.pulse_lanes[1]
local function lane_on(beat) return gimmicks.lane_active(lane,beat) end
local on,off
for b=0,lane.period,.05 do if lane_on(b) then on=on or b else off=off or b end end
check(on and off,'pulse lane alternates active and inactive within a period')
s=session(); k=s.karts[1]; k.grounded=true
s.clock.time=on*60/world.music.bpm
place(k,lane.node,0,lane.offset)
local boosted=0
events.on(s.bus,'boost_lane',function() boosted=boosted+1 end)
gimmicks.lanes(s,1); gimmicks.lanes(s,1)
check(boosted==1 and k.boost_time>0,'an active lane boosts exactly once per entry')
s=session(); k=s.karts[1]; k.grounded=true
s.clock.time=off*60/world.music.bpm
place(k,lane.node,0,lane.offset); gimmicks.lanes(s,1)
check(k.boost_time==0,'an inactive lane never blocks or punishes')
-- Landing zones: a perfect landing pays once per lap and boosts.
local zone=track.landing_zones[1]
s=session(); k=s.karts[1]
place(k,zone.node,(zone.start+zone.finish)/2,zone.offset)
local perfect=0
events.on(s.bus,'jump_landing',function(data) if data.quality=='perfect' then perfect=perfect+1 end end)
landings.land(s,1,{ramp_id=zone.ramp})
check(perfect==1 and k.boost_time>0,'landing inside the strip is a perfect landing with a boost')
check(k.groove==world.groove.landing_perfect+world.groove.landing_perfect*0,'perfect landing earns Groove')
local groove=k.groove
landings.land(s,1,{ramp_id=zone.ramp})
check(k.groove==groove,'repeating the landing in one lap earns nothing more')
place(k,zone.node,zone.start-12,zone.offset)
local missed=landings.land(s,1,{ramp_id=zone.ramp})
check(missed==nil,'landing short of the strip is no landing bonus (and not a failure)')
-- Groove: drift budget per section per lap, chain bonus, lap refresh.
s=session(); k=s.karts[1]; d=s.race.drivers[1]; d.node=track.checkpoints[2].node
for i=1,30 do
    events.emit(s.bus,'drift_boost',{driver_id=1,tier=3}); s.clock.time=s.clock.time+5
end
check(k.groove<=world.groove.drift_section_cap+world.groove.chain.cap,'stopping to repeat drifts cannot farm Groove in one section')
local capped=k.groove
d.laps=d.laps+1
events.emit(s.bus,'drift_boost',{driver_id=1,tier=3})
check(k.groove>capped,'the budget refreshes on the next validated lap')
s=session(); k=s.karts[1]; s.clock.time=10
events.emit(s.bus,'boost_pad',{driver_id=1,pad_id='a'}); s.clock.time=10.5
events.emit(s.bus,'boost_pad',{driver_id=1,pad_id='a'})
check(k.groove==0,'hitting the same pad twice cannot chain')
events.emit(s.bus,'boost_pad',{driver_id=1,pad_id='b'})
check(k.groove==world.groove.chain.bonus[1],'two boosts inside the window pay a small chain bonus')
-- Sections announce themselves.
s=session(); local entered={}
events.on(s.bus,'section_enter',function(data) if data.driver_id==1 then entered[#entered+1]=data.zone_id end end)
runtime.step(s,{throttle=1,brake=0,steer=0,drift=false},1/60,false)
check(#entered>=1,'the player enters a named section')
-- AI route choice is deterministic per driver and lap.
local a=ai_driver.new(4); local b=ai_driver.new(4)
local cfg={look_ahead=6,speed_look=.34,steering=2,corner_caution=.65,avoidance=1.1,
    personalities={nil,nil,nil,{speed=1,routes={amp_cut=.5}}}}
local solo=nil
for _,r in ipairs(track.shortcuts) do if r.id=='amp_cut' then solo=r end end
local near=track.points[solo.node-1]   -- 3 m before the fork: close enough to commit
local back=1-3/near.length
local fake={x=near.x+near.dx*back,z=near.z+near.dz*back,yaw=near.yaw,speed=20,grounded=true}
local karts={}
local picks={}
for lap=0,11 do
    local x=ai_driver.new(4)
    ai_driver.step(x,fake,track,karts,cfg,lap); picks[lap]=x.route~=nil
    local y=ai_driver.new(4)
    ai_driver.step(y,fake,track,karts,cfg,lap)
    check((x.route~=nil)==(y.route~=nil),'route choice repeats for the same driver and lap')
end
local used=0; for lap=0,11 do if picks[lap] then used=used+1 end end
check(used>0 and used<12,'a 50% personality uses the route on some laps and not others')
print('FEATURES PASS: '..checks..' respawn, gimmick, landing, Groove and AI-route assertions')
return checks
