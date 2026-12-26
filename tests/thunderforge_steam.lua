-- Thunderforge H2 STEAM VENTS (Sprint 6 T04-T10): two vents that make the outer edge of the Forge bend slick for a moment. The shared `grate` hazard (game/core/track/gimmicks.lua) and the shared surface interface
-- (zones.M.grates, docs/grip-contract.md row 3b), no second hazard engine and no second grip rule.
-- 1. where: on the outside of the bend, clear of gates, respawns, pads, ramps and shortcut mouths, more than half of the road stays dry  2. when: whole beats, 2 s of warning, a short live window, a long pause, and a
-- kart that met one vent live finds the other at rest  3. what it is, on the real zones.grates and gimmicks.collide: grip, drive and a push off the barrier, never speed, steering or a penalty; nothing in the air,
-- nothing during the warning, nothing beside the field  4. what it does, on the real controller: a kart on the edge is thrown off its line, meets no wall, is never set back and has its grip again behind the field, dry and in heavy rain
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local catalog=require 'game.content.catalog'
local entry=catalog.track('machine_reign')
local world=require('game.core.overlay').apply(catalog.world(entry.world_id).config,entry.overlay)
local track=require 'game.worlds.metal.machine_reign.track'
local life=require 'game.worlds.metal.machine_reign.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points,count=track.points,#track.points
local BEAT=60/world.music.bpm
local vents={}
for _,h in ipairs(track.timed_hazards) do if h.id:sub(1,5)=='steam' then vents[#vents+1]=h end end
local function half(node) return (points[node].width or track.width)/2 end
local function wall(node) return half(node)+(points[node].shoulder or track.shoulder)-.25 end
local function turn(node)          -- heading change over five nodes, + = the road bends to the driver's left
    local sum=0
    for i=node-3,node+1 do sum=sum+(points[(i%count)+1].yaw-points[(i-1)%count+1].yaw+math.pi)%(2*math.pi)-math.pi end
    return sum
end

-- 1. Where.
check(#vents==2,'two steam vents ('..#vents..')')
for _,h in ipairs(vents) do
    check(h.kind=='grate' and h.cue=='steam' and not h.solid and not h.route and not h.penalty and not h.push,h.id..' is the shared surface hazard with the steam cue: no penalty, no kick, nothing solid')
    check(h.side*turn(h.node)<-.3,h.id..' blows on the outside of the bend, where the race line is not')
    for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=3,h.id..' is within two nodes of gate '..g.id) end
    for _,r in ipairs(track.respawns) do check(math.abs(points[r.node].distance-points[h.node].distance)>h.length/2+5,h.id..' has a respawn in or right before its field') end
    for _,b in ipairs(track.boost_pads) do check(math.abs(b.node-h.node)>=3,h.id..' is clear of the pad '..b.id) end
    for _,r in ipairs(track.ramps) do if r.node then check(math.abs(r.node-h.node)>=5,h.id..' is far from the ramp '..r.id) end end
    for _,r in ipairs(track.shortcuts) do for _,mouth in ipairs({r.node,r.exit_node}) do check(math.abs(h.node-mouth)>=3,h.id..' is clear of the mouths of '..r.id) end end
    local dry=wall(h.node)-h.reach-tuning.radius*.5+half(h.node)
    check(dry>=11.5,string.format('%s leaves %.1f m of the %.0f m of asphalt dry',h.id,dry,2*half(h.node)))
    check(wall(h.node)-h.reach-tuning.radius>=3.3,h.id..' stays clear of the middle line by more than three metres')
end

-- 2. When.
for _,h in ipairs(vents) do
    for _,key in ipairs({'period','telegraph','offset'}) do check(math.abs(h[key]/BEAT-math.floor(h[key]/BEAT+.5))<1e-6,h.id..': '..key..' is a whole number of beats') end
    check(h.telegraph>=2,h.id..' warns for two seconds: at 25 m/s that is 50 m of road')
    local live,lit=0,0
    for i=0,1599 do
        local t=(h.offset or 0)+i*h.period/1600
        local phase,warn=gimmicks.piston(h,t)
        local stage=gimmicks.stage(h,t)
        if stage=='idle' or stage=='telegraph' then check(gimmicks.extent(h,t)==0,h.id..': harmless while it rests and while it warns') end
        if stage=='telegraph' then check(warn,h.id..': its lamps are lit for the whole warning') end
        if gimmicks.extent(h,t)>0 then live=live+h.period/1600 end
        if warn or phase>.02 then lit=lit+h.period/1600 end
    end
    check(live>1.2 and live<1.8,string.format('%s is live for %.2f s',h.id,live))
    check(lit<h.period*.55,string.format('%s rests in the dark for most of its cycle (lit %.2f of %.0f s)',h.id,lit,h.period))
    local parts,jets={},0
    for _,e in ipairs(life) do local c=e.environment_animation;if c and c.hazard==h.id then parts[e.asset]=c;if e.asset=='tf-steam-jet' then jets=jets+1 end end end
    check(jets==1 and parts['tf-steam-jet'].steam and parts['tf-vent-grate'].lamp and parts['tf-beacon'].lamp,
        h.id..' shows its state three times: the lamps of the field, the beacon and the steam (game/render/steam.vp, tests/test_steam_vents.py)')
end
local first,second=vents[1],vents[2]
local gap=points[second.node].distance-points[first.node].distance
for speed=12,36 do for i=0,159 do
    local t=i*first.period/160
    check(not (gimmicks.extent(first,t)>0 and gimmicks.extent(second,t+gap/speed)>0),string.format('a kart at %d m/s that meets the first vent live finds the second one at rest',speed))
end end

-- 3. What it is.
local s=runtime.new(world,track,harness.environment(track))
manager.start(s.race);manager.step(s.race,3.1)
local k,hits,entered=s.karts[1],0,0
events.on(s.bus,'hazard_hit',function(e) if e.hazard_id:sub(1,5)=='steam' then hits=hits+1 end end)
events.on(s.bus,'grate_enter',function(e) if e.hazard_id:sub(1,5)=='steam' then entered=entered+1 end end)
local KEYS={'grip_scale','yaw_scale','traction_scale','lat_limit','speed_scale','charge_scale'}
local carried=0
local function put(h,lateral,forward,t,air)
    local p,q=points[h.node],points[h.node%count+1]
    local yaw=math.atan2(q.x-p.x,q.z-p.z);local sn,cs=math.sin(yaw),math.cos(yaw)
    k.x,k.z,k.y=p.x+sn*forward+cs*lateral,p.z+cs*forward-sn*lateral,p.y+(air or 0)
    k.vx,k.vz,k.speed,k.grounded=sn*24,cs*24,24,not air
    for _,key in ipairs(KEYS) do k[key]=nil end
    s.clock.time=t
    local x,z=k.x,k.z
    zones.grates(s,1,1/60);gimmicks.collide(s,1)
    local dx,dz=k.x-x,k.z-z;carried=-h.side*(dx*cs-dz*sn)*60          -- m/s toward the middle of the road
    check(k.speed==24 and hits==0,h.id..' never takes speed, is never a hit')
    check(math.abs(dx*sn+dz*cs)<1e-3 and carried>-1e-6 and carried<=h.carry+1e-6,h.id..': it blows a kart off the barrier, never toward it, and never along the road')
    check(k.grip_scale~=nil or carried<1e-9,h.id..': and only on the field while it blows')
    return k.grip_scale~=nil
end
for _,h in ipairs(vents) do
    local live=(h.offset or 0)+h.period-h.retract-h.extended/2
    local warn=(h.offset or 0)+h.period-h.retract-h.extended-h.strike-.05
    local middle=h.side*(wall(h.node)-h.reach/2)
    entered=0
    check(put(h,middle,0,live) and math.abs(carried-h.carry)<.01,h.id..': slick while it blows, and the jet pushes with its full strength in the middle of the field')
    check(h.carry>=2 and h.carry<=6 and h.carry*h.length/12<h.reach,h.id..': even a slow kart (12 m/s) is not blown across the whole field in one visit')
    check(math.abs(k.grip_scale-h.grip)<1e-9 and math.abs(k.traction_scale-h.traction)<1e-9 and math.abs(k.yaw_scale-h.steer)<1e-9 and k.lat_limit==h.lat,h.id..': its numbers reach the kart through the surface interface')
    check(h.grip>=.55 and h.grip<1 and h.steer>=.9 and h.traction>=.7 and not h.lat,h.id..': slick, never ice: the kart still steers and drives, and no cap on its side force (with one it went into the wall in heavy rain)')
    check(k.speed_scale==1 and k.charge_scale==1,h.id..': the top speed and the drift charge stay')
    put(h,middle,0,live+.05);check(entered==1,h.id..' reports a kart once per visit')
    check(not put(h,middle,0,warn),h.id..': dry a moment before it blows')
    check(not put(h,middle,0,(h.offset or 0)+.5),h.id..': dry while it rests')
    check(not put(h,middle,0,live,1.5),h.id..' does not reach a kart in the air')
    check(not put(h,0,0,live) and not put(h,-middle,0,live),h.id..' never reaches the middle line or the inside')
    local edge=wall(h.node)-h.reach-tuning.radius*.5
    check(not put(h,h.side*(edge-.05),0,live) and put(h,h.side*(edge+.05),0,live),h.id..': the lamps along the field are its edge')
    check(not put(h,middle,h.length/2+tuning.radius*.5+.05,live) and not put(h,middle,-h.length/2-tuning.radius*.5-.05,live),h.id..': and so are both its ends')
end

-- 4. What it does: a kart holds a line on the outside of the bend and meets the field while it is live, against the same drive with the vent at rest.
local env=harness.environment(track)
local function smooth(f) f=util.clamp(f,0,1);return f*f*(3-2*f) end
local function trial(h,lane,speed,live,rain)
    local race=runtime.new(world,track,env,{seed=731,weather=rain and {seed=731,override={state='heavy_rain',wetness=1}} or nil})
    manager.start(race.race);manager.step(race.race,3.1)
    local kart,d=race.karts[1],race.race.drivers[1]
    for i=2,#race.karts do race.race.drivers[i].finished=true;race.karts[i].x,race.karts[i].z=3000+i*20,3000 end
    local start,line=h.node-9,{}
    for n=start,h.node+14 do
        local p=points[n];local side=lane*smooth((n-start-1)/5)*(1-smooth((n-h.node-2)/4))
        line[#line+1]={p.x+math.cos(p.yaw)*side,p.z-math.sin(p.yaw)*side}
    end
    local a=points[start]
    kart.x,kart.z,kart.y,kart.yaw=a.x,a.z,a.y+.28,a.yaw;kart.vx,kart.vz,kart.speed=math.sin(a.yaw)*speed,math.cos(a.yaw)*speed,speed
    for _,g in ipairs(track.checkpoints) do if g.node>start then d.next_gate,d.last_gate=g.order,g.order-1;break end end
    local R={walls=0,back=0,wide=0,on=0,path={}}
    events.on(race.bus,'wall_contact',function(e) if e.driver_id==1 then R.walls=R.walls+1 end end)
    events.on(race.bus,'recovery',function(e) if e.driver_id==1 then R.back=R.back+1 end end)
    local rest=(h.period-h.telegraph-h.strike-h.extended-h.retract)/2
    local other=h==first and second or first
    local keep,queue=other.offset,{}
    for tick=1,60*12 do
        local clock=(h.offset or 0)+(live and h.period-h.retract-h.extended/2 or rest)          -- the vent is held in one stage, the other one at rest
        local own=race.clock.time;race.clock.time=clock;other.offset=clock-rest
        local best,seg,part=1e18,1,0
        for i=1,#line-1 do
            local p,q=line[i],line[i+1];local dx,dz=q[1]-p[1],q[2]-p[2]
            local u=util.clamp(((kart.x-p[1])*dx+(kart.z-p[2])*dz)/(dx*dx+dz*dz),0,1)
            local e=(kart.x-p[1]-dx*u)^2+(kart.z-p[2]-dz*u)^2
            if e<best then best,seg,part=e,i,u end
        end
        local i,u,left,tx,tz=seg,part,5+kart.speed*.14
        while true do
            local p,q=line[i],line[i+1];local len=math.sqrt((q[1]-p[1])^2+(q[2]-p[2])^2)
            if len*(1-u)>=left or i>=#line-1 then local f=math.min(1,u+left/len);tx,tz=p[1]+(q[1]-p[1])*f,p[2]+(q[2]-p[2])*f;break end
            left=left-len*(1-u);i=i+1;u=0
        end
        queue[#queue+1]=util.clamp(util.angle(math.atan2(tx-kart.x,tz-kart.z)-kart.yaw)*2,-1,1)          -- a hand reacts a tenth of a second late
        runtime.step(race,{throttle=kart.speed<speed and 1 or 0,brake=kart.speed>speed+2 and .35 or 0,steer=queue[math.max(1,#queue-6)],drift=false,jump=false},1/60,false)
        harness.clamp_walls(track,kart,race)
        race.clock.time=clock
        if gimmicks.on_grate(track,h,kart,clock) then R.on=R.on+1/60 end
        race.clock.time=own
        local n=kart.track_node or h.node;local p=points[n]
        local lateral=(kart.x-p.x)*math.cos(p.yaw)-(kart.z-p.z)*math.sin(p.yaw)
        if n>=h.node-2 and n<=h.node+7 then R.wide=math.max(R.wide,h.side*lateral);R.path[n]=R.path[n] or h.side*lateral end
        if n>=h.node+10 then R.time=tick/60;R.lateral=lateral;R.limit=kart.lat_limit;break end
    end
    other.offset=keep
    return R
end
local most,least,wider=0,math.huge,-math.huge
for _,h in ipairs(vents) do for _,c in ipairs({{-4.5,22},{-6.2,22},{-6.2,26},{-6.2,22,true},{-6.2,26,true}}) do
    local name=string.format('%s, lane %.1f at %d m/s%s',h.id,c[1],c[2],c[3] and ' in heavy rain' or '')
    local dry,wet=trial(h,c[1],c[2],false,c[3]),trial(h,c[1],c[2],true,c[3])
    check(dry.on==0 and wet.on>.35,name..': the run meets the field ('..string.format('%.2f',wet.on)..' s)')
    check(dry.walls==0 and wet.walls==0,name..': no wall')
    check(dry.back==0 and wet.back==0,name..': never set back')
    check(wet.time and wet.time-dry.time<1,name..': it costs well under a second ('..string.format('%.2f',(wet.time or 99)-dry.time)..' s)')
    check(wet.wide<wall(h.node)-tuning.radius,name..': it stays on the road side of the barrier')
    check(math.abs(wet.lateral)<3,name..': ten nodes on the kart is back on its line')
    local moved,out=0,wet.wide-dry.wide
    for n,at in pairs(wet.path) do if dry.path[n] then moved=math.max(moved,math.abs(at-dry.path[n])) end end
    most=math.max(most,moved);least=math.min(least,moved);wider=math.max(wider,out)
end end
check(least>.6,string.format('every run through the steam is thrown off its line (least %.2f m)',least))
check(most<2.5,string.format('but never by more than a kart and a bit (%.2f m)',most))
check(wider<1,string.format('and not toward the wall: the jet holds against the slide (%.2f m farther out)',wider))
for _,h in ipairs(vents) do local free=trial(h,0,26,true);check(free.on==0 and free.walls==0,h.id..': the middle of the road never touches the field') end
print(string.format('THUNDERFORGE STEAM PASS: %d checks; a run through the live field is thrown %.1f to %.1f m off its line, at most %.1f m farther out',checks,least,most,wider))
