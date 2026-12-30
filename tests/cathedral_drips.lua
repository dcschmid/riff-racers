-- Cathedral Circuit H4 STONE DRIPS (Sprint 6 C03-T12): one field of wet flagstones on the INSIDE edge of the last bend. Nothing here is a second hazard engine or a new physics: the phases come
-- from gimmicks.stage/extent, the surface from the real zones.grates window (docs/grip-contract.md row 3b), the hardware from the track's own life and landmark data.
-- 1. where (inside of the last bend, after the finale chicane, clear of every gate, respawn, ramp and the other traps; the puddles are tests/test_stone_drips.py)  2. timing (whole beats, a long warning, a short live window, a real pause)
-- 3. fairness (a free lane of at least 11 m, never a hit, no multiplier is a stop, a slick that keeps the speed)  4. the real window (what a kart on the field gets, what it does not)
-- 5. what you see is where it takes grip  6. the field is silent (no free cue in the bank)  7. the safe line against the other traps, also when all four families are live at once.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.cathedral_of_ash.track'
local life=require 'game.worlds.metal.cathedral_of_ash.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local environment=require('tests.lap_harness').environment(track)
local s=runtime.new(world,track,environment)
manager.start(s.race); manager.step(s.race,3.1)
local k=s.karts[1]
local beat=120/world.music.bpm          -- the Cathedral's beat is the 74 BPM of the Doom Metal: the metal world counts 148 (half-time)
local h
for _,x in ipairs(track.timed_hazards) do if x.id=='stone_drips' then h=x end end
check(h~=nil,'the Cathedral Circuit has the Stone Drips field (H4)')
local p=track.points[h.node]
local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
local wall=width/2+shoulder-.25
local function turn_around(node)
    local turn=0
    for i=node-3,node+3 do
        local p0,p1,p2=track.points[(i-1)%#track.points+1],track.points[i%#track.points+1],track.points[(i+1)%#track.points+1]
        local d=math.atan2(p2.x-p1.x,p2.z-p1.z)-math.atan2(p1.x-p0.x,p1.z-p0.z)
        turn=turn+((d+math.pi)%(2*math.pi)-math.pi)
    end
    return turn
end
local function metres(n0,n1)          -- metres of road between two nodes, the short way round the lap
    local lo,hi=math.min(n0,n1),math.max(n0,n1)
    local d=0
    for i=lo,hi-1 do local a,b=track.points[i],track.points[i+1];d=d+math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end
    local lap=d
    for i=hi,#track.points do local a,b=track.points[i],track.points[i%#track.points+1];lap=lap+math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end
    for i=1,lo-1 do local a,b=track.points[i],track.points[i+1];lap=lap+math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end
    return math.min(d,lap-d)
end

-- 1. Where: the last bend of the final nave, on its INSIDE (the apex, the racing line), clear of every gate, respawn, pad, ramp and every other trap, and the puddles of the weather.
check(h.kind=='grate' and h.cue=='drips','stone drips is the shared `grate` surface with the drips cue, not a new mechanism')
local zone
for _,z in ipairs(track.art_zones) do if z.nodes[1]<=h.node and h.node<=z.nodes[2] then zone=z.id end end
check(zone=='final_nave',h.id..': in the final nave ('..tostring(zone)..')')
check(h.node>track.marks.finale_chicane+5,h.id..': after the finale chicane')
check(math.abs(turn_around(h.node))>.5,h.id..': in a real bend (the last one: '..string.format('%.2f',turn_around(h.node))..' rad over seven nodes)')
check((turn_around(h.node)>0 and 1 or -1)==h.side,h.id..': on the INSIDE of its bend (side '..h.side..'): the apex, not the shy outside the other fields keep to')
for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=3,h.id..': three nodes from every gate ('..g.node..')') end
for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=3,h.id..': three nodes from every respawn ('..r.node..')') end
for _,pad in ipairs(track.boost_pads) do if pad.node then check(math.abs(pad.node-h.node)>=5,h.id..': a boost pad is at least 5 nodes away ('..pad.id..')') end end
for _,ramp in ipairs(track.ramps) do if ramp.node then check(math.abs(ramp.node-h.node)>=20,h.id..': no road ramp within 20 nodes') end end
for _,route in ipairs(track.shortcuts) do check(h.node<route.node-3 or h.node>route.exit_node+3,h.id..': clear of the shortcut '..route.id) end
for _,ramp in ipairs(track.ramps) do
    if ramp.node then check(metres(ramp.node,h.node)>=400,h.id..': a jump landing is not followed by the field ('..ramp.id..' is '..string.format('%.0f',metres(ramp.node,h.node))..' m of road away)') end
