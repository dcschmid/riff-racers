-- Opt-in integration fixture. Exercises real Bullet ground and ordinary controls.
local util=require "game.core.math"
local events=require "game.core.audio.events"
local remix=require "game.core.remix.interface"
local M={}
function M.new(session)
    local r=session.track.shortcuts[1]
    local a,b=r.points[1],r.points[2]
    local k=session.karts[1]
    k.x,k.z=a.x+(b.x-a.x)*.12,a.z+(b.z-a.z)*.12
    k.y=a.y+(b.y-a.y)*.12+.28
    k.yaw=util.atan2(b.x-a.x,b.z-a.z)
    k.vx,k.vz=math.sin(k.yaw)*16,math.cos(k.yaw)*16
    k.speed=16
    local d=session.race.drivers[1]
    d.last_gate,d.next_gate,d.passed=5,r.entry_gate,4
    session.race.phase="racing"
    local p={time=0,route=r,completed=false,activated=false,ended=false}
    events.on(session.bus,"special_route_enter",function(data)
        if data.driver_id==1 then print("POLISH_PROBE_ROUTE_ACTIVE") end
    end)
    events.on(session.bus,"special_route_complete",function(data)
        if data.driver_id~=1 then return end
        -- The first shortcut of the track pays its own configured reward (per-route Groove, base `route` as fallback); a route with a jump
        -- also pays the once-per-lap AIRTIME reward of its ramp, earned on the way.
        local groove=session.world.groove
        local jump=0
        for _,ramp in ipairs(session.track.ramps or {}) do if ramp.route==r.id then jump=groove.landing end end
        assert(k.groove==(groove.routes[r.reward] or groove.route)+jump,"Route reward mismatch")
        assert(d.next_gate==r.entry_gate,"Route granted checkpoint credit")
        p.completed=true; p.complete_time=p.time
        print("POLISH_PROBE_SOLO_PASS",p.time,k.groove)
        -- Fixture supply exercises the real paid request; earnings are tested separately.
        k.groove=session.world.remix.cost
        remix.request(session.bus,k,1,session.world.id)
    end)
    events.on(session.bus,"special_route_failed",function(data)
        if data.driver_id==1 then print("POLISH_PROBE_ROUTE_FAILED",k.x,k.y,k.z) end
    end)
    events.on(session.bus,"remix_activated",function(data)
        if data.driver_id==1 then
            assert(k.groove==0); p.activated=true
            print("POLISH_PROBE_AMPLIFY_ACTIVE")
        end
    end)
    events.on(session.bus,"remix_ended",function(data)
        if data.driver_id==1 then p.ended=true end
    end)
    return p
end
function M.controls(p,session,dt)
    p.time=p.time+dt
    if p.completed then return {throttle=1,brake=0,steer=0,drift=false} end
    local state=session.routes[1]
    -- A route with `confirm_gate` (Razorline's Catwalk Cut) is pending, not active, until that gate is crossed: the pilot follows the gates in both states.
    local progress=(state.active or state.pending) and state.next or 1
    local target=p.route.gates[progress]
    local k=session.karts[1]
    local dx,dz=target.x-k.x,target.z-k.z
    -- Follow through a gate, rather than steering toward the point after passing it.
    if dx*dx+dz*dz<9 then
        target=p.route.gates[math.min(progress+1,#p.route.gates)]
        dx,dz=target.x-k.x+target.nx*3,target.z-k.z+target.nz*3
    end
    local error=util.angle(util.atan2(dx,dz)-k.yaw)
    return {throttle=k.speed<18 and 1 or 0,brake=k.speed>20 and .3 or 0,
        steer=util.clamp(error*2,-1,1),drift=false}
end
function M.check(p,session)
    if p.ended then
        assert(p.completed and p.activated)
        assert(session.karts[1].remix_time==0)
        print("POLISH_PROBE_PASS real Bullet Solo traversal, reward, paid Amplify and expiry")
        sys.exit(0)
    elseif p.time>14 then
        print("POLISH_PROBE_FAIL timeout",session.karts[1].x,session.karts[1].y,session.karts[1].z)
        sys.exit(1)
    end
end
return M
