-- Pit lane (Round 4): the service lane beside the start straight, a second drivable surface next to the racing road.
-- It is infrastructure, not gameplay: no speed limit, no stops, no service. The lane polyline (`track.pitlane.points`, with `left` / `right`
-- drivable metres per segment) answers three questions: is this point road (query.surface), where does a crashed racer go back to
-- (recovery: the pit respawns, never the racing line), and what would an AI pit line follow (`ai_route`, same shape as a shortcut route).
-- The lane crosses the checkpoint gates 22, 23, 24, 1 and 2; gates 23, 24 and 1 are wider than their road through a lateral `span` (query.prepare),
-- so a lap through the lane counts exactly like a lap on the racing line.
local util=require "game.core.math"
local M={}
M.APPROACH,M.DEPART,M.EASE=12,6,3    -- nodes of racing line before the lane entry and after the exit that the AI pit line includes
M.EDGE=.7      -- metres of tolerance at the polygon edge: the corner wedges of an arc between two segments stay road
function M.prepare(track)
    local pit=track.pitlane
    if not pit or pit.segments then return end
    pit.segments={}
    local length,x0,x1,z0,z1=0,math.huge,-math.huge,math.huge,-math.huge
    local reach=0
    for i=1,#pit.points-1 do
        local a,b=pit.points[i],pit.points[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local len=math.sqrt(dx*dx+dz*dz)
        pit.segments[i]={x=a.x,z=a.z,dx=dx/len,dz=dz/len,length=len,yaw=util.atan2(dx,dz),cos=math.cos(util.atan2(dx,dz)),sin=math.sin(util.atan2(dx,dz)),s=length,left=a.left,right=a.right,speed=a.speed}   -- speed: the authored limit at the segment's start; pit/manager.lua `cap` reads it (P01: without it the cap was a flat 19 m/s)
        length=length+len
        reach=math.max(reach,a.left,a.right)
        x0,x1,z0,z1=math.min(x0,a.x,b.x),math.max(x1,a.x,b.x),math.min(z0,a.z,b.z),math.max(z1,a.z,b.z)
    end
    pit.path_length=length
    pit.box={x0-reach-2,x1+reach+2,z0-reach-2,z1+reach+2}
    -- The AI pit line of a future pit logic: a route-shaped polyline with the same shape ai.special gives a shortcut (ai_path: leg length and curvature,
    -- ai_info: no jump, no minimum speed). It is the lane preceded by an approach on the racing line (the speed ramps down to the lane's entry speed, so a
    -- bot is already slow when it leaves the line) and followed by a short departure back on the racing line. The race AI never reads it (ai.special only
    -- offers `track.shortcuts`); lap probes and a later pit logic hand it to a driver as `ai.route` when the driver is within a node of `route.node`.
    -- `lane_offset` is the length of the approach, so a position "metres along the lane" is `lane_offset + metres` along the route.
    local points,count=track.points,#track.points
    local route_points={}
    local first=(pit.entry_node-M.APPROACH-1)%count+1
    local lane_speed=pit.points[1].speed
    for k=0,M.APPROACH-1 do
        local p=points[(first+k-1)%count+1]
        route_points[#route_points+1]={x=p.x,z=p.z,speed=p.speed+(lane_speed-p.speed)*(k+1)/M.APPROACH}
    end
    local approach=0
    for i=1,#route_points-1 do approach=approach+math.sqrt((route_points[i+1].x-route_points[i].x)^2+(route_points[i+1].z-route_points[i].z)^2) end
    approach=approach+math.sqrt((pit.points[1].x-route_points[#route_points].x)^2+(pit.points[1].z-route_points[#route_points].z)^2)
    for _,p in ipairs(pit.points) do route_points[#route_points+1]={x=p.x,z=p.z,speed=p.speed} end
    -- The lane ends beside the racing line (4 m on every track). The way back leads over in a curve of M.EASE nodes: aimed at the middle of the very next node it was a kink of 30 degrees, the kart swung
    -- 2.5 m past the middle and, on Razorline Riot, into the ramp 18 m behind the exit after every stop (Sprint 6 F02).
    local last,out,tail=pit.exit_node,points[pit.exit_node],pit.points[#pit.points]
    local side=(tail.x-out.x)*math.cos(out.yaw or 0)-(tail.z-out.z)*math.sin(out.yaw or 0)
    for k=1,M.DEPART do
        local i=(pit.exit_node+k-1)%count+1
        local p=points[i]
        local w=math.max(0,1-k/M.EASE)
        w=side*w*w*(3-2*w)
        route_points[#route_points+1]={x=p.x+math.cos(p.yaw or 0)*w,z=p.z-math.sin(p.yaw or 0)*w,speed=math.min(p.speed,pit.points[#pit.points].speed+(p.speed-pit.points[#pit.points].speed)*k/M.DEPART)}
        last=i
    end
    local route={id=pit.id,kind="pit",points=route_points,width=pit.width,node=first,exit_node=last,lane_offset=approach,ai_path={}}
    for i=1,#route_points-1 do
        local a,b,c=route_points[i],route_points[i+1],route_points[i+2]
        local leg=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
        local curve=0
        if c then
            local following=math.sqrt((c.x-b.x)^2+(c.z-b.z)^2)
            curve=math.abs(util.angle(util.atan2(c.x-b.x,c.z-b.z)-util.atan2(b.x-a.x,b.z-a.z)))/math.max(1,(leg+following)/2)
        end
        route.ai_path[i]={length=leg,curvature=curve}
    end
    route.ai_info={length=length+approach,gain=0,risk=.25,min_speed=0,jump_speed=0,skill=0}
    pit.ai_route=route
end
-- Nearest lane segment of (x, z): segment index, fraction along it, signed lateral (right +) and the plan distance outside the lane polygon (0 inside).
function M.locate(track,x,z)
    local pit=track.pitlane
    if not pit then return end
    local best,index,fraction,lateral=math.huge,nil,0,0
    for i,sg in ipairs(pit.segments) do
        local rx,rz=x-sg.x,z-sg.z
        local along=rx*sg.dx+rz*sg.dz
        local side=rx*sg.cos-rz*sg.sin
        local out_side=math.max(-sg.left-side,side-sg.right,0)
        local out_along=math.max(-along,along-sg.length,0)
        local d=out_side*out_side+out_along*out_along
        if d<best then best,index,fraction,lateral=d,i,util.clamp(along/sg.length,0,1),side end
    end
    return index,fraction,lateral,math.sqrt(best)
end
-- False when (x, z) is certainly more than two metres outside the lane polygon (cheap: most karts are, most of the time).
function M.close(track,x,z)
    local box=track.pitlane and track.pitlane.box
    return box~=nil and x>=box[1] and x<=box[2] and z>=box[3] and z<=box[4]
end
-- True inside the lane polygon (the apron in front of the bays included), `margin` metres of tolerance.
function M.contains(track,x,z,margin)
    local pit=track.pitlane
    if not pit then return false end
    local box=pit.box
    if x<box[1] or x>box[2] or z<box[3] or z>box[4] then return false end
    local _,_,_,distance=M.locate(track,x,z)
    return distance<=(margin or M.EDGE)
end
-- Arclength of the nearest lane point (metres from the pit entry).
function M.progress(track,x,z)
    local index,fraction=M.locate(track,x,z)
    if not index then return end
    local sg=track.pitlane.segments[index]
    return sg.s+sg.length*fraction
end
-- Where a racer in the lane goes back to: the latest pit respawn behind it that belongs to its validated gate interval (the gate it has passed
-- last), so a recovery in the lane never skips a gate and never lands on the racing line. Right after a gate no respawn of its interval lies behind the
-- racer yet: it then gets the first one of that interval (a few metres ahead, still inside the lane). `lane` metres right of the lane line. nil when the racer is not in the lane.
function M.recovery(track,driver,kart,lane)
    local pit=track.pitlane
    if not pit or not M.contains(track,kart.x,kart.z,3) then return end
    local s=M.progress(track,kart.x,kart.z)
    local best,first
    for _,r in ipairs(pit.respawns) do
        if r.gate==driver.last_gate then
            first=first or r
            if r.s<=s then best=r end
        end
    end
    local r=best or first
    if not r then return end
    return {x=r.x+math.cos(r.yaw)*lane,y=.28,z=r.z-math.sin(r.yaw)*lane,yaw=r.yaw}
end
return M
