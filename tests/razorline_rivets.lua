-- Razorline Riot H4 DECK RIVETS (Sprint 6 R02-T12): the finale. Two fields of riveted deck seams on the OUTSIDE of the long left bend onto the start-finish straight. Nothing here is a second hazard engine
-- or a new physics: the phases come from gimmicks.stage/extent, the grip from the real zones.grates window (docs/grip-contract.md row 3b), the hardware from the track's own life data.
-- The seams tax the DRIFT (grip, steering, drift charge), never the speed and never a hit: the complement of the Gravel & Dust fields (H2: grip, traction, top speed, no charge).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.razorline_riot.track'
local life=require 'game.worlds.metal.razorline_riot.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local environment=require('tests.lap_harness').environment(track)
local s=runtime.new(world,track,environment)
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]
local beat=60/(track.bpm or 176)
local N=#track.points
local function circ(a,b) local d=math.abs(a-b)%N; return math.min(d,N-d) end
local fields,gravel={},{}
for _,h in ipairs(track.timed_hazards) do
    if h.id:find('^deck_rivets_') then fields[#fields+1]=h elseif h.id:find('^gravel_dust_') then gravel[#gravel+1]=h end
end
check(#fields==2,'Razorline Riot has two Deck Rivets fields (H4)')
check(#gravel==2,'the Gravel & Dust fields (H2) are still there')
local a,b=fields[1],fields[2]

-- Where: the finale bend (after the mark finale_chicane, before the start-finish line), the outside of the bend, level ground, clear of every other hazard, ramp, landing, boost pad, the pit mouth and the gates' recovery points.
for _,h in ipairs(fields) do
    check(h.kind=='grate' and h.cue=='rivets','a deck seam field is the shared `grate` surface with the rivets cue, not a new mechanism ('..h.id..')')
    check(h.node>track.marks.finale_chicane and h.node<N-6,h.id..': in the finale bend before the line ('..h.node..')')
    local p=track.points[h.node]
    check(math.abs(p.y or 0)<.05,h.id..': on level ground')
    for _,o in ipairs(track.timed_hazards) do
        if o.id~=h.id and not o.id:find('^deck_rivets_') then check(circ(o.node,h.node)>40,h.id..': no other hazard within 40 nodes ('..o.id..')') end
    end
    for _,pad in ipairs(track.boost_pads) do if pad.node then check(circ(pad.node,h.node)>=10,h.id..': a boost pad is at least 10 nodes away') end end
    for _,ramp in ipairs(track.ramps) do if ramp.node then check(circ(ramp.node,h.node)>=30,h.id..': the twin ramps on the start straight are 30+ nodes away, a landing never ends on the seams') end end
    for _,l in ipairs(track.landing_zones or {}) do check(circ(l.node,h.node)>=30,h.id..': no landing zone within 30 nodes') end
    -- the outside of its bend: the sum of the turn of the nodes around it points away from the field's side
    local turn=0
    for i=h.node-3,h.node+3 do
        local p0,p1,p2=track.points[(i-1)%N+1],track.points[i%N+1],track.points[(i+1)%N+1]
        local d=math.atan2(p2.x-p1.x,p2.z-p1.z)-math.atan2(p1.x-p0.x,p1.z-p0.z)
        turn=turn+((d+math.pi)%(2*math.pi)-math.pi)
    end
    check(turn>0,h.id..': in a LEFT bend')
    check((turn>0 and -1 or 1)==h.side,h.id..': on the OUTSIDE of its bend (side '..h.side..')')
end
check(a.side==b.side,'both fields lie on the outside of the same left bend')
check(b.node-a.node>=4 and b.node-a.node<=8,'the second field follows the first within 4-8 nodes (entry and exit of the bend)')
for _,r in ipairs(track.respawns) do
    for _,h in ipairs(fields) do check(not (r.node>=h.node-2 and r.node<=h.node+1),'no recovery point in or just before '..h.id) end
end

-- Timing: whole beats of 176 BPM (the fastest cycle of the lap), a warning of at least 1.0 s before the seams stand up, a real quiet time, the second field half a cycle behind the first.
check(math.abs(a.period/beat-12)<.02 and math.abs(a.telegraph/beat-3)<.02,'12 beats per cycle, 3 beats of warning')
check(math.abs(((b.offset-a.offset)%a.period)-a.period/2)<.01,'the second field is half a cycle behind the first')
local function phases(h)
    local first,live=nil,0
    for t=0,h.period,.005 do
        if gimmicks.extent(h,t+h.offset)>0 then live=live+.005;first=first or t end
    end
    return first,live
end
for _,h in ipairs(fields) do
    local first,live=phases(h)
    check(h.telegraph>=1.0,string.format('%s: a warning of %.2f s',h.id,h.telegraph))
    check(live>=.6 and live<=2.0,string.format('%s: live %.2f s per cycle (0.6-2.0 s)',h.id,live))
    check(h.period-live-h.telegraph>=1.2,string.format('%s: at least 1.2 s of quiet (%.2f s)',h.id,h.period-live-h.telegraph))
    local stage_t=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
    check(gimmicks.extent(h,stage_t+.1)==0,h.id..': nothing grips differently while the warning starts')
    local _,lit=gimmicks.piston(h,stage_t+.1)
    check(lit,h.id..': the lamp is lit while the field warns')
    check(select(2,gimmicks.piston(h,0.05+(h.offset or 0)))==false,h.id..': the lamp is dark in the cooldown')
end
-- never both live at once: the two fields alternate
local overlap=0
for t=0,a.period,.01 do if gimmicks.extent(a,t)>0 and gimmicks.extent(b,t)>0 then overlap=overlap+1 end end   -- the offset is part of M.stage
check(overlap==0,'the two fields are never live together')

-- Fairness: the racing line (the inside) and at least 10 m of the road are free; no number is a stop; speed and traction are untouched.
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
    local wall=width/2+shoulder-.25
    local free=width-math.max(0,h.reach-(wall-width/2))
    check(free>=10,string.format('%s: a free lane of %.2f m of the %.0f m road (at least 10 m)',h.id,free,width))
    check(h.reach<=6.5 and h.reach>=4,h.id..': the field is a margin of the road (reach '..h.reach..' m)')
    check(h.penalty==nil and h.push==nil,h.id..': a surface: no penalty, no push, never a hit')
    check(h.speed==1 and h.traction==1 and h.lat==nil,h.id..': no drag, no traction loss, no cornering cap: the speed is the driver\'s')
    check(h.grip==.85 and h.steer==.88 and h.charge==.30,h.id..': seams: grip .85, steering .88, drift charge .3')
    check(h.grip>=.7 and h.steer>=.8 and h.charge>0,h.id..': every multiplier leaves the kart drivable and a drift possible')
end

-- Apart from H1-H3: it is the only field that cuts the drift charge and the only surface that leaves the speed alone; Gravel (H2) is its mirror image.
for _,g in ipairs(gravel) do
    check(g.charge==1 and g.steer==1 and g.speed<1 and g.traction<1,'Gravel & Dust (H2) takes speed and traction, never charge or steering')
    check(a.charge<g.charge and a.steer<g.steer and a.speed>g.speed and a.traction>g.traction,'Deck Rivets (H4) take the drift (charge, steering), never speed or traction: the opposite of '..g.id)
    check(a.period~=g.period,'its cycle differs from '..g.id)
end
for _,o in ipairs(track.timed_hazards) do
    if not o.id:find('^deck_rivets_') then check(o.kind~='grate' or o.cue~='rivets','no other hazard carries the rivets cue') end
end

-- Contact: the real window. Live, a grounded kart on the field gets the slots and nothing else (no hit, no push, no reset); cold, in the air, on the line (the inside) it is untouched.
local function stand(h,lateral,forward)
    local p=track.points[h.node]
    local x,z=p.x+math.cos(p.yaw)*lateral+math.sin(p.yaw)*(forward or 0),p.z-math.sin(p.yaw)*lateral+math.cos(p.yaw)*(forward or 0)
    k.x,k.z,k.y=x,z,(p.y or 0)+.28
end
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
    local wall=width/2+shoulder-.25
    local first=phases(h)
    local live_t=first+h.offset+.2
    local entries=0
    events.on(s.bus,'grate_enter',function(d) if d.hazard_id==h.id then entries=entries+1;check(d.cue=='rivets','grate_enter names the rivets cue') end end)
    local function on(lateral,t,air,forward)
        s.clock.time=t;s.hazard_hits[1]={};stand(h,lateral,forward);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=not air
        k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
        local x,z,hit=k.x,k.z,false
        events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
        gimmicks.collide(s,1);zones.grates(s,1)
        check(not hit and k.speed==20 and k.x==x and k.z==z,h.id..': a seam field is never a hit and never moves or slows a kart by itself')
        return k.grip_scale,k.yaw_scale,k.charge_scale,k.traction_scale,k.speed_scale,k.lat_limit
    end
    s.zone_state[1]={}
    local g,st,ch,tr,sp,lat=on(h.side*(wall-h.reach/2),live_t)
    check(math.abs(g-.85)<1e-9 and math.abs(st-.88)<1e-9 and math.abs(ch-.30)<1e-9,h.id..': a kart on live seams has less grip, less steering and 30 % of its drift charge')
    check(math.abs((tr or 1)-1)<1e-9 and math.abs((sp or 1)-1)<1e-9 and lat==nil,h.id..': its traction, top speed and cornering are untouched')
    on(h.side*(wall-h.reach/2),live_t+.05)
    check(entries==1,h.id..': grate_enter fires once per entry ('..entries..')')
    check(on(h.side*(wall-h.reach+tuning.radius*.5+.05),live_t)~=nil,h.id..': a kart with a wheel on the inner edge of the field is on it')
    check(on(h.side*(wall-h.reach-.8),live_t)==nil,h.id..': 0.8 m inside the edge of the field is normal road')
    check(on(0,live_t)==nil and on(-h.side*2.2,live_t)==nil and on(-h.side*4,live_t)==nil,h.id..': the middle, the AI dodge lane and the inside of the bend (the racing line) are normal road')
    check(on(h.side*(wall-h.reach/2),h.offset+.2)==nil,h.id..': a clean deck (cooldown) is normal road')
    check(on(h.side*(wall-h.reach/2),live_t,true)==nil,h.id..': a kart in the air over the field is not touched')
    check(on(h.side*(wall-h.reach/2),live_t,false,h.length/2+tuning.radius+1)==nil,h.id..': a kart 1 m past the end of the field is not on it')
    s.clock.time=0;s.hazard_hits[1]={};k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
end

-- The effect on a real drift: the same controller step with the seams' multipliers gathers less than a third of the charge in the same time, and still gathers some.
do
    local controller=require 'game.core.kart.controller'
    local env={surface=function() return 'road' end,ground=function() return 0,0 end}
    local function drift_charge(scale)
        local kk=controller.new({x=0,y=.28,z=0,yaw=0})
        kk.vx,kk.vz,kk.speed=0,20,20
        local peak=0
        for _=1,60 do
            kk.grip_scale,kk.yaw_scale,kk.charge_scale=nil,nil,scale
            controller.step(kk,{steer=1,throttle=1,brake=0,drift=true,jump=false},tuning,world.handling,env,1/60,function() end)
            peak=math.max(peak,kk.charge)
        end
        return peak,kk.drifting
    end
    local clean,d1=drift_charge(nil)
    local seams,d2=drift_charge(.30)
    check(d1 and d2,'both test karts are really drifting')
    check(clean>0 and seams>0 and seams<clean*.35 and seams>clean*.25,string.format('a one second drift gathers %.2f on clean road and %.2f over the seams (30 %%)',clean,seams))
end

-- What you see is where it grips: the seams and their outlines cover the footprint, the seams lie flush in the deck and stand up on the hazard clock, the outline grows with the warning.
local function entries_of(id,pattern)
    local out={}
    for _,e in ipairs(life) do if e.environment_animation and e.environment_animation.hazard==id and e.id:find(pattern) then out[#out+1]=e end end
    return out
end
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
    local seams,warns,beacons=entries_of(h.id,'_seam_'),entries_of(h.id,'_warn_'),entries_of(h.id,'_beacon')
    check(#seams==5 and #warns==5 and #beacons==1,h.id..': five seams, five outlines, one beacon')
    local lo,hi=math.huge,-math.huge
    for i,e in ipairs(seams) do
        local c=e.environment_animation
        check(e.asset=='razor-deck-rivets' and c.axis=='y' and c.sign==1 and c.travel>=.05 and c.travel<=.12,h.id..': the seam stands up out of the deck on the hazard clock')
        check(e.position[2]<=p.y-.02 and e.position[2]>=p.y-.12,string.format('%s: the seam lies flush in the deck while it is cold (%.3f under %.3f)',h.id,e.position[2],p.y))
        local w=warns[i]
        check(w.asset=='razor-deck-rivets-warn' and w.environment_animation.shadow and w.environment_animation.lamp and w.environment_animation.glow and w.unlit,h.id..': the outline is a shadow with a lamp and a glow, unlit')
        check(math.abs(w.position[1]-e.position[1])<.01 and math.abs(w.position[3]-e.position[3])<.01 and w.position[2]>e.position[2]+c.travel+.05,h.id..': the outline lies over its seam, also over the raised one')
        check(math.abs((e.scale or 1)*10-h.reach)<.01,string.format('%s: a seam is as wide as the reach (%.2f m)',h.id,(e.scale or 1)*10))
        local lateral=(e.position[1]-p.x)*math.cos(p.yaw)-(e.position[3]-p.z)*math.sin(p.yaw)
        check(math.abs(h.side*lateral-(wall-h.reach/2))<.5,h.id..': the seams lie across the footprint (their middle is '..string.format('%.2f',h.side*lateral)..' m from the middle of the road)')
        local forward=(e.position[1]-p.x)*math.sin(p.yaw)+(e.position[3]-p.z)*math.cos(p.yaw)
        lo,hi=math.min(lo,forward-(e.scale or 1)*1.6/2),math.max(hi,forward+(e.scale or 1)*1.6/2)
    end
    check(hi-lo>=h.length-1.1 and hi-lo<=h.length+.1 and math.abs(lo+hi)<.7,string.format('%s: the seams cover the length of the footprint (%.1f m of %.1f m)',h.id,hi-lo,h.length))
    check(beacons[1].environment_animation.lamp and beacons[1].environment_animation.fixed,h.id..': the beacon is a lamp bound to the hazard')
    -- a beacon is read as the warning of the field AFTER it: it stands before its own field (the bend makes the along-distance a chord, so the test uses the straight distance
    -- to the middle of the footprint) and never inside the footprint (+ 2 m) of the other one
    local function around(o) -- straight distance from the beacon to the middle of the footprint of o
        local po=track.points[o.node]
        local mid=(track.points[o.node].width or track.width)/2+(track.points[o.node].shoulder or track.shoulder)-.25-o.reach/2
        local mx=po.x+math.cos(po.yaw)*o.side*mid
        local mz=po.z-math.sin(po.yaw)*o.side*mid
        return math.sqrt((beacons[1].position[1]-mx)^2+(beacons[1].position[3]-mz)^2)
    end
    local own=around(h)
    check(own>h.length/2+1 and own<=36,string.format('%s: its beacon stands %.1f m from the middle of its own field (before it, at most 36 m)',h.id,own))
    for _,o in ipairs(fields) do
        if o~=h then check(around(o)>o.length/2+2,string.format('%s: its beacon is not beside the field %s (%.1f m from its middle)',h.id,o.id,around(o))) end
    end
end
print('RAZORLINE RIVETS PASS: '..checks..' assertions on placement, timing, fairness, the grip window and the hardware')
return checks
