-- FROSTFIRE RUN (track id frostfire_run): the layout contract, the HIGH ROAD, the GLACIER CUT corridor, the Valhalla kickers, their recoveries and a bot lap.
-- Registry-wide invariants live in tests/tracks.lua; the Frostfire Leap has tests/frostfire_cuts.lua, the pit lane tests/frostfire_pit.lua and tests/frostfire_exploit.lua.
-- Pure Lua on the lap harness's analytic ground; the real-engine confirmation is ./tools/defold smoke / lap-probe / cut-probe --track frostfire_run.
-- Everything is coupled to the track's named marks and ids, never to node numbers, so a retuned layout moves the assertions with it.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track); require('game.core.track.routes').prepare(track); require('game.core.ai.special').prepare(track)
local marks,points=track.marks,track.points
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end
local function ramp(id) for _,r in ipairs(track.ramps) do if r.id==id then return r end end end
local function zone(id) for _,z in ipairs(track.landing_zones) do if z.id==id then return z end end end

-- Sections: the seven stretches in lap order plus the grid, each named, covering the lap once; the audio profile is keyed by the same ids.
local expected={'start','fang','split','maw','rift','collapse','valhalla','pit'}
check(#track.art_zones==#expected,'eight art zones (seven stretches and the grid)')
for i,id in ipairs(expected) do check(track.art_zones[i].id==id and track.art_zones[i].name~='','section '..id..' is named and in lap order') end
local audio=require 'game.content.audio.worlds.frostfire_run'
for _,id in ipairs(expected) do check(audio.zones[id]~=nil,'the ambience profile has a zone for '..id) end
for id in pairs(audio.zones) do
    local found=false
    for _,z in ipairs(expected) do if z==id then found=true end end
    check(found,'the ambience zone '..id..' belongs to a section that exists')
end
check(track.length>=2400 and track.length<=2600,'the finale lap is about 2.5 km long ('..string.format('%.0f',track.length)..' m)')

-- Levels: ground level at the line, the Fang rises to the plateau, the Split and the Maw sit lower, the Collapse climbs to the glacier shelf and on to the summit, the descent brings the lap back to zero.
check(math.abs(points[1].y)<.01 and math.abs(points[#points].y)<.01,'the lap starts and ends at ground level')
local function top(a,b) local m=-1; for n=a,b do m=math.max(m,points[n].y) end; return m end
local function bottom(a,b) local m=1e9; for n=a,b do m=math.min(m,points[n].y) end; return m end
local function zone_nodes(id) for _,z in ipairs(track.art_zones) do if z.id==id then return z.nodes[1],z.nodes[2] end end end
local a,b=zone_nodes('start'); check(top(a,b)<=.3,'the start straight is flat')
a,b=zone_nodes('fang'); check(top(a,b)>=6.5 and top(a,b)<=7.5,'the Frozen Fang climbs to about 7 m ('..string.format('%.1f',top(a,b))..')')
a,b=zone_nodes('maw'); check(top(a,b)-bottom(a,b)<.01,'the road through the Dragon\'s Maw is flat')
a,b=zone_nodes('rift'); check(bottom(a,b)>=3.5 and top(a,b)<=10.5,'the Inferno Rift stays low, down in the canyon ('..string.format('%.1f..%.1f',bottom(a,b),top(a,b))..')')
a,b=zone_nodes('collapse'); check(top(a,b)>=26 and bottom(a,b)<=11,'the Collapse climbs from the rift to the summit ('..string.format('%.1f..%.1f',bottom(a,b),top(a,b))..')')
check(math.abs(points[marks.summit].y-27)<.3,'the summit is the highest point of the lap (27 m)')
local steepest=0
for n=1,#points do
    local q=points[n%#points+1]
    steepest=math.max(steepest,math.abs(q.y-points[n].y)/math.max(.1,math.sqrt((q.x-points[n].x)^2+(q.z-points[n].z)^2)))
end
check(steepest<=.12,'no grade above 12 % ('..string.format('%.1f',steepest*100)..' %)')
check(steepest>=.06,'the climbs and the great descent are steep enough to be felt ('..string.format('%.1f',steepest*100)..' %)')
check(points[marks.last_corner].y<.01 and points[track.pitlane.entry_node].y<.01,'the final run is down at ground level before the pit lane leaves it')
check(points[marks.descent_end].y<3.5,'the descent has lost nearly all its height before the last corners')

-- HIGH ROAD: the narrow raised ledge over the inside of the Low Road's bulge; the Low Road is the main line.
local high=route('high_road')
check(high and high.kind=='bridge' and high.ai_trait=='risk_tolerance','the High Road is a bridge route driven by risk tolerance')
check(high.width<=8.5 and high.width<points[high.node].width*.45,'the High Road is much narrower than the Low Road')
for _,g in ipairs(track.checkpoints) do check(not (high.node<g.node and g.node<high.exit_node),'no mandatory gate lies inside the High Road') end
local crest=-1
for _,p in ipairs(high.points) do crest=math.max(crest,p.y-points[high.node].y) end
check(crest>=8,'the ledge rises at least 8 m over the road at the fork ('..string.format('%.1f',crest)..')')
local main,alt=0,0
for n=high.node,high.exit_node-1 do main=main+points[n].length end
for i=1,#high.points-1 do alt=alt+math.sqrt((high.points[i+1].x-high.points[i].x)^2+(high.points[i+1].z-high.points[i].z)^2) end
check(alt<main*.85 and alt>main*.5,'the High Road is shorter than the Low Road but not absurdly ('..string.format('%.0f vs %.0f',alt,main)..' m)')
check(high.ai_info and high.ai_info.gain>=.5 and high.ai_info.gain<=2.5,'the expected gain of the High Road is a second or two ('..string.format('%.2f',high.ai_info.gain)..' s)')
for i=1,#high.points-1 do
    local p,q=high.points[i],high.points[i+1]
    local run=math.sqrt((q.x-p.x)^2+(q.z-p.z)^2)
    check(math.abs(q.y-p.y)/math.max(run,.1)<=.20,'the High Road never climbs steeper than 20 % ('..string.format('%.1f',math.abs(q.y-p.y)/math.max(run,.1)*100)..' %)')
end

-- GLACIER CUT (Sprint 6 F05-T05): a walled ground corridor through an ice tunnel, narrow, flat, between the same two gates as the loop and shorter than it. Its middle is a bend on an ice floor: who brakes
-- before it comes out ahead of the loop, who carries the speed of the road runs wide into the ice wall and loses the route.
local glacier=route('glacier_cut')
check(glacier and glacier.kind=='corridor' and glacier.wall_penalty~=nil,'the Glacier Cut is a walled corridor with a wall penalty')
check(glacier.width<=6.0 and glacier.width<points[glacier.node].width*.5,'the Glacier Cut is much narrower than the loop')
do local w=glacier.wall_penalty;check(w.fast and w.fast.speed<=20 and w.fast.severity<=1 and w.min_severity>=2.5 and w.min_severity<=3.5,'rubbing along the wall flat out loses the Glacier Cut, a light brush at the speed of the ice does not') end
for _,g in ipairs(track.checkpoints) do check(not (glacier.node<g.node and g.node<glacier.exit_node),'no mandatory gate lies inside the Glacier Cut') end
main,alt=0,0
for n=glacier.node,glacier.exit_node-1 do main=main+points[n].length end
for i=1,#glacier.points-1 do alt=alt+math.sqrt((glacier.points[i+1].x-glacier.points[i].x)^2+(glacier.points[i+1].z-glacier.points[i].z)^2) end
check(alt<main*.9 and alt>main*.5,'the Glacier Cut is a real but not absurd shortcut ('..string.format('%.0f vs %.0f',alt,main)..' m)')
check(glacier.ai_info and glacier.ai_info.gain>=.4 and glacier.ai_info.gain<=1,'the AI weighs the Glacier Cut by what a clean run was measured to gain, about half a second ('..string.format('%.2f',glacier.ai_info.gain)..' s)')
for _,p in ipairs(glacier.points) do check(math.abs(p.y-points[glacier.node].y)<.01,'the Glacier Cut stays at the level of the shelf') end
local ice=glacier.ice
check(ice and ice.lat<=10 and ice.grip<.8 and ice.width>=glacier.width,'the bend of the Glacier Cut lies on an ice floor from wall to wall')
local reach=0
do local a,b=glacier.points[1],glacier.points[#glacier.points];local l=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
    for i=ice.from,ice.to do local p=glacier.points[i];reach=math.max(reach,math.abs((p.x-a.x)*(b.z-a.z)-(p.z-a.z)*(b.x-a.x))/l) end
    local before=0;for i=1,ice.from-1 do before=before+math.sqrt((glacier.points[i+1].x-glacier.points[i].x)^2+(glacier.points[i+1].z-glacier.points[i].z)^2) end
    check(before>=25,'there are at least 25 m of dry floor to brake on before the ice ('..string.format('%.0f',before)..' m)')
end
check(reach>6,'the ice bend swings '..string.format('%.1f',reach)..' m out of the straight: nobody drives it flat out')
do local tunnel=0;for _,l in ipairs(track.landmarks) do if l.asset:find('ff-glacier-gate',1,true) then tunnel=tunnel+1;local p=glacier.points[math.floor((ice.from+ice.to)/2)];check(math.abs(l.position.x-p.x)<.01 and math.abs(l.position.z-p.z)<.01,'the ice tunnel stands on the middle of the ice') end end;check(tunnel==1,'one ice tunnel') end
check(glacier.ai_trait=='drift_skill','the Glacier Cut rewards a precise line (drift skill), the Frostfire Leap courage')
local env=harness.environment(track)
local function freeze_field(s) for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end end
local function follow(s,k,line,speed,ticks,on_tick)
    for tick=1,ticks do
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
        harness.clamp_corridor(s,k)
        if on_tick and on_tick(tick)=='stop' then break end
    end
end
local function cut_trial(r,speed,lateral)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    freeze_field(s)
    d.next_gate=r.entry_gate; d.last_gate=r.entry_gate-1
    local p0,p1=r.points[1],r.points[2]
    local yaw0=util.atan2(p1.x-p0.x,p1.z-p0.z)
    k.x=p0.x-math.sin(yaw0)*30+math.cos(yaw0)*(lateral or 0); k.z=p0.z-math.cos(yaw0)*30-math.sin(yaw0)*(lateral or 0)
    k.y=p0.y+.28; k.yaw=yaw0; k.vx,k.vz,k.speed=math.sin(yaw0)*speed,math.cos(yaw0)*speed,speed
    local result={enter=0,complete=0,failed=0,recovery=0,passed=d.passed,next_gate=d.next_gate}
    for name,key in pairs({special_route_enter='enter',special_route_complete='complete',special_route_failed='failed',recovery='recovery'}) do
        events.on(s.bus,name,function(data) if data.driver_id==1 then result[key]=result[key]+1 end end)
    end
    local line={}
    for _,p in ipairs(r.points) do line[#line+1]={x=p.x,z=p.z} end
    table.insert(line,1,{x=p0.x-math.sin(yaw0)*40,z=p0.z-math.cos(yaw0)*40})
    follow(s,k,line,speed,60*24,function() if result.complete>0 then return 'stop' end end)
    result.passed_after,result.next_gate_after=d.passed,d.next_gate
    return result
end
for _,v in ipairs({22,25}) do
    local t=cut_trial(glacier,v)
    check(t.enter==1 and t.complete==0 and t.failed==1,'at '..v..' m/s the ice of the Glacier Cut throws the kart into the wall and the route is lost (complete '..t.complete..', failed '..t.failed..')')
    check(t.passed_after-t.passed<=1,'a lost Glacier Cut grants at most the gate of the road it crawls out to')
end
for _,case in ipairs({{glacier,'Glacier Cut'},{high,'High Road'}}) do
    local r=case[1]
    for _,v in ipairs(r==glacier and {14,16,18} or {14,18,22}) do
        local t=cut_trial(r,v)
        check(t.enter==1 and t.complete==1 and t.failed==0 and t.recovery==0,'at '..v..' m/s a clean line through the '..case[2]..' enters and completes it once (enter '..t.enter..', complete '..t.complete..', failed '..t.failed..', recovery '..t.recovery..')')
        check(t.passed_after==t.passed and t.next_gate_after==t.next_gate,'the '..case[2]..' grants no checkpoint credit at '..v..' m/s')
    end
    check(r.confirm_gate~=nil,'the '..case[2]..' confirms its entry on the route itself, so the Low Road never announces it')
    local function loop_run(lane,speed)
        local s=runtime.new(world,track,env)
        manager.start(s.race); manager.step(s.race,3.1)
        local k,d=s.karts[1],s.race.drivers[1]
        freeze_field(s)
        d.next_gate=r.entry_gate; d.last_gate=r.entry_gate-1; d.passed=r.entry_gate-2
        local line={}
        for node=r.node-6,r.exit_node+3 do local q,l=points[node],type(lane)=='function' and lane(node) or lane; line[#line+1]={x=q.x+math.cos(q.yaw)*l,z=q.z-math.sin(q.yaw)*l} end
        k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,points[r.node-6].y+.28,math.atan(line[2].x-line[1].x,line[2].z-line[1].z)
        k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
        local out={enter=0,failed=0,complete=0,passed=d.passed}
        for name,key in pairs({special_route_enter='enter',special_route_failed='failed',special_route_complete='complete'}) do
            events.on(s.bus,name,function(data) if data.driver_id==1 then out[key]=out[key]+1 end end)
        end
        follow(s,k,line,speed,60*24,nil)
        out.passed_after=d.passed
        return out
    end
    for _,lane in ipairs({-5,-3,0,3,5}) do
        local out=loop_run(lane,19)
        check(out.enter==0 and out.failed==0 and out.complete==0,'a kart on the loop (lane '..lane..' m) never enters, fails or completes the '..case[2]..' (enter '..out.enter..', failed '..out.failed..')')
        check(out.passed_after>out.passed,'the loop of the '..case[2]..' (lane '..lane..' m) credits the gate after the cut')
    end
    -- The High Road leaves the 32 m wide fork as a lane of its own: a kart that drives in this lane and goes back to the Low Road within eight nodes never took it (rework package after C03-T16: with
    -- confirm gate 4 every such line "entered" and failed it, which is tyre damage).
    if r==high then for _,lane in ipairs{6,8,10,12} do for _,speed in ipairs{18,21} do
        local out=loop_run(function(node) return lane*(1-math.max(0,math.min(1,(node-r.node-2)/6))) end,speed)
        check(out.enter==0 and out.failed==0 and out.complete==0,'a kart in the inner lane '..lane..' m of the fork at '..speed..' m/s never enters or fails the High Road (enter '..out.enter..', failed '..out.failed..')')
    end end end
end

-- THE SUMMIT: twin ramps on the flat before the great descent: a wide low kicker (safe) and, on the driver's left, the narrow high one of the GLACIER SHELF HOP (jump J2, Sprint 6 F05-T08) over a crevasse.
local function check_pair(prefix,node,flat_before)
    local normal,risk=ramp(prefix..'_normal'),ramp(prefix..'_risk')
    check(normal and risk and normal.variant=='normal' and risk.variant=='risk','the '..prefix..' jump has a safe and a risk ramp')
    check(normal.node==node and risk.node==node,'both ramps stand on the same node')
    check(normal.offset*risk.offset<0,'the two ramps are on opposite sides of the road')
    check(risk.offset>0,'the risky ramp is on the driver\'s left (positive plan offset)')
    check(normal.width>risk.width and normal.height<risk.height and normal.impulse<risk.impulse,'the risk ramp is narrower, higher and stronger')
    check(normal.width>=8 and risk.width<=5.5,'the safe ramp is wide, the risky one narrow')
    local grade=math.abs(points[node%#points+1].y-points[node].y)/points[node].length
    check(grade<=.03,'the ramp node is flat ('..string.format('%.1f',grade*100)..' %)')
    for i=1,flat_before do check(math.abs(points[node-i].y-points[node].y)<.3,'the approach to '..prefix..' is flat') end
    local rz,nz=zone(prefix..'_risk_landing'),zone(prefix..'_normal_landing')
    check(rz and nz and rz.quality=='perfect' and nz.quality=='clean' and rz.boost_strength>0 and nz.boost_strength==0,'the risk landing pays a boost, the safe landing does not')
    check(rz.start>nz.start and rz.finish>nz.finish,'the risky ramp lands further ahead than the safe one')
    check(rz.finish<=70 and nz.finish<=70,'both landing strips lie within the descent after the ramp')
    return normal,risk
end
local kick=marks.summit-1
local kick_normal,kick_risk=check_pair('valhalla',kick,3)
check(kick_risk.impulse<10.5 and kick_risk.height<=3.2,'the summit jumps are small, nothing like the Frostfire Leap')
local function jump_trial(r,speed)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    freeze_field(s)
    local node=r.node
    d.next_gate=0
    for i,g in ipairs(track.checkpoints) do if g.node>node-9 then d.next_gate=i; break end end
    d.last_gate=(d.next_gate-2)%#track.checkpoints+1
    local line={}
    for n=node-7,node+22 do local p=points[n]; line[#line+1]={x=p.x+math.cos(p.yaw)*r.offset,z=p.z-math.sin(p.yaw)*r.offset} end
    local q=points[node-7]
    k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,q.y+.28,util.atan2(line[2].x-line[1].x,line[2].z-line[1].z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    local result={jump=0,land=0,landing={},recovery=0,wall=0}
    events.on(s.bus,'jump',function(data) if data.driver_id==1 then result.jump=result.jump+1 end end)
    events.on(s.bus,'land',function(data) if data.driver_id==1 then result.land=result.land+1 end end)
    events.on(s.bus,'recovery',function(data) if data.driver_id==1 then result.recovery=result.recovery+1 end end)
    events.on(s.bus,'wall_contact',function(data) if data.driver_id==1 then result.wall=result.wall+1 end end)
    events.on(s.bus,'jump_landing',function(data) if data.driver_id==1 then result.landing[#result.landing+1]=data.quality end end)
    result.lowest=math.huge
    follow(s,k,line,speed,60*(speed<18 and 12 or 6),function() result.lowest=math.min(result.lowest,k.y); if k.z~=k.z then return 'stop' end end)
    result.after=k
    return result
end
for _,v in ipairs({16,20,24}) do
    local r=jump_trial(kick_normal,v)
    check(r.jump>=1 and r.land>=1 and r.recovery==0 and r.wall==0,'the safe kicker at '..v..' m/s is a clean jump without recovery or wall contact (jump '..r.jump..', recovery '..r.recovery..', wall '..r.wall..')')
end
for _,v in ipairs({21,24,28}) do
    local r=jump_trial(kick_risk,v)
    check(r.jump>=1 and r.recovery==0 and r.wall==0,'the Glacier Shelf Hop at '..v..' m/s is a clean jump ('..r.jump..' jumps, '..r.recovery..' recoveries, '..r.wall..' walls)')
    check(r.landing[1]=='perfect','at '..v..' m/s it lands in the zone that pays ('..tostring(r.landing[1])..')')
end
for _,v in ipairs({12,16}) do                      -- too slow: down onto the floor of the crevasse, set back once, on the road beside it
    local r=jump_trial(kick_risk,v)
    local p=points[marks.summit+1]
    check(r.jump>=1 and r.recovery>=1 and #r.landing==0,'the Glacier Shelf Hop at '..v..' m/s falls short and is recovered ('..r.recovery..' recoveries, landings '..#r.landing..')')
    check(r.lowest<p.y-3,'at '..v..' m/s the kart drops into the crevasse (lowest point '..string.format('%.1f',r.lowest)..' m)')
end

-- Recovery points: every dangerous stretch has a respawn on the road, ahead of the landing strip and in the direction of travel.
local respawns={}
for _,r in ipairs(track.respawns) do respawns[r.kind]=r.node end
local kinds={'high_mid','high_landing','leap_mid','leap_landing','glacier_mid','maw_mid','summit','lake_mid'}
for _,kind in ipairs(kinds) do check(respawns[kind],'the track has a recovery point '..kind) end
check(respawns.leap_landing>marks.leap_exit and respawns.leap_landing<marks.leap_exit+8,'the landing respawn of the Frostfire Leap lies on the road behind the merge')
check(respawns.high_landing>marks.split_exit and respawns.high_landing<marks.split_exit+8,'the High Road landing respawn lies on the road behind the merge')
for _,kind in ipairs(kinds) do
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    local node=respawns[kind]
    local p=points[node]
    d.last_gate,d.next_gate=0,0
    for i,g in ipairs(track.checkpoints) do if g.node<=node then d.last_gate=i end end
    d.next_gate=d.last_gate%#track.checkpoints+1
    local before=d.passed
    k.x,k.z,k.y=p.x+30,p.z+30,-8
    runtime.respawn(s,1)
    local node_after=query.nearest(track,k.x,k.z,k.y)
    local sg=points[node_after]
    check(math.abs(util.angle(k.yaw-sg.yaw))<.6,'the '..kind..' recovery faces the direction of travel')
    check(d.passed==before,'the '..kind..' recovery grants no checkpoint credit')
    check(query.surface(track,k.x,k.z,k.y)=='road','the '..kind..' recovery lands on the road')
end

-- The two fires (Sprint 6 F05-T02): frost on the driver's left, fire on the right. Two pairs of war horns behind the barrier, the banner avenue of the start straight, steady cyan and ember pools beside
-- the road instead of one wide warm light over it at the start gate and the Gates of Valhalla.
do
    local rules=require('game.worlds.metal.frostfire_run.overlay').environment.lighting.rules
    local KIT='assets/processed/metal/'
    local function place(p)
        local near,best=nil,1e9
        for i,q in ipairs(points) do local d=(q.x-p.x)^2+(q.z-p.z)^2; if d<best then near,best=i,d end end
        local a,b=points[near],points[near%#points+1]
        local dx,dz=b.x-a.x,b.z-a.z; local l=math.sqrt(dx*dx+dz*dz)
        return near,((p.x-a.x)*dz-(p.z-a.z)*dx)/l                                          -- + is the driver's left, as in the layout generator
    end
    local horns,pairs_at,banners={frost=0,fire=0},{},{a=0,b=0,c=0}
    for _,item in ipairs(track.landmarks) do
        local kind=(item.asset or ''):match('ff%-horn%-(%a+)%.glb$')
        if kind then
            local near,lateral=place(item.position)
            horns[kind]=horns[kind]+1; pairs_at[near]=(pairs_at[near] or 0)+(kind=='frost' and 1 or 10)
            check(lateral*(kind=='frost' and 1 or -1)>points[near].width/2+track.shoulder+4,kind..' horn at node '..near..' stands on its own side, behind the barrier')
        end
        local cloth=(item.asset or ''):match('ff%-banner%-(%a)%.glb$')
        if cloth and item.id:find('^start_banner') then
            local near,lateral=place(item.position)
            check((cloth=='b')==(lateral>0) and cloth~='c','the avenue at node '..near..' hangs frost on the left and fire on the right'); banners[cloth]=banners[cloth]+1
        end
    end
    check(horns.frost==2 and horns.fire==2,'two pairs of war horns')
    for near,n in pairs(pairs_at) do check(n==11,'a frost horn and a fire horn face each other at node '..near) end
    check(banners.a>=8 and banners.b>=8,'the banner avenue of the start straight')
    check(not rules[KIT..'ff-start-gate.glb'] and not rules[KIT..'ff-valhalla-arch.glb'],'no wide light over the road at the start gate and the Gates of Valhalla')
    for _,name in ipairs({'ff-horn-frost','ff-horn-fire','ff-ember-wave'}) do local r=rules[KIT..name..'.glb']; check(r and not r.music and not r.flicker and r.intensity<=1.4 and r.radius<=20,name..' is a small steady light') end
    local cold,warm=0,0
    for _,pool in ipairs(track.light_pools) do
        if not pool.music then
            local near,lateral=place({x=pool.position[1],z=pool.position[3]})
            local blue=pool.color[3]>pool.color[1]
            if blue then cold=cold+1 else warm=warm+1 end
            check(math.abs(lateral)>points[near].width/2+1,'the pool at node '..near..' lies beside the road')
            check(blue or lateral<0,'no ember pool on the frost side (node '..near..')')
            check(not pool.flicker and pool.intensity<=1.5 and pool.radius<=24,'the pool at node '..near..' is small and steady')
        end
    end
    check(cold==7 and warm==5,'four pairs at the gates, two cold pools before the Maw and one pair at the Twin Dragon Stage ('..cold..'/'..warm..')')
end

-- The Twin Dragon Stage (Sprint 6 F05-T03): one hero setpiece straight ahead of the start straight, beyond any place a kart can reach, turned to the field, standing still, with no warning light behind it in the order.
do
    local overlay,life=require('game.worlds.metal.frostfire_run.overlay').environment,require('game.worlds.metal.frostfire_run.life')
    local stage
    for _,item in ipairs(track.landmarks) do
        if (item.asset or ''):find('ff%-dragon%-stage') then check(not stage,'one stage only'); stage=item end
    end
    check(stage and not stage.collision_boxes and stage.position.y==0,'the stage stands on the snow field without a collider')
    local s,c=math.sin(stage.yaw),math.cos(stage.yaw)
    local k=stage.scale[1]
    for side=-28.1,28.1,5.62 do for _,front in ipairs({-7.2,9.7}) do                       -- the footprint of the module (tests/test_frostfire_emblems.py holds its size)
        local x,z=stage.position.x+(side*c+front*s)*k,stage.position.z+(-side*s+front*c)*k
        for i,q in ipairs(points) do
            local n=points[i%#points+1]
            local dx,dz=n.x-q.x,n.z-q.z; local u=math.max(0,math.min(1,((x-q.x)*dx+(z-q.z)*dz)/(dx*dx+dz*dz)))
            local gap=math.sqrt((x-q.x-dx*u)^2+(z-q.z-dz*u)^2)-q.width/2
            if gap<q.width then check(false,('the stage stands %.1f m from the road at node %d, less than its width'):format(gap,i)) end
        end
    end end
    local a=points[6]; local dx,dz=stage.position.x-a.x,stage.position.z-a.z; local l=math.sqrt(dx*dx+dz*dz)
    check(math.abs(dx/l)<.1 and dz/l>.99,'the stage stands straight ahead of the start straight')
    check(-(dx*s+dz*c)/l>.9,'its front faces the field')
    for _,entry in ipairs(life) do check(not (entry.asset or ''):find('dragon%-stage'),'nothing on the stage moves') end
    for key in pairs(overlay.lighting.rules) do check(not key:find('ff%-dragon%-stage'),'the stage is lit by its two steady pools, not by one light in one colour') end
    local found=0
    for _,pool in ipairs(track.light_pools) do
        if (pool.position[1]-stage.position.x)^2+(pool.position[3]-stage.position.z)^2<900 then
            found=found+1; check(not pool.music and not pool.flicker and pool.priority<=1.3,'a stage light is steady and gives way to the guide lights')
            local right=(pool.position[1]-stage.position.x)*c-(pool.position[3]-stage.position.z)*s
            check((pool.color[3]>pool.color[1])==(right<0),'frost on the left of the stage, ember on the right')
        end
    end
    check(found==2,'two stage lights')
end

-- The audience (Sprint 6 F05-T04): the Thermal Hall in one straight row on the left of the line, lookouts behind stone and glass, a concert crowd at the stage. Frost people on the driver's left, fire people on the
-- right, no neighbour is a twin, nobody stands near lava, falling ice or steam, and nothing of it is a collider.
do
    local life=require('game.worlds.metal.frostfire_run.life')
    local people,stands,count={},{},{}
    for _,e in ipairs(life) do if e.asset:find('^crowd%-ff%-') then people[e.id]=e end end
    for _,item in ipairs(track.landmarks) do
        local name=(item.asset or ''):match('([%w%-]+)%.glb$') or ''
        check(not name:find('^ff%-platform'),'no timber platform with box people is left')
        if name=='ff-hall-a' or name=='ff-hall-b' or name=='ff-lookout' or name=='ff-stand-a' or name=='ff-stand-b' then
            local kind=name:match('^ff%-(%a+)');count[kind]=(count[kind] or 0)+1;stands[#stands+1]={item=item,kind=kind}
            local e=people[item.id..'_people']
            check(e,item.id..' is not empty')
            check(math.abs(e.position[1]-item.position.x)<.01 and math.abs(e.position[2]-item.position.y)<.01 and math.abs(e.position[3]-item.position.z)<.01 and math.abs(e.yaw-item.yaw)<.001,'the people of '..item.id..' stand on it')
            check(not item.collision_boxes,item.id..' needs no collider')
        end
    end
    check(count.hall==8 and count.lookout==3 and count.stand==7,'eight hall segments, three lookouts, seven stations')
    for _,s in ipairs(stands) do
        local p=s.item.position
        if s.kind=='hall' then
            check(math.abs(p.x-26.5)<.01 and math.abs(p.z)>16 and p.z>-65 and p.z<108,s.item.id..' stands in the row and leaves the gate free')
            check(p.x-5.4>=30/2+track.shoulder+2,s.item.id..' stands behind the barrier')
            for _,o in ipairs(stands) do
                if o~=s and o.kind=='hall' and math.abs(o.item.position.z-p.z)<64 then check(people[o.item.id..'_people'].asset~=people[s.item.id..'_people'].asset,s.item.id..' and '..o.item.id..' are no twins') end
            end
        end
    end
    local CAMP={a='frost',c='frost',b='fire',d='fire'}
    local blocks,fans=0,0
    for id,e in pairs(people) do
        blocks=blocks+1
        check(not e.environment_animation,'the people of '..id..' move one by one, not as a block')
        local best,near,side
        for i,q in ipairs(points) do
            local r=points[i%#points+1]
            local d=(q.x-e.position[1])^2+(q.z-e.position[3])^2
            if not best or d<best then best,near=d,i;local dx,dz=r.x-q.x,r.z-q.z;side=(e.position[1]-q.x)*dz-(e.position[3]-q.z)*dx end
        end
        local camp=e.asset:find('hall') and 'frost' or e.asset:find('lookout') and 'fire' or CAMP[e.asset:match('(%a)$')]
        if id:find('^stage_fans') then fans=fans+1
        else check((side>0)==(camp=='frost'),id..' at node '..near..': the '..camp..' camp stands on the wrong side') end
    end
    local terrace
    for _,item in ipairs(track.landmarks) do
        if item.id:find('^plinth') then
            local p,q=people.stage_fans_1.position,people.stage_fans_2.position
            if math.abs(item.position.x-(p[1]+q[1])/2)<3 and math.abs(item.position.z-(p[3]+q[3])/2)<3 then terrace=item end
        end
    end
    check(terrace and math.abs(terrace.scale[2]*22-people.stage_fans_1.position[2])<.02 and people.stage_fans_1.position[2]==people.stage_fans_2.position[2],'the concert crowd stands on its terrace, not in the snow of the slope')
    check(blocks==36 and fans==2,'36 blocks of people, two of them in front of the stage ('..blocks..')')
    local danger=0
    for _,h in ipairs(track.timed_hazards) do
        local q=points[h.node]
        for id,e in pairs(people) do
            local d=math.sqrt((e.position[1]-q.x)^2+(e.position[3]-q.z)^2)
            check(d>((h.cue=='steam' or h.cue=='cinder') and 25 or h.verge and 50 or 60),id..' keeps clear of '..h.id..' ('..string.format('%.0f',d)..' m)')          -- steam and ash (F05-T12) end at the barrier and hit nobody; a practice zone (F05-T11) never reaches the road, the people stand across it
        end
        danger=danger+1
    end
    for _,l in ipairs(track.landmarks) do
        if (l.asset or ''):find('lava%-pool') or (l.asset or ''):find('lavafall') then
            danger=danger+1
            for id,e in pairs(people) do check(math.sqrt((e.position[1]-l.position.x)^2+(e.position[3]-l.position.z)^2)>40,id..' stands at the lava ('..l.id..')') end
        end
    end
    check(danger>=10,'the dangerous places are found ('..danger..')')
end

-- A bot lap: the baseline AI drives the whole circuit on the main route without a recovery, a hazard or a wall run, in a time that fits the design range.
local result=harness.run({world=world,track=track,laps=2,max_time=320})
check(result.finished,'the baseline bot finishes two laps')
check(result.events.recovery==0 and result.events.hazard_hit==0,'the bot needs no recovery ('..result.events.recovery..')')
local flying=harness.flying(result)
check(flying>80 and flying<125,'a flying lap takes 80 to 125 seconds ('..string.format('%.1f',flying)..' s)')
print('FROSTFIRE PASS: '..checks..' sections, levels, High Road, Glacier Cut, Valhalla kickers, recoveries and bot lap assertions; flying lap '..string.format('%.1f',flying)..' s')
return checks
