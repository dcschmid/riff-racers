local M={}
local function line(a,b,color) msg.post("@render:","draw_line",{start_point=a,end_point=b,color=color}) end
function M.draw(session)
    if not session.debug or not require("game.core.build_info").is_development() then return end
    local track=session.track
    for i,p in ipairs(track.points) do
        local q=track.points[i%#track.points+1]
        line(vmath.vector3(p.x,.2,p.z),vmath.vector3(q.x,.2,q.z),vmath.vector4(0,1,1,1))
    end
    for _,g in ipairs(track.checkpoints) do
        line(vmath.vector3(g.x-g.nz*g.width/2,1,g.z+g.nx*g.width/2),
            vmath.vector3(g.x+g.nz*g.width/2,1,g.z-g.nx*g.width/2),vmath.vector4(1,1,0,1))
        line(vmath.vector3(g.x,0,g.z),vmath.vector3(g.x,4,g.z),vmath.vector4(1,0,1,1))
    end
    for i,k in ipairs(session.karts) do
        line(vmath.vector3(k.x,k.y+1,k.z),vmath.vector3(k.x+k.vx*.3,k.y+1,k.z+k.vz*.3),vmath.vector4(0,1,0,1))
        local p=track.points[track.checkpoints[session.race.drivers[i].last_gate].node]
        line(vmath.vector3(p.x,.3,p.z),vmath.vector3(p.x,2.3,p.z),vmath.vector4(.5,1,.5,1))
    end
end
return M
