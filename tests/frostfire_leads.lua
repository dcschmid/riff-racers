-- FROSTFIRE RUN, THE LEADS OF THE FORKS (Sprint 6 F05-T15). High Road, Frostfire Leap and Glacier Cut used to begin AT their fork, 7 to 8 m beside the racing line: the race AI turns towards the first point of a
-- route some 25 m before it, so half the field crossed the road on the last 20 m, met in the mouth, or gave the leap up in the swing and drove into its rail. Now the route begins further up the straight, near the
-- racing line, and its first metres bring a driver over. This file proves the shape of the leads, that the entry still counts at the old place, and that a lone AI gets in without touching the mouth.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local events=require 'game.core.audio.events'
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.frostfire_run.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
query.prepare(track)
local points=track.points
local function route(id) for _,r in ipairs(track.shortcuts) do if r.id==id then return r end end end
local function lateral(p,node) local q=points[node]; return (p.x-q.x)*math.cos(q.yaw)-(p.z-q.z)*math.sin(q.yaw) end
local function heading(a,b) return util.atan2(b.x-a.x,b.z-a.z) end
local function dist(a,b) return math.sqrt((b.x-a.x)^2+(b.z-a.z)^2) end

-- 1. The shape. `gate` = where the entry gate of the route stood on the ground before the leads: a human driver meets it at the same place.
local FORKS={high_road={gate={x=323.03,z=215.86}},hellfire_leap={gate={x=373.06,z=-270.25},speed=22.2},glacier_cut={gate={x=211.44,z=-557.82}}}
for id,f in pairs(FORKS) do
    local r=route(id); local a=r.points[1]; local start,finish=lateral(a,r.node),lateral(r.points[#r.points],r.exit_node)
    check(math.abs(start)<=4.01 and start*finish>0,string.format('%s begins near the middle of the road, on the side it leaves toward (%.1f m)',id,start))
    check(math.abs(finish)>=6.9,string.format('%s comes back in its own lane at the edge (%.1f m)',id,finish))
    check(math.abs(util.angle(heading(a,r.points[2])-points[r.node].yaw))<=math.rad(12.5),string.format('%s: the first leg is a change of lane, not a turn (%.1f degrees)',id,math.deg(math.abs(util.angle(heading(a,r.points[2])-points[r.node].yaw)))))
    for i=2,5 do
        local bend=math.abs(util.angle(heading(r.points[i],r.points[i+1])-heading(r.points[i-1],r.points[i])))
        check(bend<=math.rad(9),string.format('%s: no sharp bend at point %d (%.1f degrees)',id,i,math.deg(bend)))
    end
    local u=r.entry_u; local b=r.points[2]; local g={x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u}
    check(dist(g,f.gate)<2.3,string.format('%s: the entry counts at the old place (%.1f m beside it)',id,dist(g,f.gate)))
    check(dist(g,b)>=1.5,string.format('%s: two gates of the route do not melt into one (%.1f m)',id,dist(g,b)))
end
-- The end of the High Road lies in the lane it merges in, from where it touches the road: it used to cut in to 4 m from the middle, across the karts of the Low Road.
do
    local r=route('high_road'); local n=0
    for i=#r.points-9,#r.points do local q=r.points[i]; local node=query.nearest(track,q.x,q.z,q.y); local l=lateral(q,node)
        if math.abs(q.y-points[node].y)<.1 then n=n+1; check(l>=7.4,string.format('point %d of the High Road keeps to the outer lane (%.1f m)',i,l)) end end
    check(n>=5,'the end of the deck runs beside the road for a while')
end

-- 2. A lone AI on dry and on snowy road, from both sides of the racing line: it comes over early, is inside the mouth before the entry gate, with the speed the leap needs, and finishes the route.
local env=harness.environment(track)
local function drive(id,seed,lane,weather)
    local r=route(id); local s=runtime.new(world,track,env,{difficulty=({'legendary_set','encore','headliner'})[seed%3+1],seed=700+seed,weather=weather and {seed=1,override={state=weather}} or nil,telemetry=false})
    manager.start(s.race); manager.step(s.race,3.1)
    for i=1,#s.karts do if i~=2 then s.race.drivers[i].finished=true; s.karts[i].x,s.karts[i].z=3000+i*20,3000 end end
    local k,d,ai=s.karts[2],s.race.drivers[2],s.ai[2]; local n=r.node-14; local p=points[n]
    k.x,k.z,k.y,k.yaw=p.x+math.cos(p.yaw)*lane,p.z-math.sin(p.yaw)*lane,p.y+.28,p.yaw; k.vx,k.vz,k.speed=math.sin(p.yaw)*23,math.cos(p.yaw)*23,23; k.grounded=true
    d.next_gate=r.entry_gate; while d.next_gate>1 and track.checkpoints[d.next_gate-1].node>n do d.next_gate=d.next_gate-1 end
    d.last_gate,d.passed,d.node=d.next_gate-1,d.next_gate-2,n
    for lap=0,2 do ai.plan[id..':'..lap]=true end
    local out={}
    events.on(s.bus,'special_route_enter',function(q) if q.driver_id==2 and q.route_id==id then out.enter=true end end)
    events.on(s.bus,'special_route_complete',function(q) if q.driver_id==2 and q.route_id==id then out.done=true end end)
    for _,name in ipairs({'special_route_failed','recovery'}) do events.on(s.bus,name,function(q) if q.driver_id==2 and not out.lost then out.lost=name; out.lost_at=dist(k,r.points[2]) end end) end
    local a,b=r.points[1],r.points[2]
    for _=1,60*22 do
        runtime.step(s,nil,1/60,true); harness.clamp_walls(track,k,s,2); harness.clamp_corridor(s,k,2)
        local far=dist(k,b)
        if out.near==nil and dist(k,a)>=dist(a,b) and far<8 then out.near=true
            local h=heading(a,b); out.off=math.abs((k.x-b.x)*math.cos(h)-(k.z-b.z)*math.sin(h)); out.at=k.speed end
        if weather and not out.near then out.grip=math.min(out.grip or 1,k.grip_scale or 1) end
        if out.done or out.lost then break end
    end
    return out
end
local worst,slid={},0
for id,f in pairs(FORKS) do
    for seed=2,3 do for _,lane in ipairs({-3,0,3}) do for _,weather in ipairs({false,'heavy_snow'}) do
        local o=drive(id,seed,lane,weather); if weather then check(o.grip and o.grip<.9,'the road before '..id..' is slippery in heavy snow ('..tostring(o.grip)..')') end
        local name=string.format('%s, seed %d, lane %d, %s',id,seed,lane,weather or 'dry')
        local ice=id=='glacier_cut' and weather and o.lost_at and o.lost_at>40          -- the ice floor of the tunnel is the risk of the cut (F05-T05): who slides there has long passed the mouth
        check(o.enter and (o.done and not o.lost or ice),name..': the AI gets in and through ('..tostring(o.enter)..', '..tostring(o.done)..', '..tostring(o.lost)..' '..string.format('%.0f',o.lost_at or 0)..' m behind the mouth)'); if ice then slid=slid+1 end
        check(o.near and o.off<1.6,name..': it is on the line of the route at the mouth ('..tostring(o.off)..' m beside it)'); worst[id]=math.max(worst[id] or 0,o.off)
        if f.speed then check(o.at>f.speed,name..': and fast enough for the jump ('..string.format('%.1f',o.at)..' m/s)') end
    end end end
end
check(slid<=1,'at most one of six karts slides on the ice of the tunnel in heavy snow ('..slid..')')
print('FROSTFIRE LEADS PASS: '..checks..' checks, '..slid..' slid on the ice of the tunnel')
for id,v in pairs(worst) do print('  '..id..': at most '..string.format('%.1f',v)..' m beside the line at the mouth') end
