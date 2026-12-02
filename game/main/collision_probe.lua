-- Opt-in engine trial of the track's solid things (racing.collision_probe=<json file written by tools/validation/collision_probe.py>), run on the real Bullet scene.
-- Each trial puts the kart somewhere with a heading, a speed and constant controls, lets it drive for a fixed time and reports how it ended. The kart is aimed at a barrier, a prop,
-- a gate leg or the body of a ramp; a trial carries a plane (a normal and an offset in the ground plane) that the kart's centre must never cross: if it does, it drove through
-- something solid. A `jump` trial is a pilot that follows the road on a lane and takes a ramp at a chosen speed. Never enabled in normal play.
--   trial   {id, x, y, z, yaw, speed, steer, throttle, time, plane={nx,nz,d}}                      -> COLLISION_TRIAL id=... crossed=0|1 max_s=... final_s=... walls=... recov=...
--   jump    {id, kind="jump", node, lane, speed, back, time}                                          -> COLLISION_TRIAL id=... kind=jump takeoff_s=... land_s=... walls=... recov=... end_y=...
--   launch  {id, kind="launch", x, y, z, yaw, speed, time, node}   an unsteered kart that takes a ramp at an angle (a side launch); the gates are set as for a kart on that node
--                                                                  -> COLLISION_TRIAL id=... kind=launch jumps=... recov=... node=... passed=... next=... path=... end_x=... end_y=...
local events=require "game.core.audio.events"
local util=require "game.core.math"
local M={}
local function read(path)
    local file=assert(io.open(path,"r"),"collision_probe: cannot read "..tostring(path))
    local text=file:read("*a");file:close()
    return json.decode(text)
end
local function place(session,t)
    local k=session.karts[1]
    local p
    if t.kind=="jump" then
        local track=session.track
        local want=(track.points[t.node].distance-(t.back or 40))%track.length
        local node=1
        for i,q in ipairs(track.points) do if q.distance<=want then node=i end end
        local n=track.points[node]
        k.x,k.z,k.y,k.yaw=n.x+math.cos(n.yaw)*t.lane,n.z-math.sin(n.yaw)*t.lane,(n.y or 0)+.28,n.yaw
    else
        k.x,k.y,k.z,k.yaw=t.x,t.y,t.z,t.yaw
    end
    if t.kind=="launch" then                         -- the lap state of a kart that drives there: the gates before the start node are behind it
        local d,track=session.race.drivers[1],session.track
        local last=1
        for i,g in ipairs(track.checkpoints) do if g.node<=t.node then last=i end end
        d.last_gate,d.next_gate,d.passed=last,last%#track.checkpoints+1,last-1
        d.node=t.node
    end
    local speed=t.speed or 20
    k.vx,k.vz,k.vy,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,0,speed
    k.grounded,k.airtime,k.stuck=true,0,0
    k.boost_time,k.boost_strength,k.charge,k.drifting,k.ramp=0,0,0,false,nil
    return {t=t,time=0,walls=0,recov=0,jumps=0,max_s=-1e9,s=-1e9,lands=0,takeoff=nil,landing=nil,min_y=99,path=0,last_x=k.x,last_z=k.z}
