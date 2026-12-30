-- Razorline Riot CUTLINE ALLEY (R02-T05): the optional container lane across the yard of the Driftwall Ring. Pure Lua on the lap harness's analytic ground (route, main walls);
-- the engine confirmation (Bullet ground, lane walls, wall penalty, wet grip, 12 karts) is `ramp_probe.py route cutline_alley`, `./tools/defold lap-probe` and `foundation-smoke`.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local ai_driver=require 'game.core.ai.driver'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.razorline_riot.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local route
for _,r in ipairs(track.shortcuts) do if r.id=='cutline_alley' then route=r end end
check(route and route.kind=='corridor' and route.name=='CUTLINE ALLEY','Razorline Riot has Cutline Alley, a corridor route with its own id')
check(#track.shortcuts==2 and track.shortcuts[1].id=='catwalk_cut','Cutline Alley is the second route; the Catwalk Cut stays the first')
-- Structure: a narrow lane, joined to the main road at both ends, between the same two mandatory gates, no gate inside, fork and merge nearly tangent to the road.
local a,b=route.points[1],route.points[#route.points]
check(math.abs(a.y)<.01 and math.abs(b.y)<.01,'the lane lies at road level at both ends')
check(math.abs(a.x-track.points[route.node].x)<.01 and math.abs(b.x-track.points[route.exit_node].x)<.01,'the lane starts and ends on the road nodes of its marks')
check(route.width>=5.2 and route.width<=6.0 and route.width<track.points[route.node].width*.45,'the lane is narrow, much narrower than the loop ('..route.width..' m)')
check(route.entry_width>route.width and route.entry_width<=track.points[route.node].width*.7,'the mouth is flared')
check(route.wall_penalty and route.wall_penalty.min_severity and route.wall_penalty.speed_factor<1,'a hard hit on a lane wall costs the route and speed')
check(route.ai_trait=='drift_skill' and (route.ai_line_mistakes or 0)>0,'the AI uses the lane by its drift skill and can slip')
for _,g in ipairs(track.checkpoints) do check(not (route.node<g.node and g.node<route.exit_node),'no mandatory gate lies inside the lane') end
local function heading(p,q) return util.atan2(q.x-p.x,q.z-p.z) end
local fork=math.abs(util.angle(heading(route.points[1],route.points[2])-track.points[route.node].yaw))
local merge=math.abs(util.angle(heading(route.points[#route.points-1],route.points[#route.points])-track.points[route.exit_node].yaw))
check(fork<math.rad(10) and merge<math.rad(10),string.format('the lane leaves and rejoins the road within 10 degrees (fork %.1f, merge %.1f)',math.deg(fork),math.deg(merge)))
for i=2,#route.points-1 do
    local t=math.abs(util.angle(heading(route.points[i],route.points[i+1])-heading(route.points[i-1],route.points[i])))
    check(t<math.rad(25),string.format('no kink of the lane turns more than 25 degrees (point %d: %.1f)',i,math.deg(t)))
end
local main=0
for node=route.node,route.exit_node-1 do main=main+track.points[node].length end
local alt=0
for i=1,#route.points-1 do alt=alt+math.sqrt((route.points[i+1].x-route.points[i].x)^2+(route.points[i+1].z-route.points[i].z)^2) end
check(alt<main*.8,'the lane is clearly shorter than the safe loop ('..string.format('%.0f vs %.0f',alt,main)..' m)')
check(#route.openings>=2,'the barrier line of the loop is opened where the lane crosses it')
local before=track.checkpoints[route.entry_gate-2].node
check(before<=route.node and track.points[route.node].distance-track.points[before].distance>=10,'the gate before the entry gate lies at least 10 m before the mouth')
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
    k.y=.28; k.yaw=yaw0+(o.yaw or 0)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*o.speed,math.cos(k.yaw)*o.speed,o.speed
    local r={enter=0,complete=0,failed=0,recovery=0,passed=d.passed,next_gate=d.next_gate}
    local function on(name,f) events.on(s.bus,name,function(data) if data.driver_id==1 then f(data) end end) end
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
        if r.complete>0 then break end
        if r.recovery>0 then break end
    end
    r.passed_after=d.passed; r.next_gate_after=d.next_gate
    return r
end
-- Speeds: any kart with a racing speed completes the lane; a walled run needs no minimum speed, only the 8 s timeout (88 m at 10 m/s fails it, from 12 m/s it completes).
local slow=trial({speed=10})
check(slow.complete==0 and slow.failed==1,'a crawl (10 m/s) runs into the timeout and fails the route')
for _,v in ipairs({12,14,18,22,26,30}) do
    local r=trial({speed=v})
    check(r.complete==1 and r.failed==0 and r.recovery==0,'at '..v..' m/s the lane completes ('..r.complete..' / '..r.failed..' / '..r.recovery..')')
    check(r.enter==1,'at '..v..' m/s the entry is announced exactly once ('..r.enter..')')
end
-- Angles and lateral offsets at the mouth: a small error is forgiven; the steering of the harness follows the line.
for _,e in ipairs({-.08,.08}) do check(trial({speed=22,yaw=e}).complete==1,'a heading error of '..e..' rad at 36 m before the mouth is steered out') end
for _,off in ipairs({-1.5,1.5}) do check(trial({speed=22,lateral=off}).complete==1,'a lateral offset of '..off..' m at 36 m before the mouth is forgiven') end
local function loop_run(lane,speed)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    d.next_gate=route.entry_gate; d.last_gate=route.entry_gate-1; d.passed=route.entry_gate-2
    local line={}
    for node=route.node-6,route.exit_node+3 do local q=track.points[node]; line[#line+1]={x=q.x+math.cos(q.yaw)*lane,z=q.z-math.sin(q.yaw)*lane} end
    k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,.28,util.atan2(line[2].x-line[1].x,line[2].z-line[1].z)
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
for _,lane in ipairs({-5,-3,-1,0,1,3,4.5}) do
    local r=loop_run(lane,20)
    check(r.enter==0 and r.failed==0 and r.complete==0,'a kart on the safe loop (lane '..lane..' m) never enters, fails or completes the lane (enter '..r.enter..', failed '..r.failed..')')
    check(r.passed_after>r.passed,'the safe loop (lane '..lane..' m) credits the gate after the fork')
end
-- No checkpoint credit from the lane (the gates stay mandatory).
local r=trial({speed=22})
check(r.passed_after==r.passed and r.next_gate_after==r.next_gate,'the lane grants no checkpoint credit')
-- Once per lap: a second pass in the same lap pays nothing.
do
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local d=s.race.drivers[1]
    d.next_gate=route.entry_gate
    s.routes[1].done={cutline_alley=d.laps}
    local g=route.gates[1]
    local k=s.karts[1]
    k.x,k.z,k.y=g.x+g.nx*.2,g.z+g.nz*.2,route.points[1].y+.28
    require('game.core.track.routes').step(s,1,g.x-g.nx*.2,g.z-g.nz*.2,.1)
    check(not s.routes[1].active and not s.routes[1].pending,'the lane cannot be farmed twice in one lap')
end
-- AI: a bot commits to the lane by its drift skill and its speed at the fork.
local function committed(speed,personality_id)
    local ai=ai_driver.new(personality_id)
    local cfg={look_ahead=6,speed_look=.34,steering=2,corner_caution=.65,avoidance=1.1,personalities={}}
    cfg.personalities[personality_id]={speed=1,routes={cutline_alley=1}}
    local near=track.points[route.node-1]
    local fake={x=near.x+near.dx*.6,z=near.z+near.dz*.6,yaw=near.yaw,speed=speed,grounded=true,y=near.y or 0}
    ai_driver.step(ai,fake,track,{},cfg,0)
    return ai.route~=nil and ai.route.id=='cutline_alley'
end
check(committed(22,3) and committed(26,3),'a bot at racing speed takes the lane')
print('RAZORLINE CUTLINE PASS: '..checks..' lane structure, speed, angle, loop, credit and AI assertions')
return checks
