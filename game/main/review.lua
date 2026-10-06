-- Opt-in art/gameplay review start (racing.review_node=<node>): puts the player on the racing line
-- at a node with some speed, gates consistent, the rest of the field parked. Never used in normal play.
local query=require "game.core.track.query"
local M={}
function M.apply(session)
    local node=tonumber(require("game.core.build_info").dev_config("racing.review_node","0")) or 0
    if node<1 then return false end
    local track=session.track
    local last=1
    for i,gate in ipairs(track.checkpoints) do if gate.node<=node then last=i end end
    local d,k=session.race.drivers[1],session.karts[1]
    local spawn=query.spawn(track,node,tonumber(require("game.core.build_info").dev_config("racing.review_lane","0")) or 0)
    k.x,k.y,k.z,k.yaw=spawn.x,spawn.y,spawn.z,spawn.yaw
    local speed=tonumber(require("game.core.build_info").dev_config("racing.review_speed","18")) or 18
    k.vx,k.vz,k.speed=math.sin(spawn.yaw)*speed,math.cos(spawn.yaw)*speed,speed
    d.last_gate=last; d.next_gate=last%#track.checkpoints+1; d.passed=last-1
    for i=2,#session.karts do
        session.race.drivers[i].finished=true
        session.karts[i].x,session.karts[i].z=3000+i*20,3000
    end
    session.race.phase="racing"
    return true
end
return M
