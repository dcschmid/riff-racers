-- Thunderforge H1 THUNDER COILS (Sprint 6 T04-T09): three lightning coils on the shared `burst` hazard (game/core/track/gimmicks.lua), no second hazard engine.
-- 1. where: on the outside of a bend, in a strip the race does not need, clear of gates, respawns, pads, ramps and shortcut mouths  2. when: whole beats, 2 s of warning in four steps, a short live window, a pause
-- 3. what a hit is, on the real gimmicks.collide: speed once, never a stop, nothing in the air, nothing during the warning, nothing beside the painted field
-- 4. there is always a way: with H1 to H4 ALL live at once a kart drives the whole lap without a hit, and at every phase of the clock  5. the timeline is the race clock: the tempo of the music changes nothing
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local gimmicks=require 'game.core.track.gimmicks'
local events=require 'game.core.audio.events'
local tuning=require 'game.core.kart.tuning'
local query=require 'game.core.track.query'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.machine_reign.track'
local life=require 'game.worlds.metal.machine_reign.life'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points,count=track.points,#track.points
local BEAT=60/require('game.worlds.metal.machine_reign.overlay').music.bpm
local coils={}
for _,h in ipairs(track.timed_hazards) do if h.id:sub(1,3)=='arc' then coils[#coils+1]=h end end
local function half(node) return (points[node].width or track.width)/2 end
local function wall(node) return half(node)+(points[node].shoulder or track.shoulder)-.25 end
local function turn(node)          -- heading change over five nodes, + = the road bends to the driver's left
    local sum=0
    for i=node-3,node+1 do
        local d=points[(i%count)+1].yaw-points[(i-1)%count+1].yaw
        sum=sum+(d+math.pi)%(2*math.pi)-math.pi
    end
    return sum
end

-- 1. Where.
check(#coils==3,'three Thunder Coils, a signature and not one lonely arc ('..#coils..')')
for _,h in ipairs(coils) do
    check(h.kind=='burst' and h.cue=='arc' and not h.solid and not h.route,h.id..' is the shared burst with the arc cue, on the road')
    local bend=math.min(h.side*turn(h.node),h.side*turn(h.node-1))          -- the bend at the coil or the one a kart just runs out of
    check(bend<-.05,string.format('%s stands on the outside of its bend (side %d, %.2f rad)',h.id,h.side,bend))
    for _,g in ipairs(track.checkpoints) do check(math.abs(g.node-h.node)>=3,h.id..' is within two nodes of gate '..g.id) end
    for _,r in ipairs(track.respawns) do check(math.abs(r.node-h.node)>=3,h.id..' has a respawn within two nodes') end
    for _,b in ipairs(track.boost_pads) do check(math.abs(b.node-h.node)>=2,h.id..' is clear of the pad '..b.id) end
    for _,r in ipairs(track.ramps) do if r.node then check(math.abs(r.node-h.node)>=5,h.id..' is far from the ramp '..r.id) end end
    for _,r in ipairs(track.shortcuts) do check(h.node<r.node-2 or h.node>r.exit_node+2,h.id..' is clear of the mouths of '..r.id) end
    -- the racing half of the road stays: from the middle line to the other barrier and at least four metres on the coil's own side
    check(wall(h.node)-h.reach-tuning.radius*.5>=4,h.id..' leaves four metres on its own side of the middle line')
end
local a,b=coils[1],coils[2]
check(a.side==-b.side and b.node-a.node<=4,'the two coils of the climb stand on both outsides of the S')
check(math.abs(((b.offset-a.offset)%a.period)-a.period/2)<1e-6,'and strike half a cycle apart, never together')

-- 2. When.
for _,h in ipairs(coils) do
    for _,key in ipairs({'period','telegraph'}) do check(math.abs(h[key]/BEAT-math.floor(h[key]/BEAT+.5))<1e-6,h.id..': '..key..' is a whole number of beats') end
    check(h.telegraph>=2,h.id..' warns for two seconds: at 33 m/s that is 66 m of road')
    local live,first,last=0
    for i=0,999 do
        local t=(h.offset or 0)+i*h.period/1000
        local stage,u=gimmicks.stage(h,t)
        local fill=gimmicks.fill(h,t,4)
        if stage=='idle' then check(fill==0,h.id..': the core is empty while the coil rests')
        elseif stage=='telegraph' then
            check(fill==math.min(4,math.floor(u*4)+1)/4,h.id..': one window more per beat')
            check(gimmicks.extent(h,t)==0,h.id..': harmless while it loads')
        elseif stage~='retract' then check(fill==1,h.id..': full while it strikes') end
        if gimmicks.extent(h,t)>0 then live=live+h.period/1000;first=first or t;last=t end
    end
    check(live>.6 and live<1.0,string.format('%s is live for %.2f s',h.id,live))
    check(gimmicks.fill(h,first-.02,4)==1 and gimmicks.fill(h,first-h.telegraph*.9,4)==.25,h.id..': the first window lights almost two seconds before the strike, the last one before it')
    local parts={}
    for _,e in ipairs(life) do local c=e.environment_animation;if c and c.hazard==h.id then parts[e.asset]=c end end
    check(parts['tf-arc-charge'] and parts['tf-arc-charge'].fill==math.floor(h.telegraph/BEAT+.5) and parts['tf-arc-bolt'] and parts['tf-beacon'] and parts['tf-beacon'].lamp,
        h.id..' shows its state three times: the core, the arcs and the beacon')
end

-- 3. What a hit is.
local s=runtime.new(world,track,require('tests.lap_harness').environment(track))
manager.start(s.race);manager.step(s.race,3.1)
local k,hits=s.karts[1],0
events.on(s.bus,'hazard_hit',function(e) if e.hazard_id:sub(1,3)=='arc' then hits=hits+1 end end)
local function put(h,lateral,forward,t,air)
    local p=points[h.node];local sn,cs=math.sin(p.yaw),math.cos(p.yaw)
    k.x,k.z,k.y=p.x+sn*forward+cs*lateral,p.z+cs*forward-sn*lateral,p.y+(air or 0)
    k.vx,k.vz,k.speed,k.grounded=sn*24,cs*24,24,not air
    s.clock.time=t;hits=0;gimmicks.collide(s,1)
    return hits,k.speed,k.x,k.z
end
local function clear(h) s.hazard_hits[1][h.id]=nil end
for _,h in ipairs(coils) do
    local live=(h.offset or 0)+h.period-h.retract-h.extended/2
    local load=(h.offset or 0)+h.period-h.retract-h.extended-h.strike-.1
    local middle=h.side*(wall(h.node)-h.reach/2)
    local x=points[h.node].x+math.cos(points[h.node].yaw)*middle
    local n,v,kx=put(h,middle,0,live)
    check(n==1 and math.abs(v-24*h.penalty)<1e-9 and v>=17,h.id..' costs a quarter of the speed')
    check(math.abs(kx-x)<1e-6,h.id..' never moves or stops the kart')
    s.clock.time=live+.05;gimmicks.collide(s,1);check(hits==1 and math.abs(k.speed-24*h.penalty)<1e-9,h.id..' costs it once');clear(h)
    n,v=put(h,middle,0,load);check(n==0 and v==24,h.id..' is harmless a tenth of a second before the strike')
    n,v=put(h,middle,0,live,1.5);check(n==0 and v==24,h.id..' does not reach a kart in the air')
    n=put(h,0,0,live);check(n==0,h.id..' never reaches the middle line')
    n=put(h,-middle,0,live);check(n==0,h.id..' never reaches the other half')
    local edge=wall(h.node)-h.reach-tuning.radius*.5
    n=put(h,h.side*(edge-.05),0,live);check(n==0,h.id..': the painted edge is the edge');clear(h)
    n=put(h,h.side*(edge+.05),0,live);check(n==1,h.id..': and behind it the arc hits');clear(h)
    n=put(h,middle,h.length/2+tuning.radius*.5+.05,live);check(n==0,h.id..': nor behind its far end')
end

-- 4. There is always a way: every hazard of the road (coils H1, steam H2, hammers H3, rocks) live at the same moment, all lap long, which is worse than any real moment. The free strip at each node, and a line through
-- the strips that never moves sideways by more than 12 cm per metre of road (a kart does 40 and more). The crosswind H4 stands on the deck of a shortcut: the road beside it is the way.
local wind=0;for _,h in ipairs(track.timed_hazards) do if h.route then wind=wind+1 end end
check(wind==1,'the crosswind is on a route and never on the road')
local lo,hi={}, {}
for i=1,count do lo[i],hi[i]=-(half(i)-tuning.radius),half(i)-tuning.radius end
for _,h in ipairs(track.timed_hazards) do if not h.route then
    local free=wall(h.node)-h.reach-tuning.radius
    for i=1,count do
        local d=math.abs(points[i].distance-points[h.node].distance);d=math.min(d,track.length-d)
        if d<=h.length/2+tuning.radius+6 then if h.side>0 then hi[i]=math.min(hi[i],free) else lo[i]=math.max(lo[i],-free) end end
    end
end end
local narrow=math.huge
local from,to=lo[1],hi[1]
for lap=1,2 do for i=1,count do
    local step=.12*points[i].length
    local j=i%count+1
    from,to=math.max(lo[j],from-step),math.min(hi[j],to+step)
    narrow=math.min(narrow,hi[j]-lo[j])
    check(from<=to,string.format('with every hazard live at once the way ends at node %d',j))
end end
check(narrow>=6,string.format('the narrowest free strip of the lap is %.1f m, three karts wide',narrow))
-- and in time: a kart that keeps one line through the S of the climb is never hit, whenever it comes
for _,speed in ipairs({14,20,25,31,36}) do for phase=0,49 do for _,lateral in ipairs({-3.6,-2,0,2,3.6}) do
    local t=phase/50*a.period
    for d=-20,60,.5 do
        s.clock.time=t+d/speed
        local at=points[a.node].distance+d
        local node=a.node-5;while points[node+1].distance<=at do node=node+1 end
        local p,u=points[node],at-points[node].distance
        k.x,k.z,k.y=p.x+math.sin(p.yaw)*u+math.cos(p.yaw)*lateral,p.z+math.cos(p.yaw)*u-math.sin(p.yaw)*lateral,p.y
        k.grounded,k.speed=true,speed;hits=0;gimmicks.collide(s,1)
        assert(hits==0,string.format('a kart on the line %.1f at %d m/s is hit at node %d, phase %.2f',lateral,speed,node,phase/50))
    end
    checks=checks+1
end end end

-- The field of the first lap (twelve karts within two seconds) meets no strike on the climb. Measured in 36 simulated dry starts, 432 passes per coil: node 45 at 16.60-18.43 s, node 47 at 17.42-19.25 s of the
-- race clock. In rain the tail of the field is later: 9 of 288 karts pass node 45 while its coil is live (from 18.8 s), none was hit.
for id,span in pairs({arc_climb={16.6,18.45},arc_climb_2={17.4,19.3}}) do
    local h; for _,q in ipairs(track.timed_hazards) do if q.id==id then h=q end end
    for t=span[1],span[2],.05 do check(gimmicks.extent(h,t)==0,id..' strikes into the field of the first lap at '..t) end
end
-- 5. The music only decorates: another tempo, another place in the song, the same strike.
local h=coils[3]
local live=(h.offset or 0)+h.period-h.retract-.3
local bpm=s.world.music.bpm
for _,tempo in ipairs({60,120,197}) do
    s.world.music.bpm=tempo;clear(h)
    local n=put(h,h.side*(wall(h.node)-3),0,live);check(n==1,'the coil strikes by the race clock at '..tempo..' BPM too')
    clear(h);n=put(h,h.side*(wall(h.node)-3),0,live-1.2);check(n==0,'and rests by it')
end
s.world.music.bpm=bpm
print(string.format('THUNDERFORGE COILS PASS: %d checks; the narrowest free strip with everything live is %.1f m',checks,narrow))
