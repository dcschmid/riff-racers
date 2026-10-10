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
        local ai=session.ai[i]
        if session.telemetry and session.telemetry.enabled and ai.speed_target then
            msg.post("@render:","draw_text",{text=string.format("%02d P%d %s TARGET %s PASS %s V %.1f LINE %.1f",i,session.race.drivers[i].position,ai.state,tostring(ai.target or "-"),ai.pass_side,ai.speed_target,ai.lane),position=vmath.vector3(16,18+i*18,0)})
            if ai.target_x then line(vmath.vector3(k.x,k.y+.4,k.z),vmath.vector3(ai.target_x,k.y+.4,ai.target_z),vmath.vector4(1,.4,.1,1)) end
        end
    end
end
return M
