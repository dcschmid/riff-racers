-- Cathedral Circuit (track id cathedral_of_ash): the layout contract, the Cloister Cut (display name CRYPT PASSAGE), the two twin-ramp jumps, their recoveries and a bot lap.
-- Registry-wide invariants live in tests/tracks.lua; the Broken Gallery has tests/cathedral_cuts.lua, the pit lane tests/cathedral_pit.lua and tests/cathedral_exploit.lua.
-- Pure Lua on the lap harness's analytic ground; the real-engine confirmation is ./tools/defold smoke / lap-probe / cut-probe --track cathedral_of_ash.
-- Everything is coupled to the track's named marks and ids, never to node numbers, so a retuned layout moves the assertions with it.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.cathedral_of_ash.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track); require('game.core.track.routes').prepare(track); require('game.core.ai.special').prepare(track)
local marks,points=track.marks,track.points
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end
local function ramp(id) for _,r in ipairs(track.ramps) do if r.id==id then return r end end end
local function zone(id) for _,z in ipairs(track.landing_zones) do if z.id==id then return z end end end

-- Sections: the eight stretches in lap order plus the grid, each named, covering the lap once; the audio profile is keyed by the same ids.
local expected={'nave','north_transept','grand_apse','south_transept','cloister','ruined_gallery','bell_tower','final_nave','pit'}
check(#track.art_zones==#expected,'nine art zones (eight stretches and the grid)')
for i,id in ipairs(expected) do check(track.art_zones[i].id==id and track.art_zones[i].name~='','section '..id..' is named and in lap order') end
local audio=require 'game.content.audio.worlds.cathedral_of_ash'
for _,id in ipairs(expected) do check(audio.zones[id]~=nil,'the ambience profile has a zone for '..id) end
for id in pairs(audio.zones) do
    local found=false
    for _,z in ipairs(expected) do if z==id then found=true end end
    check(found,'the ambience zone '..id..' belongs to a section that exists')
end
check(track.length>=2300 and track.length<=2600,'the lap is about 2.4 km long ('..string.format('%.0f',track.length)..' m)')

-- Vertical layers: ground level at the line, the nave low, the apse and the gallery high, the cloister one flat level, the tower the highest.
check(math.abs(points[1].y)<.01 and math.abs(points[#points].y)<.01,'the lap starts and ends at ground level')
local function top(a,b) local m=-1; for n=a,b do m=math.max(m,points[n].y) end; return m end
local function zone_nodes(id) for _,z in ipairs(track.art_zones) do if z.id==id then return z.nodes[1],z.nodes[2] end end end
local a,b=zone_nodes('nave'); check(top(a,b)<=2.5,'the nave stays low')
a,b=zone_nodes('grand_apse'); check(top(a,b)>=9 and top(a,b)<=11,'the grand apse climbs to the upper nave level')
a,b=zone_nodes('bell_tower'); check(top(a,b)>=14,'the bell tower is the highest level')
check(points[marks.cloister_entry].y==points[marks.cloister_exit].y,'the cloister ring is one flat level (a ground corridor needs it)')
local steepest=0
for n=1,#points do
    local q=points[n%#points+1]
    steepest=math.max(steepest,math.abs(q.y-points[n].y)/math.max(.1,math.sqrt((q.x-points[n].x)^2+(q.z-points[n].z)^2)))
end
check(steepest<=.12,'no grade above 12 % ('..string.format('%.1f',steepest*100)..' %)')
check(points[marks.finale_chicane].y<.01 and points[track.pitlane.entry_node].y<.01,'the final run is down at ground level before the pit lane leaves it')

-- CLOISTER CUT: a narrow ground corridor through the courtyard between two mandatory gates, clearly shorter than the ring.
local cloister=route('cloister_cut')
check(cloister and cloister.kind=='corridor' and cloister.wall_penalty~=nil,'the Cloister Cut is a walled corridor with a wall penalty')
check(cloister.width<=6.4 and cloister.width<points[cloister.node].width*.5,'the cut is much narrower than the ring')
for _,g in ipairs(track.checkpoints) do check(not (cloister.node<g.node and g.node<cloister.exit_node),'no mandatory gate lies inside the Cloister Cut') end
local main,alt=0,0
for n=cloister.node,cloister.exit_node-1 do main=main+points[n].length end
for i=1,#cloister.points-1 do alt=alt+math.sqrt((cloister.points[i+1].x-cloister.points[i].x)^2+(cloister.points[i+1].z-cloister.points[i].z)^2) end
check(alt<main*.85 and alt>main*.5,'the cut is a real but not absurd shortcut ('..string.format('%.0f vs %.0f',alt,main)..' m)')
check(cloister.ai_info and cloister.ai_info.gain>=.8 and cloister.ai_info.gain<=3,'the expected time gain is about one to two seconds ('..string.format('%.2f',cloister.ai_info.gain)..' s)')
for _,p in ipairs(cloister.points) do check(math.abs(p.y-points[cloister.node].y)<.01,'the corridor stays at the ring level') end
-- Sprint 6 C03-T05, CRYPT PASSAGE: it was a free bonus (a nearly straight line 6 m wide, a wall counted from 6.5 m/s). It is a narrow S now: the name, 5.4 m at most, a wall touch from about
-- 4 m/s, the AI's line slips reach it, kinks of at most 22 degrees (the engine bot hit the wall at 24 in the Foundry Lane), turning both ways by 12+ degrees, a merge on the outer lane.
check(cloister.name=='CRYPT PASSAGE' and cloister.label=='CRYPT PASSAGE','the Cloister Cut shows the name CRYPT PASSAGE (the id stays cloister_cut)')
check(cloister.width<=5.4,'the passage is at most 5.4 m wide ('..cloister.width..')')
check(cloister.wall_penalty.min_severity<=4.5 and cloister.wall_penalty.speed_factor>=.4,'a wall touch from about 4 m/s counts and costs speed')
check((cloister.ai_line_mistakes or 0)>0,'the AI line slips reach the passage')
check(cloister.exit_strength*cloister.exit_duration>=9,'only a clean run earns the exit boost, and it is pad-sized ('..cloister.exit_strength..' m/s for '..cloister.exit_duration..' s)')
do
    local cp=cloister.points
    local head={}
    for i=1,#cp-1 do head[i]=util.atan2(cp[i+1].x-cp[i].x,cp[i+1].z-cp[i].z) end
    local function wrap(a) return util.atan2(math.sin(a),math.cos(a)) end
    local chord=util.atan2(cp[#cp].x-cp[1].x,cp[#cp].z-cp[1].z)
    local lo,hi,worst=0,0,0
    for i=1,#head do local rel=math.deg(wrap(head[i]-chord)); lo=math.min(lo,rel); hi=math.max(hi,rel) end
    for i=1,#head-1 do worst=math.max(worst,math.abs(math.deg(wrap(head[i+1]-head[i])))) end
    check(hi>12 and lo<-12,string.format('the passage is an S that turns both ways (%.0f / %.0f degrees against the chord)',lo,hi))
    check(worst<=22,string.format('no kink sharper than 22 degrees (%.1f)',worst))
    -- C03-T15: the passage comes back on the outside of a bend. It rejoins on the outer lane, parallel to the road (it ran straight to the centre, across the lane of the road karts).
    for i=#cp-1,#cp do
        local node=query.nearest(track,cp[i].x,cp[i].z,cp[i].y)
        local q=points[node]
        local lateral=(cp[i].x-q.x)*math.cos(q.yaw)-(cp[i].z-q.z)*math.sin(q.yaw)
        check(lateral>=4.2 and lateral<=(q.width or track.width)/2-1.2,string.format('merge point %d lies on the outer lane (%.1f m right of the centre)',i,lateral))
    end
end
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
    follow(s,k,line,speed,60*14,function() if result.complete>0 then return 'stop' end end)
    result.passed_after,result.next_gate_after=d.passed,d.next_gate
    return result
end
for _,v in ipairs({14,18,22,26}) do
    local r=cut_trial(cloister,v)
    check(r.enter==1 and r.complete==1 and r.failed==0 and r.recovery==0,'at '..v..' m/s a clean line through the courtyard enters and completes the cut once (enter '..r.enter..', complete '..r.complete..', failed '..r.failed..', recovery '..r.recovery..')')
    check(r.passed_after==r.passed and r.next_gate_after==r.next_gate,'the cut grants no checkpoint credit at '..v..' m/s')
end
-- The ring road shares the first metres of the cut's flared mouth: a kart that only drives the ring never enters, fails or completes the cut; its entry counts at the confirm gate.
check(cloister.confirm_gate==3,'the Cloister Cut confirms its entry at the third route gate')
local function ring_run(lane,speed)
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    freeze_field(s)
    d.next_gate=cloister.entry_gate; d.last_gate=cloister.entry_gate-1; d.passed=cloister.entry_gate-2
    local line={}
    for node=cloister.node-6,cloister.exit_node+3 do local q=points[node]; line[#line+1]={x=q.x+math.cos(q.yaw)*lane,z=q.z-math.sin(q.yaw)*lane} end
    k.x,k.z,k.y,k.yaw=line[1].x,line[1].z,points[cloister.node-6].y+.28,math.atan(line[2].x-line[1].x,line[2].z-line[1].z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    local r={enter=0,failed=0,complete=0,passed=d.passed}
    for name,key in pairs({special_route_enter='enter',special_route_failed='failed',special_route_complete='complete'}) do
        events.on(s.bus,name,function(data) if data.driver_id==1 then r[key]=r[key]+1 end end)
    end
    follow(s,k,line,speed,60*14,nil)
    r.passed_after=d.passed
    return r
end
for _,lane in ipairs({-5,-3,0,3,5}) do
    local r=ring_run(lane,19)
    check(r.enter==0 and r.failed==0 and r.complete==0,'a kart on the ring (lane '..lane..' m) never enters, fails or completes the cut (enter '..r.enter..', failed '..r.failed..')')
    check(r.passed_after>r.passed,'the ring (lane '..lane..' m) credits the gate after the cut')
end

-- TWIN-RAMP JUMPS: Ruin Gap (viaduct plateau) and Bell Tower (after the drop): a wide safe ramp, a narrow high one with a perfect-landing strip.
local function check_pair(prefix,node_mark,flat_before)
    local normal,risk=ramp(prefix..'_normal'),ramp(prefix..'_risk')
    check(normal and risk and normal.variant=='normal' and risk.variant=='risk','the '..prefix..' jump has a safe and a risk ramp')
    check(normal.node==marks[node_mark] and risk.node==marks[node_mark],'both ramps stand on the '..node_mark..' node')
    check(normal.offset*risk.offset<0,'the two ramps are on opposite sides of the road')
    check(normal.width>risk.width and normal.height<risk.height and normal.impulse<risk.impulse,'the risk ramp is narrower, higher and stronger')
    local grade=math.abs(points[marks[node_mark]%#points+1].y-points[marks[node_mark]].y)/points[marks[node_mark]].length
    check(grade<=.03,'the ramp node is flat ('..string.format('%.1f',grade*100)..' %)')
    for i=1,flat_before do check(math.abs(points[marks[node_mark]-i].y-points[marks[node_mark]].y)<.3,'the approach to '..prefix..' is flat') end
    local rz,nz=zone(prefix..'_risk_landing'),zone(prefix..'_normal_landing')
    check(rz and nz and rz.quality=='perfect' and nz.quality=='clean' and rz.boost_strength>0 and nz.boost_strength==0,'the risk landing pays a boost, the safe landing does not')
    check(rz.finish<=70 and nz.finish<=70,'both landing strips lie within the straight after the ramp')
    local length=0
    for n=marks[node_mark],marks[node_mark]+10 do length=length+points[n].length end
    check(length>=60,'the road after the ramp is long enough to land on ('..string.format('%.0f',length)..' m)')
    return normal,risk
end
local gap_normal,gap_risk=check_pair('gap','gap_ramp',3)
-- Sprint 6 C03-T07: the Ruin Gap is the J1 jump VAULT LEAP (ids and ramp data stay). Its name board is scenery on the portal in front of the ramps (geometry in tests/test_vault_leap.py):
-- one landmark, no collision box, and the jump itself is the same twin ramp with a continuous road beside and behind it.
do
    local boards,gates=0,0
    for _,l in ipairs(track.landmarks) do
        if l.id=='jump_board_1' then
            boards=boards+1
            check(l.asset:find('cath-vault-leap.glb',1,true) and not l.collision_boxes,'the Vault Leap board is scenery: the ramps and the road are the only obstacles')
        elseif l.id=='jump_gate_1' then gates=gates+1 end
    end
    check(boards==1 and gates==1,'one Vault Leap board hangs on the one portal in front of the Ruin Gap ('..boards..' boards, '..gates..' portals)')
    -- Sprint 6 C03-T07: J1 has its own stone lintel, the Bell Tower keeps the timber one; the two landing zones are painted flat on the deck (scenery, no collision)
    local lintels,marks={},0
    for _,l in ipairs(track.landmarks) do
        if l.id:find('^jump_gate_') then lintels[l.id]=l.asset:match('[^/]+$') end
        if l.id:find('^landing_mark') then
            marks=marks+1
            check((l.asset:find('cath-landing-perfect.glb',1,true) or l.asset:find('cath-landing-clean.glb',1,true)) and not l.collision_boxes,'a landing mark is paint: no collision box')
        end
    end
    check(lintels.jump_gate_1=='cath-vault-beam.glb' and lintels.jump_gate_2=='cath-bell-beam.glb','the Vault Leap portal is the stone lintel, the Bell Tower portal keeps the timber one')
    check(marks==4,'both landing zones of the Ruin Gap and both of the Bell Tower Jump are painted ('..marks..' marks)')
    check(gap_normal.offset==-5.0 and gap_risk.offset==5.5 and gap_normal.impulse==7.8 and gap_risk.impulse==10.8,'the Vault Leap ramps keep their lanes and impulses (the pass dressed the jump, it did not retune it)')
end
local bell_normal,bell_risk=check_pair('bell','jump_ramp',3)
-- Sprint 6 C03-T08: the Bell Tower Jump is the J2 jump GALLERY STEP (ids and ramp data stay). Its name board is scenery on the portal in front of the ramps (geometry in tests/test_gallery_step.py): one landmark,
-- no collision box, a separate jump (not at the Ruin Gap), and the same twin ramp with a continuous road beside and behind it.
do
    local boards=0
    for _,l in ipairs(track.landmarks) do
        if l.id=='jump_board_2' then
            boards=boards+1
            check(l.asset:find('cath-gallery-step.glb',1,true) and not l.collision_boxes,'the Gallery Step board is scenery: the ramps and the road are the only obstacles')
        end
    end
    check(boards==1,'one Gallery Step board hangs on the portal in front of the Bell Tower Jump ('..boards..' boards)')
    check(bell_normal.offset==5.0 and bell_risk.offset==-5.5 and bell_normal.impulse==8.0 and bell_risk.impulse==11.2,'the Gallery Step ramps keep their lanes and impulses (the pass dressed the jump, it did not retune it)')
    check(marks.jump_ramp-marks.gap_ramp>=20,'Gallery Step is a separate jump, '..(marks.jump_ramp-marks.gap_ramp)..' nodes behind Vault Leap')
end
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
for _,case in ipairs({{gap_normal,'gap'},{bell_normal,'bell'}}) do
    for _,v in ipairs({16,20,24}) do
        local r=jump_trial(case[1],v)
        check(r.jump>=1 and r.land>=1 and r.recovery==0 and r.wall==0,'the safe '..case[2]..' ramp at '..v..' m/s is a clean jump without recovery or wall contact (jump '..r.jump..', recovery '..r.recovery..', wall '..r.wall..')')
    end
end
for _,case in ipairs({{gap_risk,'gap'},{bell_risk,'bell'}}) do
    for _,v in ipairs({22,26}) do
        local r=jump_trial(case[1],v)
        check(r.jump>=1 and r.recovery==0 and r.wall==0,'the risk '..case[2]..' ramp at '..v..' m/s is a clean jump ('..r.jump..' jumps, '..r.recovery..' recoveries)')
    end
    local slow=jump_trial(case[1],14)
    check(slow.recovery==0,'a slow kart on the risk '..case[2]..' ramp lands on the road below, it never falls ('..slow.recovery..' recoveries)')
end

-- Recovery points: every dangerous stretch has a respawn on the road, ahead of the landing strip and in the direction of travel.
local respawns={}
for _,r in ipairs(track.respawns) do respawns[r.kind]=r.node end
for _,kind in ipairs({'gap_landing','bell_landing','cloister_mid','gallery_mid','tower_top','apse_top'}) do check(respawns[kind],'the track has a recovery point '..kind) end
check(respawns.gap_landing>marks.gap_ramp and respawns.gap_landing<marks.gap_ramp+14,'the Ruin Gap landing respawn lies behind the ramp, inside the landing run')
check(respawns.bell_landing>marks.jump_ramp and respawns.bell_landing<marks.jump_ramp+14,'the Bell Tower landing respawn lies behind the ramp, inside the landing run')
for _,kind in ipairs({'gap_landing','bell_landing','cloister_mid','gallery_mid','tower_top','apse_top'}) do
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

-- The traps (cathedral_hazards.py): two rockfalls in the north transept, a pair of gargoyle jets in the south transept, the bell pendulum after the Ruin Gap and (Sprint 6 C03-T10) two banks of stage fog
-- on the outside of two bends of the ruined gallery (tests/cathedral_fog.lua) and (Sprint 6 C03-T11) the Organ Shutters, a pair of gates that close together on one node of the west run
-- (tests/cathedral_shutters.lua) and (Sprint 6 C03-T12) Stone Drips, a field of wet flagstones on the inside of the last bend (tests/cathedral_drips.lua). Few, spread over the lap, clear of every gate and every respawn, and each on the beat grid of the music (a whole number of beats of 74 BPM).
do
    local hazards,kinds=track.timed_hazards,{}
    check(#hazards==10,'ten hazards, not a trap course ('..#hazards..')')
    for _,h in ipairs(hazards) do kinds[h.kind]=(kinds[h.kind] or 0)+1 end
    check(kinds.press==2 and kinds.piston==2 and kinds.swing==1 and kinds.grate==3 and kinds.gate==2,'two rockfalls, two gargoyle jets, one pendulum, two fog banks and the stone drips, two organ shutters')
    local beat=60/world.music.bpm
    for _,h in ipairs(hazards) do
        local cycles=h.period/beat
        check(math.abs(cycles-math.floor(cycles+.5))<.02,h.id..' cycles on the beat grid ('..string.format('%.2f',cycles)..' beats)')
        check(((h.offset or 0)/beat)%1<.02 or ((h.offset or 0)/beat)%1>.98,h.id..' starts on a beat')
        for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=2,h.id..' is not on a gate') end
        for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=2,h.id..' has no respawn in its footprint') end
        local telegraph=h.kind=='swing' and 99 or h.telegraph
        check(telegraph>=1.0,h.id..' warns at least one second ahead')
    end
    local sections={}
    for _,h in ipairs(hazards) do local z=track.art_zones[1]; for _,zone in ipairs(track.art_zones) do if zone.nodes[1]<=h.node and h.node<=zone.nodes[2] then z=zone end end; sections[z.id]=true end
    check(sections.north_transept and sections.south_transept and sections.ruined_gallery and sections.bell_tower and not sections.grand_apse,'the traps sit in the transepts, the ruined gallery and the bell tower, not in the apse')
    -- Sprint 6 C03-T11: the west run of the final nave is the one long straight of the lap with nothing on it, and the home of the Organ Shutters (the old rule "not in the finale" kept the finale a race:
    -- it still is one, the pair stands 13 nodes before the pit entry and the finale chicane). Sprint 6 C03-T12: the package "Streckenabschluss" puts the fourth hazard on the last bend (the apex, a field the
    -- racing line can leave); the pit, its entry and the finale chicane stay free of traps
    local last
    for _,h in ipairs(hazards) do
        if h.kind=='gate' then sections.shutters=true;check(h.node>=track.pitlane.entry_node-20 and h.node<=track.pitlane.entry_node-10,h.id..' stands 10-20 nodes before the pit entry');last=h.node end
    end
    check(sections.shutters and sections.final_nave,'the Organ Shutters stand on the west run of the final nave')
    for _,h in ipairs(hazards) do if h.node>=track.marks.jump_landing then check(h.kind=='gate' or h.id=='stone_drips','the only traps after the Bell Tower Jump are the Organ Shutters and Stone Drips ('..h.id..')') end end
    check(last and last<track.marks.finale_chicane-20,'the finale chicane and the pit stay free of traps')
    for _,h in ipairs(hazards) do
        if h.id=='stone_drips' then
            local zone=track.art_zones[#track.art_zones-1]
            check(zone.id=='final_nave' and h.node>track.marks.finale_chicane+5 and h.node<=zone.nodes[2]-5,'Stone Drips lie on the last bend of the final nave, after the finale chicane and clear of the start straight')
        end
    end
end

-- The stone ramps have solid cheeks inside the plank edges: a driver that does not take a ramp is moved to the free strip beside the planks (nav.ramp_lane), from well before it,
-- and a driver far from every ramp keeps its lane. The calibration lane of driver 1 (-1.3) used to run along the inner edge of the Ruin Gap plank and stop dead on its cheek.
do
    local nav=require 'game.core.ai.navigation'
    check(track.palette and track.palette.masonry,'the Cathedral is a masonry track (its ramps have cheeks)')
    for _,pair in ipairs({{'gap_normal','gap_risk'},{'bell_normal','bell_risk'}}) do
        local a,b=ramp(pair[1]),ramp(pair[2])
        local node=a.node
        local function blocked(lane,margin)
            for _,r in ipairs({a,b}) do if lane>r.offset-r.width/2-margin and lane<r.offset+r.width/2+margin then return true end end
            return false
        end
        for _,before in ipairs({0,1,2,3,5}) do                  -- nodes before the ramp centre (6 m each): the lane is fully corrected for the last 20 m, blended before
            local at=node-before
            for lane=-9,9,.5 do
                local moved=nav.ramp_lane(track,at,lane)
                if before<=3 then check(not blocked(moved,.85+.2),pair[1]..': lane '..lane..' becomes '..string.format('%.2f',moved)..', clear of both planks') end
                check(math.abs(moved-lane)<=14,'the correction moves a lane by at most the width of the ramps')
            end
        end
        check(nav.ramp_lane(track,node-(pair[1]=='bell_normal' and 9 or 30),-1.3)==-1.3,pair[1]..': far from the ramp the lane is untouched')
        -- the legacy calibration driver (take): a lane already on the safe plank drives to the middle of it; a lane in the strip or on the risk plank's side is unchanged or moved clear
        local on_plank=a.offset+(a.offset<0 and 3.7 or -3.7)
        check(math.abs(nav.ramp_lane(track,node-1,on_plank,true)-a.offset)<.01,pair[1]..': a lane on the safe plank drives to its middle')
        local low,high=a,b; if b.offset<a.offset then low,high=b,a end
        local mid=(low.offset+low.width/2+high.offset-high.width/2)/2          -- the middle of the strip between the inner plank edges
        check(math.abs(nav.ramp_lane(track,node-1,mid,true)-mid)<.01,pair[1]..': the strip between the planks is a free lane')
        local strip_lane=nav.ramp_lane(track,node-3,-1.3)
        check(math.abs(strip_lane)<=track.points[node].width/2,pair[1]..': the strip lane is on the road')
    end
end

-- A bot lap: the baseline AI drives the whole circuit on the main route without a recovery, a hazard or a wall run, in a time that fits the design range.
local result=harness.run({world=world,track=track,laps=2,max_time=320})
check(result.finished,'the baseline bot finishes two laps')
check(result.events.recovery==0 and result.events.hazard_hit==0,'the bot needs no recovery ('..result.events.recovery..')')
local flying=harness.flying(result)
check(flying>70 and flying<125,'a flying lap takes 70 to 125 seconds ('..string.format('%.1f',flying)..' s)')
print('CATHEDRAL CIRCUIT PASS: '..checks..' sections, levels, Cloister Cut, twin-ramp jumps, recoveries and bot lap assertions; flying lap '..string.format('%.1f',flying)..' s')
return checks
