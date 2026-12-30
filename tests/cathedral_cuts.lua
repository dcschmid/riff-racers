-- Cathedral Circuit BROKEN GALLERY: the optional upper-gallery shortcut with the gap jump. Pure Lua on the lap harness's analytic ground (route deck, ramp, walls);
-- the real-engine confirmation is `./tools/defold cut-probe --track cathedral_of_ash` (Bullet ground, pit walls, recovery).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local ai_driver=require 'game.core.ai.driver'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.cathedral_of_ash.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local route
for _,r in ipairs(track.shortcuts) do if r.id=='broken_gallery' then route=r end end
check(route and route.kind=='bridge','Cathedral Circuit has the Broken Gallery')
-- Sprint 6 C03-T06: the route is shown as the CHOIR GALLERY (the id stays), framed by four scenery arches (the geometry is checked in tests/test_choir_gallery.py)
check(route.name=='CHOIR GALLERY' and route.label=='CHOIR GALLERY','the Broken Gallery is shown as the Choir Gallery, the route id stays')
do
    local arches=0
    for _,l in ipairs(track.landmarks) do
        if l.id:find('^choir_arch') then arches=arches+1; check(l.asset:find('cath-choir-arch.glb',1,true) and not l.collision_boxes,'a choir arch is scenery: the deck and the gap are the only obstacles') end
    end
    check(arches==4,'four choir arches frame the gallery ('..arches..')')
end
-- Structure: a jump over a gap, joined to the main road at both ends, between the same two mandatory gates, no gate inside.
local ramp
for _,r in ipairs(track.ramps) do if r.id=='gallery_kicker' then ramp=r end end
check(ramp and ramp.route==route.id and ramp.variant=='risk','the risk ramp belongs to the route')
local air=0
for i,p in ipairs(route.points) do if p.air then air=air+1 end end
check(air==2,'the gap is one airborne leg (ramp centre to the lip) followed by the landing deck')
local a,b=route.points[1],route.points[#route.points]
check(math.abs(a.y-track.points[route.node].y)<.01 and math.abs(b.y-track.points[route.exit_node].y)<.01,'the route starts and ends flush with the main road')
local gap,lip,land=0,nil,nil
for i=1,#route.points-1 do
    local p,q=route.points[i],route.points[i+1]
    if p.air and not q.air then lip=p; land=q end
end
gap=math.sqrt((land.x-lip.x)^2+(land.z-lip.z)^2)
check(gap>=18 and gap<=28,'the gap is wide enough to read as a jump and short enough to clear at a normal racing speed ('..string.format('%.1f',gap)..' m)')
check(route.width<=6.4 and route.width<track.points[route.node].width*.5,'the shortcut deck is much narrower than the safe loop')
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
    local p0,p1=route.points[1],route.points[2]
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
        for i=1,#route.points-1 do
            local q,t=route.points[i],route.points[i+1]
            local dx,dz=t.x-q.x,t.z-q.z
            local u=util.clamp(((k.x-q.x)*dx+(k.z-q.z)*dz)/(dx*dx+dz*dz),0,1)
            local dd=(k.x-q.x-dx*u)^2+(k.z-q.z-dz*u)^2
            if dd<best then best,seg,u0=dd,i,u end
        end
        local i,u,remaining=seg,u0,5+k.speed*.12
        local tx,tz
        while true do
            local q,t=route.points[i],route.points[i+1]
            local len=math.sqrt((t.x-q.x)^2+(t.z-q.z)^2)
            if len*(1-u)>=remaining or i>=#route.points-1 then local f=math.min(1,u+remaining/len); tx,tz=q.x+(t.x-q.x)*f,q.z+(t.z-q.z)*f; break end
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
-- (Sprint 6 C03-T16) The rule of routes.prepare for corridors holds here too: the confirm gate is the first one wholly beside the road. Gate 4 reached 2.4 m onto the asphalt, so karts that ran wide in
-- the bend (17 times in two long engine races in rain, node 193, lane -5.9 to -7.4) were charged with a shortcut they never took: a failed route is tyre damage.
do
    local first
    for i,p in ipairs(route.points) do
        local node,_,distance=query.nearest(track,p.x,p.z,p.y)
        if distance>((track.points[node].width or track.width)+route.width)/2 then first=i;break end
    end
    check(route.confirm_gate==first and first==5,'the Choir Gallery confirms its entry at the first route gate wholly beside the road ('..tostring(first)..', data '..tostring(route.confirm_gate)..')')
end
local function loop_run(lane,speed)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    d.next_gate=route.entry_gate; d.last_gate=route.entry_gate-1; d.passed=route.entry_gate-2
    local line={}
    for node=route.node-6,track.checkpoints[route.entry_gate].node+3 do
        local q,l=track.points[node],type(lane)=='function' and lane(node) or lane
        line[#line+1]={x=q.x+math.cos(q.yaw)*l,z=q.z-math.sin(q.yaw)*l}
    end
    k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,track.points[route.node-6].y+.28,util.atan2(line[2].x-line[1].x,line[2].z-line[1].z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    local r={enter=0,failed=0,complete=0,passed=d.passed}
    for name,key in pairs({special_route_enter='enter',special_route_failed='failed',special_route_complete='complete'}) do
        events.on(s.bus,name,function(data) if data.driver_id==1 then r[key]=r[key]+1 end end)
    end
    for tick=1,60*14 do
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
-- A kart that turns in late and runs out to the edge of the asphalt at node 192 to 194 crosses the first gates on the way: still only the road.
for _,edge in ipairs({-5,-6,-7}) do for _,start in ipairs({-3,0,3}) do
    local r=loop_run(function(node) local u=util.clamp((node-route.node)/5,0,1); return start+(edge-start)*u end,21)
    check(r.enter==0 and r.failed==0,'a kart that runs wide from lane '..start..' to '..edge..' m never enters or fails the route (enter '..r.enter..', failed '..r.failed..')')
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
    s.routes[1].done={broken_gallery=d.laps}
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
    cfg.personalities[personality_id]={speed=1,routes={broken_gallery=1}}
    local near=track.points[route.node-1]          -- the segment before the fork: the bot is about 2 m from the route's first point
    local fake={x=near.x+near.dx*.6,z=near.z+near.dz*.6,yaw=near.yaw,speed=speed,grounded=true,y=near.y or 0}
    ai_driver.step(ai,fake,track,{},cfg,0)
    return ai.route~=nil
end
check(not committed(10,3) and not committed(14,3),'a slow bot stays on the safe loop')
check(committed(20,3) and committed(24,3),'a fast bot takes the shortcut')
print('CATHEDRAL GALLERY PASS: '..checks..' route structure, jump, speed, angle, credit and AI assertions')
return checks
