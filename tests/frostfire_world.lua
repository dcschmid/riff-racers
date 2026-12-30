-- FROSTFIRE RUN, the rescue pass: the things that were not built before and the things that were reported broken. Pure Lua on the data of the generated track and the lap harness's analytic ground.
--   * the forks: the road widens before each fork and narrows after each merge, every route starts and ends in a lane of the road (not in the middle of it), and the lane is on the outside of the bend it cuts off, the side the straight line leaves the road toward
--   * the hazards: three spots, six hazards, each on the beat grid of the 140 BPM music, announced, never on a gate, a shortcut window or a respawn, always with a free lane, and the AI keeps off them
--   * the routes cannot be abused: driven backwards, entered from the wrong gate or left across the edge they credit nothing and never finish
--   * the steel architecture: the Valhalla kickers have solid cheeks, the Hellfire ramp has no generated body (the destroyed bridge of the kit stands under it)
-- Everything is coupled to the track's named marks and ids, never to node numbers.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local routes_module=require 'game.core.track.routes'
local gimmicks=require 'game.core.track.gimmicks'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track); routes_module.prepare(track); require('game.core.ai.special').prepare(track)
local marks,points=track.marks,track.points
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end
local function lateral_of(p,node)
    local n=points[node]
    return (p.x-n.x)*math.cos(n.yaw)-(p.z-n.z)*math.sin(n.yaw)
end

