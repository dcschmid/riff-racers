-- Opt-in art/gameplay review start (racing.review_node=<node>; racing.review_route=<route>:<metres>; racing.review_pit=<metres>): puts the player on the racing line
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
-- Review start in the pit lane: racing.review_pit=<metres along the lane> puts the player in the lane there, heading along it, with racing.review_speed (art review of the lane, its bays and what stands around it).
local function in_pit_lane(session,metres)
    local track=session.track
    local pit=track.pitlane
    if not (pit and pit.segments) then return false end
    local x,z,yaw
    for _,sg in ipairs(pit.segments) do
        if metres<=sg.s+sg.length then
            local f=math.max(0,(metres-sg.s)/sg.length)
            x,z,yaw=sg.x+sg.dx*sg.length*f,sg.z+sg.dz*sg.length*f,sg.yaw
            break
        end
    end
    if not x then local sg=pit.segments[#pit.segments];x,z,yaw=sg.x+sg.dx*sg.length,sg.z+sg.dz*sg.length,sg.yaw end
    local k,d=session.karts[1],session.race.drivers[1]
    k.x,k.z,k.yaw=x,z,yaw
    k.y=(track.points[pit.entry_node].y or 0)+.28
    local speed=tonumber(require("game.core.build_info").dev_config("racing.review_speed","18")) or 18
    k.vx,k.vz,k.speed=math.sin(yaw)*speed,math.cos(yaw)*speed,speed
    local best=pit.respawns and pit.respawns[1]
    for _,spawn in ipairs(pit.respawns or {}) do if spawn.s<=metres then best=spawn end end
    local gate=best and best.gate or 1
    d.last_gate=gate;d.next_gate=gate%#track.checkpoints+1;d.passed=gate-1
    for j=2,#session.karts do
        session.race.drivers[j].finished=true
        session.karts[j].x,session.karts[j].z=3000+j*20,3000
    end
    session.race.phase="racing"
    print(string.format("REVIEW_PIT s=%s x=%.1f z=%.1f yaw=%.2f",metres,x,z,yaw))
    return true
end
-- Scripted pedals for art review (racing.review_input="throttle:0-60,brake:6-7.5,drift:9-12,left:9-12", race seconds): holds the named inputs over their
-- window on top of the player's own, so a hard stop, a hand brake drift or a turn can be filmed on a real track without a hand on the keys. Never used in normal play.
local function parse_input(spec)
    local windows={}
    for name,from,to in spec:gmatch("(%a+):([%d%.]+)%-([%d%.]+)") do windows[#windows+1]={name=name,from=tonumber(from),to=tonumber(to)} end
    return windows
end
function M.controls(session,controls)
    local spec=session.review_input
    if spec==nil then
        spec=parse_input(require("game.core.build_info").dev_config("racing.review_input",""))
        session.review_input=spec
    end
    local t=session.race.elapsed
    for _,w in ipairs(spec) do
        if session.race.phase=="racing" and t>=w.from and t<w.to then
            if w.name=="throttle" then controls.throttle=1
            elseif w.name=="brake" then controls.brake=1
            elseif w.name=="drift" then controls.drift=true
            elseif w.name=="left" then controls.steer=1
            elseif w.name=="right" then controls.steer=-1 end
        end
    end
    return controls
end
function M.apply(session)
    -- Review aid: racing.physics_debug=1 draws every collision shape (the engine's own debug draw, rendered by the world pass); development builds only.
    if require("game.core.build_info").dev_config("racing.physics_debug","0")=="1" then msg.post("@system:","toggle_physics_debug") end
    -- racing.review_clock=<seconds> freezes the race clock, so the timed hazards (rockfall, jets, the bell) hold the pose of that moment of their cycle while the kart drives past.
    local freeze=tonumber(require("game.core.build_info").dev_config("racing.review_clock",""))
    if freeze then session.clock_freeze=freeze;print("REVIEW_CLOCK "..freeze) end
    local pit_s=tonumber(require("game.core.build_info").dev_config("racing.review_pit",""))
    if pit_s and in_pit_lane(session,pit_s) then return true end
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
