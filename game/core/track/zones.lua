-- Positional track zones driven by track.json: frost grip zones, conveyor belts and rectangular boost pads.
-- Zones only change per-tick kart multipliers or add belt motion; the controller and its tuning are shared.
-- Everything is a pure function of the kart position, so AI, player and tests see the same result.
--   span zone  {from,to,offset,width}              follows the road through bends (grip zones)
--   rect zone  {node,offset,length,width}          straight patch in a node's frame, or
--              {x,z,yaw,length,width}              an explicit frame (belts on a corridor, pads on a route deck)
local events=require "game.core.audio.events"
local landings=require "game.core.track.landings"
local gimmicks=require "game.core.track.gimmicks"
local util=require "game.core.math"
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
-- The ice floor of a shortcut (Sprint 6 F05-T05, Frostfire Run's Glacier Cut). The frost zones above follow the nodes of the road; a shortcut has a line of its own, so its ice is a field of the
-- route: `ice` = {id, from, to, width, grip, traction, steer, lat, charge}, the floor between its points `from` and `to`. It uses the slots of a frost zone, and like the grates below a `traction` and a `lat`
-- (m/s^2, the lateral acceleration the ice allows): who takes the bend faster runs wide. A pure function of the position, whatever the route rules say about the kart. Once per tick, after the road and the
-- puddles (core/weather/gameplay.lua sets the traction and the lat slot) and before the tyre set, which judges the ice as on every frost zone (`on_ice`).
local function on_floor(r,ice,k)
    if not k.grounded then return false end
    local reach=(ice.width/2)^2
    for i=ice.from,ice.to-1 do
        local a,b=r.points[i],r.points[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local u=util.clamp(((k.x-a.x)*dx+(k.z-a.z)*dz)/(dx*dx+dz*dz),0,1)
        if (k.x-a.x-dx*u)^2+(k.z-a.z-dz*u)^2<=reach and math.abs(k.y-a.y-(b.y-a.y)*u)<1.5 then return true end
    end
    return false
end
function M.ice(session,id)
    for _,r in ipairs(session.track.shortcuts or {}) do
        local ice=r.ice
        if ice then
            local k,entered=session.karts[id],session.zone_state[id]
            local here=on_floor(r,ice,k)
            if here then
                k.grip_scale=(k.grip_scale or 1)*(ice.grip or 1)
                k.yaw_scale=(k.yaw_scale or 1)*(ice.steer or 1)
                k.traction_scale=(k.traction_scale or 1)*(ice.traction or 1)
                k.charge_scale=(k.charge_scale or 1)*(ice.charge or 1)
                if ice.lat then k.lat_limit=math.min(k.lat_limit or ice.lat,ice.lat) end
                k.on_ice=true
                if not entered[ice.id] then events.emit(session.bus,"zone_enter",{driver_id=id,zone_id=ice.id,kind="frost"}) end
            end
            entered[ice.id]=here
        end
    end
end
-- Hot grates (Sprint 6 I01-T10): a timed hazard of kind `grate` is a surface while it is live. A grounded kart on it has its grip, steering and traction multiplied by
-- the grate's `grip`, `steer` and `traction`, and its `lat` (m/s^2) caps the lateral acceleration the surface allows (`lat_limit`, the slot the wet road uses: a kart that
-- turns harder runs wide, as it does on a wet road). `speed` scrubs the top speed (`speed_scale`, the slush slot) and `charge` multiplies the drift charge (`charge_scale`,
-- the slot of the grip zones): the hot tyres slide and lose speed, but a drift across the grate charges faster. A Gravel field (R02-T10, `cue` "gravel", Razorline Riot) uses the same slots (grip .72, traction .8, lat 9, speed .93, steering and charge untouched); a Stage Fog field (C03-T10, `cue` "fog", Cathedral Circuit) uses them with a milder film (grip .78, traction .85, steering .95, lat 9.5, speed .96); a Stone Drips field (C03-T12, `cue` "drips", Cathedral Circuit) is a slick with the speed left alone (grip .62, traction .72, steering .92, lat 8, speed 1); a Forge Grate (I01-T12, `cue` "forge") uses the same slots with other
-- numbers: grip and traction 1, `steer` .4 and `speed` .85, so it is a steering lock and a drag, not a slide. Once per tick, nothing carries over to the next tick, nothing is reset or teleported. Call after the road and the puddles
-- (core/weather/gameplay.lua sets the traction slot) and before the tyre set, so the grate multiplies the slots of this tick like every other surface (docs/grip-contract.md).
-- A wind (`cue` "wind", Sprint 6 T04-T06, Thunderforge) leaves every slot at 1 and carries the kart sideways at `carry` m/s instead, like a belt that comes and goes.
-- Steam (`cue` "steam", Sprint 6 T04-T10, Thunderforge) uses both: grip and traction as a slick road, and a `carry` away from the barrier its nozzles stand behind, so a kart that runs wide on it is blown off the wall.
-- The Cinder Drifts (`cue` "cinder", Sprint 6 F05-T12, Frostfire Run) are loose ash: `grip`, `lat` and `charge` only, no drag. A kart that corners there runs wide, a kart that drifts there is paid for it.
-- The Ice Bridge Winds (`cue` "icewind", Sprint 6 F05-T10, Frostfire Run) use both as well, on one half of a bridge deck: the carry goes toward the open edge, the driver steers against it or stays on the calm half.
function M.grates(session,id,dt)
    local k,track=session.karts[id],session.track
    local entered=session.zone_state[id]
    local t=session.clock.time
    for _,h in ipairs(track.timed_hazards or {}) do
        if h.kind=="grate" and not h.brittle then          -- an icefall (F05-T11) is no surface: gimmicks.collide smashes it
            local here=gimmicks.on_grate(track,h,k,t)
            if here then
                k.grip_scale=(k.grip_scale or 1)*(h.grip or 1)
                k.yaw_scale=(k.yaw_scale or 1)*(h.steer or 1)
                k.traction_scale=(k.traction_scale or 1)*(h.traction or 1)
                if h.lat then k.lat_limit=math.min(k.lat_limit or h.lat,h.lat) end
                k.speed_scale=(k.speed_scale or 1)*(h.speed or 1)
                k.charge_scale=(k.charge_scale or 1)*(h.charge or 1)
                if h.carry then
                    local push=-h.side*h.carry*gimmicks.blow(h,k,t)*(dt or 0)
                    k.x,k.z=k.x+math.cos(h.yaw)*push,k.z-math.sin(h.yaw)*push
                end
                if not entered[h.id] then events.emit(session.bus,"grate_enter",{driver_id=id,hazard_id=h.id,speed=k.speed,cue=h.cue}) end
            end
            entered[h.id]=here
        end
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
