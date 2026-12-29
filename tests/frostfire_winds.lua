-- FROSTFIRE RUN, ICE BRIDGE WINDS (Sprint 6 F05-T10, hazard H2): a side wind on the climb of the High Road (a grate with cue `icewind` on the route). It carries a kart toward the open lee edge, and the ice on that half
-- of the deck gives less grip while it blows. The rule for the driver: the half to the right of the middle line is always calm. This file proves that rule, that nobody on the Low Road ever feels the wind, that a driver who
-- meets the gust gets out of it by steering against it, that a gust without an end still lets a kart through, that the race AI gets over, and what a fall costs. The real-engine runs are in the task report.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local gimmicks=require 'game.core.track.gimmicks'
local zones=require 'game.core.track.zones'
local query=require 'game.core.track.query'
local nav=require 'game.core.ai.navigation'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local life=require 'game.worlds.metal.frostfire_run.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points=track.points
local BEAT=60/require('game.worlds.metal.frostfire_run.overlay').music.bpm
local route,wind
for _,r in ipairs(track.shortcuts) do if r.id=='high_road' then route=r end end
for _,h in ipairs(track.timed_hazards) do if h.cue=='icewind' then check(not wind,'one wind on the track'); wind=h end end
check(wind and wind.id=='bridge_wind' and wind.kind=='grate' and wind.route==route.id,'the wind stands on the High Road')
check(not wind.solid and not wind.penalty and not wind.push and not wind.steer and not wind.speed and not wind.lat,'it is a surface with a wind over it: no hit, no kick, no brake')

