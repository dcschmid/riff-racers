-- Cathedral Circuit PIT LANE (the Sacristy Service Lane): infrastructure only. Pure Lua on the lap harness's analytic ground; the real-engine confirmation (Bullet walls, mouth and merge,
-- lap times, recovery, AI field) is `./tools/defold pit-probe --track cathedral_of_ash`.
-- The lane is a second way through the same checkpoints. Everything below is an exploit or a regression the lane must not allow:
-- a lap through it counts once, the gates stay in order, a reverse run, a skipped gate or a shortcut grants nothing, a crash in it returns to the lane.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
require 'tests.step_guard'                  -- no unannounced move in any step (G07)
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local pitlane=require 'game.core.track.pitlane'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.cathedral_of_ash.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local env=harness.environment(track)
local pit=track.pitlane
local gates=track.checkpoints
local npts=#track.points
-- The gates the lane crosses are the ones the racing line passes between the lane's entry and exit node (the same rule as tools/validation/pitlane.py).
local expected={}
for k,g in ipairs(gates) do
    local after=(g.node-pit.entry_node)%npts
    if after>0 and after<=(pit.exit_node-pit.entry_node)%npts then expected[#expected+1]=k end
end
table.sort(expected,function(a,b) return (gates[a].node-pit.entry_node)%npts<(gates[b].node-pit.entry_node)%npts end)
local first,last=expected[1],expected[#expected]
local after_last=last%#gates+1
local function prior(order) return (order-2)%#gates+1 end
check(pit and #pit.points>=20 and pit.segments and #pit.segments==#pit.points-1,'Cathedral Circuit has a prepared pit lane')
-- Structure: named hooks for the future pit logic, bays on the outer side, spans only where the lane leaves the racing road.
local marks={}
for _,m in ipairs(pit.markers) do marks[m.id]=m end
for _,name in ipairs({'pit_entry','pit_speed_start','pit_bay_01','pit_bay_12','pit_speed_end','pit_exit','pit_timing'}) do check(marks[name],'hook '..name) end
check(#pit.bays==12,'twelve service bays')
check(marks.pit_entry.s<marks.pit_speed_start.s and marks.pit_speed_start.s<marks.pit_bay_01.s and marks.pit_bay_12.s<marks.pit_speed_end.s and marks.pit_speed_end.s<marks.pit_exit.s,'markers run entry, speed zone, bays, speed zone end, exit')
local spans=0
for _,g in ipairs(gates) do if g.span then spans=spans+1; check(g.lo<0 and g.hi>0 and g.lo==g.span[1] and g.hi==g.span[2],'a gate span reaches both sides of the gate node') end end
check(spans>=2 and spans<=#expected,'the gates the lane crosses beyond the racing road carry a span ('..spans..')')
-- Surface: the lane and its apron are road, the pocket between the racing barrier and the pit wall and the area behind the garages are not.
local function on(path) return query.surface(track,path.x,path.z,0) end
for i=1,#pit.points,6 do check(on(pit.points[i])=='road','the lane centre is road at point '..i) end
for _,b in ipairs(pit.bays) do check(on(b)=='road' and pitlane.contains(track,b.x,b.z),'the stop of '..b.id..' is on the lane') end
local mid=pit.segments[math.floor(#pit.segments*.55)]
check(query.surface(track,mid.x+math.cos(mid.yaw)*(-mid.left-6),mid.z-math.sin(mid.yaw)*(-mid.left-6),0)=='offroad','behind the bay row is not road')
-- The pocket: inside the pit wall, outside the racing barrier: nothing drivable (a kart cannot be there without breaking a wall).
local pocket,tested=0,0
for node=1,npts do
    local p=track.points[node]
    if p.z>-18 and p.z<16 and math.abs(p.x)<1 then tested=tested+1 end
end
for node=1,npts do
    local p=track.points[node]
    if not (p.z>-18 and p.z<16 and math.abs(p.x)<1) then goto skip end
    local x,z=p.x-math.cos(p.yaw)*(p.width/2+(p.shoulder or track.shoulder)+2.2),p.z+math.sin(p.yaw)*(p.width/2+(p.shoulder or track.shoulder)+2.2)
    if query.surface(track,x,z,0)=='offroad' then pocket=pocket+1 end
    ::skip::
end
check(tested>=5 and pocket>=tested-1,'the strip between the racing barrier and the pit wall stays off-road ('..pocket..'/'..tested..')')
-- A pilot: pure pursuit along a polyline, with a target speed profile; steps the real runtime (gates, laps, route state, offtrack, recovery).
local function trial(o)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    track.laps=o.laps or 3
    d.last_gate,d.next_gate,d.passed,d.laps=o.last_gate,o.next_gate,o.passed or 0,0
    local line=o.line
    local a,b=line[1],line[2]
    local yaw=util.atan2(b.x-a.x,b.z-a.z)
    k.x,k.z,k.y,k.yaw=a.x,a.z,.28,yaw
    local v=o.speed or 16
    k.vx,k.vz,k.speed=math.sin(yaw)*v,math.cos(yaw)*v,v
    local r={credited={},laps_seen=0,recovery=0,start_laps=d.laps,min_speed=99}
    events.on(s.bus,'recovery',function(data) if data.driver_id==1 then r.recovery=r.recovery+1 end end)
    local last_passed=d.passed
    local finish=line[#line]
    for tick=1,(o.max_time or 90)*60 do
        local best,seg,u0=math.huge,1,0
        for i=1,#line-1 do
            local q,t=line[i],line[i+1]
            local dx,dz=t.x-q.x,t.z-q.z
            local u=util.clamp(((k.x-q.x)*dx+(k.z-q.z)*dz)/(dx*dx+dz*dz),0,1)
            local dd=(k.x-q.x-dx*u)^2+(k.z-q.z-dz*u)^2
            if dd<best then best,seg,u0=dd,i,u end
        end
        local i,u,remaining=seg,u0,5+k.speed*.14
        local tx,tz,target
        while true do
            local q,t=line[i],line[i+1]
            local len=math.sqrt((t.x-q.x)^2+(t.z-q.z)^2)
            if len*(1-u)>=remaining or i>=#line-1 then
                local f=math.min(1,u+remaining/len); tx,tz=q.x+(t.x-q.x)*f,q.z+(t.z-q.z)*f; target=(q.speed or 16)+((t.speed or q.speed or 16)-(q.speed or 16))*f; break
            end
            remaining=remaining-len*(1-u); i=i+1; u=0
        end
        target=target*(o.pace or 1)
        local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
        runtime.step(s,{throttle=k.speed<target and 1 or 0,brake=k.speed>target+2 and .35 or 0,steer=steer,drift=false,jump=false},1/60,false)
        if d.passed~=last_passed then r.credited[#r.credited+1]=d.last_gate; last_passed=d.passed; r.gate_time=r.gate_time or {}; r.gate_time[d.last_gate]=s.race.elapsed end
        r.min_speed=math.min(r.min_speed,k.speed)
        if (k.x-finish.x)^2+(k.z-finish.z)^2<16 then r.arrived=s.race.elapsed; break end
    end
    r.laps=d.laps; r.passed=d.passed; r.next_gate=d.next_gate; r.last_gate=d.last_gate; r.session=s; r.kart=k
    return r
end
local function polyline(first,last)
    local line={}
    local n=#track.points
    local i=first
    while true do
        local p=track.points[i]
        line[#line+1]={x=p.x,z=p.z,speed=p.speed}
        if i==last then break end
        i=i%n+1
    end
    return line
end
local function reversed(line) local out={}; for i=#line,1,-1 do out[#out+1]=line[i] end; return out end
-- A lap through the lane: gates 22, 23, 24, the finish line, then 2, in order, once each; the lap counts exactly once.
local lane=trial({line=pit.points,last_gate=prior(first),next_gate=first,passed=first-2,speed=17})
check(table.concat(lane.credited,',')==table.concat(expected,','),'the lane credits gates '..table.concat(expected,', ')..' in order ('..table.concat(lane.credited,',')..')')
check(lane.laps==1 and lane.next_gate==after_last,'a lap through the pit lane counts as exactly one lap')
check(lane.recovery==0,'the lane is drivable without a recovery')
check(lane.arrived,'the pilot reaches the pit exit')
-- The same stretch on the racing line credits the same gates, so both ways through are interchangeable.
local main=trial({line=polyline(pit.entry_node,pit.exit_node),last_gate=prior(first),next_gate=first,passed=first-2,speed=17})
check(table.concat(main.credited,',')==table.concat(lane.credited,','),'the racing line credits the same gates as the lane')
check(main.laps==1 and main.next_gate==after_last,'a lap on the racing line counts once as well')
-- Never the fast way round: the same pilot at the same pace needs clearly longer through the lane.
local from,to=lane.gate_time[first],lane.gate_time[last]
local mfrom,mto=main.gate_time[first],main.gate_time[last]
check(to-from>mto-mfrom+3,string.format('the pit lane is slower than the racing line (lane %.1f s, racing line %.1f s)',to-from,mto-mfrom))
-- Reverse: no exit-to-entry run earns anything, whatever gate the driver is waiting for.
local orders={}
for _,o in ipairs(expected) do orders[#orders+1]=o end
orders[#orders+1]=after_last
for _,next_gate in ipairs(orders) do
    local r=trial({line=reversed(pit.points),last_gate=(next_gate-2)%#gates+1,next_gate=next_gate,passed=20,speed=12,max_time=40})
    check(#r.credited==0 and r.laps==0,'driving the pit lane backwards grants no credit for gate '..next_gate)
end
-- Skipping: a racer that has not passed gate 21 gets nothing for driving through the lane (gates are only credited in order).
local before=prior(first)
local skip=trial({line=pit.points,last_gate=prior(before),next_gate=before,passed=first-3,speed=17})
check(#skip.credited==0 and skip.laps==0 and skip.next_gate==before,'entering the lane without having passed gate '..before..' skips nothing and credits nothing')
-- The finish line cannot be triggered twice: after the lap a second pass over the span grants nothing.
local again=trial({line=pit.points,last_gate=last,next_gate=after_last,passed=25,speed=17})
check(#again.credited==0 and again.laps==0,'a second pass through the lane in the same lap credits nothing')
-- The lane cannot finish a race early: three laps through the lane need three laps of gates.
local three=trial({line=pit.points,last_gate=#gates-1,next_gate=#gates,passed=71,speed=17,laps=1})
check(three.laps==1 and three.session.race.drivers[1].finished,'crossing the finish line in the lane finishes a one-lap race exactly like the racing line')
-- Recovery: a crash in the lane returns to the lane (a pit respawn of the validated gate interval), never to the racing line, never behind a wall.
local function crash(index,state)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local sg=pit.segments[index]
    local k,d=s.karts[1],s.race.drivers[1]
    k.x,k.z,k.y,k.yaw=sg.x+sg.dx*sg.length*.5,sg.z+sg.dz*sg.length*.5,.28,sg.yaw
    d.last_gate,d.next_gate=state[1],state[2]
    local before_passed=d.passed
    runtime.respawn(s,1)
    return s,k,d,before_passed
end
local function distance_to_road(x,z) local _,_,dist=query.nearest(track,x,z,0); return dist end
local function state_at(index)
    -- the validated gate interval at a lane segment: the last gate the lane has crossed before it (a pit respawn of that interval belongs to the same gate)
    local sg=pit.segments[index]
    local best
    for _,r in ipairs(pit.respawns) do if r.s<=sg.s+sg.length*.5 then best=r end end
    best=best or pit.respawns[1]
    return {best.gate,best.gate%#gates+1}
end
for _,case in ipairs({{math.floor(#pit.segments*.3)},{math.floor(#pit.segments*.55)},{math.floor(#pit.segments*.75)},{math.floor(#pit.segments*.9)}}) do
    case[2]=state_at(case[1])
    local s,k,d,before=crash(case[1],case[2])
    check(pitlane.contains(track,k.x,k.z,.3),'a crash in the lane (segment '..case[1]..') respawns inside the lane')
    check(distance_to_road(k.x,k.z)>track.points[query.nearest(track,k.x,k.z,0)].width/2+1 or case[1]>#pit.segments*.85,'a pit respawn is not on the racing asphalt (segment '..case[1]..')')
    local sg=pit.segments[select(1,pitlane.locate(track,k.x,k.z))]
    check(math.abs(util.angle(k.yaw-sg.yaw))<.25,'a pit respawn faces down the lane (segment '..case[1]..')')
    check(d.passed==before and d.last_gate==case[2][1] and d.next_gate==case[2][2],'a pit recovery grants no checkpoint credit')
end
-- A crash on the racing asphalt where the lane shares the footprint (the merge) is still a racing-line recovery.
do
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local p=track.points[10]
    local k,d=s.karts[1],s.race.drivers[1]
    k.x,k.z,k.y,k.yaw=p.x,p.z,.28,p.yaw
    d.last_gate,d.next_gate=1,2
    runtime.respawn(s,1)
    check(distance_to_road(k.x,k.z)<=track.points[10].width/2,'a crash on the racing asphalt beside the merge respawns on the racing line')
end
-- AI: the race AI never turns into the lane: one flying lap on the racing line, nobody on lane-only ground.
local entered=0
local result=harness.run({world=world,track=track,laps=2,max_time=260,on_tick=function(session,k)
    local node,_,distance=query.nearest(track,k.x,k.z,k.y)
    if distance>track.points[node].width/2+(track.points[node].shoulder or track.shoulder)+.5 and pitlane.contains(track,k.x,k.z,0) then entered=entered+1 end
end})
check(result.finished,'the AI laps the track with the pit lane in place')
check(entered==0,'the racing AI never drives onto lane-only ground ('..entered..' ticks)')
-- The AI pit line (approach on the racing line, the lane, a departure) is followable by the shared AI for a later pit logic: a bot that is handed the route at its approach
-- drives the whole lane, finishes the race without a recovery and loses time against a bot that stays on the racing line.
do
    local route=pit.ai_route
    check(route and route.lane_offset>40 and #route.points>#pit.points and route.node~=pit.entry_node,'the AI pit line has an approach and a departure')
    local cfg={};for k,v in pairs(world.ai) do cfg[k]=v end;cfg.personalities={{speed=1.0}}
    local function laps(use_pit)
        local lane_ticks,used=0,false
        local r=harness.run({world=world,track=track,ai=cfg,laps=2,max_time=260,on_tick=function(session,k)
            local d,ai=session.race.drivers[1],session.ai[1]
            -- inject the route only once the bot is inside the route's own tolerance of its first points (S5-07 follow-up: the follower drops a route farther than width/2+3 = 7 m and the bot
            -- was 6.89 / 7.01 / 7.15 m away at the first tick of the window for three paces; the pass or fail of the test was a tenth of a metre)
            local _,_,route_distance=require('game.core.ai.navigation').nearest_on_route(route,k.x,k.z)
            if use_pit and d.laps==0 and not used and not ai.route and (route.node-(d.node or 1))%#track.points<=1 and route_distance<=route.width/2+1 then
                ai.route,ai.route_entered,ai.route_validated,ai.route_since=route,true,true,session.clock.time; used=true
            end
            local node,_,distance=query.nearest(track,k.x,k.z,k.y)
            if distance>track.points[node].width/2+(track.points[node].shoulder or track.shoulder)+.5 and pitlane.contains(track,k.x,k.z,0) then lane_ticks=lane_ticks+1 end
        end})
        return r,lane_ticks
    end
    local base,none=laps(false)
    local piti,ticks=laps(true)
    check(base.finished and piti.finished and none==0,'the baseline bot stays on the racing line')
    check(ticks>=800,'a bot given the pit line drives the whole lane ('..ticks..' ticks on lane-only ground)')
    check(piti.events.recovery==0,'the pit line needs no recovery')
    local a,b=0,0
    for _,t in ipairs(base.lap_times) do a=a+t end
    for _,t in ipairs(piti.lap_times) do b=b+t end
    check(b>a+3,string.format('the AI loses time in the lane (%.1f s against %.1f s over two laps)',b,a))
end
print('CATHEDRAL PIT PASS: '..checks..' lane structure, gate credit, anti-exploit, recovery and AI separation assertions')
return checks
