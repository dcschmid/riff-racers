-- Cathedral Circuit H2 STAGE FOG (Sprint 6 C03-T10): two banks of stage haze on the outside of two bends of the ruined gallery. Nothing here is a second hazard engine or a new physics:
-- the phases come from gimmicks.stage/extent, the surface from the real zones.grates window (docs/grip-contract.md row 3b), the hardware from the track's own life data.
-- 1. where (outside of a bend, between the marks, clear of every gate, respawn, pad, ramp, jump and other trap)  2. timing (whole beats, a long warning, a short live window, a real pause)
-- 3. fairness (a free lane of at least 11 m, never a hit, no multiplier is a stop)  4. the real window (what a kart on the field gets, what it does not)  5. what you see is where it takes grip
-- 6. the field is silent (no free cue in the bank)  7. the safe line against the existing traps and the AI's racing line.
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
local fields={}
for _,h in ipairs(track.timed_hazards) do if h.id:find('^stage_fog_') then fields[#fields+1]=h end end
check(#fields==2,'the Cathedral Circuit has two Stage Fog fields (H2)')
local a,b=fields[1],fields[2]
local function turn_around(h)
    local turn=0
    for i=h.node-3,h.node+3 do
        local p0,p1,p2=track.points[(i-1)%#track.points+1],track.points[i%#track.points+1],track.points[(i+1)%#track.points+1]
        local d=math.atan2(p2.x-p1.x,p2.z-p1.z)-math.atan2(p1.x-p0.x,p1.z-p0.z)
        turn=turn+((d+math.pi)%(2*math.pi)-math.pi)
    end
    return turn
end

-- 1. Where: the ruined gallery, on the outside of a bend, clear of the gates, the respawns, the pads, the ramps and every other trap, and the puddles of the weather.
for _,h in ipairs(fields) do
    check(h.kind=='grate' and h.cue=='fog','stage fog is the shared `grate` surface with the fog cue, not a new mechanism ('..h.id..')')
    local zone
    for _,z in ipairs(track.art_zones) do if z.nodes[1]<=h.node and h.node<=z.nodes[2] then zone=z.id end end
    check(zone=='ruined_gallery',h.id..': in the ruined gallery ('..tostring(zone)..')')
    check((turn_around(h)>0 and -1 or 1)==h.side,h.id..': on the OUTSIDE of its bend (side '..h.side..')')
    check(math.abs(turn_around(h))>.1,h.id..': in a real bend')
    for _,o in ipairs(track.timed_hazards) do
        if o.id~=h.id then check(math.abs(o.node-h.node)>=40,h.id..': no other hazard within 40 nodes ('..o.id..')') end
    end
    for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=3,h.id..': three nodes from every gate ('..g.node..')') end
    for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=3,h.id..': three nodes from every respawn ('..r.node..')') end
    for _,pad in ipairs(track.boost_pads) do if pad.node then check(math.abs(pad.node-h.node)>=10,h.id..': a boost pad is at least 10 nodes away') end end
    for _,ramp in ipairs(track.ramps) do if ramp.node then check(math.abs(ramp.node-h.node)>=20,h.id..': no road ramp within 20 nodes') end end
    for _,route in ipairs(track.shortcuts) do check(h.node<route.node-3 or h.node>route.exit_node+3,h.id..': clear of the shortcut '..route.id) end
end
check(a.side==-b.side,'the two fields are on opposite sides (a left bend and a right bend)')
check(b.node-a.node>=40,'the two fields are at least 40 nodes apart')

-- 2. Timing: whole beats of 74 BPM, a warning of three beats before anything lies on the road, a short live window, a real pause.
check(math.abs(a.period/beat-12)<.02 and math.abs(a.telegraph/beat-3)<.02,'12 beats per cycle, 3 beats of warning')
for _,h in ipairs(fields) do check(((h.offset or 0)/beat)%1<.02 or ((h.offset or 0)/beat)%1>.98,h.id..' starts on a beat') end
local function phases(h)
    local first,live
    live=0
    for t=0,h.period,.005 do
        if gimmicks.extent(h,t+(h.offset or 0))>0 then live=live+.005;first=first or t end
    end
    return first,live
end
for _,h in ipairs(fields) do
    local first,live=phases(h)
    check(h.telegraph>=1.0,string.format('%s: a warning of %.2f s',h.id,h.telegraph))
    check(live>=1.2 and live<=2.0,string.format('%s: live %.2f s per cycle (1.2-2.0 s)',h.id,live))
    check(h.period-live-h.telegraph>=1.2,string.format('%s: at least 1.2 s of quiet (%.2f s)',h.id,h.period-live-h.telegraph))
    local stage_t=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
    check(gimmicks.extent(h,stage_t+.1)==0,h.id..': nothing lies on the road while the warning starts')
    local _,lit=gimmicks.piston(h,stage_t+.1)
    check(lit,h.id..': the lamp is lit while the field warns')
    check(select(2,gimmicks.piston(h,.05+(h.offset or 0)))==false,h.id..': the lamp is dark in the cooldown')
end

-- 3. Fairness: never a closure. The field covers the outer edge only: at least 11 m of the road are free, nothing is a hit, no multiplier is a stop.
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
    local wall=width/2+shoulder-.25
    local free=width-math.max(0,h.reach-(wall-width/2))
    check(free>=11,string.format('%s: a free lane of %.2f m of the %.0f m road (at least 11 m)',h.id,free,width))
    check(h.reach>=6 and h.reach<=8,h.id..': the field is a margin of the road (reach '..h.reach..' m)')
    check(h.penalty==nil and h.push==nil,h.id..': a surface: no penalty, no push, never a hit')
    check(h.grip>=.5 and h.grip<1 and h.traction>=.5 and h.traction<=1 and h.speed>=.8 and h.speed<=1 and h.lat>=5 and h.lat<=12 and h.steer>=.8 and h.steer<=1.25,h.id..': every multiplier leaves the kart drivable')
    check(h.grip==.78 and h.traction==.85 and h.steer==.95 and h.lat==9.5 and h.speed==.96 and (h.charge or 1)==1,h.id..': stage fog: grip .78, traction .85, steering .95, lateral 9.5 m/s^2, top speed .96, drift charge untouched')
    -- milder than the gravel of Razorline (grip .72, traction .8, lateral 9, speed .93): a damp film, not stones
    check(h.grip>.72 and h.traction>.80 and h.speed>.93 and h.lat>9,h.id..': milder than the loose gravel of Razorline Riot')
end

-- 4. The real window. Live, a grounded kart on the field gets the slots and nothing else (no hit, no push, no reset); cold, in the air, off the field it is untouched.
local function stand(h,lateral,forward)
    local p=track.points[h.node]
    k.x,k.z,k.y=p.x+math.cos(p.yaw)*lateral+math.sin(p.yaw)*(forward or 0),p.z-math.sin(p.yaw)*lateral+math.cos(p.yaw)*(forward or 0),(p.y or 0)+.28
end
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local width,shoulder=(p.width or track.width),(p.shoulder or track.shoulder)
    local wall=width/2+shoulder-.25
    local first=phases(h)
    local live_t=first+(h.offset or 0)+.2
    local entries=0
    events.on(s.bus,'grate_enter',function(d) if d.hazard_id==h.id then entries=entries+1;check(d.cue=='fog','grate_enter names the fog cue (no hot-grate sizzle)') end end)
    local function on(lateral,t,air,forward)
        s.clock.time=t;s.hazard_hits[1]={};stand(h,lateral,forward);k.speed=20;k.vx,k.vz=math.sin(p.yaw)*20,math.cos(p.yaw)*20;k.grounded=not air
        k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
        local x,z,hit=k.x,k.z,false
        events.on(s.bus,'hazard_hit',function(d) if d.hazard_id==h.id then hit=true end end)
        gimmicks.collide(s,1);zones.grates(s,1)
        check(not hit and k.speed==20 and k.x==x and k.z==z,h.id..': fog is never a hit and never moves or slows a kart by itself')
        return k.grip_scale,k.traction_scale,k.yaw_scale,k.lat_limit,k.speed_scale,k.charge_scale
    end
    s.zone_state[1]={}
    local g,tr,st,lat,sp,ch=on(h.side*(wall-h.reach/2),live_t)
    check(math.abs(g-.78)<1e-9 and math.abs(tr-.85)<1e-9 and math.abs(st-.95)<1e-9 and lat==9.5 and math.abs(sp-.96)<1e-9 and math.abs(ch-1)<1e-9,
        h.id..': a kart on live fog has a little less grip and traction, a cornering cap and a little less top speed, its drift charge is untouched')
    on(h.side*(wall-h.reach/2),live_t+.05)
    check(entries==1,h.id..': grate_enter fires once per entry ('..entries..')')
    check(on(h.side*(wall-h.reach+tuning.radius*.5+.05),live_t)~=nil,h.id..': a kart with a wheel on the inner edge of the field is on it')
    check(on(h.side*(wall-h.reach-.8),live_t)==nil,h.id..': 0.8 m inside the edge of the field is normal road')
    check(on(0,live_t)==nil and on(-h.side*2.2,live_t)==nil and on(-h.side*4,live_t)==nil,h.id..': the middle, the AI dodge lane (2.2 m on the other side) and the inside of the bend are normal road')
    check(on(h.side*(wall-h.reach/2),(h.offset or 0)+.2)==nil,h.id..': a clean road (cooldown) is normal road')
    check(on(h.side*(wall-h.reach/2),(h.offset or 0)+h.period-h.telegraph-h.strike-h.extended-h.retract+h.telegraph*.9)==nil,h.id..': the warning does not take grip yet')
    check(on(h.side*(wall-h.reach/2),live_t,true)==nil,h.id..': a kart in the air over the field is not touched')
    check(on(h.side*(wall-h.reach/2),live_t,false,h.length/2+tuning.radius+1)==nil,h.id..': a kart 1 m past the end of the field is not on it')
    s.clock.time=0;s.hazard_hits[1]={};k.grip_scale,k.yaw_scale,k.traction_scale,k.lat_limit,k.speed_scale,k.charge_scale=nil,nil,nil,nil,nil,nil
end

-- 5. What you see is where it takes grip: one patch over exactly the footprint, one beacon on the barrier before it, one machine behind the barrier at the field.
local function entries_of(id,pattern)
    local out={}
    for _,e in ipairs(life) do if e.environment_animation and e.environment_animation.hazard==id and e.id:find(pattern) then out[#out+1]=e end end
    return out
end
local function frame(p,x,z) return (x-p.x)*math.cos(p.yaw)-(z-p.z)*math.sin(p.yaw),(x-p.x)*math.sin(p.yaw)+(z-p.z)*math.cos(p.yaw) end
for _,h in ipairs(fields) do
    local p=track.points[h.node]
    local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
    local patches,beacons=entries_of(h.id,'_patch$'),entries_of(h.id,'_beacon$')
    check(#patches==1 and #beacons==1 and #entries_of(h.id,'.')==2,h.id..': one patch and one beacon')
    local e=patches[1]
    local c=e.environment_animation
    check(e.asset=='cath-fog-patch' and c.shadow==true,h.id..': the patch is a `shadow` (it gathers while the field warns and is gone through the cooldown)')
    local lateral,forward=frame(p,e.position[1],e.position[3])
    check(math.abs(h.side*lateral-(wall-h.reach/2))<.1 and math.abs(forward)<.5,string.format('%s: the patch is centred on the footprint (%.2f m from the middle of the road, %.2f m along)',h.id,h.side*lateral,forward))
    check(e.position[2]>p.y and e.position[2]<p.y+.2,h.id..': the patch lies just over the road ('..string.format('%.2f',e.position[2]-p.y)..' m)')
    check((e.scale or 1)==1,h.id..': the patch is modelled at the size of the footprint (no scale)')
    check(beacons[1].asset=='cath-beacon-lamp' and beacons[1].environment_animation.lamp and beacons[1].environment_animation.fixed,h.id..': the beacon is a lamp bound to the hazard')
    -- the beacon stands on the barrier line of an earlier node (the road bends, so its own node gives the lateral position; the node it is nearest to gives the distance before the field)
    local bx,bz,near,near_d=beacons[1].position[1],beacons[1].position[3],nil,math.huge
    for i=h.node-8,h.node do local q=track.points[i];local d=(q.x-bx)^2+(q.z-bz)^2;if d<near_d then near,near_d=i,d end end
    local q=track.points[near]
    local bl=frame(q,bx,bz)
    local before=0
    for i=near,h.node-1 do local p0,p1=track.points[i],track.points[i+1];before=before+math.sqrt((p1.x-p0.x)^2+(p1.z-p0.z)^2) end
    check(before>=h.length/2+8 and before<=h.length/2+30 and math.abs(h.side*bl-wall)<.5,string.format('%s: the beacon stands on the barrier line %.1f m before the field (lateral %.2f m, barrier %.2f m)',h.id,before-h.length/2,h.side*bl,wall))
    local machine
    for _,l in ipairs(track.landmarks) do
        if l.asset:find('cath-fog-machine',1,true) then
            local ml,mf=frame(p,l.position.x,l.position.z)
            if math.abs(mf)<2 and h.side*ml>wall then machine=l end
        end
    end
    check(machine~=nil,h.id..': a fog machine stands behind the barrier at the field')
end
check(#life>0,'the life data loads')

-- 6. The sound: none. The Cathedral's bank has no free cue for the fog (the steam vent is cue-free against the gargoyles, rule R11; the structure creak is an accent of the ruined gallery, rule R3; the
-- grate sizzle is not in the bank), so the field is silent and its warning is the beacon and the patch (checked above); ambience.lua has an explicit silent branch and tests/audio_hazard_cues.lua knows it.
local ambience_source=assert(io.open('game/core/audio/ambience.lua')):read('*a')
check(ambience_source:find('elseif h.kind=="grate" and (h.cue=="fog" or h.cue=="drips") then',1,true)~=nil,'a fog field has its own (silent) branch in the hazard cues (shared with Stone Drips since C03-T12)')
local cue_source=assert(io.open('tests/audio_hazard_cues.lua')):read('*a')
check(cue_source:find('hazard.kind=="grate" and (hazard.cue=="fog" or hazard.cue=="drips") then return {} end',1,true)~=nil,'the cue test knows that a fog field plays nothing (and, since C03-T12, no drips field)')

-- 7. The safe line: the nearest other traps are hundreds of metres away, so a field is never one row of a hazard pair, and at least 11 m of the road are free all the time.
local function nearest_other(h)
    local best=math.huge
    for _,o in ipairs(track.timed_hazards) do
        if o.id~=h.id and not o.id:find('^stage_fog_') then
            local d=0
            local lo,hi=math.min(h.node,o.node),math.max(h.node,o.node)
            for i=lo,hi-1 do local p,q=track.points[i],track.points[i+1];d=d+math.sqrt((q.x-p.x)^2+(q.z-p.z)^2) end
            best=math.min(best,d)
        end
    end
    return best
end
for _,h in ipairs(fields) do check(nearest_other(h)>=100,string.format('%s: the nearest other trap is %.0f m of road away (at least 100 m)',h.id,nearest_other(h))) end

print('CATHEDRAL FOG PASS: '..checks..' assertions on placement, timing, fairness, the grip window, the hardware and the silence')
return checks