-- 1. What announces it: the kerb and the arrows light up, four streamers lift, the snow runs over the half that is meant. All of it reads the clock of the wind.
local parts={}
for _,e in ipairs(life) do local c=e.environment_animation; if c and c.hazard==wind.id then local kind=c.lamp and 'lamp' or c.swing and 'swing' or c.steam and 'snow' or '?'; parts[kind]=(parts[kind] or 0)+1 end end
check(parts.lamp==2 and parts.swing==4 and parts.snow==1 and not parts['?'],'kerb and arrows, four streamers and the blown snow follow the wind')
local quiet=wind.period-wind.telegraph-wind.strike-wind.extended-wind.retract
local blowing=quiet+wind.telegraph+wind.strike+.3
check(math.abs(wind.period/BEAT-math.floor(wind.period/BEAT+.5))<.001 and wind.telegraph>=4*BEAT-.01,'on the beat, with four beats of warning')
check(quiet>=2 and wind.strike+wind.extended+wind.retract<=2.2,'calm at least as long as it blows')
check(gimmicks.sweep_angle(wind,.1)==0 and gimmicks.sweep_angle(wind,wind.period-wind.retract-.1)==wind.open,'the streamers hang while it is calm and stand out while it blows')
do
    local order={}
    for i=0,599 do local t=wind.period*i/600; local s=gimmicks.stage(wind,t); if order[#order]~=s then order[#order+1]=s end
        if gimmicks.extent(wind,t)>0 then check(s~='idle' and s~='telegraph','it blows only after the warning') end end
    check(table.concat(order,' ')=='idle telegraph strike extended retract','warning, active, cooldown, in that order ('..table.concat(order,' ')..')')
end

-- 2. The field: a kart at (metres ahead, metres to the left of the middle of the DECK) at a moment, two steps of the zone code.
local S={0}; for i=2,#route.points do local a,b=route.points[i-1],route.points[i]; S[i]=S[i-1]+math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end
local function at(s,v)
    local i=1; while i<#S-1 and s>S[i+1] do i=i+1 end
    local a,b=route.points[i],route.points[i+1]; local u=(s-S[i])/(S[i+1]-S[i]); local yaw=math.atan2(b.x-a.x,b.z-a.z)
    return a.x+(b.x-a.x)*u+math.cos(yaw)*v,a.z+(b.z-a.z)*u-math.sin(yaw)*v,a.y+(b.y-a.y)*u,yaw
end
local function place(x,z)          -- metres along the route, metres to the left of its middle
    local best,s,v=1e18,0,0
    for i=1,#S-1 do
        local a,b=route.points[i],route.points[i+1]; local dx,dz,l=b.x-a.x,b.z-a.z,S[i+1]-S[i]
        local u=util.clamp(((x-a.x)*dx+(z-a.z)*dz)/(l*l),0,1); local d=(x-a.x-dx*u)^2+(z-a.z-dz*u)^2
        if d<best then best,s,v=d,S[i]+u*l,((x-a.x)*dz-(z-a.z)*dx)/l end
    end
    return s,v
end
local ws,wv=place(wind.x,wind.z)
local FORK=ws-60          -- the fork, in metres along the route: the wind blows 60 m behind it; what lies before is the lead on the straight (Sprint 6 F05-T15)
local FORK_NODE; do local x,z,y=at(FORK,0); FORK_NODE=query.nearest(track,x,z,y) end
check(wv-wind.width/2>=.39 and wv+wind.width/2<=route.width/2+.01,string.format('the field lies on the lee half, %.1f to %.1f m left of the middle',wv-wind.width/2,wv+wind.width/2))
local function step(ahead,left,t,change)
    local x,z,y,yaw=at(ws+ahead,left)
    local k={x=x,z=z,y=y+.28,yaw=yaw,vx=math.sin(yaw)*22,vz=math.cos(yaw)*22,speed=22,grounded=true}
    for key,v in pairs(change or {}) do k[key]=v end
    local out={}
    local session={karts={k},track=track,clock={time=t},hazard_hits={{}},zone_state={{}},bus=events.new()}
    for _,name in ipairs({'hazard_hit','grate_enter'}) do events.on(session.bus,name,function() out[name]=(out[name] or 0)+1 end) end
    local x0,z0=k.x,k.z
    gimmicks.collide(session,1); zones.grates(session,1,1/60); k.grip_scale,k.traction_scale=1,1; zones.grates(session,1,1/60)          -- the runtime sets the scales back before every step
    out.left=((k.x-x0)*math.cos(yaw)-(k.z-z0)*math.sin(yaw))/2*60; out.ahead=(k.x-x0)*math.sin(yaw)+(k.z-z0)*math.cos(yaw); out.grip,out.traction=k.grip_scale or 1,k.traction_scale or 1
    out.rest=(k.yaw_scale or 1)==1 and (k.speed_scale or 1)==1 and (k.charge_scale or 1)==1 and k.lat_limit==nil and k.speed==22
    return out
end
local full=step(0,wv,blowing)
check(math.abs(full.left-wind.carry)<.02,'at full strength it carries the kart '..wind.carry..' m/s to the driver\'s left ('..full.left..')')
check(math.abs(full.grip-wind.grip)<.02 and math.abs(full.traction-wind.traction)<.02 and full.grip>=.6,'the grip goes down a little through the surface interface ('..full.grip..', '..full.traction..')')
check(math.abs(full.ahead)<1e-2 and full.rest and not full.hazard_hit and full.grate_enter==1,'and nothing else: no push forward or back, no change of steering, speed or drift, no hit')
for t=0,quiet+wind.telegraph,.05 do local s=step(0,wv,t); check(math.abs(s.left)<1e-9 and s.grip==1 and s.traction==1,'no wind and full grip while it is calm or still warning ('..t..' s)') end
for v=-3.6,-.1,.25 do for t=0,wind.period-.01,.1 do local s=step(0,v,t); check(math.abs(s.left)<1e-9 and s.grip==1,'to the right of the middle it is always calm ('..v..' m, '..t..' s)') end end
check(step(0,wv,quiet+wind.telegraph+wind.strike*.5).left<wind.carry*.99,'the gust builds up')
check(step(5.4,wv,blowing).left<wind.carry*.6 and step(-5.4,wv,blowing).left<wind.carry*.6 and step(7.5,wv,blowing).left==0,'it fades at both ends of the field')
check(step(0,wv,blowing,{grounded=false}).left==0 and step(0,wv,blowing,{y=wind.y-6}).left==0,'a kart in the air or below the bridge is not in the field')

-- 3. The Low Road is the free line: nobody on it feels the wind, at any width, and the race AI on it neither moves aside nor waits for it. No other hazard stands on the bridge.
local felt=0
for node=route.node-6,route.exit_node+3 do
    local p=points[node]; local half=(p.width or track.width)/2+1
    for left=-half,half,.5 do for along=0,p.length,1 do
        local k={x=p.x+math.cos(p.yaw)*left+math.sin(p.yaw)*along,z=p.z-math.sin(p.yaw)*left+math.cos(p.yaw)*along,y=(p.y or 0)+.28,grounded=true}
        if gimmicks.on_grate(track,wind,k,blowing) then felt=felt+1 end
    end end
end
check(felt==0,'the wind never reaches the main road ('..felt..')')
local without={}; for _,h in ipairs(track.timed_hazards) do if h~=wind then without[#without+1]=h end end
local bare=setmetatable({timed_hazards=without},{__index=track})
for node=route.node-8,route.exit_node,2 do for _,t in ipairs({0,quiet+.2,quiet+1.5,blowing}) do
    check(nav.hazard_lane(track,node,0,22,t)==nav.hazard_lane(bare,node,0,22,t),'the lane on the road ignores the wind at node '..node)
end end
for _,h in ipairs(without) do for s=0,S[#S],2 do local x,z=at(s,0); local p=h.x and h or points[h.node]
    check((p.x-x)^2+(p.z-z)^2>(h.length and h.length/2 or 2)^2+20^2 or h.route,h.id..' stands clear of the High Road') end
    check(h.route~=route.id,h.id..' is not on the High Road') end

-- 4. A driver on the bridge. Pure pursuit on a line `lane` m to the left of the middle, full throttle up to `speed`, the steering answers `late` frames late; lane nil = the Low Road; `held` = the clock stands still.
local env=harness.environment(track)
local function begin(speed,phase,id,opt)
    local s=runtime.new(world,track,env,opt); manager.start(s.race); manager.step(s.race,3.1)
    for i=1,#s.karts do if i~=id then s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end end
    local k,d=s.karts[id],s.race.drivers[id]; d.next_gate,d.last_gate=route.entry_gate,route.entry_gate-1; s.clock.time=phase
    local x,z,y,yaw=at(0,0); k.x,k.z,k.y,k.yaw=x-math.sin(yaw)*30,z-math.cos(yaw)*30,y+.28,yaw; k.vx,k.vz,k.speed=math.sin(yaw)*speed,math.cos(yaw)*speed,speed; k.grounded=true
    return s,k,d
end
local function drive(speed,phase,lane,late,held)
    local s,k=begin(speed,phase,1); local line={{k.x,k.z}}
    if lane then for q=0,S[#S],3 do local x,z=at(q,lane*math.max(0,math.min(1,(q-FORK-14)/16,(FORK+150-q)/16))); line[#line+1]={x,z} end
    else for n=route.node-2,route.exit_node do line[#line+1]={points[n].x,points[n].z} end end
    for n=route.exit_node+1,route.exit_node+14 do line[#line+1]={points[n].x,points[n].z} end
    local out={wide=0}; local delay={}
    events.on(s.bus,'grate_enter',function(q) if q.driver_id==1 and q.hazard_id==wind.id then out.met=true end end)
    events.on(s.bus,'recovery',function(q) if q.driver_id==1 then out.back=out.back or true end end)
    events.on(s.bus,'special_route_failed',function(q) if q.driver_id==1 then out.lost=true end end)
    local last=points[route.exit_node+8]
    for t=1,60*34 do
        if out.back==true then out.back=query.nearest(track,k.x,k.z,k.y); out.speed_back=k.speed; line={{k.x,k.z}}; for n=out.back+1,route.exit_node+14 do line[#line+1]={points[n].x,points[n].z} end end
        local best,seg,u0=1e18,1,0
        for i=1,#line-1 do
            local a,b=line[i],line[i+1]; local dx,dz=b[1]-a[1],b[2]-a[2]; local u=util.clamp(((k.x-a[1])*dx+(k.z-a[2])*dz)/(dx*dx+dz*dz+1e-9),0,1)
            local q=(k.x-a[1]-dx*u)^2+(k.z-a[2]-dz*u)^2; if q<best then best,seg,u0=q,i,u end
        end
        local i,u,rem=seg,u0,5+k.speed*.14; local tx,tz
        while not tx do
            local a,b=line[i],line[i+1]; local len=math.sqrt((b[1]-a[1])^2+(b[2]-a[2])^2)
            if len*(1-u)>=rem or i>=#line-1 then local f=math.min(1,u+rem/math.max(len,1e-6)); tx,tz=a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f else rem=rem-len*(1-u); i=i+1; u=0 end
        end
        delay[#delay+1]=util.clamp(util.angle(math.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
        runtime.step(s,{throttle=k.speed<speed and 1 or 0,brake=k.speed>speed+2 and .35 or 0,steer=delay[math.max(1,#delay-late)],drift=false,jump=false},1/60,false)
        if held then s.clock.time=phase end
        harness.clamp_walls(track,k,s)
        local q,v=place(k.x,k.z); if lane and not out.back and q>FORK+45 and q<FORK+95 then out.wide=math.max(out.wide,v) end
        if (k.x-last.x)^2+(k.z-last.z)^2<16^2 then out.time=t/60; return out end
    end
    return out
end
local met,calm,widest=0,0,0
for _,speed in ipairs({18,22,25}) do for phase=0,wind.period-.01,.6 do
    local word='('..speed..' m/s, phase '..phase..')'
    for _,lane in ipairs(speed==22 and {-1.6,-.8} or {-.8}) do local o=drive(speed,phase,lane,4); check(o.time and not o.back and not o.lost and not o.met,'on the right half the bridge is crossed without meeting the gust '..word) end
    local o=drive(speed,phase,0,4); check(o.time and not o.back and not o.lost,'a driver in the middle who steers against the gust stays on the deck '..word)
    if o.met then met=met+1; widest=math.max(widest,o.wide) else calm=calm+1 end
end end
check(met>=5 and calm>=8,'both happen in the middle: a gust ('..met..') and a calm crossing ('..calm..')')
check(widest<=3.4,string.format('and the gust leaves the kart inside the kerb (%.1f m from the middle at most)',widest))

-- 5. All hazards at once is worse than any real moment. On the bridge that is a gust that never ends: the right half never feels it and the middle still gets through. (On the road the other hazards stand alone: section 3.)
local kept,endless=0,0
for _,speed in ipairs({18,22,25}) do for _,lane in ipairs({-1.6,-.8,0}) do
    local o=drive(speed,blowing,lane,4,true); check(o.time and not o.back and not o.lost,'an endless gust still lets a kart through ('..speed..' m/s, lane '..lane..')')
    if lane<0 then check(not o.met,'the right half does not even feel it'); kept=kept+1 else check(o.met,'the middle does'); endless=math.max(endless,o.wide) end
end end

-- 6. The race AI does not know the wind. Its line over the bridge runs just beside the field, so on its own it never meets the gust; a kart that is pushed into it is a driver in the middle (section 4) and races are counted in the report.
local gusts=0
for _,speed in ipairs({19,23}) do for phase=0,wind.period-.01,1 do
    local s,k=begin(speed,phase,2,{difficulty='legendary_set',seed=731,telemetry=false}); local ai=s.ai[2]; local out,gust
    ai.route,ai.route_state,ai.route_since=route,nil,s.clock.time
    events.on(s.bus,'special_route_complete',function(q) if q.driver_id==2 then out=true end end)
    for _,name in ipairs({'special_route_failed','recovery'}) do events.on(s.bus,name,function(q) if q.driver_id==2 and out==nil then out=false end end) end
    events.on(s.bus,'grate_enter',function(q) if q.driver_id==2 and q.hazard_id==wind.id then gust=true end end)
    for _=1,60*16 do runtime.step(s,nil,1/60,true); harness.clamp_walls(track,k,s,2); if out~=nil then break end end
    if gust then gusts=gusts+1 end
    check(out==true and not gust,'the race AI gets over the bridge beside the field ('..speed..' m/s, phase '..phase..', gust '..tostring(gust)..')')
end end

-- 7. The recovery: who goes over the edge comes back on the road at the foot of the bridge, rolling, and has lost time against the Low Road; nothing resets a kart that is still on the deck.
local falls=0
for _,speed in ipairs({20,22}) do
    local road=drive(speed,0,nil,4); local clean=drive(speed,0,-.8,4)
    check(road.time and clean.time and clean.time<road.time-1,string.format('a clean crossing is faster than the Low Road (%.1f s, %.1f s)',clean.time or -1,road.time or -1))
    for phase=0,wind.period-.01,1.5 do
        local o=drive(speed,phase,3.2,4)
        if o.back then falls=falls+1
            check(o.back>=FORK_NODE-3 and o.back<=FORK_NODE+6,'a fall is set back to the fork (node '..tostring(o.back)..')')
            check(o.time and o.time>road.time+1,'and costs more than the Low Road ('..tostring(o.time)..' s, the road '..road.time..' s)')
        end
    end
end
check(falls>0,'the outer edge of the lee half does lose karts ('..falls..')')
print('FROSTFIRE WINDS PASS: '..checks..' checks; '..met..' gusts met in the middle, at most '..string.format('%.1f',widest)..' m to the lee, '..string.format('%.1f',endless)..' m in a gust without an end, '..falls..' falls from the outer edge')
