-- Razorline Riot H3 CARGO SLIDERS (Sprint 6 R02-T11): two crimson cargo containers that crawl out of a pocket behind the barrier across a marked rail field onto the edge of the long left bend of the Driftwall,
-- one on the inside of the bend, one on the outside. Nothing here is a second hazard engine: the phases come from gimmicks.stage/extent, the contact from the real gimmicks.collide, the hardware from the
-- track's own life data. Run: python3 tools/validation/run_lua.py tests/razorline_sliders.lua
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
local sliders,shutters={},{}
for _,h in ipairs(track.timed_hazards) do
    if h.id:find('^cargo_slider_') then sliders[#sliders+1]=h end
    if h.id:find('^razor_shutter_') then shutters[#shutters+1]=h end
end
check(#sliders==2 and #shutters==2,'Razorline Riot has two Cargo Sliders (H3) and still its two Shutters (H1)')
local a,b=sliders[1],sliders[2]
local beat=60/176
-- Where: the long left bend of the Driftwall (between the marks cut_entry and cut_exit), on the ground, on the 14 m road, clear of the presses, every other hazard row, the ramps, the pit and the route mouths.
for _,h in ipairs(sliders) do
    check(h.kind=='gate','a slider is the shared `gate` kind (a solid that slides in from the wall), not a new mechanism ('..h.id..')')
    check(h.node>track.marks.cut_entry+8 and h.node<track.marks.cut_exit-8,h.id..': in the long bend between the marks cut_entry and cut_exit ('..h.node..')')
    local p=track.points[h.node]
    check((p.y or 0)==0 and p.width==14,h.id..': on the ground, on the 14 m road')
    for _,o in ipairs(track.timed_hazards) do
        if o.id~=h.id and not o.id:find('^cargo_slider_') then check(math.abs(o.node-h.node)>=15,h.id..': at least 15 nodes from '..o.id) end
    end
    for _,ramp in ipairs(track.ramps) do if ramp.node then check(math.abs(ramp.node-h.node)>60,h.id..': no road ramp near') end end
    for _,pad in ipairs(track.boost_pads) do if pad.node then check(math.abs(pad.node-h.node)>=10,h.id..': a boost pad is at least 10 nodes away') end end
    -- recovery points: none in or within two nodes before the footprint (tests/razorline_circuit.lua rule, kept here for the track's own two sliders)
    for _,r in ipairs(track.respawns) do check(not (r.node>=h.node-2 and r.node<=h.node+1),h.id..': recovery point '..r.node..' is outside the footprint') end
end
-- the bend: a left bend (the turn of the nodes around both sliders points toward +lateral); the first slider guards its inside, the second its outside
local function turn(node)
    local t=0
    for i=node-5,node+5 do
        local p0,p1,p2=track.points[(i-1)%#track.points+1],track.points[i%#track.points+1],track.points[(i+1)%#track.points+1]
        local d=math.atan2(p2.x-p1.x,p2.z-p1.z)-math.atan2(p1.x-p0.x,p1.z-p0.z)
        t=t+((d+math.pi)%(2*math.pi)-math.pi)
    end
    return t
end
check(turn(a.node)>.15 and turn(b.node)>.15,'both sliders stand in the long LEFT bend (the nodes turn toward +lateral)')
check(a.side==1 and b.side==-1,'the first slider guards the INSIDE of the bend (side +1), the second the OUTSIDE (side -1): the container slalom')
check(b.node-a.node>=8 and b.node-a.node<=12,'the two sliders are 8 to 12 nodes (about 40 m) apart')
-- Timing: whole beats of 176 BPM, 4 beats of warning, a slow long cycle that is clearly not the Shutters'.
check(math.abs(a.period/beat-28)<.02 and math.abs(a.telegraph/beat-4)<.02,'28 beats per cycle, 4 beats of warning')
check(math.abs(((b.offset-a.offset)%a.period)-a.period/2)<.01,'the second slider runs half a cycle behind the first')
local function phases(h)
    local start=h.period-h.telegraph-h.strike-h.extended-h.retract+(h.offset or 0)
    local first,live
    for i=0,math.floor(h.period*240) do
        if gimmicks.extent(h,start+i/240)>0 then first=first or i/240;live=(live or 0)+1/240 end
    end
    return first,live,h.period-first-live
end
local sh=shutters[1]
for _,h in ipairs(sliders) do
    local warning,live,cooldown=phases(h)
    check(warning>=1.0,string.format('%s: at least 1 s of warning before the container is solid (%.2f s)',h.id,warning))
    check(live>=2.5 and live<=4.8,string.format('%s: out %.2f s per cycle (2.5-4.8 s)',h.id,live))
    check(cooldown>=3.0,string.format('%s: cooldown %.2f s',h.id,cooldown))
    check(h.period>sh.period*1.5,string.format('%s: a slower cycle than the Shutters (%.2f s against %.2f s)',h.id,h.period,sh.period))
    -- a crawl: the fastest the front moves is a few m/s (the Shutters slam at more than 20), and it creeps over the shoulder only while it warns
    local fastest,previous=0,0
    for i=0,math.floor(h.period*240) do
        local e=gimmicks.piston(h,i/240+(h.offset or 0))*h.reach
        if i>0 then fastest=math.max(fastest,math.abs(e-previous)*240) end
        previous=e
    end
    check(fastest<=4.5,string.format('%s: the container crawls (front speed at most %.2f m/s)',h.id,fastest))
    check(fastest*5<(sh.reach-sh.creep)/sh.strike,'the Shutters slam more than five times faster than the slider crawls')
    local width,shoulder=track.points[h.node].width,track.points[h.node].shoulder or track.shoulder
    local telegraph_from=h.period-h.telegraph-h.strike-h.extended-h.retract
    local worst=0
    for i=0,math.floor(h.telegraph*100)-1 do worst=math.max(worst,gimmicks.piston(h,telegraph_from+i/100+(h.offset or 0))*h.reach) end
    check(worst<=shoulder-.25,string.format('%s: the container only creeps over the shoulder while it warns (%.2f m from the wall, asphalt from %.2f m)',h.id,worst,shoulder-.25))
    local on_road=h.reach-(shoulder-.25)
    check(on_road>0 and on_road/width<=.34,string.format('%s: it covers at most a third of the road (%.2f of %d m)',h.id,on_road,width))
    check(h.length<=2.6,h.id..': a narrow stopper (2.4 m along the road): you pass in front of it or behind it')
end
-- Never a full closure and never both out: at every moment the free width is the road minus what the live containers cover.
local worst,both=math.huge,false
for i=0,math.floor(a.period*50) do
    local t=i/50
    local free,out=track.points[a.node].width,0
    for _,h in ipairs(sliders) do
        local p=track.points[h.node]
        local wall=p.width/2+(p.shoulder or track.shoulder)-.25
        local e=math.max(0,gimmicks.extent(h,t)-(wall-p.width/2))
        if e>0 then out=out+1 end
        free=free-e
    end
    worst=math.min(worst,free); if out==2 then both=true end
end
check(worst>=9,string.format('the free width never drops under 9 m (worst %.2f of 14 m)',worst))
check(not both,'the two containers are never out together (a slalom, not a gate)')
-- The real contact: a kart beside the container while it stands out is hit; in front of it or behind it, in the middle, on the other side or while it is parked it is not.
local function hit(h,lateral,forward,t)
    local node=track.points[h.node]
    local k={x=node.x+math.cos(node.yaw)*lateral+math.sin(node.yaw)*forward,z=node.z-math.sin(node.yaw)*lateral+math.cos(node.yaw)*forward,y=(node.y or 0)+.28,vx=0,vz=0,speed=0,yaw=node.yaw,grounded=true}
    local session={karts={k},track={points=track.points,width=track.width,shoulder=track.shoulder,timed_hazards={h}},clock={time=t},hazard_hits={{}},zone_state={{}},bus=events.new()}
    local struck=false
    events.on(session.bus,'hazard_hit',function() struck=true end)
    gimmicks.collide(session,1)
    return struck
end
for _,h in ipairs(sliders) do
    local p=track.points[h.node]
    local wall=p.width/2+(p.shoulder or track.shoulder)-.25
    local live_at=h.period-h.retract-h.extended/2+(h.offset or 0)
    local idle_at=h.period-h.retract-h.extended-h.strike-h.telegraph-.3+(h.offset or 0)
    local in_field=h.side*(wall-h.reach/2)
    check(hit(h,in_field,0,live_at),h.id..': a kart in the field is hit while the container stands out')
    check(not hit(h,in_field,0,idle_at),h.id..': the same place is free while the container is parked')
    check(not hit(h,in_field,h.length/2+tuning.radius+1.0,live_at) and not hit(h,in_field,-(h.length/2+tuning.radius+1.0),live_at),h.id..': a kart before or behind the container (timing) is not hit')
    check(not hit(h,0,0,live_at) and not hit(h,-h.side*5,0,live_at),h.id..': the middle and the other side are free while the container stands out')
end
-- Hardware: rail (the marked side field), container on it, beacon (a lamp bound to the hazard: the warning without sound).
local function entry(id) for _,e in ipairs(life) do if e.id==id then return e end end end
local K=1.15
for _,h in ipairs(sliders) do
    local rail,cargo,beacon=entry(h.id..'_rail'),entry(h.id..'_cargo'),entry(h.id..'_beacon')
    check(rail and rail.asset=='razor-slider-track' and not rail.environment_animation,'the rail of '..h.id..' is static (the marked side field)')
    check(cargo and cargo.asset=='razor-cargo-slider' and cargo.environment_animation.hazard==h.id and cargo.environment_animation.axis=='x','the container of '..h.id..' slides on the hazard clock')
    check(cargo.environment_animation.travel==h.reach and math.abs(cargo.environment_animation.sign)==1,'its travel is the reach (visual = footprint)')
    check(math.abs(cargo.scale-K)<.001 and math.abs(rail.scale-K)<.001,'container and rail share one scale')
    local node=track.points[h.node]
    local wall=node.width/2+(node.shoulder or track.shoulder)-.25
    local function lateral(e,ext)
        local sign=ext and cargo.environment_animation.sign or 0
        local x,z=e.position[1]+math.cos(e.yaw)*(ext or 0)*sign,e.position[3]-math.sin(e.yaw)*(ext or 0)*sign
        return (x-node.x)*math.cos(node.yaw)-(z-node.z)*math.sin(node.yaw)
    end
    local half=1.43*K
    check(math.abs(h.side*lateral(cargo,0)-half-wall)<.05,string.format('%s: parked, the container lies behind the wall line (inner edge %.2f, wall %.2f)',h.id,h.side*lateral(cargo,0)-half,wall))
    check(math.abs(h.side*lateral(cargo,h.reach)-half-(wall-h.reach))<.05,string.format('%s: out, the container front is exactly the solid footprint',h.id))
    local rail_in=h.side*lateral(rail)-4.5*K                                     -- the rail's inner end (4.5 m x scale each way from its middle)
    check(rail_in<=wall-h.reach+.05,string.format('%s: the rail runs at least to the container front (%.2f, front %.2f)',h.id,rail_in,wall-h.reach))
    check(h.side*lateral(rail)+4.5*K>wall+half,h.id..': the rail starts behind the barrier, in the container pocket')
    check(beacon and beacon.environment_animation.lamp and beacon.environment_animation.hazard==h.id,'the beacon of '..h.id..' is a lamp bound to the hazard')
    local bx=(beacon.position[1]-node.x)*math.sin(node.yaw)+(beacon.position[3]-node.z)*math.cos(node.yaw)
    check(bx<-h.length/2-10 and bx>-h.length/2-30,string.format('%s: the beacon stands 10-30 m before the container (%.1f m)',h.id,bx))
    check(not (rail.collision_boxes or cargo.collision_boxes),'life entries carry no collider: the hazard itself is the only solid')
end
print('RAZORLINE SLIDERS PASS: '..checks..' assertions on placement, the crawl, timing, never-a-full-closure, contact and hardware')
return checks
