-- Opt-in art/gameplay review start (racing.review_node=<node>): puts the player on the racing line
-- at a node with some speed, gates consistent, the rest of the field parked. Never used in normal play.
local query=require "game.core.track.query"
local M={}
-- Review start on a shortcut: racing.review_route="<route id>:<metres along the route polyline>" puts the player on the deck there, heading
-- along the route, with racing.review_speed; the lap state is consistent with having entered the route (art review of decks and jumps).
local function on_route(session,spec)
    local id,metres=spec:match("^([%w_]+):(%-?[%d%.]+)$")
    if not id then return false end
    local track=session.track
    local candidates={}
    for _,r in ipairs(track.shortcuts or {}) do candidates[#candidates+1]=r end
    -- The pit lane is reviewable like a route (its `ai_route` is the AI pit line); the lap state is the one a racer has at that point of the lane.
    local pit=track.pitlane and track.pitlane.ai_route
    if pit then candidates[#candidates+1]=pit end
    for _,r in ipairs(candidates) do
        if r.id==id then
            local left=tonumber(metres)+(r.lane_offset or 0)        -- the pit route starts on the approach: metres count from the lane entry
            for i=1,#r.points-1 do
                local a,b=r.points[i],r.points[i+1]
                local len=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
                if left<=len or i==#r.points-1 then
                    local u=math.max(0,math.min(1,left/len))
                    local k,d=session.karts[1],session.race.drivers[1]
                    k.x,k.z=a.x+(b.x-a.x)*u,a.z+(b.z-a.z)*u
                    k.y=(a.y or 0)+((b.y or 0)-(a.y or 0))*u+.28
                    k.yaw=math.atan2(b.x-a.x,b.z-a.z)
                    local speed=tonumber(require("game.core.build_info").dev_config("racing.review_speed","18")) or 18
                    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
                    if r==pit then
                        local best=track.pitlane.respawns[1]
                        for _,spawn in ipairs(track.pitlane.respawns) do if spawn.s<=tonumber(metres) then best=spawn end end
                        d.last_gate=best.gate; d.next_gate=best.gate%#track.checkpoints+1; d.passed=best.gate-1
                    else
                        d.last_gate=r.entry_gate-1; d.next_gate=r.entry_gate; d.passed=r.entry_gate-2
                    end
                    for j=2,#session.karts do
                        session.race.drivers[j].finished=true
                        session.karts[j].x,session.karts[j].z=3000+j*20,3000
                    end
                    session.race.phase="racing"
                    session.ai[1].route=r                        -- the autoplay driver follows the route instead of rejoining the loop
                    print(string.format("REVIEW_ROUTE %s s=%s x=%.1f y=%.2f z=%.1f yaw=%.2f",id,metres,k.x,k.y,k.z,k.yaw))
                    return true
                end
                left=left-len
            end
        end
    end
    return false
end
function M.apply(session)
    -- Review aid: racing.physics_debug=1 draws every collision shape (the engine's own debug draw, rendered by the world pass); development builds only.
    if require("game.core.build_info").dev_config("racing.physics_debug","0")=="1" then msg.post("@system:","toggle_physics_debug") end
    -- racing.review_clock=<seconds> freezes the race clock, so the timed hazards (rockfall, jets, the bell) hold the pose of that moment of their cycle while the kart drives past.
    local freeze=tonumber(require("game.core.build_info").dev_config("racing.review_clock",""))
    if freeze then session.clock_freeze=freeze;print("REVIEW_CLOCK "..freeze) end
    local route=require("game.core.build_info").dev_config("racing.review_route","")
    if route~="" and on_route(session,route) then return true end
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
