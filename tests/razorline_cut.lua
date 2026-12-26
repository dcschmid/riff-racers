-- Razorline Riot CATWALK CUT: the optional shortcut with the risk jump. Pure Lua on the lap harness's analytic ground (route deck, ramp, walls);
-- the real-engine confirmation is `./tools/defold cut-probe --track razorline_riot` (Bullet ground, pit walls, recovery).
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
for _,r in ipairs(track.shortcuts) do if r.id=='catwalk_cut' then route=r end end
check(route and route.kind=='bridge','Razorline Riot has the Catwalk Cut')
-- Structure: a jump over a gap, joined to the main road at both ends, between the same two mandatory gates, no gate inside.
local ramp
for _,r in ipairs(track.ramps) do if r.id=='cut_kicker' then ramp=r end end
check(ramp and ramp.route==route.id and ramp.variant=='risk','the risk ramp belongs to the route')
local air=0
for i,p in ipairs(route.points) do if p.air then air=air+1 end end
check(air==2,'the gap is one airborne leg (ramp centre to the lip) followed by the landing deck')
local a,b=route.points[1],route.points[#route.points]
check(math.abs(a.y)<.01 and math.abs(b.y)<.01,'the route starts and ends flush with the main road')
local gap,lip,land=0,nil,nil
for i=1,#route.points-1 do
    local p,q=route.points[i],route.points[i+1]
    if p.air and not q.air then lip=p; land=q end
end
gap=math.sqrt((land.x-lip.x)^2+(land.z-lip.z)^2)
check(gap>=16 and gap<=26,'the gap is wide enough to read as a jump and short enough to clear at a normal racing speed ('..string.format('%.1f',gap)..' m)')
check(route.width<=6.4 and route.width<track.points[route.node].width*.6,'the shortcut deck is much narrower than the safe loop')
check((route.ai_min_speed or 0)>=15,'the route declares the speed a bot needs for the gap')
-- The Riot Gap (R02-T07): a solid abutment under the landing platform, so a short jump cannot carry on beneath the deck (real physics: cut-probe short_*). Its face lies far enough inside the
-- platform that a landed kart is up on the deck before its collision sphere (radius .85) gets there.
do
    local module_
    for _,l in ipairs(track.landmarks) do if l.id:find('^cut_riot_gap') then module_=l end end
    check(module_ and module_.collision_boxes and #module_.collision_boxes==1,'the Riot Gap module stands on the deck cut with one collider')
    local box=module_.collision_boxes[1]
    local dx,dz=land.x-lip.x,land.z-lip.z
    local along=((module_.position.x-lip.x)*dx+(module_.position.z-lip.z)*dz)/math.sqrt(dx*dx+dz*dz)+box.position.z
    check(box.size[1]>=route.width,'the abutment is at least as wide as the deck')
    check(box.position.y+box.size[2]/2<=land.y-.5 and box.position.y+box.size[2]/2>=2.2,'the abutment top stays under the landing deck and above what a short jump can clip')
    local face=along-box.size[3]/2-gap       -- metres inside the platform
    check(face>=1.0 and face<=2.0,'the abutment face is past any contact with a landed kart and still under the near end of the platform')
end
-- The Container Kick (R02-T08): the twin ramps on the start straight are the second jump of the lap, independent of the Riot Gap. This pins what the real-engine ramp trials
-- (tools/validation/ramp_probe.py, kicker_normal / kicker_risk) were measured on: a road pair far from the first jump, clear of the pit exit, a free strip between the ramps
-- (the bypass), landing strips on the road, nothing of the name board on or beside the road.
do
    local normal,risk
    for _,r in ipairs(track.ramps) do if r.id=='kicker_normal' then normal=r elseif r.id=='kicker_risk' then risk=r end end
    check(normal and risk and normal.node==risk.node and not normal.route and not risk.route,'the Container Kick is a ramp pair on the road, not a route ramp')
    local at=track.points[risk.node]
    local ahead=(track.points[route.node].distance-at.distance)%track.length
    check(ahead>=500 and track.length-ahead>=500,'the Container Kick lies far from the Riot Gap on the lap ('..string.format('%.0f',ahead)..' m ahead of the fork, '..string.format('%.0f',track.length-ahead)..' m behind it)')
    local pit_exit=track.pitlane.exit_node
    check(risk.node-pit_exit>=3 and risk.node-pit_exit<=8,'the pit exit merges 3-8 nodes before the ramps, never on them')
    local lo,hi=normal.offset+normal.width/2,risk.offset-risk.width/2
    check(hi-lo>=4.4,'the strip between the ramps is the bypass and stays at least 4.4 m wide ('..string.format('%.1f',hi-lo)..' m)')
    local half=at.width/2+(at.shoulder or track.shoulder)
    for _,z in ipairs(track.landing_zones) do
        if z.ramp==normal.id or z.ramp==risk.id then
            check(math.abs(z.offset)+z.width/2<=half,z.id..' lies on the road')
            check(z.start>0 and z.finish>z.start,z.id..' starts after the ramp')
        end
    end
    for _,h in ipairs(track.timed_hazards or {}) do
        check(not (h.node>=risk.node-6 and h.node<=risk.node+11),'no timed hazard in the ramps or their landing strips ('..tostring(h.id)..')')
    end
    local board
    for _,l in ipairs(track.landmarks) do if l.id:find('^kick_board') then board=l end end
    check(board and not board.collision_boxes,'the Container Kick name board is a landmark without a collider')
    check(board and math.abs(board.position.x-at.x)>=half+1.5,'its mast stands beyond the barrier line (nothing of it on or beside the road)')
    -- the service plates lie flat in the strip between the ramps and add no collider (the strip stays what S5-22 measured)
    local plates
    for _,l in ipairs(track.landmarks) do if l.id:find('^kick_plates') then plates=l end end
    check(plates and not plates.collision_boxes,'the Container Kick service plates are a landmark without a collider')
    check(plates and plates.position.x-1.8>=normal.offset+normal.width/2-0.8 and plates.position.x+1.8<=risk.offset-risk.width/2+0.8,'the plates (3.6 m wide) lie inside the strip between the ramp bodies, not on a ramp')
    check(plates and math.abs(plates.position.z-track.points[risk.node].z)<=2.5,'the plates lie at the ramps')
end
for _,g in ipairs(track.checkpoints) do check(not (route.node<g.node and g.node<route.exit_node),'no mandatory gate lies inside the cut') end
local main=0
for node=route.node,route.exit_node-1 do main=main+track.points[node].length end
local alt=0
for i=1,#route.points-1 do alt=alt+math.sqrt((route.points[i+1].x-route.points[i].x)^2+(route.points[i+1].z-route.points[i].z)^2) end
check(alt<main*.85,'the cut is clearly shorter than the safe loop ('..string.format('%.0f vs %.0f',alt,main)..' m)')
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
        local along=(k.x-p0.x)*ux+(k.z-p0.z)*uz
        if o.blind and along>=o.blind and not (o.sighted and along>=o.sighted) then steer=0 end      -- `sighted`: the wheel is back in hand once the kart is down (the tail of the route follows the road, a straight line does not)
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
for _,e in ipairs({-.04,.04}) do check(trial({speed=22,yaw=e,blind=0,sighted=100}).complete==1,'a heading error of '..e..' rad is forgiven') end
for _,e in ipairs({-.12,.12}) do
    local r=trial({speed=22,yaw=e,blind=0,sighted=100})
    check(r.complete==0,'a heading error of '..e..' rad misses the deck')
end
-- The safe loop: the mouth is flared (9 m) and the first metres of the route lie on the main road, so a kart that only drives the loop crosses the mouth gate. It must never
-- announce the route (an entry cue, an attempt in the telemetry) or fail it: the entry counts at `confirm_gate`, on the narrow deck, which the loop has left by then.
check(route.confirm_gate==4,'the Catwalk Cut confirms its entry at the fourth route gate')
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
    check(r.enter==0 and r.failed==0 and r.complete==0,'a kart on the safe loop (lane '..lane..' m) never enters, fails or completes the route (enter '..r.enter..', failed '..r.failed..')')
    check(r.passed_after>r.passed,'the safe loop (lane '..lane..' m) credits the gate after the fork')
end
-- The road is 13 m wide at the fork (lane +-6.5 m): a kart that hugs the inner edge of the loop (lane 5 m) shares the first metres of the deck's footprint, but the loop curves away from the chord and
-- the kart is 8 m off the deck by the confirm gate (the second kink, 22 m along it): it never enters. Only a kart that follows the route enters (the speed trials above count exactly one entry).
do
    local r=loop_run(5,20)
    check(r.enter==0 and r.failed==0,'a kart that hugs the inner edge of the loop leaves the deck footprint before the confirm gate and never enters ('..r.enter..')')
end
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
    s.routes[1].done={catwalk_cut=d.laps}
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
    cfg.personalities[personality_id]={speed=1,routes={catwalk_cut=1}}
    local near=track.points[route.node-1]          -- the segment before the fork: the bot is about 2 m from the route's first point
    local fake={x=near.x+near.dx*.6,z=near.z+near.dz*.6,yaw=near.yaw,speed=speed,grounded=true,y=near.y or 0}
    ai_driver.step(ai,fake,track,{},cfg,0)
    return ai.route~=nil
end
check(not committed(10,3) and not committed(14,3),'a slow bot stays on the safe loop')
check(committed(20,3) and committed(24,3),'a fast bot takes the shortcut')
-- R02-T06 OVERDRIVE DECK: the player-facing name of this route is OVERDRIVE DECK, its id stays `catwalk_cut` (tests, nav pin, results and saves key on it).
check(route.id=='catwalk_cut' and route.name=='OVERDRIVE DECK' and route.label=='OVERDRIVE DECK','the route is shown as OVERDRIVE DECK under the stable id catwalk_cut')
-- It is a different decision from Cutline Alley (the Razorline route B must not repeat route A): another kind (a raised bridge deck with a jump against a ground corridor),
-- its own stretch of the lap with a mandatory gate and at least 60 m of main road between the two windows, and the two never share a node.
local other
for _,r in ipairs(track.shortcuts) do if r.id=='cutline_alley' then other=r end end
check(other and other.kind=='corridor' and route.kind=='bridge','Overdrive Deck (bridge deck) and Cutline Alley (ground corridor) are different kinds of decision')
check(route.exit_node<other.node,'the Overdrive Deck ends before Cutline Alley begins')
local between=0
for node=route.exit_node,other.node-1 do between=between+track.points[node].length end
check(between>=60,'at least 60 m of main road lie between the two shortcut windows ('..string.format('%.0f',between)..' m)')
local gate_between=false
for _,g in ipairs(track.checkpoints) do if g.node>=route.exit_node and g.node<=other.node then gate_between=true end end
check(gate_between,'a mandatory gate stands between the two shortcut windows')
-- No way to cut the lap through the pit lane: the pit lane's entry..exit nodes and every pit lane point stay far from the deck, and the deck's gate window holds no pit node.
local pit=track.pitlane
local inside_pit=function(node) return node>=pit.entry_node or node<=pit.exit_node end
check(not inside_pit(route.node) and not inside_pit(route.exit_node),'the Overdrive Deck lies outside the pit lane window of the lap')
local nearest=math.huge
for _,p in ipairs(route.points) do
    for _,q in ipairs(pit.points) do nearest=math.min(nearest,math.sqrt((p.x-q.x)^2+(p.z-q.z)^2)) end
end
check(nearest>60,'the deck stays more than 60 m from every pit lane point ('..string.format('%.0f',nearest)..' m)')
-- The re-entry ends tangent to the road and flush with it: the last 19 m of the deck lie on the asphalt, and the last segment heads within 10 degrees of the road at the merge node.
local q,r=route.points[#route.points-1],route.points[#route.points]
local heading=math.deg(util.atan2(r.x-q.x,r.z-q.z))
local road=track.points[route.exit_node]
local road_heading=math.deg(util.atan2(road.dx,road.dz))
local turn=math.abs((heading-road_heading+180)%360-180)
check(turn<=10,'the deck ends within 10 degrees of the road heading ('..string.format('%.1f',turn)..')')
check(math.abs(q.y)<.05 and math.abs(r.y)<.05,'the last two route points lie flush with the road')
-- R02-T06: the merge lies behind the loop's r16 hairpin, not at its apex. The loop ends at `cut_exit` (the road then turns right, 2.5 degrees a node); the deck joins at least 8 nodes later,
-- and from there it follows the road: no segment of its last 40 m closes on the road at more than 16 degrees (a straight deck met it at 20 and crossed the apex at 40).
check(track.marks.cut_merge==route.exit_node and route.exit_node-track.marks.cut_exit>=8,'the deck joins the road '..(route.exit_node-track.marks.cut_exit)..' nodes behind the end of the loop')
local worst=0
for i=#route.points-9,#route.points-1 do
    local a,b=route.points[i],route.points[i+1]
    local best,node=math.huge,1
    for n=route.exit_node-10,route.exit_node do
        local p=track.points[n]
        local d=(p.x-a.x)^2+(p.z-a.z)^2
        if d<best then best,node=d,n end
    end
    local p=track.points[node]
    local off=math.abs((math.deg(util.atan2(b.x-a.x,b.z-a.z))-math.deg(util.atan2(p.dx,p.dz))+180)%360-180)
    worst=math.max(worst,off)
end
check(worst<=16,'the last nine segments of the deck close on the road at '..string.format('%.1f',worst)..' degrees at most')
check(route.exit_node-route.node>=40,'the route window covers the climb, the jump and the merge ('..(route.exit_node-route.node)..' nodes)')
-- The Groove reward is the 18 the overlay documents (it paid the world default 22 while the overlay key was `catwalk_cut` and the route's reward key is `catwalk`).
local catalog=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local entry=catalog.track('razorline_riot')
local groove=overlay.apply(catalog.world(entry.world_id).config,entry.overlay).groove
check(route.reward=='catwalk' and groove.routes.catwalk==18 and groove.routes.catwalk~=groove.route,'the Overdrive Deck pays its own Groove reward of 18, not the world default ('..tostring(groove.route)..')')
print('RAZORLINE CUT PASS: '..checks..' route structure, jump, speed, angle, credit and AI assertions')
return checks
