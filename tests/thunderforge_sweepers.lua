-- Thunderforge H3 HAMMER SWEEPERS (Sprint 6 T04-T11): two war hammers on the shoulder that turn out over their own half of the road at walking pace. The shared `sweep` hazard (game/core/track/gimmicks.lua,
-- I01-T11) with a `head` and a `park` angle, no second hazard engine.
-- 1. where: the S of the Forge Drop and the long right-hander behind it, on opposite sides, clear of gates, respawns, pads, ramps, shortcut mouths and puddles  2. when: whole beats, 2 s of harmless warning, slower than
-- any other hazard of the track, at rest when the field of the first lap comes through  3. what it is, on the real gimmicks.collide: the other half of the road is never touched, the warning and the parked hammer push but
-- never hit, the moving one hits once, on the grade too, and never a kart in the air  4. what it does, on the real controller: the free half and the slalom between both hammers at racing speed, waiting in front of
-- a hammer, and a run into one: no wall, nobody set back
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local gimmicks=require 'game.core.track.gimmicks'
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
local R=tuning.radius
local hammers,others={},{}
for _,h in ipairs(track.timed_hazards) do if h.id:sub(1,14)=='hammer_sweeper' then hammers[#hammers+1]=h elseif not h.route then others[#others+1]=h end end
local function half(node) return (points[node].width or track.width)/2 end
local function wall(node) return half(node)+(points[node].shoulder or track.shoulder)-.25 end
local function stage_at(h,name,u)          -- the race clock at the share `u` of a stage
    local t=(h.offset or 0)+h.period-h.telegraph-h.strike-h.extended-h.retract
    if name=='idle' then return (h.offset or 0)+u*(t-(h.offset or 0)) end
    for _,s in ipairs({'telegraph','strike','extended','retract'}) do if s==name then return t+u*h[s] end;t=t+h[s] end
end

-- 1. Where.
check(#hammers==2,'two Hammer Sweepers ('..#hammers..')')
local a,b=hammers[1],hammers[2]
check(a.side==-b.side,'they stand on opposite sides: with both out the way is a slalom')
local apart=points[b.node].distance-points[a.node].distance
check(apart>=80 and apart<=130,string.format('%.0f m between them: room to change sides',apart))
for _,h in ipairs(hammers) do
    check(h.kind=='sweep' and h.head and h.head>h.radius and not h.route,h.id..' is the shared sweep with a hammer head')
    for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=3,h.id..' is within two nodes of gate '..g.id) end
    for _,r in ipairs(track.respawns) do check(math.abs(points[r.node].distance-points[h.node].distance)>h.length/2+5,h.id..' has a respawn in or right before its field') end
    for _,p in ipairs(track.boost_pads) do check(math.abs(p.node-h.node)>=3,h.id..' is clear of the pad '..p.id) end
    for _,r in ipairs(track.ramps) do if r.node then check(math.abs(r.node-h.node)>=5,h.id..' is far from the ramp '..r.id) end end
    for _,r in ipairs(track.shortcuts) do for _,mouth in ipairs({r.node,r.exit_node}) do check(math.abs(h.node-mouth)>=3,h.id..' is clear of the mouths of '..r.id) end end
    for _,o in ipairs(others) do check(math.abs(points[o.node].distance-points[h.node].distance)>=h.length/2+o.length/2+30,h.id..' and '..o.id..' never have to be read at the same moment') end
    local free=wall(h.node)-h.reach+half(h.node)
    check(free>=9.5,string.format('%s leaves %.1f m of the %.0f m of asphalt free, whatever the clock says',h.id,free,2*half(h.node)))
    check(wall(h.node)-h.reach>=.5,h.id..' never reaches the middle line')
end

-- 2. When.
local function tip_speed(h) local top=0;for i=0,599 do local t=stage_at(h,'strike',i/600);top=math.max(top,(gimmicks.sweep_angle(h,t+.004)-gimmicks.sweep_angle(h,t))/.004*(h.arm+h.head)) end;return top end
for _,h in ipairs(hammers) do
    for _,key in ipairs({'period','telegraph','strike','extended','retract','offset'}) do check(math.abs(h[key]/BEAT-math.floor(h[key]/BEAT+.5))<1e-6,h.id..': '..key..' is a whole number of beats') end
    check(h.telegraph>=2,h.id..' warns for two seconds: at 25 m/s that is 50 m of road')
    local live=0
    for i=0,2399 do
        local t=(h.offset or 0)+i*h.period/2400
        local stage=gimmicks.stage(h,t)
        if gimmicks.extent(h,t)>0 then live=live+h.period/2400 end
        if stage=='idle' or stage=='telegraph' then check(gimmicks.extent(h,t)==0,h.id..': harmless while it rests and while it warns') end
        check(gimmicks.extent(h,t)<=h.reach+.01,h.id..': never farther out than the painted field')
    end
    check(h.penalty>=.65 and h.penalty<=.75,h.id..': a hit takes about a third of the speed')
    check(live<=h.period*.45,string.format('%s is out %.1f of %.0f s',h.id,live,h.period))
    check(h.strike>=2.4 and tip_speed(h)<10,string.format('%s crawls: %.1f s out, its head is at most %.1f m/s fast, a kart is three times faster',h.id,h.strike,tip_speed(h)))
    for _,o in ipairs(others) do check(o.period<h.period and (o.strike or 0)<h.strike/2 and o.kind~='sweep',h.id..' moves like nothing else on the track ('..o.id..')') end
    local parts={}
    for _,e in ipairs(life) do local c=e.environment_animation;if c and c.hazard==h.id then parts[e.asset]=c end end
    check(parts['tf-hammer-sweeper'].swing and parts['tf-hammer-sweeper'].sign==-h.side and parts['tf-sweeper-heat'].swing and parts['tf-sweeper-heat'].lamp and parts['tf-sweeper-heat'].sign==-h.side
        and parts['tf-sweeper-warn'].shadow and parts['tf-beacon'].lamp,h.id..' shows its state four times: the hammer, its heat, the fan on the road and the beacon')
end
-- the learning phase: the field of the first lap comes through 47 to 56 s (first hammer) and 51 to 60 s (second one) after the lights (simulation of 72 karts, T04-T11): nearly all of it meets both hammers at rest or warning,
-- after the second one has made a whole swing in plain sight of the karts on the descent
for _,w in ipairs({{a,48,55},{b,52,59}}) do for t=w[2],w[3]-.01,.05 do check(gimmicks.extent(w[1],t)==0,w[1].id..' is harmless while the first lap comes through') end end
local shown=0;for t=44,52,.05 do shown=math.max(shown,gimmicks.extent(b,t)) end
check(shown>b.reach-.1,'the field sees the second hammer swing out and back before it is there')

-- 3. What it is.
local s=runtime.new(world,track,harness.environment(track))
manager.start(s.race);manager.step(s.race,3.1)
local k,hits=s.karts[1],0
events.on(s.bus,'hazard_hit',function(e) if e.hazard_id:sub(1,14)=='hammer_sweeper' then hits=hits+1 end end)
local function put(h,lateral,forward,t,air)
    local p,q=points[h.node],points[h.node%count+1]
    local yaw=math.atan2(q.x-p.x,q.z-p.z);local sn,cs=math.sin(yaw),math.cos(yaw)
    local grade=(q.y-p.y)/math.sqrt((q.x-p.x)^2+(q.z-p.z)^2)
    k.x,k.z,k.y=p.x+sn*forward+cs*lateral,p.z+cs*forward-sn*lateral,p.y+grade*forward+(air or 0)
    k.vx,k.vz,k.speed,k.grounded=sn*24,cs*24,24,not air
    s.clock.time=t;s.hazard_hits[1][h.id]=nil
    local x,z=k.x,k.z;hits=0
    gimmicks.collide(s,1)
    return math.sqrt((k.x-x)^2+(k.z-z)^2),hits
end
for _,h in ipairs(hammers) do
    for u=0,.99,.02 do for _,stage in ipairs({'idle','telegraph','strike','extended','retract'}) do
        local t=stage_at(h,stage,u)
        for forward=-h.length/2-2,h.length/2+2,1 do for _,lateral in ipairs({0,-3,-6,-half(h.node)+R}) do
            local moved,hit=put(h,h.side*math.min(lateral,wall(h.node)-h.reach-R-.01),forward,t)
            check(moved==0 and hit==0,h.id..': the free half is never touched')
        end end
    end end
    check(h.ahead and math.cos(h.open+(h.park or 0))>=.45,h.id..' opens like a boom: it slants away from the traffic, so a kart slides off along it toward the free half')
    local hx,hz,ux,uz=gimmicks.sweep_state(h,stage_at(h,'idle',.5))
    check(ux>.9 and h.side*uz<.2,h.id..' lies along the barrier while it rests, ahead of its hub')
    for _,share in ipairs({0,.5,1}) do
        local at,lateral=hx+ux*h.arm*share,hz+uz*h.arm*share
        for _,case in ipairs({{'idle',.5},{'telegraph',.5}}) do
            local moved,hit=put(h,lateral-h.side*.3,at,stage_at(h,case[1],case[2]))
            check(moved>0 and hit==0 and k.speed>0,h.id..': the parked and the warning hammer push like a wall, they never hit')
        end
        check(put(h,lateral,at,stage_at(h,'idle',.5),h.top+.05)==0 and put(h,lateral-h.side*.3,at,stage_at(h,'idle',.5),h.top-.05)>0,h.id..': it is as high over the road at both ends, on the grade too: a kart in the air passes over it, one a hand lower does not')
    end
    local out=stage_at(h,'extended',.5)
    hx,hz,ux,uz=gimmicks.sweep_state(h,out)
    for _,share in ipairs({.3,.6,1}) do          -- three places along the hammer that stands out, each on the grade of the road
        local forward,lateral=hx+ux*h.arm*share,hz+uz*h.arm*share
        local moved,hit=put(h,lateral,forward-.6,out)
        check(moved>0 and hit==1 and math.abs(k.speed-24*h.penalty)<3,h.id..string.format(': standing out it hits once and takes a third of the speed (%.1f m/s left)',k.speed))
        gimmicks.collide(s,1);check(hits==1,h.id..': one hit per contact')
        local x,z=k.x,k.z;k.x,k.z=x+200,z;gimmicks.collide(s,1);k.x,k.z=x,z;gimmicks.collide(s,1)
        check(hits==1,h.id..': and one per swing: a kart that bounces off and touches it again is not hit twice')
        s.clock.time=stage_at(h,'idle',.5)+h.period;k.x=x+200;gimmicks.collide(s,1);s.clock.time=out+h.period;k.x=x;gimmicks.collide(s,1);check(hits==2,h.id..': the next swing hits again')
        check(select(2,put(h,lateral,forward,out,h.top+.05))==0,h.id..': a kart that jumps clears it')
    end
    check(select(2,put(h,h.lateral+h.side*(h.hub+R+.05),h.along,out))==0,h.id..': a kart fits between the hub and the barrier')
    local p,q=points[h.node],points[h.node%count+1]
    check(math.abs((q.y-p.y))<1.2,h.id..' lies on an even grade')
end

-- 4. What it does: a kart holds a line of (node, lateral) while both hammers keep a clock of their own.
local env=harness.environment(track)
local function smooth(f) f=util.clamp(f,0,1);return f*f*(3-2*f) end
local function drive(lane,speed,options)
    options=options or {}
    local race=runtime.new(world,track,env,{seed=731,weather=options.rain and {seed=731,override={state='heavy_rain',wetness=1}} or nil})
    manager.start(race.race);manager.step(race.race,3.1)
    local kart,d=race.karts[1],race.race.drivers[1]
    for i=2,#race.karts do race.race.drivers[i].finished=true;race.karts[i].x,race.karts[i].z=3000+i*20,3000 end
    local first,last=options.first or a.node-9,options.last or b.node+5
    local function path(lane)
        local line={}
        for n=first,last+8 do
            local p,lateral=points[n],0
            for i=1,#lane-1 do local u,v=lane[i],lane[i+1];if n>=u[1] and n<=v[1] then lateral=u[2]+(v[2]-u[2])*smooth((n-u[1])/(v[1]-u[1])) end end
            if n<lane[1][1] then lateral=lane[1][2] elseif n>lane[#lane][1] then lateral=lane[#lane][2] end
            line[#line+1]={p.x+math.cos(p.yaw)*lateral,p.z-math.sin(p.yaw)*lateral}
        end
        return line
    end
    local line=path(lane)
    local p=points[first]
    kart.x,kart.z,kart.y,kart.yaw=line[1][1],line[1][2],p.y+.28,p.yaw;kart.vx,kart.vz,kart.speed=math.sin(p.yaw)*speed,math.cos(p.yaw)*speed,speed
    for _,g in ipairs(track.checkpoints) do if g.node>first then d.next_gate,d.last_gate=g.order,g.order-1;break end end
    local r={walls=0,back=0,hits=0,slowest=99}
    events.on(race.bus,'wall_contact',function(e) if e.driver_id==1 then r.walls=r.walls+1 end end)
    events.on(race.bus,'recovery',function(e) if e.driver_id==1 then r.back=r.back+1 end end)
    events.on(race.bus,'hazard_hit',function(e) if e.driver_id==1 and e.hazard_id:sub(1,14)=='hammer_sweeper' then r.hits=r.hits+1;if options.around then line=path(options.around) end end end)
    local queue={}
    for tick=1,60*20 do
        local own=race.clock.time;race.clock.time=options.clock and options.clock+(options.hold and 0 or tick/60) or own
        local best,seg,part=1e18,1,0
        for i=1,#line-1 do
            local u,v=line[i],line[i+1];local dx,dz=v[1]-u[1],v[2]-u[2]
            local f=util.clamp(((kart.x-u[1])*dx+(kart.z-u[2])*dz)/(dx*dx+dz*dz),0,1)
            local e=(kart.x-u[1]-dx*f)^2+(kart.z-u[2]-dz*f)^2
            if e<best then best,seg,part=e,i,f end
        end
        local i,f,left,tx,tz=seg,part,5+kart.speed*.14
        while true do
            local u,v=line[i],line[i+1];local len=math.sqrt((v[1]-u[1])^2+(v[2]-u[2])^2)
            if len*(1-f)>=left or i>=#line-1 then local g=math.min(1,f+left/len);tx,tz=u[1]+(v[1]-u[1])*g,u[2]+(v[2]-u[2])*g;break end
            left=left-len*(1-f);i=i+1;f=0
        end
        queue[#queue+1]=util.clamp(util.angle(math.atan2(tx-kart.x,tz-kart.z)-kart.yaw)*2,-1,1)          -- a hand reacts a tenth of a second late
        local goal=options.brake and options.brake(race.clock.time,first+seg-1+part) or speed
        runtime.step(race,{throttle=kart.speed<goal and 1 or 0,brake=(goal==0 and kart.speed>.5) and 1 or kart.speed>goal+2 and .35 or 0,steer=queue[math.max(1,#queue-6)],drift=false,jump=false},1/60,false)
        harness.clamp_walls(track,kart,race)
        race.clock.time=own
        r.slowest=math.min(r.slowest,kart.speed)
        if first+seg-1+part>=last then r.time=tick/60;break end
    end
    return r
end
local both=0          -- a clock at which both hammers stand (nearly) all the way out: the worst road this hazard can build
for t=0,a.period-.05,.05 do local m=math.min(gimmicks.extent(a,t),gimmicks.extent(b,t));if m>both then both=m end end
check(both<9,'the two hammers are never all the way out together ('..string.format('%.1f',both)..' m)')
local right,left=-a.side*4.6,-b.side*4.6
local slalom={{a.node-3,right},{a.node+2,right},{b.node-4,left},{b.node+3,left}}
for _,rain in ipairs({false,true}) do
    local tag=rain and ' in heavy rain' or ''
    for _,speed in ipairs({22,26,rain and 26 or 30}) do
        for clock=0,a.period-.5,1.5 do
            local r=drive(slalom,speed,{rain=rain,clock=clock})
            check(r.hits==0 and r.walls==0 and r.back==0 and r.time,string.format('the free halves at %d m/s%s, clock %.1f: %d hits, %d walls, %d set back',speed,tag,clock,r.hits,r.walls,r.back))
        end
    end
    for _,h in ipairs(hammers) do
        -- waiting: a kart on the side of the hammer brakes when the beacon lights, stands before the field and goes on when the hammer is back
        local lane=h.side*4.6;local field=h.node-math.ceil(h.length/2/(points[h.node+1].distance-points[h.node].distance))-1
        local r=drive({{h.node-9,lane},{h.node+8,lane}},22,{rain=rain,first=h.node-14,last=h.node+7,clock=stage_at(h,'telegraph',0)-1,
            brake=function(t,node) return node<field and node>field-8 and gimmicks.stage(h,t)~='idle' and 0 or 22 end})
        check(r.hits==0 and r.walls==0 and r.back==0 and r.time and r.slowest<1.5,string.format('%s%s: a kart can stop in front of it and go on (%d hits, %d walls, slowest %.1f)',h.id,tag,r.hits,r.walls,r.slowest))
        -- recovery: a kart runs into the hammer that stands out, loses speed and is racing again on its own
        local clean=drive({{h.node-9,lane},{h.node+8,lane}},24,{rain=rain,first=h.node-9,last=h.node+8,clock=stage_at(h,'idle',.1),hold=true})
        local hit=drive({{h.node-9,lane},{h.node+8,lane}},24,{rain=rain,first=h.node-9,last=h.node+8,clock=stage_at(h,'extended',0)-points[h.node].distance/24+points[h.node-9].distance/24,around={{h.node-9,-lane},{h.node+8,-lane}}})
        local stubborn=drive({{h.node-9,lane},{h.node+8,lane}},24,{rain=rain,first=h.node-9,last=h.node+8,clock=stage_at(h,'extended',0)-points[h.node].distance/24+points[h.node-9].distance/24})
        check(clean.hits==0 and clean.walls==0,h.id..tag..': the side lane is free while it rests')
        check(hit.hits==1 and hit.back==0 and hit.walls==0 and hit.time and hit.time-clean.time<3.5,string.format('%s%s: a run into it costs %.1f s, %d hits, nobody is set back',h.id,tag,(hit.time or 99)-clean.time,hit.hits))
        check(stubborn.hits==1 and stubborn.back==0 and stubborn.walls==0 and stubborn.time and stubborn.time-clean.time<3.5,h.id..tag..': and a driver who never steers away gets past it too, it is no trap')
    end
end
print(string.format('THUNDERFORGE SWEEPERS PASS: %d checks; %.0f m between the hammers, together never more than %.1f m out of their walls',checks,apart,both))
