-- Perfect-landing strips for ramps: a jump that lands inside a zone earns a bonus event.
-- Zones are authored in a node's road frame (forward metres along the heading, lateral
-- right-positive) so they follow the track data. Rewards live in groove/rewards.lua.
local events=require "game.core.audio.events"
local controller=require "game.core.kart.controller"
local M={}
function M.frame(track,node,x,z)
    local p=track.points[node]
    local dx,dz=x-p.x,z-p.z
    return dx*math.sin(p.yaw)+dz*math.cos(p.yaw), dx*math.cos(p.yaw)-dz*math.sin(p.yaw)
end
function M.land(session,id,data)
    local k=session.karts[id]
    for _,zone in ipairs(session.track.landing_zones or {}) do
        if zone.ramp==data.ramp_id then
            local forward,side=M.frame(session.track,zone.node,k.x,k.z)
            if forward>=zone.start and forward<=zone.finish and math.abs(side-zone.offset)<=zone.width/2 then
                if zone.boost_strength>0 then controller.boost(k,zone.boost_strength,zone.boost_duration) end
                events.emit(session.bus,"jump_landing",{driver_id=id,ramp_id=zone.ramp,zone_id=zone.id,quality=zone.quality})
                return zone
            end
        end
    end
end
return M
