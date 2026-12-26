-- THUNDERFORGE (track id machine_reign): the layout contract, the two corridor cuts (Anvil Passage, Maintenance Tunnel), THE HAMMER twin ramps, their recoveries and a bot lap.
-- Registry-wide invariants live in tests/tracks.lua; the Broken Bridge has tests/thunderforge_cuts.lua, the pit lane tests/thunderforge_pit.lua and tests/thunderforge_exploit.lua.
-- Pure Lua on the lap harness's analytic ground; the real-engine confirmation is ./tools/defold smoke / lap-probe / cut-probe --track machine_reign.
-- Everything is coupled to the track's named marks and ids, never to node numbers, so a retuned layout moves the assertions with it.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local gimmicks=require 'game.core.track.gimmicks'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.machine_reign.track'
local routes=require 'game.core.track.routes'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track); require('game.core.track.routes').prepare(track); require('game.core.ai.special').prepare(track)
local marks,points=track.marks,track.points
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end
local function ramp(id) for _,r in ipairs(track.ramps) do if r.id==id then return r end end end
local function zone(id) for _,z in ipairs(track.landing_zones) do if z.id==id then return z end end end

-- Sections: the nine stretches in lap order plus the grid, each named, covering the lap once; the audio profile is keyed by the same ids.
local expected={'start','climb','bridge','cliff','forge','drop','hammer','tunnel','thunder','pit'}
check(#track.art_zones==#expected,'ten art zones (nine stretches and the grid)')
for i,id in ipairs(expected) do check(track.art_zones[i].id==id and track.art_zones[i].name~='','section '..id..' is named and in lap order') end
local audio=require 'game.content.audio.worlds.machine_reign'
for _,id in ipairs(expected) do check(audio.zones[id]~=nil,'the ambience profile has a zone for '..id) end
for id in pairs(audio.zones) do
    local found=false
    for _,z in ipairs(expected) do if z==id then found=true end end
    check(found,'the ambience zone '..id..' belongs to a section that exists')
end
check(track.length>=2300 and track.length<=2600,'the lap is about 2.4 km long ('..string.format('%.0f',track.length)..' m)')

-- Vertical layers: ground level at the line, the climb to the plateau, the cliff run to the forge level, the drop, the hammer floor, the descent.
check(math.abs(points[1].y)<.01 and math.abs(points[#points].y)<.01,'the lap starts and ends at ground level')
local function top(a,b) local m=-1; for n=a,b do m=math.max(m,points[n].y) end; return m end
local function bottom(a,b) local m=1e9; for n=a,b do m=math.min(m,points[n].y) end; return m end
local function zone_nodes(id) for _,z in ipairs(track.art_zones) do if z.id==id then return z.nodes[1],z.nodes[2] end end end
local a,b=zone_nodes('start'); check(top(a,b)<=.3,'the start straight is flat')
a,b=zone_nodes('climb'); check(top(a,b)>=20 and top(a,b)<=23,'the lightning climb gains about 22 m ('..string.format('%.1f',top(a,b))..')')
a,b=zone_nodes('cliff'); check(top(a,b)>=29 and top(a,b)<=30.5,'the cliff run reaches the forge level')
a,b=zone_nodes('forge'); check(top(a,b)-bottom(a,b)<.01 and top(a,b)>=29,'the forge is one flat level, the highest of the lap')
a,b=zone_nodes('drop'); check(top(a,b)>=29 and bottom(a,b)<=13,'the forge drop loses about 18 m ('..string.format('%.1f..%.1f',bottom(a,b),top(a,b))..')')
a,b=zone_nodes('hammer'); check(top(a,b)-bottom(a,b)<.01 and bottom(a,b)>=11 and top(a,b)<=13,'the hammer floor is one flat level')
a,b=zone_nodes('tunnel'); check(top(a,b)-bottom(a,b)<.01,'the tunnel level is flat (a ground corridor needs it)')
a,b=zone_nodes('thunder'); check(top(a,b)>=11 and bottom(a,b)<=1,'thunder run descends to ground level')
local steepest=0
for n=1,#points do
    local q=points[n%#points+1]
    steepest=math.max(steepest,math.abs(q.y-points[n].y)/math.max(.1,math.sqrt((q.x-points[n].x)^2+(q.z-points[n].z)^2)))
end
check(steepest<=.12,'no grade above 12 % ('..string.format('%.1f',steepest*100)..' %)')
check(steepest>=.06,'the climb and the drop are steep enough to be felt ('..string.format('%.1f',steepest*100)..' %)')
check(points[marks.last_corner].y<.01 and points[track.pitlane.entry_node].y<.01,'the final run is down at ground level before the pit lane leaves it')
local lowest,highest=1e9,-1e9
for n=1,#points do lowest=math.min(lowest,points[n].y); highest=math.max(highest,points[n].y) end
check(highest-lowest>=28,'the lap has about 30 m of total height ('..string.format('%.1f',highest-lowest)..')')

-- THE TWO GROUND CORRIDORS: Anvil Passage (id furnace_cut, the furnace hall) and Maintenance Tunnel (the switchback): narrow, flat, between the same two mandatory gates, clearly shorter than the loop.
local function check_corridor(id,name,max_alt,min_alt,max_width,gain_min,gain_max)
    local r=route(id)
    check(r and r.kind=='corridor' and r.wall_penalty~=nil,name..' is a walled corridor with a wall penalty')
    check(r.width<=max_width and r.width<points[r.node].width*.5,name..' is much narrower than the loop')
    for _,g in ipairs(track.checkpoints) do check(not (r.node<g.node and g.node<r.exit_node),'no mandatory gate lies inside the '..name) end
    local main,alt=0,0
    for n=r.node,r.exit_node-1 do main=main+points[n].length end
    for i=1,#r.points-1 do alt=alt+math.sqrt((r.points[i+1].x-r.points[i].x)^2+(r.points[i+1].z-r.points[i].z)^2) end
    check(alt<main*max_alt and alt>main*min_alt,name..' is a real but not absurd shortcut ('..string.format('%.0f vs %.0f',alt,main)..' m)')
    check(r.ai_info and r.ai_info.gain>=gain_min and r.ai_info.gain<=gain_max,'the expected time gain of the '..name..' is about one to two seconds ('..string.format('%.2f',r.ai_info.gain)..' s)')
    for _,p in ipairs(r.points) do check(math.abs(p.y-points[r.node].y)<.01,'the '..name..' stays at the level of the road') end
    return r
end
local furnace=check_corridor('furnace_cut','Anvil Passage',.9,.5,6.0,.8,3)
local tunnel=check_corridor('maintenance_cut','Maintenance Tunnel',.9,.5,6.0,.8,3)
check(tunnel.width<furnace.width,'the Maintenance Tunnel is the narrower cut')
-- Sprint 6 T04-T05, ANVIL PASSAGE: it was a free bonus (kinks of 2 m in a 6.2 m lane, a wall counted from 6.5 m/s; 512 of 512 AI entries and every gamepad run at 14 to 25 m/s came through). It runs straight at
-- a giant anvil now, bends once by 47 degrees to the driver's left in front of it and comes back in a long right-hander: a bend to brake for, a straight before the merge.
do
    check(furnace.name=='ANVIL PASSAGE' and furnace.label=='ANVIL PASSAGE','the route furnace_cut shows the name ANVIL PASSAGE (the id stays)')
    check(furnace.wall_penalty.min_severity<=5.5 and furnace.wall_penalty.speed_factor<=.25,'a wall hit from 5.5 m/s (it was 6.5) forfeits the cut and takes most of the speed')
    check((furnace.ai_line_mistakes or 0)>0,'the AI line slips reach the passage')
    check(furnace.exit_strength>=11 and furnace.exit_duration>=1.5 and furnace.exit_strength<=13,'only a clean run earns the exit boost, it is the main part of the reward and stronger than the pad behind the merge ('..furnace.exit_strength..' m/s for '..furnace.exit_duration..' s)')
    local fp=furnace.points
    local head,len={},{}
    for i=1,#fp-1 do head[i]=util.atan2(fp[i+1].x-fp[i].x,fp[i+1].z-fp[i].z); len[i]=math.sqrt((fp[i+1].x-fp[i].x)^2+(fp[i+1].z-fp[i].z)^2) end
    local function wrap(a) return math.deg(util.atan2(math.sin(a),math.cos(a))) end
    local A,B=points[marks.furnace_entry],points[marks.furnace_exit]           -- the hall stands on this line; the lane leaves it at the merge (T04-T15)
    local chord=util.atan2(B.x-A.x,B.z-A.z)
    local sight,bend,worst=0,0,0
    for i=1,#head do if math.abs(wrap(head[i]-chord))<1 then sight=sight+len[i] else break end end
    for i=1,#head do bend=math.max(bend,wrap(head[i]-chord)) end                           -- plan-right of the chord = the driver's left
    for i=1,#head-1 do worst=math.max(worst,math.abs(wrap(head[i+1]-head[i]))) end
    check(sight>=32 and sight<=45,string.format('a straight approach of %.0f m: long enough to brake, and every kart has to',sight))
    check(bend>=42 and bend<=50,string.format('one tight bend to the left (%.0f degrees)',bend))
    check(worst<=25,string.format('no more than 25 degrees between two legs: 95 %% of the AI entries failed on a plain 51 degree kink (%.1f)',worst))
    -- (how it comes back to the road: the block about the rejoins below; until T04-T15 the lane ran 19 m straight into the middle of the road)
    -- the bend with the sign is the hard one: the legs are equally long, so the angle between two of them says how tight an arc is (with 11 m radius, 32 degrees, every engine run that braked for the bend
    -- crashed in the right-hander behind it, which no board announces)
    local left,right=0,0
    for i=1,#head-1 do local t=wrap(head[i+1]-head[i]); left=math.max(left,t); right=math.max(right,-t) end
    check(left>=20 and right<=20,string.format('the right-hander behind the signed bend is the easier one (%.0f and %.0f degrees between two legs)',right,left))
    check(furnace.brake_for and furnace.brake_for[3]<=18 and furnace.brake_for[2]<=#fp,'the calibration driver knows the bend')
    -- the anvil stands on the inside of the bend with air to the walls (0.6 m thick), the channel walls outside, and no panel of the hall reaches into the lane (one stood 1.2 m inside)
    local function lane(x,z)
        local best=math.huge
        for i=1,#fp-1 do
            local dx,dz=fp[i+1].x-fp[i].x,fp[i+1].z-fp[i].z
            local u=util.clamp(((x-fp[i].x)*dx+(z-fp[i].z)*dz)/(dx*dx+dz*dz),0,1)
            best=math.min(best,math.sqrt((x-fp[i].x-dx*u)^2+(z-fp[i].z-dz*u)^2))
        end
        return best-furnace.width/2
    end
    local anvil,walls
    walls=0
    for _,l in ipairs(track.landmarks) do
        local name=l.asset:match('([^/]+)%.glb$')
        local x,z,c,s=l.position.x,l.position.z,math.cos(l.yaw or 0),math.sin(l.yaw or 0)
        local half=name=='tf-anvil-wall' and {4.6,.35} or name=='tf-forge-wall-a' and {.9,6.1} or name=='tf-anvil' and {4.05,3.85} or nil
        if half then
            local near=math.huge
            for a=-1,1,.25 do for b=-1,1,.25 do near=math.min(near,lane(x+half[1]*a*c+half[2]*b*s,z-half[1]*a*s+half[2]*b*c)) end end
            check(near>=.75,string.format('%s keeps clear of the walls of the Anvil Passage (%.1f m from the lane)',l.id,near))
            if name=='tf-anvil' then anvil=l; check(math.abs(wrap(l.yaw-chord-math.pi))<1,'the anvil faces the driver, its arrows point into the bend') end
            if name=='tf-anvil-wall' then walls=walls+1 end
        end
    end
    check(anvil and walls==4,'the anvil and four channel walls stand at the passage')
    -- the floor is drawn in straight pieces: a plate closes the wedge on the outside of every corner that is not yet on the road (the lava 30 m below shone through)
    for i=2,#fp-3 do          -- the last corner lies on the road
        local turn=wrap(head[i]-head[i-1])
        if math.abs(turn)>3 then
            local plate
            for _,l in ipairs(track.landmarks) do if l.asset:find('tf-lane-joint',1,true) and math.abs(l.position.x-fp[i].x)+math.abs(l.position.z-fp[i].z)<.1 then plate=l end end
            check(plate and math.abs(wrap(plate.yaw-(head[i-1]+math.rad(turn)/2)+math.pi/2*(turn>0 and 1 or -1)))<1,'a plate closes the outside of corner '..i..' of the Anvil Passage')
        end
    end
end
local env=harness.environment(track)
local function freeze_field(s) for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end end
local function follow(s,k,line,speed,ticks,on_tick,late)          -- `late`: the steering arrives that many frames late, as from a hand on the pad
    local queue={}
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
        queue[tick]=steer; steer=queue[math.max(1,tick-(late or 0))]
        runtime.step(s,{throttle=k.speed<speed and 1 or 0,brake=k.speed>speed+2 and .35 or 0,steer=steer,drift=false,jump=false},1/60,false)
        harness.clamp_walls(track,k,s)
        harness.clamp_corridor(s,k)
        if on_tick and on_tick(tick)=='stop' then break end
    end
end
local function cut_trial(r,speed,lateral,late,wide)          -- `wide`: metres to the driver's right at the last two points, where the lane already lies on the road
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
    if wide then
        local a,b=r.points[1],r.points[#r.points]
        local yaw=util.atan2(b.x-a.x,b.z-a.z)
        for i=#line-1,#line do line[i].x,line[i].z=line[i].x-math.cos(yaw)*wide,line[i].z+math.sin(yaw)*wide end
    end
    table.insert(line,1,{x=p0.x-math.sin(yaw0)*40,z=p0.z-math.cos(yaw0)*40})
    follow(s,k,line,speed,60*14,function() if result.complete>0 or result.failed>0 then return 'stop' end end,late)       -- the harness has no corridor walls after a failure, the engine has
    result.passed_after,result.next_gate_after=d.passed,d.next_gate
    return result
end
for _,case in ipairs({{furnace,'Anvil Passage',{14,16,18}},{tunnel,'Maintenance Tunnel',{14,18,22,26}}}) do
    local r=case[1]
    for _,v in ipairs(case[3]) do
        local t=cut_trial(r,v)
        check(t.enter==1 and t.complete==1 and t.failed==0 and t.recovery==0,'at '..v..' m/s a clean line through the '..case[2]..' enters and completes the cut once (enter '..t.enter..', complete '..t.complete..', failed '..t.failed..', recovery '..t.recovery..')')
        check(t.passed_after==t.passed and t.next_gate_after==t.next_gate,'the '..case[2]..' grants no checkpoint credit at '..v..' m/s')
    end
    -- the risk of the Anvil Passage: who does not brake for the bend enters, hits the wall and gets nothing, and is still on the track without a recovery
    -- (steering 4 frames late: with it this pilot matches the gamepad runs in the engine; a pilot without any delay scrapes through at some speeds)
    for _,v in ipairs(r==furnace and {22,25} or {}) do
        local t=cut_trial(r,v,0,4)
        check(t.enter==1 and t.complete==0 and t.failed==1 and t.recovery==0,'at '..v..' m/s without braking the '..case[2]..' is lost on the wall (enter '..t.enter..', complete '..t.complete..', failed '..t.failed..', recovery '..t.recovery..')')
        check(t.passed_after==t.passed and t.next_gate_after==t.next_gate,'a lost '..case[2]..' grants no checkpoint credit at '..v..' m/s')
    end
    -- The walls end 20 m before the merge, there the lane is open road: who has driven the bend and runs wide keeps the cut (`exit_width`), who leaves the lane earlier does not exist (walls).
    if r==furnace then
        for _,wide in ipairs({3.5,5.5,-3,-5}) do
            local t=cut_trial(r,16,0,4,wide)
            check(t.enter==1 and t.complete==1 and t.failed==0,'running '..wide..' m wide on the open road behind the walls keeps the Anvil Passage (complete '..t.complete..', failed '..t.failed..')')
        end
        local function at(i,right) local a,b=r.points[i],r.points[i+1]; local yaw=util.atan2(b.x-a.x,b.z-a.z); local x,z=(a.x+b.x)/2,(a.z+b.z)/2          -- beside the middle of leg i
            return {x=x-math.cos(yaw)*right,z=z+math.sin(yaw)*right,y=a.y,grounded=true} end
        for _,side in ipairs({-1,1}) do check(r.exit_width<=14 and routes.on_deck(r,at(#r.points-1,6*side)) and not routes.on_deck(r,at(#r.points-1,8*side)) and not routes.on_deck(r,at(2,4*side)),'only the end of the lane is wide') end
    end
    -- The loop shares the first metres of the cut's flared mouth: a kart that only drives the loop never enters, fails or completes the cut; its entry counts at the confirm gate.
    check(r.confirm_gate==3,'the '..case[2]..' confirms its entry at the third route gate')
    local function loop_run(lane,speed)
        local s=runtime.new(world,track,env)
        manager.start(s.race); manager.step(s.race,3.1)
        local k,d=s.karts[1],s.race.drivers[1]
        freeze_field(s)
        d.next_gate=r.entry_gate; d.last_gate=r.entry_gate-1; d.passed=r.entry_gate-2
        local line={}
        for node=r.node-6,r.exit_node+3 do local q=points[node]; line[#line+1]={x=q.x+math.cos(q.yaw)*lane,z=q.z-math.sin(q.yaw)*lane} end
        k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,points[r.node-6].y+.28,math.atan(line[2].x-line[1].x,line[2].z-line[1].z)
        k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
        local out={enter=0,failed=0,complete=0,passed=d.passed}
        for name,key in pairs({special_route_enter='enter',special_route_failed='failed',special_route_complete='complete'}) do
            events.on(s.bus,name,function(data) if data.driver_id==1 then out[key]=out[key]+1 end end)
        end
        follow(s,k,line,speed,60*20,nil)
        out.passed_after=d.passed
        return out
    end
    for _,lane in ipairs({-5,-3,0,3,5}) do
        local out=loop_run(lane,19)
        check(out.enter==0 and out.failed==0 and out.complete==0,'a kart on the loop (lane '..lane..' m) never enters, fails or completes the '..case[2]..' (enter '..out.enter..', failed '..out.failed..')')
        check(out.passed_after>out.passed,'the loop of the '..case[2]..' (lane '..lane..' m) credits the gate after the cut')
    end
end

-- Where the two corridors rejoin (Sprint 6 T04-T15): both come back on the outside of a bend, where the road karts run wide. They end on the outer lane, parallel to the road, never in the middle; .4 m inside the edge of the asphalt, where the lane is painted and not laid out in plates with kerbs (circuit_masonry.route_pieces).
for _,r in ipairs({furnace,tunnel}) do
    local rp,exit=r.points,points[r.exit_node]; local last,before=rp[#rp],rp[#rp-1]
    local next_,prev=points[r.exit_node+1],points[r.exit_node-1]; local road=util.atan2(next_.x-prev.x,next_.z-prev.z)
    local function beside(p,n) local q=points[n]; local y=util.atan2(points[n+1].x-points[n-1].x,points[n+1].z-points[n-1].z); return (p.x-q.x)*math.cos(y)-(p.z-q.z)*math.sin(y) end
    local lane,turn=beside(last,r.exit_node),math.abs(math.deg(util.angle(util.atan2(last.x-before.x,last.z-before.z)-road)))
    check(r.exit_node==marks[(r==furnace and 'furnace' or 'tunnel')..'_exit']-1 and math.abs(lane-r.end_lane)<.05,r.id..' ends beside node '..r.exit_node..' in the lane it declares')
    check(lane>=3.6 and lane+r.width/2+.4<=exit.width/2 and beside(before,r.exit_node-1)>=lane,string.format('%s rejoins on the outer lane, wholly on the asphalt (%.1f m beside the middle of %.0f m)',r.id,lane,exit.width))
    check(turn<=8,string.format('%s rejoins parallel to the road (%.0f degrees)',r.id,turn))
end

-- THE HAMMER: twin ramps on the long flat run: a wide safe ramp, a narrow high one with a perfect-landing strip (the risky one is the left one on the driver's side).
local function check_pair(prefix,node_mark,flat_before)
    local normal,risk=ramp(prefix..'_normal'),ramp(prefix..'_risk')
    check(normal and risk and normal.variant=='normal' and risk.variant=='risk','the '..prefix..' jump has a safe and a risk ramp')
    check(normal.node==marks[node_mark] and risk.node==marks[node_mark],'both ramps stand on the '..node_mark..' node')
    check(normal.offset*risk.offset<0,'the two ramps are on opposite sides of the road')
    check(risk.offset>0,'the risky ramp is on the driver\'s left (positive plan offset)')
    check(normal.width>risk.width and normal.height<risk.height and normal.impulse<risk.impulse,'the risk ramp is narrower, higher and stronger')
    check(normal.width>=8 and risk.width<=5.5,'the safe ramp is wide, the risky one narrow')
    local grade=math.abs(points[marks[node_mark]%#points+1].y-points[marks[node_mark]].y)/points[marks[node_mark]].length
    check(grade<=.03,'the ramp node is flat ('..string.format('%.1f',grade*100)..' %)')
    for i=1,flat_before do check(math.abs(points[marks[node_mark]-i].y-points[marks[node_mark]].y)<.3,'the approach to '..prefix..' is flat') end
    local rz,nz=zone(prefix..'_risk_landing'),zone(prefix..'_normal_landing')
    check(rz and nz and rz.quality=='perfect' and nz.quality=='clean' and rz.boost_strength>0 and nz.boost_strength==0,'the risk landing pays a boost, the safe landing does not')
    check(rz.start>nz.start and rz.finish>nz.finish,'the risky ramp lands further ahead than the safe one')
    check(rz.finish<=70 and nz.finish<=70,'both landing strips lie within the straight after the ramp')
    local length=0
    for n=marks[node_mark],marks[node_mark]+10 do length=length+points[n].length end
    check(length>=60,'the road after the ramp is long enough to land on ('..string.format('%.0f',length)..' m)')
    return normal,risk
end
local hammer_normal,hammer_risk=check_pair('hammer','hammer_ramp',3)
check(hammer_risk.impulse>=10.8 and hammer_risk.height>=4.2,'the Hammer is the biggest jump of the lap')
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
    for n=node-9,node+22 do local p=points[n]; line[#line+1]={x=p.x+math.cos(p.yaw)*r.offset,z=p.z-math.sin(p.yaw)*r.offset} end
    local q=points[node-9]
    k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,q.y+.28,util.atan2(line[2].x-line[1].x,line[2].z-line[1].z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    local result={jump=0,land=0,landing={},recovery=0,wall=0}
    events.on(s.bus,'jump',function(data) if data.driver_id==1 then result.jump=result.jump+1 end end)
    events.on(s.bus,'land',function(data) if data.driver_id==1 then result.land=result.land+1 end end)
    events.on(s.bus,'recovery',function(data) if data.driver_id==1 then result.recovery=result.recovery+1 end end)
    events.on(s.bus,'wall_contact',function(data) if data.driver_id==1 then result.wall=result.wall+1 end end)
    events.on(s.bus,'jump_landing',function(data) if data.driver_id==1 then result.landing[#result.landing+1]=data.quality end end)
    follow(s,k,line,speed,60*7,function() if k.z~=k.z then return 'stop' end end)
    result.after=k
    return result
end
for _,v in ipairs({16,20,24}) do
    local r=jump_trial(hammer_normal,v)
    check(r.jump>=1 and r.land>=1 and r.recovery==0 and r.wall==0,'the safe hammer ramp at '..v..' m/s is a clean jump without recovery or wall contact (jump '..r.jump..', recovery '..r.recovery..', wall '..r.wall..')')
end
for _,v in ipairs({22,26}) do
    local r=jump_trial(hammer_risk,v)
    check(r.jump>=1 and r.recovery==0 and r.wall==0,'the risk hammer ramp at '..v..' m/s is a clean jump ('..r.jump..' jumps, '..r.recovery..' recoveries)')
end
local slow=jump_trial(hammer_risk,14)
check(slow.recovery==0,'a slow kart on the risk hammer ramp lands on the road below, it never falls ('..slow.recovery..' recoveries)')

-- Recovery points: every dangerous stretch has a respawn on the road, ahead of the landing strip and in the direction of travel.
local respawns={}
for _,r in ipairs(track.respawns) do respawns[r.kind]=r.node end
local kinds={'bridge_landing','bridge_mid','cliff_mid','forge_top','furnace_mid','drop_top','hammer_landing','tunnel_mid'}
for _,kind in ipairs(kinds) do check(respawns[kind],'the track has a recovery point '..kind) end
check(respawns.hammer_landing>marks.hammer_ramp and respawns.hammer_landing<marks.hammer_ramp+14,'the Hammer landing respawn lies behind the ramp, inside the landing run')
check(respawns.bridge_landing>marks.bridge_exit and respawns.bridge_landing<marks.bridge_exit+8,'the Broken Bridge landing respawn lies on the road behind the merge')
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

-- The hazards (machine_reign_hazards.py): three Thunder Coils (H1, T04-T09: two on the Lightning Climb, one on Thunder Run; tests/thunderforge_coils.lua), two rockfalls on the Cliff Run, two Steam Vents in the Forge (H2, T04-T10: a slick edge, not a hit; tests/thunderforge_steam.lua) and the pair of hammers before the left U-turn of
-- The Hammer; and the wind of the Stormwalk Connector (T04-T06), which stands on the deck of a shortcut and is proved by tests/thunderforge_stormwalk.lua. two Hammer Sweepers in the S of the Forge Drop (H3, T04-T11: tests/thunderforge_sweepers.lua). Six spots on the road, none of them on a shortcut, on a gate or within two nodes of a respawn, each cycle a whole number of beats of the 120 BPM music, each warning at least a second ahead,
-- and every one leaves the road at least 4.4 m free at all times (the fairness gate of tools/validation/expanded.py asserts the same on the data).
do
    local hazards,kinds,sections={},{},{}
    local hz=track.timed_hazards
    check(#hz==12,'eleven hazards at six spots of the road and one wind on a shortcut, not a trap course ('..#hz..')')
    for _,h in ipairs(hz) do kinds[h.kind]=(kinds[h.kind] or 0)+1 end
    check(kinds.burst==3 and kinds.press==4 and kinds.grate==3 and kinds.sweep==2,'three coils (burst), two rockfalls and two hammers (press), two steam vents and the wind (grate), two Hammer Sweepers (sweep)')
    local bpm=require('game.worlds.metal.machine_reign.overlay').music.bpm       -- the music of this track (the shared Metal world runs at 148)
    check(bpm==120,'the Industrial Metal of Thunderforge runs at 120 BPM')
    local beat=60/bpm
    for _,h in ipairs(hz) do
        local cycles=h.period/beat
        check(math.abs(cycles-math.floor(cycles+.5))<.02,h.id..' cycles on the beat grid ('..string.format('%.2f',cycles)..' beats)')
        check(((h.offset or 0)/beat)%1<.02 or ((h.offset or 0)/beat)%1>.98,h.id..' starts on a beat')
        check(h.telegraph>=1.0,h.id..' warns at least one second ahead')
        if not h.route then          -- the wind has no place on the road
        for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=2,h.id..' is not on a gate') end
        for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=2,h.id..' has no respawn in its footprint') end
        for _,r in ipairs(track.shortcuts) do
            local inside=h.node>=r.node-1 and h.node<=r.exit_node+1
            -- the steam vents stand on the loop of the Anvil Passage (the road the cut bypasses), nowhere else is a hazard inside the window of a shortcut
            check(not inside or (r.id=='furnace_cut' and h.id:sub(1,5)=='steam'),h.id..' is not inside the window of '..r.id)
        end
        local width=points[h.node].width or track.width
        local wall=width/2+(points[h.node].shoulder or track.shoulder)-.25
        check(width-math.max(0,h.reach-(wall-width/2))>=4.4,h.id..' leaves at least 4.4 m of road free')
        for _,zone in ipairs(track.art_zones) do if zone.nodes[1]<=h.node and h.node<=zone.nodes[2] then sections[h.id]=zone.id end end
        end
    end
    check(sections.arc_climb=='climb' and sections.arc_climb_2=='climb' and sections.arc_run=='thunder' and sections.rockfall_1=='cliff' and sections.rockfall_2=='cliff','the coils are on the climb and on Thunder Run and the rocks fall on the Cliff Run')
    check(sections.steam_vent_1=='forge' and sections.steam_vent_2=='forge' and sections.hammer_1=='hammer' and sections.hammer_2=='hammer','the steam is in the Forge and the hammers are in The Hammer')
    check(sections.hammer_sweeper_1=='drop' and sections.hammer_sweeper_2=='hammer','the Hammer Sweepers stand in the S of the Forge Drop and in the long bend behind it')
    -- a burst never stops a kart: it is not solid, costs a speed factor and kicks sideways by at most 6 m/s
    for _,h in ipairs(hz) do
        if h.kind=='burst' then check(h.penalty and h.penalty>=.7 and h.penalty<1 and (h.push or 0)<=6,h.id..' only costs speed and a sideways kick') end
        check(not (h.kind=='burst' and h.solid),h.id..' is not solid')
    end
    -- the pair of hammers closes the road only from opposite sides and half a cycle apart: both are down together for at most a moment
    local a,b
    for _,h in ipairs(hz) do if h.id=='hammer_1' then a=h elseif h.id=='hammer_2' then b=h end end
    check(a.side==-b.side and math.abs(a.node-b.node)<=1,'the hammers are a pair on opposite sides')
    local together=0
    for i=0,399 do local t=a.period*i/400; if gimmicks.extent(a,t)>0 and gimmicks.extent(b,t)>0 then together=together+1 end end
    check(together/400<.12,'the two hammers are down together at most 12 percent of the cycle ('..together/400 ..')')
end

-- The steel ramps have solid cheeks inside the plank edges (palette.masonry = steel): a driver that does not take a ramp is moved to the free strip beside the planks (nav.ramp_lane).
do
    local nav=require 'game.core.ai.navigation'
    check(track.palette and track.palette.masonry=='steel','Thunderforge is a steel masonry track (its ramps have cheeks)')
    local a,b=ramp('hammer_normal'),ramp('hammer_risk')
    local function blocked(lane,margin)
        for _,r in ipairs({a,b}) do if lane>r.offset-r.width/2-margin and lane<r.offset+r.width/2+margin then return true end end
        return false
    end
    for _,before in ipairs({0,1,2,4}) do                      -- nodes before the ramp centre (10-11 m each on this straight): fully corrected for the last 20 m, blended before
        for lane=-9,9,.5 do
            local moved=nav.ramp_lane(track,a.node-before,lane)
            if before<=1 then check(not blocked(moved,.85+.2) or math.abs(lane)>track.points[a.node].width/2,'hammer: lane '..lane..' becomes '..string.format('%.2f',moved)..', clear of both planks') end
        end
    end
    check(nav.ramp_lane(track,a.node-40,-1.3)==-1.3,'far from the Hammer ramps the lane is untouched')
end

-- The light axes (Sprint 6 T04-T02): gold hammer left and storm-blue shield right, in pairs behind the barrier; steady lights, and a forge glow that leaves the lines readable on a wet road.
do
    local rules=world.environment.lighting.rules
    if not rules['assets/processed/metal/tf-axis-hammer.glb'] then rules=require('game.worlds.metal.machine_reign.overlay').environment.lighting.rules end
    local function rule(name) return rules['assets/processed/metal/'..name..'.glb'] end
    local pairs_at,masts={},0
    for _,item in ipairs(track.landmarks) do
        local kind=(item.asset or ''):match('tf%-axis%-(%a+)%.glb$')
        if kind then
            masts=masts+1
            local near,best=nil,1e9
            for i,p in ipairs(points) do local d=(p.x-item.position.x)^2+(p.z-item.position.z)^2; if d<best then near,best=i,d end end
            local a,b=points[near],points[near%#points+1]
            local dx,dz=b.x-a.x,b.z-a.z; local l=math.sqrt(dx*dx+dz*dz)
            local lateral=((item.position.x-a.x)*dz-(item.position.z-a.z)*dx)/l            -- + is the driver's left, as in the layout generator
            check(lateral*(kind=='hammer' and 1 or -1)>a.width/2+track.shoulder+1.5,kind..' mast at node '..near..' stands on its own side, behind the barrier')
            local key=math.floor(item.position.z+.5); pairs_at[key]=(pairs_at[key] or 0)+(kind=='hammer' and 1 or 10)
        end
    end
    check(masts==8,'four pairs of masts')
    for z,n in pairs(pairs_at) do check(n==11,'one hammer and one shield face each other at z '..z) end
    for _,name in ipairs({'tf-axis-hammer','tf-axis-shield'}) do local r=rule(name); check(r and not r.music and not r.flicker,name..' is a steady light') end
    for _,name in ipairs({'tf-forge-portal','tf-crucible','tf-cut-gate','tf-anvil','tf-forge-rib','tf-axis-hammer','tf-axis-shield'}) do check(rule(name).intensity<=1.4,name..' throws no glare over the lines') end
end

-- The Forge Stage (Sprint 6 T04-T03): one hammer stage straight ahead of the Forge Drop with two shield arches and two storm coils, at least a road width from every road, steady light, nothing that moves.
do
    local rules=world.environment.lighting.rules
    if not rules['assets/processed/metal/tf-forge-stage.glb'] then rules=require('game.worlds.metal.machine_reign.overlay').environment.lighting.rules end
    local half={['tf-forge-stage']=28,['tf-storm-coil']=5.7,['tf-shield-arch']=9.8}      -- half the diagonal of the footprint at the scale of the group (1.2)
    local count,stage={},nil
    for _,item in ipairs(track.landmarks) do
        local name=(item.asset or ''):match('([%w%-]+)%.glb$')
        if half[name] then
            count[name]=(count[name] or 0)+1
            if name=='tf-forge-stage' then stage=item end
            check(math.abs(item.scale[1]-1.2)<1e-6,name..' has the scale of the group')
            local gap,width=1e9,0
            for i,p in ipairs(points) do
                local q=points[i%#points+1]
                local dx,dz=q.x-p.x,q.z-p.z
                local u=math.max(0,math.min(1,((item.position.x-p.x)*dx+(item.position.z-p.z)*dz)/(dx*dx+dz*dz)))
                local d=math.sqrt((item.position.x-p.x-dx*u)^2+(item.position.z-p.z-dz*u)^2)-p.width/2-half[name]
                if d<gap then gap,width=d,p.width end
            end
            check(gap>=width,name..' stands a road width beyond the edge of the road ('..string.format('%.1f',gap)..' m, road '..width..' m)')
            check(not item.collision_boxes,name..' needs no collider out there')
        end
    end
    check(count['tf-forge-stage']==1 and count['tf-storm-coil']==2 and count['tf-shield-arch']==2,'one stage, two coils, two arches')
    for node=track.marks.drop_start+9,track.marks.drop_start+18 do                          -- the descent: the stage is ahead, its front turned to the driver
        local p,q=points[node],points[node+1]
        local ahead=math.atan2(q.x-p.x,q.z-p.z); local to=math.atan2(stage.position.x-p.x,stage.position.z-p.z)
        local off=math.abs((to-ahead+math.pi)%(2*math.pi)-math.pi)
        check(off<math.rad(25),'node '..node..' looks at the stage ('..string.format('%.0f',math.deg(off))..' degrees off)')
        local front=math.abs((to+math.pi-stage.yaw+math.pi)%(2*math.pi)-math.pi)
        check(front<math.rad(35),'node '..node..' sees the front of the stage ('..string.format('%.0f',math.deg(front))..' degrees)')
    end
    local portal
    for _,item in ipairs(track.landmarks) do if (item.asset or ''):match('tf%-tunnel%-portal%.glb$') then portal=item end end
    for node=track.marks.drop_start+2,track.marks.drop_start+24 do                          -- across the valley the tunnel portal stays in view past the coils (half a coil is 4.9 m, the chase camera 11 m behind the kart)
        local p,q=points[node],points[node+1]
        local l=math.sqrt((q.x-p.x)^2+(q.z-p.z)^2); local ex,ez=p.x-11*(q.x-p.x)/l,p.z-11*(q.z-p.z)/l
        for _,item in ipairs(track.landmarks) do
            if (item.asset or ''):match('tf%-storm%-coil%.glb$') then
                local dx,dz=portal.position.x-ex,portal.position.z-ez
                local u=((item.position.x-ex)*dx+(item.position.z-ez)*dz)/(dx*dx+dz*dz)
                local side=math.abs((item.position.x-ex)*dz-(item.position.z-ez)*dx)/math.sqrt(dx*dx+dz*dz)
                check(u<0 or u>1 or side>4.9,'node '..node..': '..item.id..' leaves the tunnel portal free ('..string.format('%.1f',side)..' m beside the sight line)')
            end
        end
    end
    for _,name in ipairs({'tf-forge-stage','tf-storm-coil'}) do
        local r=rules['assets/processed/metal/'..name..'.glb']
        check(r and not r.music and not r.flicker and r.intensity<=1.4,name..' is a steady light without glare')
        check(r.priority<=(name=='tf-forge-stage' and 1.3 or .7),name..' takes no light slot from the beacons')
    end
    for _,entry in ipairs(require('game.worlds.metal.machine_reign.life')) do
        check(not half[tostring(entry.asset):match('([%w%-]+)%.glb$') or tostring(entry.asset)],'no part of the stage is a life entry')
    end
end

-- The audience (Sprint 6 T04-T04): a filled main grandstand of seven segments on the left of the line, the panorama gallery outside the bend of the plateau, fans on both platforms at the stage.
-- Every block of people belongs to a stand, no neighbour is its twin, all of them are behind the barrier and far from steam, arc, rock fall and hammer, and nothing of it is a collider.
do
    local people,stands={},{}
    for _,e in ipairs(require('game.worlds.metal.machine_reign.life')) do if e.asset:find('^crowd%-tf%-') then people[e.id]=e end end
    local count={}
    for _,item in ipairs(track.landmarks) do
        local kind=item.id:match('^(main_stand)_%d+$') or item.id:match('^(panorama_gallery)_%d+$') or item.id:match('^(shield_arch)_%d+$')
        if kind then
            count[kind]=(count[kind] or 0)+1;stands[#stands+1]={item=item,kind=kind}
            local e=people[item.id..'_people']
            check(e,item.id..' is not empty')
            check(math.abs(e.position[1]-item.position.x)<.01 and math.abs(e.position[3]-item.position.z)<.01 and math.abs(e.yaw-item.yaw)<.001,'the people of '..item.id..' stand on it')
            check(math.abs(e.position[2]-(item.position.y+(kind=='shield_arch' and 9.6 or 0)))<.01,'the people of '..item.id..' stand on its deck, not in it')
            check(not item.collision_boxes,item.id..' needs no collider')
            check(not e.environment_animation,'the people of '..item.id..' move one by one, not as a block')
        end
    end
    check(count.main_stand==7 and count.panorama_gallery==2 and count.shield_arch==2,'seven segments, two halves of the gallery, two platforms')
    for _,s in ipairs(stands) do
        local p=s.item.position
        if s.kind=='main_stand' then
            check(p.x-5.96>=points[1].width/2+track.shoulder+2.5,s.item.id..' stands behind the barrier with room for a kart that climbs it')
            check(math.abs(p.x)<30 and p.z>-95 and p.z<75 and math.abs(p.z)>14,s.item.id..' looks at the grid and leaves the gate free')
            check(math.abs(p.z-77)>13,s.item.id..' leaves the hammer mast free')
        end
        for _,o in ipairs(stands) do
            if o~=s and o.kind==s.kind and math.sqrt((o.item.position.x-p.x)^2+(o.item.position.z-p.z)^2)<24 then
                check(people[o.item.id..'_people'].asset~=people[s.item.id..'_people'].asset,s.item.id..' and '..o.item.id..' are no twins')
            end
        end
    end
    local danger=0
    for _,h in ipairs(require('game.worlds.metal.machine_reign.life')) do                   -- steam, arc, rock fall, hammer, open fire
        if h.asset:find('^tf%-steam') or h.asset:find('^tf%-vent') or h.asset:find('^tf%-arc') or h.asset:find('^tf%-rock%-fall') or h.asset:find('^tf%-hammer%-head') or h.asset:find('^flame') then
            danger=danger+1
            for id,e in pairs(people) do
                local d=math.sqrt((e.position[1]-h.position[1])^2+(e.position[3]-h.position[3])^2)
                check(d>30,id..' keeps clear of '..h.id..' ('..string.format('%.0f',d)..' m)')
            end
        end
    end
    check(danger>=14,'the dangerous things are found ('..danger..')')
end

-- A bot lap: the baseline AI drives the whole circuit on the main route without a recovery, a hazard or a wall run, in a time that fits the design range.
local result=harness.run({world=world,track=track,laps=2,max_time=320})
check(result.finished,'the baseline bot finishes two laps')
check(result.events.recovery==0 and result.events.hazard_hit==0,'the bot needs no recovery ('..result.events.recovery..')')
local flying=harness.flying(result)
check(flying>75 and flying<125,'a flying lap takes 75 to 125 seconds ('..string.format('%.1f',flying)..' s)')
print('THUNDERFORGE PASS: '..checks..' sections, levels, Anvil Passage, Maintenance Tunnel, hammer jump, recoveries and bot lap assertions; flying lap '..string.format('%.1f',flying)..' s')
return checks
