-- FROSTFIRE RUN, THERMAL VENT SEQUENCE (Sprint 6 F05-T09, hazard H1, the signature of the track): four rows of two fields on the run-up to the Frostfire Leap (grates with cue `thermal`). The heat runs down one
-- half of the road, row after row, and half a cycle later down the other half. The rule for the driver is one glance: the half that is dark at the first row stays cold, and the middle of the road always is. This file
-- proves that rule on the race clock, that a hot field changes the grip and nothing else, and that no field is hot without a warning. The real-engine runs are in the task report.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local gimmicks=require 'game.core.track.gimmicks'
local controller=require 'game.core.kart.controller'
local tuning=require 'game.core.kart.tuning'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local life=require 'game.worlds.metal.frostfire_run.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points=track.points
local BEAT=60/require('game.worlds.metal.frostfire_run.overlay').music.bpm

-- 1. The pattern: four rows, one field on each half, from 1.4 m beside the middle to the barrier; one clock for all
local rows,fields={},{}
for _,h in ipairs(track.timed_hazards) do if h.cue=='thermal' then
    fields[#fields+1]=h
    if not rows[#rows] or rows[#rows].node~=h.node then rows[#rows+1]={node=h.node} end
    rows[#rows][h.side]=h
end end
check(#fields==8 and #rows==4,'four rows of two fields ('..#fields..' fields, '..#rows..' rows)')
local function wall(n) local p=points[n]; return (p.width or track.width)/2+(p.shoulder or track.shoulder)-.25 end
for i,row in ipairs(rows) do
    check(row[1] and row[-1],'row '..i..' has a field on each half of the road')
    for _,h in ipairs({row[1],row[-1]}) do
        check(h.kind=='grate' and not h.route and not h.solid and not h.penalty and not h.push and not h.carry,h.id..' is a surface: no hit, no kick, nothing solid')
        check(h.grip>=.5 and h.grip<=.7 and h.traction>=.5 and h.traction<=.7 and h.speed>=.5 and h.speed<=.7 and h.lat>=5,h.id..' takes grip, traction and speed, and leaves the kart drivable')
        check(math.abs(wall(h.node)-h.reach-1.4)<.01,h.id..' starts 1.4 m beside the middle and reaches the barrier')
        check(h.period==fields[1].period and h.telegraph>=3*BEAT-.01,h.id..' warns three beats ahead on the common clock')
        check((h.silent==true)==(i>1),h.id..': only the first row speaks')
    end
end
local at={0}; for i=2,#rows do at[i]=at[i-1]; for n=rows[i-1].node,rows[i].node-1 do at[i]=at[i]+points[n].length end end
for i=2,#rows do for _,side in ipairs({1,-1}) do
    local lag=(rows[i][side].offset-rows[i-1][side].offset)%fields[1].period
    local pace=(at[i]-at[i-1])/lag
    check(pace>=22 and pace<=34,string.format('the wave runs from row %d to row %d at the pace of a kart (%.1f m/s)',i-1,i,pace))
end end
-- no fire pad of the run-up lies under a field: the pads stay what they are, the fields decide whether the way to them is hot
for _,pad in ipairs(track.boost_pads) do for i,row in ipairs(rows) do
    local a,b=points[pad.node],points[row.node]
    local d=math.sqrt((a.x-b.x)^2+(a.z-b.z)^2)
    check(d>row[1].length/2+(pad.length or 8)/2,pad.id..' lies clear of row '..i)
end end

-- 2. The clock: warning, hot, cooling, quiet, in that order; the two halves of a row never hot together; the light and the surface read the same clock
local P=fields[1].period
for _,h in ipairs(fields) do
    local order,live,warned={},0,false
    for i=0,math.floor(P/.01) do
        local t=h.offset+i*.01
        local stage=gimmicks.stage(h,t)
        if order[#order]~=stage then order[#order+1]=stage end
        if gimmicks.extent(h,t)>0 then live=live+.01; check(stage~='idle' and stage~='telegraph',h.id..' is hot only after its warning') end
    end
    check(table.concat(order,' '):find('idle telegraph strike extended retract',1,true)==1,h.id..' runs through its stages ('..table.concat(order,' ')..')')
    check(live>=1.2 and live<=2,string.format('%s is hot for %.2f s',h.id,live))
end
for _,row in ipairs(rows) do for i=0,999 do local t=P*i/1000
    check(not (gimmicks.extent(row[1],t)>0 and gimmicks.extent(row[-1],t)>0),'the two halves of a row are never hot together') end end

-- 3. The rule for the driver. A kart that reaches the first row at the time T and drives on at the speed v along one half of the road:
local function hot(side,T,v)
    local first=rows[1][side].length/2+tuning.radius*.5
    for i,row in ipairs(rows) do
        local h=row[side]; local half=h.length/2+tuning.radius*.5
        local a,b=(at[i]-half+first)/v,(at[i]+half+first)/v
        for k=0,math.ceil((b-a)/.02) do if gimmicks.extent(h,T+math.min(b,a+k*.02))>0 then return true end end
    end
    return false
end
for _,v in ipairs({17,18,20,22,25,28,30,34,38}) do
    local both,trap=0,0
    for i=0,342 do local T=20+P*i/343
        local l,r=hot(1,T,v),hot(-1,T,v)
        if l and r then both=both+1 end
        if v>=20 and v<=30 then for side,burnt in pairs({[1]=l,[-1]=r}) do
            if burnt and gimmicks.stage(rows[1][side],T)=='idle' then trap=trap+1 end end end
    end
    check(both==0,'at '..v..' m/s one half of the road is cold all the way at every moment ('..both..' of 343 are not)')
    check(trap==0,'at '..v..' m/s the half that is dark at the first row stays cold ('..trap..' of 343 do not)')
end
-- the middle: 1 m on each side of the centre line is never hot, whatever the clock says
local function kart(node,lateral,along)
    local p,q=points[node],points[node+1]
    local yaw=math.atan2(q.x-p.x,q.z-p.z); local s,c=math.sin(yaw),math.cos(yaw)
    return {x=p.x+s*(along or 0)+c*lateral,z=p.z+c*(along or 0)-s*lateral,y=p.y,yaw=yaw,grounded=true}
end
for _,h in ipairs(fields) do
    for _,lat in ipairs({-.95,-.5,0,.5,.95}) do for i=0,99 do check(not gimmicks.on_grate(track,h,kart(h.node,lat),P*i/100),'the middle of the road is never hot ('..h.id..')') end end
    local live=h.offset+P-h.retract-h.extended/2
    check(gimmicks.on_grate(track,h,kart(h.node,h.side*4),live),h.id..' is hot on its own half')
    check(not gimmicks.on_grate(track,h,kart(h.node,-h.side*4),live),h.id..' never reaches the other half')
    check(gimmicks.on_grate(track,h,kart(h.node,h.side*(wall(h.node)-.6)),live),h.id..' reaches the barrier: no strip beside it that only looks hot')
end

-- 4. The surface: over a hot field the kart loses speed and grip, over a cold one nothing; no hit, no damage, no contact is reported
local function cross(side,live)
    local env=harness.environment(track)
    local s=runtime.new(world,track,env); manager.start(s.race); manager.step(s.race,3.1)
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    local h=rows[1][side]; local k=s.karts[1]; local from=kart(h.node,side*8,-14)          -- 8 m out: past the fire pad
    controller.reset(k,{x=from.x,y=points[h.node].y,z=from.z,yaw=from.yaw}); k.vx,k.vz,k.speed=math.sin(from.yaw)*24,math.cos(from.yaw)*24,24
    s.clock.time=60*P+h.offset+(live and P-h.retract-h.extended/2 or .5)-14/24
    s.race.drivers[1].node=h.node-1
    local bad,entered,grip,slowest=0,0,1,99
    for _,n in ipairs({'hazard_hit','wall_contact','significant_collision'}) do events.on(s.bus,n,function() bad=bad+1 end) end
    events.on(s.bus,'grate_enter',function(e) if e.hazard_id==h.id then entered=entered+1 end end)
    for _=1,70 do
        runtime.step(s,{throttle=1,brake=0,steer=0,drift=false},1/60)
        slowest=math.min(slowest,k.speed)
        if gimmicks.on_grate(track,h,k,s.clock.time) then grip=math.min(grip,k.grip_scale or 1) end
    end
    return slowest,bad,entered,grip
end
for _,side in ipairs({1,-1}) do
    local cold,b0,e0=cross(side,false); local burnt,b1,e1,grip=cross(side,true)
    check(b0==0 and b1==0,'a field reports no hit and no contact')
    check(e0==0 and e1==1,'the driver hears the tyres hiss once, only on a hot field ('..e0..', '..e1..')')
    check(grip<=.65,'a hot field takes grip ('..grip..')')
    check(burnt<cold-5,string.format('a hot field costs speed (%.1f against %.1f m/s)',burnt,cold))
end

-- 5. What the driver sees: under every field a plate as big as the field, on it a glow with the clock of the field, behind the barrier a stack with a flame; beacons at the first row
local plates,parts={},{}
for _,l in ipairs(track.landmarks) do local id=l.id:match('^(lava_vent_%d)_field'); if id then plates[id]=l end; id=l.id:match('^(lava_vent_%d)_stack'); if id then parts[id..'_stack']=l.position end end
for _,e in ipairs(life) do local id,part=e.id:match('^(lava_vent_%d)_(%a+)$'); if id then parts[id..'_'..part]=e; check(e.environment_animation.hazard==id,e.id..' runs on the clock of its own field') end end
for i,row in ipairs(rows) do for _,side in ipairs({1,-1}) do
    local h=row[side]; local plate,glow,flame,stack=plates[h.id],parts[h.id..'_glow'],parts[h.id..'_flame'],parts[h.id..'_stack']
    check(plate and glow and flame and stack,h.id..' has its plate, its glow, its stack and its flame')
    check(math.abs(plate.scale[1]*11.35-h.reach)<.02 and math.abs(plate.scale[3]*9-h.length)<.02,h.id..': the plate is as big as the field')
    local centre=kart(h.node,side*(wall(h.node)-h.reach/2))
    check(math.abs(plate.position.x-centre.x)<.05 and math.abs(plate.position.z-centre.z)<.05,h.id..': the plate lies where the field is')
    check(math.abs(glow.position[1]-plate.position.x)<.05 and math.abs(glow.position[3]-plate.position.z)<.05 and math.abs(glow.scale-plate.scale[1])<.001,h.id..': the glow lies on the plate')
    check(glow.environment_animation.lamp and glow.environment_animation.glow,h.id..': the glow warns before the field is hot')
    local rise=(points[h.node+1].y-points[h.node].y)/points[h.node].length          -- the plate lies on the grade: `pitch` lowers the model's +z end, which points down the road on the left half and up the road on the right
    check(math.abs((plate.pitch or 0)+side*math.atan(rise))<.001 and glow.pitch==plate.pitch,h.id..': plate and glow lie on the grade of the road')
    local dx,dz=stack.x-points[h.node].x,stack.z-points[h.node].z; local yaw=centre.yaw
    check(side*(dx*math.cos(yaw)-dz*math.sin(yaw))>wall(h.node)+1.5,h.id..': the stack stands behind the barrier')
    check((parts[h.id..'_beacon']~=nil)==(i==1),h.id..': a beacon at the first row only')
end end
print('Frostfire thermal checks: '..checks..' PASS')