end
check(h.node>track.pitlane.entry_node+20,h.id..': the pit entry is 20 nodes behind it (pit-bound karts never pass it)')
-- 2. Timing: whole beats of 74 BPM, a warning of three beats before anything lies on the road, a short live window, a real pause.
check(math.abs(h.period/beat-10)<.02 and math.abs(h.telegraph/beat-3)<.02,'10 beats per cycle, 3 beats of warning')
check(((h.offset or 0)/beat)%1<.02 or ((h.offset or 0)/beat)%1>.98,h.id..' starts on a beat')
local function phases(x)
    local first,live=nil,0
    for t=0,x.period,.005 do
        if gimmicks.extent(x,t+(x.offset or 0))>0 then live=live+.005;first=first or t end
    end
    return first,live
end
local first,live=phases(h)
check(h.telegraph>=1.0,string.format('%s: a warning of %.2f s',h.id,h.telegraph))
check(live>=1.2 and live<=2.0,string.format('%s: live %.2f s per cycle (1.2-2.0 s)',h.id,live))
check(h.period-live-h.telegraph>=1.2,string.format('%s: at least 1.2 s of quiet (%.2f s)',h.id,h.period-live-h.telegraph))
check(h.period/beat~=12,'its own cycle: not the fog\'s 12 beats, so the two surfaces never run in step')
local stage_t=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
check(gimmicks.extent(h,stage_t+.1)==0,h.id..': nothing lies on the road while the warning starts')
local _,lit=gimmicks.piston(h,stage_t+.1)
check(lit,h.id..': the lamp is lit while the field warns')
check(select(2,gimmicks.piston(h,.05+(h.offset or 0)))==false,h.id..': the lamp is dark in the cooldown')

-- 3. Fairness: never a closure. The field covers the inside margin only: at least 11 m of the road are free, nothing is a hit, no multiplier is a stop, and the speed is the driver's.
local free=width-math.max(0,h.reach-(wall-width/2))
check(free>=11,string.format('%s: a free lane of %.2f m of the %.0f m road (at least 11 m)',h.id,free,width))
check(h.reach>=7 and h.reach<=9 and h.length>=10 and h.length<=12,h.id..': a margin of the road, not a closure (reach '..h.reach..' m, length '..h.length..' m)')
check(h.penalty==nil and h.push==nil,h.id..': a surface: no penalty, no push, never a hit')
check(h.grip>=.5 and h.grip<1 and h.traction>=.5 and h.traction<=1 and h.speed>=.8 and h.speed<=1 and h.lat>=5 and h.lat<=12 and h.steer>=.8 and h.steer<=1.25,h.id..': every multiplier leaves the kart drivable')
check(h.grip==.62 and h.traction==.72 and h.steer==.92 and h.lat==8.0 and h.speed==1.0 and (h.charge or 1)==1,h.id..': stone drips: grip .62, traction .72, steering .92, lateral 8 m/s^2, top speed and drift charge untouched')
-- the other kind of surface: a slick (the lowest grip and the lowest cornering cap of the lap), no drag (the fog: .96)
for _,o in ipairs(track.timed_hazards) do
    if o.kind=='grate' and o.id~=h.id then
        check(h.grip<o.grip and h.lat<o.lat and h.speed>o.speed,h.id..': a slick, not a film: less grip, a lower cap and no drag against '..o.id)
    end
end
-- a kart that holds the R 40 m bend at the speed cap asks for more than the field gives: it runs a little wide, it is never stopped
local radius=0
do
    local a,b,c=track.points[h.node-2],track.points[h.node],track.points[h.node+2]
    local ab,bc,ca=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2),math.sqrt((c.x-b.x)^2+(c.z-b.z)^2),math.sqrt((c.x-a.x)^2+(c.z-a.z)^2)
    local area=math.abs((b.x-a.x)*(c.z-a.z)-(c.x-a.x)*(b.z-a.z))/2
    radius=ab*bc*ca/(4*area)
