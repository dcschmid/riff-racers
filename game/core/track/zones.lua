-- Positional track zones driven by track.json: frost grip zones, conveyor belts and rectangular boost pads.
-- Zones only change per-tick kart multipliers or add belt motion; the controller and its tuning are shared.
-- Everything is a pure function of the kart position, so AI, player and tests see the same result.
--   span zone  {from,to,offset,width}              follows the road through bends (grip zones)
--   rect zone  {node,offset,length,width}          straight patch in a node's frame, or
--              {x,z,yaw,length,width}              an explicit frame (belts on a corridor, pads on a route deck)
local events=require "game.core.audio.events"
local landings=require "game.core.track.landings"
local M={}
local function frame(track,zone,k)
    if zone.yaw then
        local dx,dz=k.x-zone.x,k.z-zone.z
        return dx*math.sin(zone.yaw)+dz*math.cos(zone.yaw),dx*math.cos(zone.yaw)-dz*math.sin(zone.yaw)
    end
    return landings.frame(track,zone.node,k.x,k.z)
end
local function in_rect(track,zone,k)
    local forward,side=frame(track,zone,k)
    return k.grounded and math.abs(forward)<=zone.length/2 and math.abs(side-(zone.offset or 0))<=zone.width/2
end
local function in_span(session,zone,id)
    local k,d=session.karts[id],session.race.drivers[id]
    local node=d.node
    if not node or node<zone.from or node>zone.to then return false end
    local _,side=landings.frame(session.track,node,k.x,k.z)
    return k.grounded and math.abs(side-(zone.offset or 0))<=zone.width/2
end
-- Boost pad test: the legacy circle (radius) or, when `length` is present, a rectangle.
function M.pad_inside(track,pad,k)
    if pad.length then return in_rect(track,pad,k) end
    local p=track.points[pad.node]
    return (k.x-p.x)^2+(k.z-p.z)^2<pad.radius^2 and k.grounded
end
-- Sets the grip/steering/charge multipliers for this tick (1 outside every zone) and `on_ice` inside a frost zone. Call before controller.step.
function M.grip(session,id)
    local k=session.karts[id]
    k.grip_scale,k.yaw_scale,k.charge_scale,k.on_ice=nil,nil,nil,nil
    local zones=session.track.grip_zones
    if not zones then return end
    local entered=session.zone_state[id]
    for _,zone in ipairs(zones) do
        local here=in_span(session,zone,id)
        if here then
            k.grip_scale=(k.grip_scale or 1)*(zone.grip or 1)
            k.yaw_scale=(k.yaw_scale or 1)*(zone.steer or 1)
            k.charge_scale=(k.charge_scale or 1)*(zone.charge or 1)
            if zone.kind=="frost" then k.on_ice=true end
            if not entered[zone.id] then
                events.emit(session.bus,"zone_enter",{driver_id=id,zone_id=zone.id,kind=zone.kind})
            end
        end
        entered[zone.id]=here
    end
end
-- Conveyor belts carry a grounded kart along their heading at `push` m/s on top of its own velocity.
function M.belts(session,id,dt)
    local k,track=session.karts[id],session.track
    local belts=track.conveyors
    if not belts then return end
    local entered=session.zone_state[id]
    for _,belt in ipairs(belts) do
        local here=in_rect(track,belt,k)
        if here then
            local yaw=belt.yaw or track.points[belt.node].yaw
            k.x=k.x+math.sin(yaw)*belt.push*dt
            k.z=k.z+math.cos(yaw)*belt.push*dt
            k.belt=belt.push
            if not entered[belt.id] then
                events.emit(session.bus,"belt_enter",{driver_id=id,belt_id=belt.id,speed=k.speed})
            end
        elseif entered[belt.id] then k.belt=nil end
        entered[belt.id]=here
    end
end
return M
