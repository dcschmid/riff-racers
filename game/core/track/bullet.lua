local query=require "game.core.track.query"
local M={}
function M.environment(track)
    local groups,from,to               -- made by the first ray and reused: this runs for every kart in every step
    query.prepare(track) -- Environment closures retain the catalog track, not its race-local lap view.
    return {
        surface=function(x,z,y) return query.surface(track,x,z,y) end,
        ground=function(x,y,z,yaw)
            if not groups then groups={hash("ground")};from,to=vmath.vector3(),vmath.vector3() end
            from.x,from.y,from.z=x,y+1.8,z
            to.x,to.y,to.z=x,y-4,z
            local hit=physics.raycast(from,to,groups)
            if not hit or hit.normal.y<0.5 then return nil end
            local forward_normal=hit.normal.x*math.sin(yaw or 0)+hit.normal.z*math.cos(yaw or 0)
            return hit.position.y, math.atan2(forward_normal,hit.normal.y)
        end,
    }
end
return M