end
check(radius>30 and radius<60,string.format('the last bend has a radius of %.0f m (30-60 m)',radius))
check(p.speed^2/radius>h.lat,string.format('at the speed cap (%.0f m/s) the bend asks for %.1f m/s^2: more than the field gives (%.0f), so the slick matters',p.speed,p.speed^2/radius,h.lat))
check(p.speed^2/radius-h.lat<6,'and the surplus is small (it runs wide by a metre, it does not leave the road)')

-- 4. The real window. Live, a grounded kart on the field gets the slots and nothing else (no hit, no push, no reset); cold, in the air, off the field it is untouched.
local function stand(lateral,forward)
    k.x,k.z,k.y=p.x+math.cos(p.yaw)*lateral+math.sin(p.yaw)*(forward or 0),p.z-math.sin(p.yaw)*lateral+math.cos(p.yaw)*(forward or 0),(p.y or 0)+.28
end
local live_t=first+(h.offset or 0)+.2
local entries=0
events.on(s.bus,'grate_enter',function(d) if d.hazard_id==h.id then entries=entries+1;check(d.cue=='drips','grate_enter names the drips cue (no hot-grate sizzle)') end end)
local function on(lateral,t,air,forward)
    s.clock.time=t;s.hazard_hits[1]={};stand(lateral,forward);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=not air
    k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
    local x,z,hit=k.x,k.z,false
    events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
    gimmicks.collide(s,1);zones.grates(s,1)
    check(not hit and k.speed==20 and k.x==x and k.z==z,h.id..': the drips are never a hit and never move or slow a kart by themselves')
    return k.grip_scale,k.traction_scale,k.yaw_scale,k.lat_limit,k.speed_scale,k.charge_scale
end
s.zone_state[1]={}
local g,tr,st,lat,sp,ch=on(h.side*(wall-h.reach/2),live_t)
check(math.abs(g-.62)<1e-9 and math.abs(tr-.72)<1e-9 and math.abs(st-.92)<1e-9 and lat==8.0 and math.abs(sp-1)<1e-9 and math.abs(ch-1)<1e-9,
    h.id..': a kart on live drips has much less grip, less traction and steering and a cornering cap; its top speed and drift charge are untouched')
on(h.side*(wall-h.reach/2),live_t+.05)
check(entries==1,h.id..': grate_enter fires once per entry ('..entries..')')
check(on(h.side*(wall-h.reach+tuning.radius*.5+.05),live_t)~=nil,h.id..': a kart with a wheel on the inner edge of the field is on it')
check(on(h.side*(wall-h.reach-.8),live_t)==nil,h.id..': 0.8 m inside the edge of the field is normal road')
check(on(0,live_t)==nil and on(-h.side*2.2,live_t)==nil and on(-h.side*4,live_t)==nil,h.id..': the middle, the AI dodge lane (2.2 m on the other side) and the outside of the bend are normal road')
check(on(h.side*(wall-h.reach/2),(h.offset or 0)+.2)==nil,h.id..': a clean road (cooldown) is normal road')
check(on(h.side*(wall-h.reach/2),(h.offset or 0)+h.period-h.telegraph-h.strike-h.extended-h.retract+h.telegraph*.9)==nil,h.id..': the warning does not take grip yet')
check(on(h.side*(wall-h.reach/2),live_t,true)==nil,h.id..': a kart in the air over the field is not touched')
check(on(h.side*(wall-h.reach/2),live_t,false,h.length/2+tuning.radius+1)==nil,h.id..': a kart 1 m past the end of the field is not on it')
s.clock.time=0;s.hazard_hits[1]={};k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil

