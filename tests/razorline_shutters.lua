-- Razorline Riot H1 RAZORLINE SHUTTERS (Sprint 6 R02-T09): two sliding gates on the ring straight that narrow one side lane at a time. Nothing here is a second hazard engine:
-- the phases come from gimmicks.stage/extent/piston, the contact from the real gimmicks.collide, the hardware from the track's own life and landmark data.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local gimmicks=require 'game.core.track.gimmicks'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local track=require 'game.worlds.metal.razorline_riot.track'
local life=require 'game.worlds.metal.razorline_riot.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local shutters={}
for _,h in ipairs(track.timed_hazards) do if h.id:find('^razor_shutter_') then shutters[#shutters+1]=h end end
check(#shutters==2,'Razorline Riot has two Razorline Shutters (H1)')
local a,b=shutters[1],shutters[2]
-- Where: the ring straight after the Cutline Alley rejoins (mark cutline_exit 306) and before the gate at 328, nowhere near another hazard row, ramp, pit mouth or route mouth.
local cutline_exit,ring_end=track.marks.cutline_exit,track.marks.ring_end
for _,h in ipairs(shutters) do
    check(h.kind=='gate','a shutter is the shared `gate` kind (slides in from the wall), not a new mechanism ('..h.id..')')
    check(h.node>cutline_exit+4 and h.node<ring_end-3,'a shutter stands on the ring straight, clear of the Cutline Alley rejoin and of the next gate ('..h.id..' at '..h.node..')')
    for _,o in ipairs(track.timed_hazards) do
        if o.id~=h.id and not o.id:find('^razor_shutter_') then check(math.abs(o.node-h.node)>40,'no press or jet within 40 nodes of '..h.id) end
    end
    for _,ramp in ipairs(track.ramps) do if ramp.node then check(math.abs(ramp.node-h.node)>60,'no road ramp near '..h.id) end end
    local p=track.points[h.node]
    check(p.width==15 and (p.shoulder or track.shoulder)==3,'the straight is the 15 m road with its 3 m shoulder')
end
check(a.side==-b.side,'the two shutters close opposite sides (one half of the road is always open)')
-- Timing: whole beats of 176 BPM, a warning of at least 1.0 s before anything solid, a cooldown.
local beat=60/176
check(math.abs(a.period/beat-16)<.02 and math.abs(a.telegraph/beat-4)<.02,'16 beats per cycle, 4 beats of warning')
check(math.abs(((b.offset-a.offset)%a.period)-a.period/2)<.01,'the second shutter is half a cycle behind the first')
local function phases(h)
    local start=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
    local first,live,warn_from
    for i=0,math.floor(h.period*240) do
        local t=start+i/240
        if gimmicks.extent(h,t)>0 then first=first or i/240;live=(live or 0)+1/240 end
    end
    return first,live,h.period-first-live
end
for _,h in ipairs(shutters) do
    local warning,live,cooldown=phases(h)
    check(warning>=1.0,string.format('%s: at least 1 s of warning before the leaf is solid (%.2f s)',h.id,warning))
    check(live>=1.4 and live<=3.0,string.format('%s: live %.2f s per cycle (1.4-3.0 s)',h.id,live))
    check(cooldown>=1.2,string.format('%s: cooldown %.2f s',h.id,cooldown))
    -- the leaf creeps through the warning but stays over the shoulder: its front never passes the road edge before it is solid
    local width,shoulder=track.points[h.node].width,track.points[h.node].shoulder or track.shoulder
    local edge_reach=h.reach-(shoulder-.25)                           -- reach that lies on the asphalt
    local worst=0
    local telegraph_from=h.period-h.telegraph-h.strike-h.extended-h.retract
    for i=0,math.floor(h.telegraph*100)-1 do
        local t=telegraph_from+i/100+(h.offset or 0)
        worst=math.max(worst,(gimmicks.piston(h,t))*h.reach)
    end
    check(worst<=shoulder-.25,'the creeping leaf stays over the shoulder while it warns ('..string.format('%.2f',worst)..' m from the wall, the asphalt begins '..(shoulder-.25)..' m from it)')
    check(edge_reach>0 and width-edge_reach>=8,'only the outer side lane is closed: '..string.format('%.2f',edge_reach)..' m of the '..width..' m asphalt')
end
-- Never a full closure: at every moment the free width of the road is the road minus what the live leaves cover; with both out the middle stays open.
local worst=math.huge
for i=0,math.floor(a.period*50) do
    local t=i/50
    local free=track.points[a.node].width
    for _,h in ipairs(shutters) do
        local wall=track.points[h.node].width/2+(track.points[h.node].shoulder or track.shoulder)-.25
        free=free-math.max(0,gimmicks.extent(h,t)-(wall-track.points[h.node].width/2))
    end
    worst=math.min(worst,free)
end
check(worst>=8,string.format('the free width never drops under 8 m (worst %.2f of 15 m)',worst))
-- The real contact: a kart in the closed lane is hit while the leaf stands out, a kart in the open lane, in the middle or while the leaf is parked is never hit.
local function hit(h,lateral,t)
    local node=track.points[h.node]
    local k={x=node.x+math.cos(node.yaw)*lateral,z=node.z-math.sin(node.yaw)*lateral,y=(node.y or 0)+.28,vx=0,vz=0,speed=0,yaw=node.yaw,grounded=true}
    local session={karts={k},track={points=track.points,width=track.width,shoulder=track.shoulder,timed_hazards={h}},clock={time=t},hazard_hits={{}},zone_state={{}},bus=events.new()}
    local struck=false
    events.on(session.bus,'hazard_hit',function() struck=true end)
    gimmicks.collide(session,1)
    return struck
end
for _,h in ipairs(shutters) do
    local live_at=h.period-h.retract-h.extended/2+(h.offset or 0)                    -- the middle of the extended stage
    local idle_at=(h.offset or 0)+.2
    check(hit(h,h.side*5.5,live_at),h.id..': a kart in the closed lane is hit while the leaf stands out')
    check(not hit(h,h.side*5.5,idle_at),h.id..': the same place is free while the leaf is parked')
    check(not hit(h,0,live_at) and not hit(h,-h.side*5.5,live_at),h.id..': the middle and the other side are free while the leaf stands out')
end
-- Hardware: leaf, beacon (a lamp bound to the hazard: the warning without sound), gantry behind the barrier, none of it a collider.
local function entry(id) for _,e in ipairs(life) do if e.id==id then return e end end end
for _,h in ipairs(shutters) do
    local leaf,beacon=entry(h.id..'_leaf'),entry(h.id..'_beacon')
    check(leaf and leaf.asset=='razor-shutter' and leaf.environment_animation.hazard==h.id and leaf.environment_animation.axis=='x','the leaf of '..h.id..' slides on the hazard clock')
    check(leaf.environment_animation.travel==h.reach and math.abs(leaf.environment_animation.sign)==1,'its travel is the reach (visual = footprint)')
    local node=track.points[h.node]
    -- the leaf's inner edge, parked and closed, in the lateral frame of its node: parked behind the wall line, closed exactly on the footprint
    local half=(leaf.scale or 1)*5.0/2
    local function lateral(ext)
        local x,z=leaf.position[1]+math.cos(leaf.yaw)*ext*leaf.environment_animation.sign,leaf.position[3]-math.sin(leaf.yaw)*ext*leaf.environment_animation.sign
        return (x-node.x)*math.cos(node.yaw)-(z-node.z)*math.sin(node.yaw)
    end
    local wall=node.width/2+(node.shoulder or track.shoulder)-.25
    local parked_inner=h.side*lateral(0)-half
    local closed_inner=h.side*lateral(h.reach)-half
    check(math.abs(parked_inner-wall)<.05,string.format('%s: parked, the leaf lies behind the wall line (inner edge %.2f, wall %.2f)',h.id,parked_inner,wall))
    check(math.abs(closed_inner-(wall-h.reach))<.05,string.format('%s: closed, the leaf front is exactly the solid footprint (%.2f, %.2f)',h.id,closed_inner,wall-h.reach))
    check(beacon and beacon.environment_animation.lamp and beacon.environment_animation.hazard==h.id,'the beacon of '..h.id..' is a lamp bound to the hazard')
    local gantry
    for _,l in ipairs(track.landmarks) do
        if l.id:find('^'..h.id..'_gantry') then gantry=l end
    end
    check(gantry and not gantry.collision_boxes,'the gantry of '..h.id..' is a landmark without a collider')
    check(gantry and math.abs(gantry.position.x-(node.x+math.cos(node.yaw)*h.side*wall))<1.5,'the gantry stands at the wall line of '..h.id)
end
print('RAZORLINE SHUTTERS PASS: '..checks..' assertions on placement, timing, never-a-full-closure, contact and hardware')
return checks
