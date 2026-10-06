local util = require "game.core.math"
local M = {}
function M.prepare(track)
    track.length = 0
    for i, p in ipairs(track.points) do
        local q = track.points[i % #track.points + 1]
        p.dx, p.dz = q.x-p.x, q.z-p.z
        p.length = math.sqrt(p.dx*p.dx+p.dz*p.dz)
        p.distance = track.length
        track.length = track.length+p.length
        p.yaw = util.atan2(p.dx, p.dz)
    end
    for _, gate in ipairs(track.checkpoints) do
        local p = track.points[gate.node]
        gate.x, gate.z = p.x, p.z
        gate.nx, gate.nz = math.sin(p.yaw), math.cos(p.yaw)
        gate.width = (p.width or track.width)+(p.shoulder or track.shoulder)*2
    end
    -- node -> art-zone index; sections (art zones) name every stretch of the lap once.
    track.zone_of = {}
    for index, zone in ipairs(track.art_zones or {}) do
        for node = zone.nodes[1], zone.nodes[2] do track.zone_of[node] = index end
    end
    -- Elevated tracks carry a height `y` on racing nodes; flat tracks never write it.
    track.elevated = false
    for _, p in ipairs(track.points) do if p.y then track.elevated = true; break end end
    for _, ramp in ipairs(track.ramps or {}) do ramp.frame = M.ramp_frame(track, ramp) end
    return track
end
-- Position/heading/base height of a ramp: its main node, or a point of a route (route ramps).
function M.ramp_frame(track, ramp)
    if ramp.route then
        for _, r in ipairs(track.shortcuts or {}) do
            if r.id == ramp.route then
                local a, b = r.points[ramp.point+1], r.points[ramp.point+2]
                return {x=a.x, z=a.z, yaw=util.atan2(b.x-a.x, b.z-a.z), y=a.y or 0}
            end
        end
        error("ramp route not found: "..ramp.route)
    end
    local p = track.points[ramp.node]
    return {x=p.x, z=p.z, yaw=p.yaw, y=p.y or 0}
end
-- Road surface height at a point of segment `node` (fraction `along`); 0 on flat tracks.
function M.height(track, node, along)
    local p = track.points[node]
    local q = track.points[node % #track.points + 1]
    return (p.y or 0) + ((q.y or 0)-(p.y or 0))*along
end
function M.nearest(track, x, z)
    local best, index, along = math.huge, 1, 0
    for i, p in ipairs(track.points) do
        local u = util.clamp(((x-p.x)*p.dx+(z-p.z)*p.dz)/(p.length*p.length),0,1)
        local d = (x-p.x-p.dx*u)^2+(z-p.z-p.dz*u)^2
        if d < best then best, index, along = d, i, u end
    end
    return index, along, math.sqrt(best)
end
function M.spawn(track, node, lane)
    local p = track.points[node]
    return {x=p.x+math.cos(p.yaw)*(lane or 0), y=(p.y or 0)+0.28,
        z=p.z-math.sin(p.yaw)*(lane or 0), yaw=p.yaw}
end
function M.surface(track, x, z, y)
    local node, along, distance = M.nearest(track,x,z)
    -- A kart far below an elevated road (terrain under the deck) is not on the road.
    if distance <= (track.points[node].width or track.width)/2
        and not (track.elevated and y and y < M.height(track,node,along)-3) then return "road" end
    for _,route in ipairs(track.shortcuts or {}) do
        for i=1,#route.points-1 do
            local a,b=route.points[i],route.points[i+1]
            local dx,dz=b.x-a.x,b.z-a.z
            local u=util.clamp(((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz),0,1)
            local deck=a.y+(b.y-a.y)*u
            if (not y or y>=deck-.35) and (x-a.x-dx*u)^2+(z-a.z-dz*u)^2 <= (route.width/2)^2 then return "road" end
        end
    end
    return "offroad"
end
function M.crossed(gate, ax, az, bx, bz)
    local before = (ax-gate.x)*gate.nx+(az-gate.z)*gate.nz
    local after = (bx-gate.x)*gate.nx+(bz-gate.z)*gate.nz
    if before >= 0 or after < 0 then return false end
    local u = -before/(after-before)
    local x, z = ax+(bx-ax)*u, az+(bz-az)*u
    return math.abs((x-gate.x)*gate.nz-(z-gate.z)*gate.nx) <= gate.width/2
end
return M