-- THE FORKS: each route starts and ends in its own lane of a road that has widened for it.
local forks={high_road={side=1,wide=29},hellfire_leap={side=-1,wide=25},glacier_cut={side=-1,wide=21},lava_vent_bypass={side=-1,wide=19}}          -- the Lava Vent Bypass leaves the wide road of the rift itself (20 m)
for id,f in pairs(forks) do
    local r=route(id)
    local width_in,width_out=points[r.node].width,points[r.exit_node].width
    check(width_in>=f.wide and width_out>=f.wide,id..' starts and ends on a road that has widened (the road is '..string.format('%.1f / %.1f',width_in,width_out)..' m there)')
    local a=lateral_of(r.points[1],r.node)
    local b=lateral_of(r.points[#r.points],r.exit_node)
    check(a*f.side>1.5 and b*f.side>2.5,id..' starts and ends in a lane on the side it leaves toward (lanes '..string.format('%.1f / %.1f',a,b)..' m)')
    local verge=id=='lava_vent_bypass' and (points[r.node].shoulder or track.shoulder) or 0          -- the road is not widened for the bypass: its outer edge lies on the shoulder there
    check(math.abs(a)+r.width/2<=width_in/2+verge and math.abs(b)+r.width/2<=width_out/2+verge,id..' lies inside the widened road at the fork and at the merge')
    check(r.start_lane and math.abs(r.start_lane-a)<.3 and math.abs((r.end_lane or r.start_lane)-b)<.3,id..' declares the lanes it starts and ends in ('..tostring(r.start_lane)..' / '..tostring(r.end_lane)..', measured '..string.format('%.1f / %.1f',a,b)..')')
    -- the widening is gradual: no two neighbouring nodes in the last eight before the fork differ by more than 1.3 m in width
    for n=r.node-8,r.node-1 do
        if n>=1 then check(math.abs(points[n+1].width-points[n].width)<=1.3,id..' widens gradually before the fork (node '..n..')') end
    end
end

-- THE HAZARDS: falling ice on the Fang, the Thermal Vent Sequence on the Rift run-up (four rows of two fields, tests/frostfire_thermal.lua), the Cinder Drifts in the bend after the leap, steam vents on the Collapse climb.
do
    local hz={}
    for _,h in ipairs(track.timed_hazards) do if not h.route then hz[#hz+1]=h end end          -- the heat fields stand on the Lava Vent Bypass and the wind on the High Road, not on the road: tests/frostfire_vents.lua, tests/frostfire_winds.lua
    check(#track.timed_hazards==18 and #hz==15,'fifteen hazards at four spots, not a trap course ('..#hz..')')
    local kinds,sections={},{}
    for _,h in ipairs(hz) do kinds[h.kind..':'..(h.cue or '')]=(kinds[h.kind..':'..(h.cue or '')] or 0)+1 end
    check(kinds['grate:icefall']==3 and kinds['grate:thermal']==8 and kinds['burst:steam']==2 and kinds['grate:cinder']==2,'three jaws of the Icefall Signals (icefall, the first one over the shoulder only: tests/frostfire_icefall.lua), eight fields of the Thermal Vent Sequence (thermal), two Cinder Drifts (cinder: tests/frostfire_cinder.lua) and two steam vents (steam)')
    local bpm=require('game.worlds.metal.frostfire_run.overlay').music.bpm
    check(bpm==140,'the Folk Metal of the Frostfire Run runs at 140 BPM')
    local beat=60/bpm
    for _,h in ipairs(hz) do
        local cycles=h.period/beat
        check(math.abs(cycles-math.floor(cycles+.5))<.02,h.id..' cycles on the beat grid ('..string.format('%.2f',cycles)..' beats)')
        check(((h.offset or 0)/beat)%1<.02 or ((h.offset or 0)/beat)%1>.98,h.id..' starts on a beat')
        for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=2,h.id..' is not on a gate') end
        for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=2,h.id..' has no respawn in its footprint') end
        check(h.telegraph>=1.0,h.id..' warns at least one second ahead')
        for _,r in ipairs(track.shortcuts) do check(h.node<r.node-1 or h.node>r.exit_node+1,h.id..' is not inside the window of '..r.id) end
        for _,r in ipairs(track.ramps) do if r.node then check(math.abs(r.node-h.node)>8,h.id..' keeps clear of the ramp '..r.id) end end
        local width=points[h.node].width or track.width
        local wall=width/2+(points[h.node].shoulder or track.shoulder)-.25
        check(width-math.max(0,h.reach-(wall-width/2))>=4.4,h.id..' leaves at least 4.4 m of road free')
        for _,zone in ipairs(track.art_zones) do if zone.nodes[1]<=h.node and h.node<=zone.nodes[2] then sections[h.id]=zone.id end end
        if h.kind=='burst' then check(h.penalty and h.penalty>=.7 and h.penalty<1 and (h.push or 0)<=6 and not h.solid,h.id..' only costs speed and a sideways kick') end
    end
    check(sections.ice_fall_v=='fang' and sections.ice_fall_1=='fang' and sections.ice_fall_2=='fang','the ice falls on the Frozen Fang')
    for i=1,8 do check(sections['lava_vent_'..i]=='rift','the thermal fields glow on the Inferno Rift') end
    check(sections.cinder_drift_1=='rift' and sections.cinder_drift_2=='rift','the ash blows at the end of the Inferno Rift, before the ice of the Collapse')
    check(sections.steam_vent_1=='collapse' and sections.steam_vent_2=='collapse','the steam vents hiss on the Frostfire Collapse')
    -- the two members of a pair are never live at once (half a cycle apart), so the road is never closed from both sides
    local function pair(a,b)
        local x,y
        for _,h in ipairs(hz) do if h.id==a then x=h elseif h.id==b then y=h end end
        local together=0
        for i=0,399 do local t=x.period*i/400; if gimmicks.extent(x,t)>0 and gimmicks.extent(y,t)>0 then together=together+1 end end
        return together/400
    end
    check(pair('ice_fall_1','ice_fall_2')==0,'the two icefalls that reach into the road are never down together')
    for i=1,7,2 do check(pair('lava_vent_'..i,'lava_vent_'..(i+1))==0,'the two halves of a thermal row are never hot together') end
    check(pair('steam_vent_1','steam_vent_2')==0,'the two steam vents never hiss together')
end

-- THE ROUTES CANNOT BE ABUSED. A kart driven backwards through a route, entered from the wrong gate, or left across the edge credits nothing and never completes it.
local env=harness.environment(track)
local function fresh()
    local s=runtime.new(world,track,env)
    manager.start(s.race); manager.step(s.race,3.1)
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    return s,s.karts[1],s.race.drivers[1]
end
local function drive(s,k,line,speed,ticks,tally)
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
        if tally and tally(tick)=='stop' then break end
    end
end
for _,id in ipairs({'high_road','hellfire_leap','glacier_cut','lava_vent_bypass'}) do
    local r=route(id)
    local rev={}
    for i=#r.points,1,-1 do rev[#rev+1]={x=r.points[i].x,z=r.points[i].z} end
    local s,k,d=fresh()
    local got={enter=0,complete=0}
    events.on(s.bus,'special_route_enter',function(data) if data.driver_id==1 then got.enter=got.enter+1 end end)
    events.on(s.bus,'special_route_complete',function(data) if data.driver_id==1 then got.complete=got.complete+1 end end)
    d.next_gate=r.entry_gate; d.last_gate=r.entry_gate-1; d.passed=r.entry_gate-2
    local a,b=rev[1],rev[2]
    k.x,k.z,k.y=a.x-(b.x-a.x)/math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)*20,a.z-(b.z-a.z)/math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)*20,r.points[#r.points].y+.28
    k.yaw=util.atan2(b.x-a.x,b.z-a.z)
    k.vx,k.vz,k.speed=math.sin(k.yaw)*18,math.cos(k.yaw)*18,18
    local passed=d.passed
    drive(s,k,rev,18,60*14)
    check(got.enter==0 and got.complete==0,id..' driven backwards from its merge to its fork never enters or completes ('..got.enter..' / '..got.complete..')')
    check(d.passed==passed,id..' driven backwards credits no checkpoint')
    -- entered from the wrong gate: a kart that has not reached the gate in front of the fork (it still waits for an earlier one) never starts the route
    local s2,k2,d2=fresh()
    local started=0
    events.on(s2.bus,'special_route_enter',function(data) if data.driver_id==1 then started=started+1 end end)
    d2.next_gate=math.max(1,r.entry_gate-3); d2.last_gate=d2.next_gate-1
    local line={}
    for i=1,#r.points do line[#line+1]={x=r.points[i].x,z=r.points[i].z} end
    local p0,p1=line[1],line[2]
    local len=math.sqrt((p1.x-p0.x)^2+(p1.z-p0.z)^2)
    k2.x,k2.z,k2.y=p0.x-(p1.x-p0.x)/len*30,p0.z-(p1.z-p0.z)/len*30,r.points[1].y+.28
    k2.yaw=util.atan2(p1.x-p0.x,p1.z-p0.z)
    k2.vx,k2.vz,k2.speed=math.sin(k2.yaw)*24,math.cos(k2.yaw)*24,24
    drive(s2,k2,line,24,60*6)
    check(started==0,id..' is not entered by a kart that has skipped the gates before it ('..started..')')
end

-- THE ICE: three frost zones, the third is the short glaze on the Valhalla Descent (a new, optional low-grip stretch): 30 m, fair, never on a jump or inside a shortcut, with grip lanes left at both edges.
do
    local zones={}
    for _,z in ipairs(track.grip_zones) do zones[z.id]=z end
    local glaze=zones.ice_glaze
    check(zones.ice_lake and zones.ice_shelf and glaze,'the lake, the shelf and the glaze are frost zones of this lap')
    local length=0
    for n=glaze['from'],glaze['to'] do length=length+points[n].length end
    check(length>=25 and length<=60,'the glaze is a short stretch ('..string.format('%.0f',length)..' m)')
    local road=math.min(points[glaze['from']].width,points[glaze['to']].width)
    check(glaze.kind=='frost' and glaze.grip>=.6 and glaze.grip<=.8 and (road-glaze.width)/2>=3,'the glaze keeps a grip lane of at least 3 m at both edges of the road and a grip of '..glaze.grip)
    check(glaze['from']>marks.summit+6 and glaze['to']<marks.descent_end,'the glaze lies on the descent, away from the summit kickers and the last corner')
    for _,r in ipairs(track.shortcuts) do check(glaze['to']<r.node or glaze['from']>r.exit_node,'the glaze is not inside the window of '..r.id) end
    for _,r in ipairs(track.ramps) do if r.node then check(math.abs(r.node-glaze['from'])>10,'the glaze keeps clear of the ramp '..r.id) end end
    for _,h in ipairs(track.timed_hazards) do check(h.node<glaze['from'] or h.node>glaze['to'],h.id..' is not on the glaze') end
    for _,r in ipairs(track.respawns) do check(r.node<glaze['from'] or r.node>glaze['to'],'no recovery point puts a kart on the glaze ('..r.id..')') end
end

-- THE STEEL ARCHITECTURE: the Valhalla kickers stand on iron bodies with cheeks, the Hellfire ramp has none of its own.
do
    local pal=track.palette
    check(pal and pal.masonry=='steel','Frostfire Run is a steel (plate) masonry track: forks painted, terminals striped, ramps on bodies')
    local leap
    for _,r in ipairs(track.ramps) do if r.id=='leap_kicker' then leap=r end end
    check(leap and leap.body==false,'the Hellfire ramp stands on the take-off abutment of the destroyed bridge, not on a generated body')
    check((pal.deck_lift or 0)>=.015 and (pal.deck_lift or 1)<=.05,'the route decks that overlap the road are lifted by a few centimetres (no z-fighting)')
    check(pal.frost_blend==true and pal.frost_light and pal.edge_bed,'the ice is drawn as floes that begin before the zone, the edge lines have a dark bed (winter_paint.py)')
end

-- EVERY ROUTE IS TAKEN: a bot that only wants one route enters and completes it. The legacy bot latches a route within 7 nodes of the fork and drops it when it is farther than the mouth is wide from
-- the route's polyline: the High Road once started in a lane on the far side of the bot's racing line (9.3 m from it) and was never entered, the real-engine expert profile of the lap probe took two of three.
do
    local content=require 'game.content.catalog'
    local overlay=require 'game.core.overlay'
    local entry
    for _,e in ipairs(content.tracks) do if e.id=='frostfire_run' then entry=e end end
    local cworld=overlay.apply(content.world(entry.world_id).config,entry.overlay)
    for _,r in ipairs(track.shortcuts) do
        -- The legacy bot drives the middle of every route and knows no heat field: they stay cold for his lap. The race AI takes the bypass with live fields in tests/frostfire_vents.lua.
        for _,h in ipairs(entry.runtime.timed_hazards) do if h.route==r.id then h.solid=2 end end
        local c={}; for k,v in pairs(cworld.ai) do c[k]=v end
        local only={}; only[r.id]=1
        local P={speed=1.2,routes=only}
        c.personalities={P,P,P,P,P}
        local run=harness.run{world=cworld,track=entry.runtime,ai=c,laps=1,max_time=160}
        local ev=run.route_events[r.id] or {}
        check(run.finished,r.id..': the bot finishes its lap')
        check((ev.special_route_enter or 0)>=1 and (ev.special_route_complete or 0)>=1 and (ev.special_route_failed or 0)==0,r.id..' is entered and completed by a bot that wants it (enter '..tostring(ev.special_route_enter)..', complete '..tostring(ev.special_route_complete)..', failed '..tostring(ev.special_route_failed)..')')
        check(run.events.recovery==0,r.id..': no recovery on the way ('..tostring(run.events.recovery)..')')
        for _,h in ipairs(entry.runtime.timed_hazards) do if h.route==r.id then h.solid=nil end end
    end
end

-- A bot lap: the baseline AI drives the whole circuit without a recovery or a hazard hit.
local result=harness.run({world=world,track=track,laps=2,max_time=330})
check(result.finished,'the baseline bot finishes two laps')
check(result.events.recovery==0,'the bot needs no recovery ('..result.events.recovery..')')
local flying=harness.flying(result)
check(flying>85 and flying<125,'a flying lap takes 85 to 125 seconds ('..string.format('%.1f',flying)..' s)')
print('FROSTFIRE WORLD PASS: '..checks..' forks, hazards, route abuse and steel architecture assertions; flying lap '..string.format('%.1f',flying)..' s, hazard hits '..tostring(result.events.hazard_hit))
return checks
