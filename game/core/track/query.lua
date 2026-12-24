local util = require "game.core.math"
local pitlane = require "game.core.track.pitlane"
local M = {}
local floor = math.floor
local near = setmetatable({}, {__mode="k"})          -- the lookup of M.nearest, per list of points; made as the race goes
function M.prepare(track)
    near[track.points] = nil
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
        gate.y = p.y or 0
        gate.nx, gate.nz = math.sin(p.yaw), math.cos(p.yaw)
        gate.width = (p.width or track.width)+(p.shoulder or track.shoulder)*2
        -- Lateral extent of the gate plane around the node (right +). A gate may reach beyond its road: the pit lane widens gates 23, 24 and 1 (gates 22 and 2 are crossed inside the road).
        gate.lo, gate.hi = -gate.width/2, gate.width/2
        if gate.span then gate.lo, gate.hi = gate.span[1], gate.span[2] end
    end
    pitlane.prepare(track)
    -- Overpass: nodes of both roads of a crossing carry `layered`, so a kart is matched to the deck it is on.
    track.layered = false
    for _, crossing in ipairs(track.crossings or {}) do
        for _, range in ipairs({crossing.upper, crossing.lower}) do
            for node = range[1], range[2] do track.points[node].layered = true end
        end
        track.layered = true
    end
    for _, gate in ipairs(track.checkpoints) do gate.layered = track.points[gate.node].layered end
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
-- A kart further than this from a deck is unlikely to be on it; beyond it plan distance is penalised.
M.LAYER_TOLERANCE, M.LAYER_WEIGHT = 3.5, 4
-- Nearest racing-line segment in plan view. With `y` and a track that has crossing roads (track.crossings), segments of a
-- layered node are ranked by plan distance plus a penalty for the height gap, so a kart under an overpass is matched to
-- the lower road and a kart on the deck to the upper one. The returned distance is always the plain plan distance.
-- The nearest segment is asked for about ten times per kart and step, and a track has 400 of them. The plan is therefore cut into squares of CELL metres; the first question in a square looks at every
-- segment once and keeps those that can be the answer for ANY point of the square, whatever its height: a segment is out when even its nearest distance to the square is larger than the largest distance to
-- another one without a height penalty. The list stays in the order of the nodes, so the result is the one of a search over all nodes, to the last bit (tests/track_nearest.lua).
local CELL, CELLS = 8, 6000
local function candidates(points, cx, cz)
    local x, z, reach = (cx+.5)*CELL, (cz+.5)*CELL, CELL*.7072
    local dist, limit = {}, math.huge
    for i, p in ipairs(points) do
        local u = util.clamp(((x-p.x)*p.dx+(z-p.z)*p.dz)/(p.length*p.length),0,1)
        local d = math.sqrt((x-p.x-p.dx*u)^2+(z-p.z-p.dz*u)^2)
        dist[i] = d
        if not p.layered and d < limit then limit = d end
    end
    local list = {}
    for i, d in ipairs(dist) do if not (d > limit+2*reach+.01) then list[#list+1] = i end end
    return list
end
local function nearby(points, x, z)
    local cx, cz = floor(x/CELL), floor(z/CELL)
    if not (cx > -30000 and cx < 30000 and cz > -30000 and cz < 30000) then return end          -- (also a coordinate that is not a number)
    local cells = near[points]
    if not cells or cells.count > CELLS then cells = {count=0}; near[points] = cells end
    local key = cx*65536+cz
    local list = cells[key]
    if not list then list = candidates(points, cx, cz); cells[key] = list; cells.count = cells.count+1 end
    return list
end
function M.nearest(track, x, z, y)
    local best, index, along, plan = math.huge, 1, 0, 0
    local points = track.points
    local layered = y and track.layered
    local list = nearby(points, x, z)
    for k = 1, list and #list or #points do
        local i = list and list[k] or k
        local p = points[i]
        local u = util.clamp(((x-p.x)*p.dx+(z-p.z)*p.dz)/(p.length*p.length),0,1)
        local d = (x-p.x-p.dx*u)^2+(z-p.z-p.dz*u)^2
        local score = d
        if layered and p.layered then
            local q = points[i % #points + 1]
            local off = math.abs(y-((p.y or 0)+((q.y or 0)-(p.y or 0))*u))-M.LAYER_TOLERANCE
            if off > 0 then score = d+(off*M.LAYER_WEIGHT)^2 end
        end
        if score < best then best, index, along, plan = score, i, u, d end
    end
    return index, along, math.sqrt(plan)
end
-- Coherent on-road motion: bounded neighbouring segments, full search on reset/excursion or layered crossings.
function M.nearest_local(track,x,z,y,previous)
    if not previous or track.layered then return M.nearest(track,x,z,y) end
    local best,index,along=math.huge,previous,0
    for offset=-5,10 do
        local i=(previous+offset-1)%#track.points+1;local p=track.points[i]
        local u=util.clamp(((x-p.x)*p.dx+(z-p.z)*p.dz)/(p.length*p.length),0,1)
        local d=(x-p.x-p.dx*u)^2+(z-p.z-p.dz*u)^2
        if d<best then best,index,along=d,i,u end
    end
    if best>225 then return M.nearest(track,x,z,y) end
    return index,along,math.sqrt(best)
end
function M.spawn(track, node, lane)
    local p = track.points[node]
    return {x=p.x+math.cos(p.yaw)*(lane or 0), y=(p.y or 0)+0.28,
        z=p.z-math.sin(p.yaw)*(lane or 0), yaw=p.yaw}
end
function M.surface(track, x, z, y)
    local node, along, distance = M.nearest(track,x,z,y)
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
    if pitlane.contains(track,x,z) then return "road" end
    return "offroad"
end
-- `y` (optional kart height) rejects a crossing made on the other level of an overpass.
function M.crossed(gate, ax, az, bx, bz, y)
    if y and gate.layered and math.abs(y-gate.y) > 6 then return false end
    local before = (ax-gate.x)*gate.nx+(az-gate.z)*gate.nz
    local after = (bx-gate.x)*gate.nx+(bz-gate.z)*gate.nz
    if before >= 0 or after < 0 then return false end
    local u = -before/(after-before)
    local x, z = ax+(bx-ax)*u, az+(bz-az)*u
    local lateral = (x-gate.x)*gate.nz-(z-gate.z)*gate.nx
    return lateral >= (gate.lo or -gate.width/2) and lateral <= (gate.hi or gate.width/2),u
end
return M
