local query=require "game.core.track.query"
local util=require "game.core.math"
local events=require "game.core.audio.events"
local controller=require "game.core.kart.controller"
local M={}
local function gate(a,b,width,u)
    local dx,dz=b.x-a.x,b.z-a.z
    local length=math.sqrt(dx*dx+dz*dz)
    return {x=a.x+dx*u,z=a.z+dz*u,nx=dx/length,nz=dz/length,width=width}
end
function M.prepare(track)
    for _,r in ipairs(track.shortcuts or {}) do
        -- A corridor mouth is flared: the entry gate may be wider than the route itself (`entry_width`).
        -- `entry_u` moves the gate along the first leg, past the point where the route splits from the main road.
        r.gates={gate(r.points[1],r.points[2],r.entry_width or r.width,r.entry_u or .22)}
        for i=2,#r.points do
            r.gates[i]=gate(r.points[i-1],r.points[i],r.width,1)
        end
    end
end
-- `wide`: use the flared mouth width (entry and the first moments on the route) when the route has one.
local function on_deck(r,k,wide)
    local best,deck,leg=math.huge,0,1
    for i=1,#r.points-1 do
        local a,b=r.points[i],r.points[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local u=util.clamp(((k.x-a.x)*dx+(k.z-a.z)*dz)/(dx*dx+dz*dz),0,1)
        local distance=(k.x-a.x-dx*u)^2+(k.z-a.z-dz*u)^2
        if distance<best then best,deck,leg=distance,a.y+(b.y-a.y)*u,i end
    end
    -- Airborne leg of a drop route (no deck): the kart only has to stay near the line.
    if r.points[leg].air then return best<=(r.width/2+3)^2 end
    local half=((wide and r.entry_width) or r.width)/2+.3
    return best<=half^2 and k.y>=deck-.35 and k.y<=deck+2
end
-- Pit Dive style corridors: a hard wall hit while on the route costs speed and forfeits the route.
function M.bind(session)
    local last={}
    events.on(session.bus,"wall_contact",function(d)
        local state=session.routes[d.driver_id]
        local r=state and state.active
        local penalty=r and r.wall_penalty
        if not penalty or (d.impact_speed or 0)<penalty.min_severity then return end
        local now=session.clock.time
        if now-(last[d.driver_id] or -9)<(penalty.cooldown or 1) then return end
        last[d.driver_id]=now
        local k=session.karts[d.driver_id]
        k.vx,k.vz=k.vx*penalty.speed_factor,k.vz*penalty.speed_factor
        state.active=nil
        events.emit(session.bus,"special_route_failed",{driver_id=d.driver_id,route_id=r.id,reason="wall",impact=d.impact_speed,contact=d.contact_id,x=k.x,z=k.z,y=k.y})
    end)
end
function M.step(session,id,ax,az,dt)
    local k,d=session.karts[id],session.race.drivers[id]
    local state=session.routes[id]
    state.done=state.done or {}
    if d.finished then state.active=nil; return end
    if state.active then
        local r=state.active
        state.time=state.time+dt
        local reason=state.time>r.timeout and "timeout" or d.next_gate~=r.entry_gate and "gate"
            or not on_deck(r,k,state.time<(r.entry_grace or 1.0)) and "deck" or nil
        if reason then
            state.active=nil
            events.emit(session.bus,"special_route_failed",{driver_id=id,route_id=r.id,reason=reason,x=k.x,z=k.z,y=k.y})
            return
        end
        if query.crossed(r.gates[state.next],ax,az,k.x,k.z) then
            state.next=state.next+1
            if state.next>#r.gates then
                state.active=nil
                state.done[r.id]=d.laps
                controller.boost(k,r.exit_strength,r.exit_duration)
                events.emit(session.bus,"special_route_complete",{driver_id=id,route_id=r.id,reward=r.reward or r.id})
            end
        end
        return
    end
    for _,r in ipairs(session.track.shortcuts or {}) do
        if d.next_gate==r.entry_gate and state.done[r.id]~=d.laps
            and query.crossed(r.gates[1],ax,az,k.x,k.z) and on_deck(r,k,true) then
            state.active,state.next,state.time=r,2,0
            events.emit(session.bus,"special_route_enter",{driver_id=id,route_id=r.id})
        end
    end
end
return M