end
function M.new(session,path)
    local list=read(path)
    local k,d=session.karts[1],session.race.drivers[1]
    for i=2,#session.karts do
        session.race.drivers[i].finished=true
        session.karts[i].x,session.karts[i].z=3000+i*20,3000
    end
    d.last_gate,d.next_gate,d.passed=1,2,0
    session.race.phase="racing"
    local p={list=list,index=1,session=session,done=false}
    p.cur=place(session,list[1])
    local function on(name,f) events.on(session.bus,name,function(data) if data.driver_id==1 and p.cur then f(data) end end) end
    on("wall_contact",function(data) if (data.impact_speed or 0)>1.0 then p.cur.walls=p.cur.walls+1 end end)
    -- S5-12: the order of the wall events and the tyre damage of this trial's driver (kart/body.script emits wall_contact, then significant_collision; the route's wall penalty hangs on wall_contact)
    local function note(token) local c=p.cur; c.order=c.order or {}; if #c.order<10 then c.order[#c.order+1]=token end end
    on("wall_contact",function(data) if (data.impact_speed or 0)>1.0 then note(string.format("wall_contact@%.1f",data.impact_speed)) end end)
    on("significant_collision",function(data) note(string.format("significant_collision@%.1f",data.impact_speed or 0)) end)
    on("tyre_damage",function(data) note(string.format("tyre_damage[%s %.3f]",tostring(data.cause),data.amount or 0)) end)
    on("recovery",function() p.cur.recov=p.cur.recov+1 end)
    on("jump",function() p.cur.jumps=p.cur.jumps+1; if p.cur.t.kind=="jump" then p.cur.takeoff={x=session.karts[1].x,z=session.karts[1].z,v=session.karts[1].speed} end end)
    on("land",function(data) p.cur.lands=p.cur.lands+1; if p.cur.takeoff and not p.cur.landing then p.cur.landing={x=session.karts[1].x,z=session.karts[1].z,air=data.airtime,impact=data.impact_speed} end end)
    print("COLLISION_PROBE_START trials="..#list)
    return p
end
-- A jump pilot: steer to a point 9 m ahead on the lane of the road, hold the speed.
local function pilot(session,t)
    local track,k=session.track,session.karts[1]
    local best,node=math.huge,1
    for i,n in ipairs(track.points) do
        local d=(n.x-k.x)^2+(n.z-k.z)^2
        if d<best then best,node=d,i end
    end
    local ahead=track.points[(node+1)%#track.points+1]
    local tx,tz=ahead.x+math.cos(ahead.yaw)*t.lane,ahead.z-math.sin(ahead.yaw)*t.lane
    local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
    local target=t.speed
    return {throttle=k.speed<target and 1 or 0,brake=k.speed>target+2 and .35 or 0,steer=steer,drift=false,jump=false}
end
function M.controls(p,session,dt)
    if p.done then return {throttle=0,brake=1,steer=0,drift=false,jump=false} end
    local t=p.cur.t
    if t.kind=="jump" then return pilot(session,t) end
    return {throttle=t.throttle or 1,brake=0,steer=t.steer or 0,drift=false,jump=false}
end
local function finish(p,session)
    local c,t,k=p.cur,p.cur.t,session.karts[1]
    if t.kind=="jump" then
        print(string.format("COLLISION_TRIAL id=%s kind=jump jumps=%d lands=%d walls=%d recov=%d takeoff_x=%s takeoff_z=%s takeoff_v=%s land_x=%s land_z=%s air=%s end_x=%.2f end_z=%.2f end_y=%.2f speed=%.1f grounded=%s",
            t.id,c.jumps,c.lands,c.walls,c.recov,c.takeoff and string.format("%.2f",c.takeoff.x) or "-",c.takeoff and string.format("%.2f",c.takeoff.z) or "-",c.takeoff and string.format("%.1f",c.takeoff.v) or "-",
            c.landing and string.format("%.2f",c.landing.x) or "-",c.landing and string.format("%.2f",c.landing.z) or "-",c.landing and string.format("%.2f",c.landing.air or 0) or "-",
            k.x,k.z,k.y,k.speed,tostring(k.grounded)))
    elseif t.kind=="launch" then
        local d=session.race.drivers[1]
        print(string.format("COLLISION_TRIAL id=%s kind=launch jumps=%d lands=%d walls=%d recov=%d node=%d dist=%.1f passed=%d next=%d path=%.1f min_y=%.2f end_x=%.2f end_z=%.2f end_y=%.2f speed=%.1f grounded=%s",
            t.id,c.jumps,c.lands,c.walls,c.recov,d.node or 0,session.track.points[d.node or 1].distance,d.passed or 0,d.next_gate or 0,c.path,c.min_y,k.x,k.z,k.y,k.speed,tostring(k.grounded)))
    else
        print(string.format("COLLISION_TRIAL id=%s crossed=%d max_s=%.2f final_s=%.2f inside=%d depth=%.2f walls=%d recov=%d speed=%.1f end_x=%.2f end_z=%.2f end_y=%.2f",
            t.id,c.max_s>0 and 1 or 0,c.max_s,c.s,(c.depth or -9)>0 and 1 or 0,c.depth or -9,c.walls,c.recov,k.speed,k.x,k.z,k.y))
    end
    local c=p.cur
    if c.order then print(string.format("COLLISION_DAMAGE id=%s tyre_damage=%.3f order=%s",c.t.id,session.karts[1].tyres and session.karts[1].tyres.damage or -1,table.concat(c.order,">"))) end
end
function M.check(p,session,dt)
    if p.done then return end
    local c,t,k=p.cur,p.cur.t,session.karts[1]
    c.time=c.time+dt
    c.min_y=math.min(c.min_y,k.y)
    local step=math.sqrt((k.x-c.last_x)^2+(k.z-c.last_z)^2)
    if step<4 then c.path=c.path+step end                                  -- metres driven or flown (a recovery's teleport is no path)
    c.last_x,c.last_z=k.x,k.z
    if t.debug and math.floor(c.time*8)~=math.floor((c.time-dt)*8) then print(string.format("COLLISION_DEBUG %s t=%.2f x=%.2f y=%.2f z=%.2f yaw=%.2f speed=%.1f grounded=%s surface=%s",t.id,c.time,k.x,k.y,k.z,k.yaw,k.speed,tostring(k.grounded),tostring(k.surface))) end
    -- A kart that sits pinned against a wall is put back on the road by the stuck rule (a teleport): nothing after that counts.
    if t.plane and c.recov==0 then
        c.s=t.plane.nx*k.x+t.plane.nz*k.z-t.plane.d
        if c.time>.05 then c.max_s=math.max(c.max_s,c.s) end
    end
    if t.box and c.recov==0 then                       -- how deep the kart's centre lies inside the solid (negative: outside); the box is the collider's own frame
        local b=t.box
        local dx,dz=k.x-b.cx,k.z-b.cz
        local lx=dx*math.cos(b.yaw)-dz*math.sin(b.yaw)
        local lz=dx*math.sin(b.yaw)+dz*math.cos(b.yaw)
        if c.time>.05 then c.depth=math.max(c.depth or -1e9,math.min(b.hw-math.abs(lx),b.hd-math.abs(lz))) end
    end
    if c.time<(t.time or 1.6) then return end
    finish(p,session)
    p.index=p.index+1
    if p.index>#p.list then
        p.done=true
        print("COLLISION_PROBE_DONE trials="..#p.list)
        sys.exit(0)
        return
    end
    p.cur=place(session,p.list[p.index])
end
return M
