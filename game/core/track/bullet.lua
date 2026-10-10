local query=require "game.core.track.query"
local M={}
function M.environment(track)
    query.prepare(track) -- Environment closures retain the catalog track, not its race-local lap view.
    return {
        surface=function(x,z,y) return query.surface(track,x,z,y) end,
        ground=function(x,y,z,yaw)
            local hit=physics.raycast(vmath.vector3(x,y+1.8,z),vmath.vector3(x,y-4,z),{hash("ground")})
            if not hit or hit.normal.y<0.5 then return nil end
            local forward_normal=hit.normal.x*math.sin(yaw or 0)+hit.normal.z*math.cos(yaw or 0)
            return hit.position.y, math.atan2(forward_normal,hit.normal.y)
        end,
    }
end
return M
