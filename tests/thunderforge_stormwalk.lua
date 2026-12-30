-- THUNDERFORGE STORMWALK CONNECTOR (Sprint 6 T04-T06) and its STORM CROSSWIND, hazard H4 of the track (T04-T12): the wind on the climb of the broken bridge (`stormwalk_wind`, a grate with cue `wind` on the route `broken_bridge`). It carries a kart
-- to the lee side while it blows and touches nothing else; it is announced; it never reaches the main road; and it can be beaten: from the windward side always, from the middle by steering against it.
-- T04-T12: and it must not spoil the jump behind it. With the first field (14 m long, 4 m before the ramp) a kart that steered back took off sideways and missed the landing on the windward side.
-- The real-engine confirmation is T04_T06_evidence and T04_T12_evidence (gamepad runs and races) and `./tools/defold cut-probe --track machine_reign`.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local nav=require 'game.core.ai.navigation'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.machine_reign.track'
local life=require 'game.worlds.metal.machine_reign.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points=track.points
local route,wind
for _,r in ipairs(track.shortcuts) do if r.id=='broken_bridge' then route=r end end
for _,h in ipairs(track.timed_hazards) do if h.cue=='wind' then check(not wind,'one wind on the track'); wind=h end end
check(route.name=='STORMWALK CONNECTOR' and route.label==route.name,'the route shows its name')
check(wind and wind.id=='stormwalk_wind' and wind.kind=='grate' and wind.route==route.id,'the wind stands on the Stormwalk Connector')

-- The warning is there to be seen: a signal that lights up, two windsocks that lift, a gust that crosses the deck.
local parts={}
for _,e in ipairs(life) do local c=e.environment_animation; if c and c.hazard==wind.id then parts[c.lamp and 'lamp' or c.swing and 'swing' or c.grow and 'grow' or '?']=(parts[c.lamp and 'lamp' or c.swing and 'swing' or c.grow and 'grow' or '?'] or 0)+1 end end
check(parts.lamp==1 and parts.swing==2 and parts.grow==1 and not parts['?'],'a lit signal, two windsocks and the gust follow the clock of the wind')
check(gimmicks.sweep_angle(wind,.1)==0 and gimmicks.sweep_angle(wind,wind.period-wind.retract-.1)==wind.open,'the windsocks hang while it is calm and stand out while it blows')

-- The field: a kart at (metres ahead, metres to the left of the middle) at a moment, one step of the zone code.
local quiet=wind.period-wind.telegraph-wind.strike-wind.extended-wind.retract
local blowing=quiet+wind.telegraph+wind.strike+.3
local function step(ahead,left,t,change)
    local s,c=math.sin(wind.yaw),math.cos(wind.yaw)
    local k={x=wind.x+s*ahead+c*left,z=wind.z+c*ahead-s*left,y=wind.y+ahead/11+.28,yaw=wind.yaw,vx=s*22,vz=c*22,speed=22,grounded=true}
    for key,v in pairs(change or {}) do k[key]=v end
    local x,z,vx,vz=k.x,k.z,k.vx,k.vz
    local out={}
    local session={karts={k},track=track,clock={time=t},hazard_hits={{}},zone_state={{}},bus=events.new()}
    for _,name in ipairs({'hazard_hit','grate_enter'}) do events.on(session.bus,name,function(d) out[name]=(out[name] or 0)+1; out.cue=d.cue end) end
    gimmicks.collide(session,1); zones.grates(session,1,1/60); zones.grates(session,1,1/60)
    out.left=((k.x-x)*c-(k.z-z)*s)/2*60; out.ahead=(k.x-x)*s+(k.z-z)*c; out.k=k
    out.same=k.vx==vx and k.vz==vz and k.speed==22 and (k.grip_scale or 1)==1 and (k.yaw_scale or 1)==1 and (k.traction_scale or 1)==1 and (k.speed_scale or 1)==1 and (k.charge_scale or 1)==1 and k.lat_limit==nil
    return out