-- 5. What you see is where it takes grip: the wet flagstones over exactly the footprint (they stand up while the field is live), the rings that gather while it warns, one beacon on the barrier before it,
-- the gutter gallery and its three spouts behind the barrier at the field.
local function entries_of(pattern)
    local out={}
    for _,e in ipairs(life) do if e.environment_animation and e.environment_animation.hazard==h.id and e.id:find(pattern) then out[#out+1]=e end end
    return out
end
local function frame(q,x,z) return (x-q.x)*math.cos(q.yaw)-(z-q.z)*math.sin(q.yaw),(x-q.x)*math.sin(q.yaw)+(z-q.z)*math.cos(q.yaw) end
local slabs,rings,beacons=entries_of('_slab_%d$'),entries_of('_rings$'),entries_of('_beacon$')
check(#slabs==2 and #rings==1 and #beacons==1 and #entries_of('.')==4,h.id..': two flagstone modules, one ring layer and one beacon: four life models')
local across,along=5.02,3.46          -- cath-stone-drip, metres
local covered,top,bottom=0,-math.huge,math.huge
for _,e in ipairs(slabs) do
    local c=e.environment_animation
    check(e.asset=='cath-stone-drip' and c.type=='timed' and c.axis=='y' and not c.shadow,h.id..': the slab is the wet flagstone module on the hazard\'s own `axis y` clock')
    local lateral,forward=frame(p,e.position[1],e.position[3])
    check(math.abs(h.side*lateral-(wall-h.reach/2))<.1,string.format('%s: the slab is centred on the footprint across (%.2f m from the middle of the road)',h.id,h.side*lateral))
    check(math.abs(across*e.scale-h.reach)<.1,string.format('%s: one module across is the reach (%.2f m)',h.id,across*e.scale))
    check(e.position[2]<p.y-.05 and e.position[2]>p.y-.12,string.format('%s: the dry slab lies %.3f m under the deck',h.id,p.y-e.position[2]))
    check(e.position[2]+c.travel>p.y+.005 and e.position[2]+c.travel<p.y+.05,string.format('%s: the live slab stands %.3f m over the deck',h.id,e.position[2]+c.travel-p.y))
    top=math.max(top,forward+along*e.scale/2);bottom=math.min(bottom,forward-along*e.scale/2)
    covered=covered+along*e.scale
end
check(math.abs((top-bottom)-h.length)<.5 and math.abs(top+bottom)<.3,string.format('%s: the two slabs cover the length of the field (%.2f m, from %.2f to %.2f)',h.id,top-bottom,bottom,top))
local e=rings[1]
do
    local c=e.environment_animation
    local lateral,forward=frame(p,e.position[1],e.position[3])
    check(e.asset=='cath-stone-drip-warn' and c.shadow==true,h.id..': the rings are a `shadow` (they gather while the field warns and are gone through the cooldown)')
    check(math.abs(h.side*lateral-(wall-h.reach/2))<.1 and math.abs(forward)<.5,string.format('%s: the rings are centred on the footprint (%.2f m from the middle of the road, %.2f m along)',h.id,h.side*lateral,forward))
    check(math.abs(4.64*e.scale-h.reach)<.1,string.format('%s: the rings fill the reach (%.2f m)',h.id,4.64*e.scale))
    check(e.position[2]>p.y+.03 and e.position[2]<p.y+.12,h.id..': the rings lie over the road and over the live slabs ('..string.format('%.2f',e.position[2]-p.y)..' m)')
end
local b=beacons[1]
check(b.asset=='cath-beacon-lamp' and b.environment_animation.lamp and b.environment_animation.fixed,h.id..': the beacon is a lamp bound to the hazard')
do
    -- the beacon stands on the barrier line of an earlier node (the road bends, so its own node gives the lateral position; the node it is nearest to gives the distance before the field)
    local bx,bz,near,near_d=b.position[1],b.position[3],nil,math.huge
    for i=h.node-8,h.node do local q=track.points[i];local d=(q.x-bx)^2+(q.z-bz)^2;if d<near_d then near,near_d=i,d end end
    local q=track.points[near]
    local bl=frame(q,bx,bz)
    local before=metres(near,h.node)
    check(before>=h.length/2+8 and before<=h.length/2+30 and math.abs(h.side*bl-wall)<.5,string.format('%s: the beacon stands on the barrier line %.1f m before the field (lateral %.2f m, barrier %.2f m)',h.id,before-h.length/2,h.side*bl,wall))
end
local cornice,spouts
spouts={}
for _,l in ipairs(track.landmarks) do
    local ml,mf=frame(p,l.position.x,l.position.z)
    if l.asset:find('cath-drip-cornice',1,true) and math.abs(mf)<2 then cornice={lateral=ml,along=mf,y=l.position.y} end
    if l.asset:find('cath-drip-spout',1,true) and math.abs(mf)<4 then spouts[#spouts+1]={lateral=ml,along=mf,y=l.position.y} end
end
check(cornice~=nil and h.side*cornice.lateral>wall+.5 and h.side*cornice.lateral<wall+3,h.id..': the gutter gallery stands behind the barrier at the field')
check(#spouts==3,h.id..': three spouts hang from it ('..#spouts..')')
table.sort(spouts,function(a,c) return a.along<c.along end)
for i,sp_ in ipairs(spouts) do
    check(math.abs(sp_.y-4.2)<.05 and math.abs(sp_.along-({-2.7,0,2.7})[i])<.3,h.id..': spout '..i..' hangs from an iron hook of the gutter slab ('..string.format('%.2f',sp_.along)..' m along, y '..sp_.y..')')
    check(h.side*sp_.lateral<wall and h.side*sp_.lateral>wall-h.reach,h.id..': spout '..i..' hangs over the field, not over the barrier ('..string.format('%.2f',h.side*sp_.lateral)..' m)')
end
check(#life>0,'the life data loads')

-- 6. The sound: none. The Cathedral's bank has no free cue for the drips (no water drop in it; the steam vent is cue-free against the gargoyles, rule R11; the structure creak is an accent of the ruined gallery,
-- rule R3), so the field is silent and its warning is the beacon, the rings and the wet slabs (checked above); ambience.lua has an explicit silent branch and tests/audio_hazard_cues.lua knows it.
local ambience_source=assert(io.open('game/core/audio/ambience.lua')):read('*a')
check(ambience_source:find('elseif h.kind=="grate" and (h.cue=="fog" or h.cue=="drips") then',1,true)~=nil,'a drips field has its own (silent) branch in the hazard cues')
local cue_source=assert(io.open('tests/audio_hazard_cues.lua')):read('*a')
check(cue_source:find('hazard.kind=="grate" and (hazard.cue=="fog" or hazard.cue=="drips") then return {} end',1,true)~=nil,'the cue test knows that a drips field plays nothing')

-- 7. The safe line: the nearest other trap is hundreds of metres away, so the field is never one row of a hazard pair, at least 11 m of the road are free all the time, and a moment when all four families
-- (H1 rockfall/jets/bell, H2 fog, H3 shutters, H4 drips) are live at once exists but harms nobody: no two of them share a stretch of road.
local nearest=math.huge
for _,o in ipairs(track.timed_hazards) do if o.id~=h.id then nearest=math.min(nearest,metres(h.node,o.node)) end end
check(nearest>=200,string.format('%s: the nearest other trap is %.0f m of road away (at least 200 m)',h.id,nearest))
local function family(o)
    if o.id=='stone_drips' then return 'H4' elseif o.kind=='gate' then return 'H3' elseif o.cue=='fog' then return 'H2' end
    return 'H1'
end
local together,first_all=0,nil
for t=0,3600,.05 do
    local seen={}
    for _,o in ipairs(track.timed_hazards) do if gimmicks.extent(o,t+(o.offset or 0))>0 then seen[family(o)]=true end end
    if seen.H1 and seen.H2 and seen.H3 and seen.H4 then together=together+1;first_all=first_all or t end
end
check(together>0,string.format('over an hour of race clock all four families are live at the same moment %d times (the first at %.1f s): the combination is real',together,first_all or -1))
for _,a in ipairs(track.timed_hazards) do
    for _,c in ipairs(track.timed_hazards) do
        if a.id<c.id and family(a)~=family(c) then check(metres(a.node,c.node)>=100,string.format('%s and %s share no stretch of road (%.0f m apart): live together they close nothing',a.id,c.id,metres(a.node,c.node))) end
    end
end

print('CATHEDRAL DRIPS PASS: '..checks..' assertions on placement, timing, fairness, the grip window, the hardware, the silence and the four-family combination')
return checks
