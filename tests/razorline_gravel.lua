-- Razorline Riot H2 GRAVEL & DUST (Sprint 6 R02-T10): two fields of loose gravel on the outside edge of the S of the Razor Bridge. Nothing here is a second hazard engine or a new physics:
-- the phases come from gimmicks.stage/extent, the grip from the real zones.grates window (docs/grip-contract.md row 3b), the hardware from the track's own life data.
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
local fields={}
for _,h in ipairs(track.timed_hazards) do if h.id:find('^gravel_dust_') then fields[#fields+1]=h end end
check(#fields==2,'Razorline Riot has two Gravel & Dust fields (H2)')
local a,b=fields[1],fields[2]

-- Where: the S of the bridge deck (between the marks bridge_top and bridge_descent), the outside of each bend, clear of the boost pad, the neck mark, ramps, the pit and every other hazard.
for _,h in ipairs(fields) do
    check(h.kind=='grate' and h.cue=='gravel','a gravel field is the shared `grate` surface with the gravel cue, not a new mechanism ('..h.id..')')
    check(h.node>track.marks.bridge_top and h.node<track.marks.bridge_descent,h.id..': on the bridge deck S ('..h.node..')')
    local p=track.points[h.node]
    check(p.y>7.9 and p.y<8.1,h.id..': on the level deck')
    for _,o in ipairs(track.timed_hazards) do
        if o.id~=h.id and not o.id:find('^gravel_dust_') then check(math.abs(o.node-h.node)>40,h.id..': no other hazard within 40 nodes ('..o.id..')') end
    end
    for _,pad in ipairs(track.boost_pads) do if pad.node then check(math.abs(pad.node-h.node)>=10,h.id..': a boost pad is at least 10 nodes away') end end
    for _,ramp in ipairs(track.ramps) do if ramp.node then check(math.abs(ramp.node-h.node)>60,h.id..': no road ramp near') end end
    -- the outside of its bend: the sum of the turn of the nodes around it points away from the field's side
    local turn=0
    for i=h.node-3,h.node+3 do
        local p0,p1,p2=track.points[(i-1)%#track.points+1],track.points[i%#track.points+1],track.points[(i+1)%#track.points+1]
        local d=math.atan2(p2.x-p1.x,p2.z-p1.z)-math.atan2(p1.x-p0.x,p1.z-p0.z)
        turn=turn+((d+math.pi)%(2*math.pi)-math.pi)
    end
    check((turn>0 and -1 or 1)==h.side,h.id..': on the OUTSIDE of its bend (side '..h.side..')')
end
check(a.side==-b.side,'the two fields are on opposite sides (a left bend and a right bend)')
check(b.node-a.node>=10,'the two fields are at least 10 nodes apart')

-- Timing: whole beats of 176 BPM, a warning of at least 1.0 s before anything lies on the road, a real quiet time.
check(math.abs(a.period/beat-16)<.02 and math.abs(a.telegraph/beat-4)<.02,'16 beats per cycle, 4 beats of warning')
check(math.abs(((b.offset-a.offset)%a.period)-a.period/2)<.01,'the second field is half a cycle behind the first')
local function phases(h)
    local first,live
    live=0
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
    -- the warning is visible before the road changes: the lamp lights at the telegraph and the extent is still 0 there
    local stage_t=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
    check(gimmicks.extent(h,stage_t+.1)==0,h.id..': nothing lies on the road while the warning starts')
    local _,lit=gimmicks.piston(h,stage_t+.1)
    check(lit,h.id..': the lamp is lit while the field warns')
    check(select(2,gimmicks.piston(h,0.05+(h.offset or 0)))==false,h.id..': the lamp is dark in the cooldown')
end

-- Fairness: never a closure. The field covers the edge only; the racing line of the S (the inside) and at least 4.4 m of the road are free; no grip number is a stop.
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
    local wall=width/2+shoulder-.25
    local free=width-math.max(0,h.reach-(wall-width/2))
    check(free>=4.4,string.format('%s: a free lane of %.2f m of the %.0f m road (at least 4.4 m)',h.id,free,width))
    check(h.reach<=6.5 and h.reach>=4,h.id..': the field is a margin of the road (reach '..h.reach..' m)')
    check(h.penalty==nil and h.push==nil,h.id..': a surface: no penalty, no push, never a hit')
    check(h.grip>=.5 and h.grip<1 and h.traction>=.5 and h.traction<=1 and h.speed>=.8 and h.speed<=1 and h.lat>=5 and h.lat<=12,h.id..': every multiplier leaves the kart drivable')
    check(h.grip==.72 and h.traction==.80 and h.steer==1 and h.lat==9 and h.speed==.93 and (h.charge or 1)==1,h.id..': gravel: grip .72, traction .8, lateral 9 m/s^2, top speed .93, steering and drift untouched')
end

-- Contact: the real window. Live, a grounded kart on the field gets the slots and nothing else (no hit, no push, no reset); cold, in the air, on the line of the S (the inside) it is untouched.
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
    events.on(s.bus,'grate_enter',function(d) if d.hazard_id==h.id then entries=entries+1;check(d.cue=='gravel','grate_enter names the gravel cue (no hot-grate sizzle)') end end)
    local function on(lateral,t,air,forward)
        s.clock.time=t;s.hazard_hits[1]={};stand(h,lateral,forward);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=not air
        k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
        local x,z,hit=k.x,k.z,false
        events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
        gimmicks.collide(s,1);zones.grates(s,1)
        check(not hit and k.speed==20 and k.x==x and k.z==z,h.id..': gravel is never a hit and never moves or slows a kart by itself')
        return k.grip_scale,k.traction_scale,k.yaw_scale,k.lat_limit,k.speed_scale,k.charge_scale
    end
    s.zone_state[1]={}
    local g,tr,st,lat,sp,ch=on(h.side*(wall-h.reach/2),live_t)
    check(math.abs(g-.72)<1e-9 and math.abs(tr-.80)<1e-9 and math.abs(st-1)<1e-9 and lat==9 and math.abs(sp-.93)<1e-9 and math.abs(ch-1)<1e-9,
        h.id..': a kart on live gravel has less grip and traction, a cornering cap and a little less top speed, its steering and drift charge are untouched')
    on(h.side*(wall-h.reach/2),live_t+.05)
    check(entries==1,h.id..': grate_enter fires once per entry ('..entries..')')
    check(on(h.side*(wall-h.reach+tuning.radius*.5+.05),live_t)~=nil,h.id..': a kart with a wheel on the inner edge of the field is on it')
    check(on(h.side*(wall-h.reach-.8),live_t)==nil,h.id..': 0.8 m inside the edge of the field is normal road')
    check(on(0,live_t)==nil and on(-h.side*2.2,live_t)==nil and on(-h.side*4,live_t)==nil,h.id..': the middle, the AI dodge lane (2.2 m on the other side) and the inside of the S are normal road')
    check(on(h.side*(wall-h.reach/2),h.offset+.2)==nil,h.id..': a clean deck (cooldown) is normal road')
    check(on(h.side*(wall-h.reach/2),live_t,true)==nil,h.id..': a kart in the air over the field is not touched')
    check(on(h.side*(wall-h.reach/2),live_t,false,h.length/2+tuning.radius+1)==nil,h.id..': a kart 1 m past the end of the field is not on it')
    s.clock.time=0;s.hazard_hits[1]={};k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
end

-- What you see is where it grips: the slabs and their outlines cover the footprint exactly, the slab is under the road while the deck is clean and the outline grows with the warning.
local function entries_of(id,pattern)
    local out={}
    for _,e in ipairs(life) do if e.environment_animation and e.environment_animation.hazard==id and e.id:find(pattern) then out[#out+1]=e end end
    return out
end
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
    local slabs,warns,beacons=entries_of(h.id,'_slab_'),entries_of(h.id,'_warn_'),entries_of(h.id,'_beacon')
    check(#slabs==4 and #warns==4 and #beacons==1,h.id..': four slabs, four outlines, one beacon')
    local lo,hi=math.huge,-math.huge
    for i,e in ipairs(slabs) do
        local c=e.environment_animation
        check(e.asset=='razor-gravel-patch' and c.axis=='y' and c.sign==1 and c.travel>=.25,h.id..': the slab rises out of the road on the hazard clock')
        check(e.position[2]<p.y-.2,string.format('%s: the slab lies under the road while the deck is clean (%.2f under %.2f)',h.id,e.position[2],p.y))
        check(math.abs(e.position[2]+c.travel-p.y)<.02,h.id..': it rises exactly to the road surface (no float, no sink)')
        local w=warns[i]
        check(w.asset=='razor-gravel-warn' and w.environment_animation.shadow and w.environment_animation.lamp and w.environment_animation.glow and w.unlit,h.id..': the outline is a shadow with a lamp and a glow, unlit')
        check(math.abs(w.position[1]-e.position[1])<.01 and math.abs(w.position[3]-e.position[3])<.01 and w.position[2]>p.y,h.id..': the outline lies over its slab')
        check(math.abs((e.scale or 1)*8-h.reach)<.01,string.format('%s: a slab is as wide as the reach (%.2f m)',h.id,(e.scale or 1)*8))
        local lateral=(e.position[1]-p.x)*math.cos(p.yaw)-(e.position[3]-p.z)*math.sin(p.yaw)
        check(math.abs(h.side*lateral-(wall-h.reach/2))<.5,h.id..': the slabs lie across the footprint (their middle is '..string.format('%.2f',h.side*lateral)..' m from the middle of the road)')
        local forward=(e.position[1]-p.x)*math.sin(p.yaw)+(e.position[3]-p.z)*math.cos(p.yaw)
        lo,hi=math.min(lo,forward-(e.scale or 1)*4/2),math.max(hi,forward+(e.scale or 1)*4/2)
    end
    check(math.abs(hi-lo-h.length)<.5 and math.abs(lo+hi)<.7,string.format('%s: the slabs cover the length of the footprint (%.1f m of %.1f m)',h.id,hi-lo,h.length))
    check(beacons[1].environment_animation.lamp and beacons[1].environment_animation.fixed,h.id..': the beacon is a lamp bound to the hazard')
end
print('RAZORLINE GRAVEL PASS: '..checks..' assertions on placement, timing, fairness, the grip window and the hardware')
return checks