end
local full=step(0,0,blowing)
check(math.abs(full.left-wind.carry)<.01 and wind.side==-1,'at full strength it carries the kart '..wind.carry..' m/s to the driver\'s left ('..full.left..')')
check(math.abs(full.ahead)<1e-6 and full.same,'it neither slows the kart nor takes grip, steering or drift')
check(not full.hazard_hit,'the wind is never a hit: no penalty, no tyre damage')
check(full.grate_enter==1 and full.cue=='wind','the gust is announced once per pass')
for t=0,quiet+wind.telegraph,.1 do check(step(0,0,t).left==0,'no wind while it is calm or still warning ('..t..' s)') end
check(step(0,0,quiet+wind.telegraph+wind.strike*.8).left<wind.carry,'the gust builds up')
check(step(6,0,blowing).left<wind.carry*.5 and step(-6,0,blowing).left<wind.carry*.5 and step(7.2,0,blowing).left==0,'it fades at both ends of the field')
check(step(0,0,blowing,{grounded=false}).left==0,'a kart in the air is not in the field')
check(step(0,0,blowing,{y=wind.y-6}).left==0,'nor one that already fell off the deck')

-- The main road is the free line: nobody on it feels the wind, at any width, and the race AI on it neither moves aside nor waits for it.
local without={}
for _,h in ipairs(track.timed_hazards) do if h~=wind then without[#without+1]=h end end
local felt=0
for node=route.node-6,route.exit_node+3 do
    local p=points[node]; local half=(p.width or track.width)/2+2          -- the asphalt and 2 m of the shoulder beside it (at the opening the shoulder beyond that is the deck itself)
    for left=-half,half,.5 do for along=0,p.length,1 do
        local k={x=p.x+math.cos(p.yaw)*left+math.sin(p.yaw)*along,z=p.z-math.sin(p.yaw)*left+math.cos(p.yaw)*along,y=(p.y or 0)+.28,grounded=true}
        if gimmicks.on_grate(track,wind,k,blowing) then felt=felt+1 end
    end end
end
check(felt==0,'the wind never reaches the main road ('..felt..')')
local bare=setmetatable({timed_hazards=without},{__index=track})
for node=route.node-8,route.node+8 do for _,t in ipairs({0,quiet+.2,quiet+1.5,blowing}) do
    check(nav.hazard_lane(track,node,0,22,t)==nav.hazard_lane(bare,node,0,22,t),'the lane on the road ignores the wind at node '..node)
end end

-- Where it lies: a driver has 10 m and more to get straight before the ramp, and the hazards before and behind it on the lap are not in reach of the same decision.
local A,B=points[track.marks.bridge_entry],route.points[#route.points]; local H=math.atan2(B.x-A.x,B.z-A.z)
local function chord(x,z) return (x-A.x)*math.sin(H)+(z-A.z)*math.cos(H) end
local first,last=chord(wind.x,wind.z)-wind.length/2,chord(wind.x,wind.z)+wind.length/2
local ramp; for _,r in ipairs(track.ramps) do if r.route==route.id then ramp=r end end
local lip=chord(ramp.frame.x,ramp.frame.z)+ramp.length/2
check(lip-ramp.length-last>=10,'the wind ends 10 m before the ramp ('..(lip-ramp.length-last)..' m)')
for _,h in ipairs(track.timed_hazards) do if h~=wind then
    local before,after=(points[route.node].distance-points[h.node].distance)%track.length,(points[h.node].distance-points[route.exit_node].distance)%track.length
    check(before>=40 or before>track.length/2 and after>=60,h.id..' is clear of the fork and of the merge ('..before..' m, '..after..' m)')
    check(not (h.node>=route.node and h.node<=route.exit_node),h.id..' does not stand on the loop beside the bridge: that is the way of whoever does not want the wind')
end end
-- The signal is a promise: whoever passes the fork while it is dark meets no gust, from 18 m/s on (the jump needs 16.5 at the lip).
local dark=0
for _,speed in ipairs({18,20,22,25,28}) do for t=0,quiet-.01,.05 do for ahead=first-1,last+1,.25 do
    local k={x=A.x+math.sin(H)*ahead,z=A.z+math.cos(H)*ahead,y=wind.y+(ahead-(first+last)/2)/11+.28,grounded=true}
    if gimmicks.blow(wind,k,t+ahead/speed)>0 then dark=dark+1 end
end end end
check(dark==0,'dark at the fork means a calm crossing ('..dark..')')

-- Driving it: a pad driver (pure pursuit) on a line `lane` m to the left of the middle, at every phase of the cycle. His steering answers `late` frames late: 4 = the pad alone, 12 = a reaction of 200 ms.
local env=harness.environment(track)
-- `gate`: drive on until the next gate of the lap is credited (after a fall along the road) and return the seconds, the node of the recovery and whether it fell; lane nil = the main road.
-- `held`: the race clock stands still at `phase` (a gust that never ends). The third result of a crossing is where it lands, metres to the left of the middle.
local function drive(speed,phase,lane,gate,late_by,held)
    local s=runtime.new(world,track,env); manager.start(s.race); manager.step(s.race,3.1)
    local k,d=s.karts[1],s.race.drivers[1]
    for i=2,#s.karts do s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end
    d.next_gate,d.last_gate=route.entry_gate,route.entry_gate-1; s.clock.time=phase
    local line={{A.x-math.sin(H)*36,A.z-math.cos(H)*36}}
    if lane then for _,q in ipairs(route.points) do line[#line+1]={q.x,q.z} end else for n=route.node,route.exit_node do line[#line+1]={points[n].x,points[n].z} end end
    lane=lane or 0
    for n=route.exit_node+1,route.exit_node+8 do line[#line+1]={points[n].x,points[n].z} end
    k.x,k.z,k.y,k.yaw=line[1][1],line[1][2],A.y+.28,H; k.vx,k.vz,k.speed=math.sin(H)*speed,math.cos(H)*speed,speed
    local out,felt_it,late,land=nil,false,{},nil; late_by=late_by or 4
    events.on(s.bus,'special_route_complete',function(q) if q.driver_id==1 then out=true end end)
    for _,name in ipairs({'special_route_failed','recovery'}) do events.on(s.bus,name,function(q) if q.driver_id==1 then out=false end end) end
    events.on(s.bus,'grate_enter',function(q) if q.driver_id==1 then felt_it=true end end)
    local back
    if gate then events.on(s.bus,'recovery',function(q) if q.driver_id==1 then back=true end end) end
    for t=1,60*(gate and 25 or 12) do
        if back==true then
            back=query.nearest(track,k.x,k.z,k.y); check(s.routes[1].fell==nil,'the recovery forgets the fall')
            line={{k.x,k.z}}; for n=back+1,route.exit_node+8 do line[#line+1]={points[n].x,points[n].z} end; lane=0
        end
        local best,seg,u0=1e18,1,0
        for i=1,#line-1 do
            local a,b=line[i],line[i+1]; local dx,dz=b[1]-a[1],b[2]-a[2]
            local u=util.clamp(((k.x-a[1])*dx+(k.z-a[2])*dz)/(dx*dx+dz*dz),0,1); local q=(k.x-a[1]-dx*u)^2+(k.z-a[2]-dz*u)^2
            if q<best then best,seg,u0=q,i,u end
        end
        local i,u,rem=seg,u0,5+k.speed*.14; local tx,tz
        while not tx do
            local a,b=line[i],line[i+1]; local len=math.sqrt((b[1]-a[1])^2+(b[2]-a[2])^2)
            if len*(1-u)>=rem or i>=#line-1 then local f=math.min(1,u+rem/len); tx,tz=a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f else rem=rem-len*(1-u); i=i+1; u=0 end
        end
        local ts=(tx-A.x)*math.sin(H)+(tz-A.z)*math.cos(H); local w=math.max(0,math.min(1,(ts-22)/8,(56-ts)/6))
        tx,tz=tx+math.cos(H)*lane*w,tz-math.sin(H)*lane*w
        late[#late+1]=util.clamp(util.angle(math.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
        runtime.step(s,{throttle=k.speed<speed and 1 or 0,brake=k.speed>speed+2 and .35 or 0,steer=late[math.max(1,#late-late_by)],drift=false,jump=false},1/60,false)
        if held then s.clock.time=phase end
        harness.clamp_walls(track,k,s)
        if not land and chord(k.x,k.z)>lip+10 and k.grounded then land=(k.x-A.x)*math.cos(H)-(k.z-A.z)*math.sin(H) end
        if gate then if d.next_gate~=route.entry_gate then return t/60,back end
        elseif out~=nil then break end
        if (k.x-A.x)*math.sin(H)+(k.z-A.z)*math.cos(H)>95 and k.grounded and k.y>B.y and not gate then return true,felt_it,land end          -- landed on the far side
    end
    return out==true,felt_it,land
end
local lee_lost,met,calm,widest=0,0,0,0
for _,speed in ipairs({22,25}) do for phase=0,wind.period-.01,.6 do
    local over,felt_it=drive(speed,phase,wind.side*1.2)
    check(over,'on the windward side the bridge is always crossed ('..speed..' m/s, phase '..phase..')')
    over=drive(speed,phase,0)
    check(over,'a driver in the middle who steers against the gust gets over ('..speed..' m/s, phase '..phase..')')
    over,felt_it=drive(speed,phase,-wind.side*1.6)
    if felt_it then met=met+1; if not over then lee_lost=lee_lost+1 end else calm=calm+1; check(over,'without a gust the lee side holds, too ('..speed..' m/s, phase '..phase..')') end
end end
check(met>=6 and calm>=6,'both happen: a gust on the deck ('..met..') and a calm crossing ('..calm..')')
check(lee_lost>=met*.3,'on the lee side the gust is a real risk ('..lee_lost..' of '..met..' lost)')
-- The same with the reaction of a human, and the landing behind the jump: the deck ends 2.9 m from the middle.
for _,speed in ipairs({18,22,25}) do for phase=0,wind.period-.01,.4 do for _,lane in ipairs({0,wind.side*1.2}) do
    local over,felt_it,land=drive(speed,phase,lane,nil,12)
    local at='('..speed..' m/s, phase '..phase..', lane '..lane..')'
    check(over,'with 200 ms of reaction the bridge is crossed '..at)
    if felt_it then widest=math.max(widest,math.abs(land or 9)) end
end end end
check(widest<=2.4,'a gust still leaves the landing on the deck, half a metre from its edge at least ('..widest..' m from the middle)')
-- All hazards at once is worse than any real moment; on the bridge that is a gust that never ends (the road is in tests/thunderforge_coils.lua).
for _,speed in ipairs({18,22,25}) do for _,lane in ipairs({0,wind.side*1.2}) do for _,late_by in ipairs({4,12}) do
    local over,felt_it=drive(speed,blowing,lane,nil,late_by,true); check(over and felt_it,'an endless gust still lets a kart through ('..speed..' m/s, lane '..lane..', '..late_by..' frames late)')
end end end
-- The race AI does not know the wind and holds the middle: it must get over and hit the landing, whenever it comes. With the first field 45 of 107 gusts threw a kart off, 119 of 120 of them on the landing.
local gusts=0
for _,speed in ipairs({21,23,24.5}) do for phase=0,wind.period-.01,.3 do
    local s=runtime.new(world,track,env,{difficulty='legendary_set',seed=731,telemetry=false}); manager.start(s.race); manager.step(s.race,3.1)
    local id=2; local k,d,ai=s.karts[id],s.race.drivers[id],s.ai[id]
    for i=1,#s.karts do if i~=id then s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end end
    d.next_gate,d.last_gate=route.entry_gate,route.entry_gate-1; s.clock.time=phase
    k.x,k.z,k.y,k.yaw=A.x-math.sin(H)*3,A.z-math.cos(H)*3,A.y+.28,H; k.vx,k.vz,k.speed=math.sin(H)*speed,math.cos(H)*speed,speed; k.grounded=true
    ai.route,ai.route_state,ai.route_since=route,nil,s.clock.time
    local out,gust
    events.on(s.bus,'special_route_complete',function(q) if q.driver_id==id then out=true end end)
    for _,name in ipairs({'special_route_failed','recovery'}) do events.on(s.bus,name,function(q) if q.driver_id==id and out==nil then out=false end end) end
    events.on(s.bus,'grate_enter',function(q) if q.driver_id==id then gust=true end end)
    for t=1,60*9 do runtime.step(s,nil,1/60,true); harness.clamp_walls(track,k,s,id); if out~=nil then break end end
    if gust then gusts=gusts+1 end
    check(out==true,'the race AI gets over the bridge ('..speed..' m/s, phase '..phase..', gust '..tostring(gust)..')')
end end
check(gusts>=12,'and it met the gust often enough to say so ('..gusts..')')
-- A fall is never a way around the loop: the kart rolls on through the gorge below it and used to come back 100 m further along (1.2 to 2 s faster than on the road). `fall_node` ends that.
check(route.fall_node and route.fall_node>route.node and route.fall_node<route.node+(route.exit_node-route.node)/2,'the route names the node a fall is set back to, in the first half of the loop')
for _,speed in ipairs({22,25}) do
    local road=drive(speed,0,nil,true); local clean=drive(speed,0,0,true); local falls=0
    check(road and clean and clean<road-2,'a clean crossing is faster than the loop ('..tostring(clean)..' s, '..tostring(road)..' s)')
    for _,phase in ipairs({.6,1.2,1.8,2.4}) do
        local time,back=drive(speed,phase,-wind.side*2.2,true)
        if back then falls=falls+1
            check(back<=route.fall_node,'a fall is set back to node '..route.fall_node..' at the latest ('..back..')')
            check(time and time>road+1,'a fall costs more than the loop ('..tostring(time)..' s, the loop '..road..' s)')
        end
    end
    check(falls>0,'the edge of the lee side does lose karts at '..speed..' m/s')
end
-- A kart that only clips the flared mouth and stays on the loop is not remembered as fallen, and a route without the field sets no limit.
do
    local routes=require 'game.core.track.routes'
    local p=points[route.node+3]; local k={x=p.x,z=p.z,y=(p.y or 0)+.28,grounded=true,track_distance=p.distance}
    local d={next_gate=route.entry_gate,laps=0}
    local session={karts={k},race={drivers={d}},routes={{fell={node=route.fall_node,gate=route.entry_gate}}},track=track,bus=events.new()}
    check(routes.recovery_limit(track,k,session.routes[1])==points[route.fall_node].distance,'while the kart is off the deck the limit holds')
    routes.step(session,1,k.x,k.z,1/60)
    check(session.routes[1].fell==nil and routes.recovery_limit(track,k,session.routes[1])==nil,'on the road the fall is forgotten')
    session.routes[1].fell={node=route.fall_node,gate=route.entry_gate}; k.y=.2
    routes.step(session,1,k.x,k.z,1/60)
    check(session.routes[1].fell~=nil,'not in the gorge below the road')
    d.next_gate=route.entry_gate+1; routes.step(session,1,k.x,k.z,1/60)
    check(session.routes[1].fell==nil,'a new gate ends it')
    for _,q in ipairs(track.shortcuts) do check(q.id==route.id or q.fall_node==nil,'only the bridge has the field') end
end
print('THUNDERFORGE STORMWALK PASS: '..checks..' checks; on the lee side the gust takes '..lee_lost..' of '..met..', '..gusts..' gusts met by the AI, landing at most '..string.format('%.1f',widest)..' m off the middle')
