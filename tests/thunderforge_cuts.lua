-- THUNDERFORGE STORMWALK CONNECTOR (route id `broken_bridge`, RISK JUMP): the optional bridge shortcut with the gap jump; its crosswind (T04-T06) is proved by tests/thunderforge_stormwalk.lua. Pure Lua on the lap harness's analytic ground (route deck, ramp, walls);
-- the real-engine confirmation is `./tools/defold cut-probe --track machine_reign` (Bullet ground, pit walls, recovery).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local ai_driver=require 'game.core.ai.driver'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.machine_reign.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local route
for _,r in ipairs(track.shortcuts) do if r.id=='broken_bridge' then route=r end end
check(route and route.kind=='bridge','Thunderforge has the Stormwalk Connector')
-- Structure: a jump over a gap, joined to the main road at both ends, between the same two mandatory gates, no gate inside.
local ramp
for _,r in ipairs(track.ramps) do if r.id=='bridge_kicker' then ramp=r end end
check(ramp and ramp.route==route.id and ramp.variant=='risk','the risk ramp belongs to the route')
local air=0
for i,p in ipairs(route.points) do if p.air then air=air+1 end end
check(air==2,'the gap is one airborne leg (ramp centre to the lip) followed by the landing deck')
local a,b=route.points[1],route.points[#route.points]
-- The route starts two nodes up the road (Sprint 6 T04-T15), so karts of two lanes come together before the mouth and not in it. The road is straight there, the fork itself has not moved.
local FORK=track.marks.bridge_entry
local fork=track.points[FORK]
check(route.node==FORK-2,'the route starts two nodes before the fork')
for node=route.node,FORK do
    local p=track.points[node]; local q=route.points[2]; local dx,dz=q.x-a.x,q.z-a.z
    check(math.abs((p.x-a.x)*dz-(p.z-a.z)*dx)/math.sqrt(dx*dx+dz*dz)<.05,'its first leg runs on the centre line of the road up to the fork (node '..node..')')
end
check(math.abs(a.y-track.points[route.node].y)<.01 and math.abs(b.y-track.points[route.exit_node].y)<.01,'the route starts and ends flush with the main road')
local gap,lip,land=0,nil,nil
for i=1,#route.points-1 do
    local p,q=route.points[i],route.points[i+1]
    if p.air and not q.air then lip=p; land=q end
end
gap=math.sqrt((land.x-lip.x)^2+(land.z-lip.z)^2)
check(gap>=18 and gap<=28,'the gap is wide enough to read as a jump and short enough to clear at a normal racing speed ('..string.format('%.1f',gap)..' m)')
check(route.width<=6.4 and route.width<track.points[route.node].width*.5,'the bridge deck is much narrower than the safe loop')
check((route.ai_min_speed or 0)>=15,'the route declares the speed a bot needs for the gap')
for _,g in ipairs(track.checkpoints) do check(not (route.node<g.node and g.node<route.exit_node),'no mandatory gate lies inside the cut') end
local main=0
for node=route.node,route.exit_node-1 do main=main+track.points[node].length end
local alt=0
for i=1,#route.points-1 do alt=alt+math.sqrt((route.points[i+1].x-route.points[i].x)^2+(route.points[i+1].z-route.points[i].z)^2) end
check(alt<main*.82,'the cut is clearly shorter than the safe loop ('..string.format('%.0f vs %.0f',alt,main)..' m)')
-- One trial: the kart starts `back` m before the mouth with a speed, lateral offset (m) and heading error (rad), is steered along the route like the AI
-- (or blind after `blind` m), and the outcome is read from the events. The rest of the field is parked.
local env=harness.environment(track)
local function trial(o)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    d.next_gate=route.entry_gate; d.last_gate=route.entry_gate-1
    local p0,p1=fork,route.points[2]
    local path={fork}; for i=2,#route.points do path[i]=route.points[i] end          -- the driver decides at the fork, not where the route starts
    local yaw0=util.atan2(p1.x-p0.x,p1.z-p0.z)
    k.x=p0.x-math.sin(yaw0)*36+math.cos(yaw0)*(o.lateral or 0)
    k.z=p0.z-math.cos(yaw0)*36-math.sin(yaw0)*(o.lateral or 0)
    k.y=p0.y+.28; k.yaw=yaw0+(o.yaw or 0)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*o.speed,math.cos(k.yaw)*o.speed,o.speed
    local r={jumps=0,enter=0,complete=0,failed=0,recovery=0,passed=d.passed,next_gate=d.next_gate}
    local function on(name,f) events.on(s.bus,name,function(data) if data.driver_id==1 then f(data) end end) end
    on('jump',function() r.jumps=r.jumps+1 end)
    on('special_route_enter',function() r.enter=r.enter+1 end)
    on('special_route_complete',function() r.complete=r.complete+1 end)
    on('special_route_failed',function() r.failed=r.failed+1 end)
    on('recovery',function() r.recovery=r.recovery+1 end)
    local ux,uz=math.sin(yaw0),math.cos(yaw0)
    for tick=1,60*14 do
        local best,seg,u0=math.huge,1,0
        for i=1,#path-1 do
            local q,t=path[i],path[i+1]
            local dx,dz=t.x-q.x,t.z-q.z
            local u=util.clamp(((k.x-q.x)*dx+(k.z-q.z)*dz)/(dx*dx+dz*dz),0,1)
            local dd=(k.x-q.x-dx*u)^2+(k.z-q.z-dz*u)^2
            if dd<best then best,seg,u0=dd,i,u end
        end
        local i,u,remaining=seg,u0,5+k.speed*.12
        local tx,tz
        while true do
            local q,t=path[i],path[i+1]
            local len=math.sqrt((t.x-q.x)^2+(t.z-q.z)^2)
            if len*(1-u)>=remaining or i>=#path-1 then local f=math.min(1,u+remaining/len); tx,tz=q.x+(t.x-q.x)*f,q.z+(t.z-q.z)*f; break end
            remaining=remaining-len*(1-u); i=i+1; u=0
        end
        local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
        if o.blind and (k.x-p0.x)*ux+(k.z-p0.z)*uz>=o.blind then steer=0 end
        runtime.step(s,{throttle=k.speed<o.speed and 1 or 0,brake=k.speed>o.speed+2 and .35 or 0,steer=steer,drift=false,jump=false},1/60,false)
        harness.clamp_walls(track,k,s)
        if r.complete>0 and ((k.x-p0.x)*ux+(k.z-p0.z)*uz)>110 then break end
        if r.recovery>0 then break end
    end
    r.passed_after=d.passed; r.next_gate_after=d.next_gate
    return r
end
-- Speeds: a bot or driver that arrives fast enough clears the gap and completes the route; one that arrives too slowly does not.
for _,v in ipairs({18,22,25,32}) do
    local r=trial({speed=v})
    check(r.jumps==1 and r.complete==1 and r.failed==0 and r.recovery==0,'at '..v..' m/s the jump is cleared and the route completes')
    check(r.enter==1,'at '..v..' m/s the entry is announced exactly once ('..r.enter..')')
end
for _,v in ipairs({10,14}) do
    local r=trial({speed=v})
    check(r.jumps==1 and r.complete==0,'at '..v..' m/s the kart falls short and the route is not completed')
    check(r.failed>=1 or r.recovery>=1,'a short jump ends the route attempt (failed or recovered)')
    check(r.enter==1,'a kart that commits to the deck and falls short entered the route once ('..r.enter..')')
end
-- Angles and offsets: a small heading error is forgiven, a large one is not; nothing lets the route complete without the jump.
for _,e in ipairs({-.04,.04}) do check(trial({speed=22,yaw=e,blind=0}).complete==1,'a heading error of '..e..' rad is forgiven') end
for _,e in ipairs({-.12,.12}) do
    local r=trial({speed=22,yaw=e,blind=0})
    check(r.complete==0,'a heading error of '..e..' rad misses the deck')
end
-- The safe loop: the mouth is flared (9 m) and the first metres of the route lie on the main road, so a kart that only drives the loop crosses the mouth gate. It must never
-- announce the route (an entry cue, an attempt in the telemetry) or fail it: the entry counts at `confirm_gate`, on the narrow deck, which the loop has left by then.
-- Gate 6 is the first one wholly beside the road (the rule for every route: tests/track_elements.lua); gate 4 reached 3.9 m onto it.
check(route.confirm_gate==6,'the Stormwalk Connector confirms its entry at the sixth route gate')
do      -- two gates closer than a tick of driving (.6 m at 36 m/s) are crossed in one step and the second is missed: three of four karts lost the route like that (T04-T15)
    for i=1,#route.gates-1 do local g,h=route.gates[i],route.gates[i+1]; local apart=math.sqrt((h.x-g.x)^2+(h.z-g.z)^2)
        check(apart>=1.5,string.format('gate %d and the next one are %.1f m apart',i,apart)) end
end
local function loop_run(lane,speed)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    d.next_gate=route.entry_gate; d.last_gate=route.entry_gate-1; d.passed=route.entry_gate-2
    local line={}
    for node=FORK-6,route.exit_node+3 do local q=track.points[node]; local l=type(lane)=='function' and lane(node) or lane; line[#line+1]={x=q.x+math.cos(q.yaw)*l,z=q.z-math.sin(q.yaw)*l} end
    k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,track.points[FORK-6].y+.28,util.atan2(line[2].x-line[1].x,line[2].z-line[1].z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    local r={enter=0,failed=0,complete=0,passed=d.passed}
    for name,key in pairs({special_route_enter='enter',special_route_failed='failed',special_route_complete='complete'}) do
        events.on(s.bus,name,function(data) if data.driver_id==1 then r[key]=r[key]+1 end end)
    end
    for tick=1,60*20 do      -- the safe loop around the gorge is about 260 m from the first start point to the gate after the merge
        local best,seg,u0=math.huge,1,0
        for i=1,#line-1 do
            local q,t=line[i],line[i+1]
            local dx,dz=t.x-q.x,t.z-q.z
            local u=util.clamp(((k.x-q.x)*dx+(k.z-q.z)*dz)/(dx*dx+dz*dz),0,1)
            local dd=(k.x-q.x-dx*u)^2+(k.z-q.z-dz*u)^2
            if dd<best then best,seg,u0=dd,i,u end
        end
        local i,u,remaining=seg,u0,5+k.speed*.12
        local tx,tz
        while true do
            local q,t=line[i],line[i+1]
            local len=math.sqrt((t.x-q.x)^2+(t.z-q.z)^2)
            if len*(1-u)>=remaining or i>=#line-1 then local f=math.min(1,u+remaining/len); tx,tz=q.x+(t.x-q.x)*f,q.z+(t.z-q.z)*f; break end
            remaining=remaining-len*(1-u); i=i+1; u=0
        end
        local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
        runtime.step(s,{throttle=k.speed<speed and 1 or 0,brake=k.speed>speed+2 and .35 or 0,steer=steer,drift=false,jump=false},1/60,false)
        harness.clamp_walls(track,k,s)
    end
    r.passed_after=d.passed
    return r
end
for _,lane in ipairs({-3,-1,0,1,3,5,6.5}) do
    local r=loop_run(lane,20)
    check(r.enter==0 and r.failed==0 and r.complete==0,'a kart on the safe loop (lane '..lane..' m) never enters, fails or completes the route (enter '..r.enter..', failed '..r.failed..')')
    check(r.passed_after>r.passed,'the safe loop (lane '..lane..' m) credits the gate after the fork')
end
-- The road is 15 m wide at the fork (lane +-7.5 m) and the loop turns right: even a kart that hugs the left edge leaves the deck footprint before the confirm gate.
do
    local r=loop_run(-7,20)
    check(r.enter==0 and r.failed==0,'a kart on the inner edge of the loop never enters the route ('..r.enter..')')
end
-- A kart that runs wide at the fork, along the mouth, and comes back to the loop never took the bridge (rework package after C03-T16: with gate 4 these lines "entered" and failed it, which is tyre damage).
for _,edge in ipairs{-8.5,-7.5,-6.5,-5.5} do for _,speed in ipairs{18,21} do
    local r=loop_run(function(node)
        local out=util.clamp((node-FORK+1)/4,0,1); local back=util.clamp((node-FORK-6)/6,0,1)
        return edge*out*(1-back)
    end,speed)
    check(r.enter==0 and r.failed==0 and r.complete==0,'a kart that runs wide to '..edge..' m at '..speed..' m/s never enters or fails the bridge (enter '..r.enter..', failed '..r.failed..')')
end end
-- No checkpoint credit from the route (the gates stay mandatory), recovery included.
local r=trial({speed=22})
check(r.passed_after==r.passed and r.next_gate_after==r.next_gate,'the route grants no checkpoint credit')
r=trial({speed=10})
check(r.passed_after==r.passed and r.next_gate_after==r.next_gate,'a failed jump and the recovery after it grant no checkpoint credit')
-- Once per lap: a second pass in the same lap pays nothing.
do
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local d=s.race.drivers[1]
    d.next_gate=route.entry_gate
    s.routes[1].done={broken_bridge=d.laps}
    local g=route.gates[1]
    local k=s.karts[1]
    k.x,k.z,k.y=g.x+g.nx*.2,g.z+g.nz*.2,route.points[1].y+.28
    require('game.core.track.routes').step(s,1,g.x-g.nx*.2,g.z-g.nz*.2,.1)
    check(not s.routes[1].active,'the route cannot be farmed twice in one lap')
end
-- AI: a bot that arrives too slowly stays on the main road instead of attempting a jump it cannot make; a fast one commits.
local function committed(speed,personality_id)
    local ai=ai_driver.new(personality_id)
    local cfg={look_ahead=6,speed_look=.34,steering=2,corner_caution=.65,avoidance=1.1,personalities={}}
    cfg.personalities[personality_id]={speed=1,routes={broken_bridge=1}}
    local near=track.points[route.node-1]          -- the segment before the fork: the bot is about 2 m from the route's first point
    local fake={x=near.x+near.dx*(1-2/near.length),z=near.z+near.dz*(1-2/near.length),yaw=near.yaw,speed=speed,grounded=true,y=near.y or 0}
    ai_driver.step(ai,fake,track,{},cfg,0)
    return ai.route~=nil
end
check(not committed(10,3) and not committed(14,3),'a slow bot stays on the safe loop')
check(committed(20,3) and committed(24,3),'a fast bot takes the shortcut')
-- O-78 (Sprint 5 S5-24): the Maintenance Tunnel's mouth lies ON race gate 16 and its first route gate is race gate 17, so the road leaves the AI about six metres before the mouth to find
-- `driver.next_gate == entry_gate`. special.think must treat the gate at the mouth as the signal to commit (a human crosses it first, too), and nothing else: a route whose mouth is
-- not on a gate keeps the plain rule (the gate before the entry gate is NOT enough), and a driver two gates away or past the route is not ready either.
do
    local special=require 'game.core.ai.special'
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local t=s.track
    local ai,k,d=s.ai[2],s.karts[2],s.race.drivers[2]
    local function ready(r,gate)
        local need,n=25,r.node                          -- 25 m before the mouth on the road centre, at racing speed (inside route_plan_distance, 40 m)
        while need>0 do n=(n-2)%#t.points+1; need=need-t.points[n].length end
        local p=t.points[n]
        k.x,k.z,k.y,k.yaw,k.speed=p.x,p.z,p.y or 0,p.yaw,22
        ai.plan={}; ai.route=nil; ai.route_candidate=nil
        ai.plan[r.id..':'..d.laps]=true                 -- the plan (a fixed dice roll) is not what is under test, the gate condition is
        d.next_gate=gate
        special.think(ai,k,t,n,s.profiles[2],d.laps,d,10)
        return ai.route_candidate~=nil and ai.route_candidate.id==r.id
    end
    local mouth_gate
    for _,r in ipairs(t.shortcuts) do
        local g=t.checkpoints[r.entry_gate-1]
        local on_a_gate=math.abs(g.node-r.node)<=1
        check(on_a_gate==(r.id=='maintenance_cut'),r.id..': only the Maintenance Tunnel has a race gate at its mouth')
        if on_a_gate then mouth_gate=r.entry_gate-1 end
        check(ready(r,r.entry_gate),r.id..': the AI commits when the entry gate is the next gate')
        check(ready(r,r.entry_gate-1)==on_a_gate,r.id..': the gate before the entry gate makes the AI ready exactly when that gate is at the mouth')
        check(not ready(r,r.entry_gate-2) and not ready(r,r.entry_gate+1),r.id..': two gates before or one after the entry gate is never ready')
    end
    check(mouth_gate==16,'the gate at the Maintenance Tunnel mouth is race gate 16')
end
print('THUNDERFORGE BRIDGE PASS: '..checks..' route structure, jump, speed, angle, credit and AI assertions')
return checks
