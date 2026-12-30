local query=require "game.core.track.query"
local util=require "game.core.math"
local events=require "game.core.audio.events"
local controller=require "game.core.kart.controller"
local M={}
-- `fall_node` (Sprint 6 T04-T06), optional: a kart that falls off this route is set back to that road node at the latest. Without it the recovery point is the one nearest the kart, and a kart
-- that rolls on below a bridge came back further along than a driver on the road. Remembered from leaving the deck until the kart is on the road again, passes a gate or recovers.
local function fell(state,r,d) if r.fall_node then state.fell={node=r.fall_node,gate=d.next_gate} end end
local function forget_fall(track,state,k,d)
    if d.next_gate~=state.fell.gate then state.fell=nil; return end
    if not k.grounded then return end
    local node,along,distance=query.nearest(track,k.x,k.z,k.y)
    if distance<=(track.points[node].width or track.width)/2+2 and math.abs(k.y-query.height(track,node,along))<1.5 then state.fell=nil end
end
-- The road distance a recovery may not pass, or nil.
function M.recovery_limit(track,k,state)
    if state.active then return k.track_distance end
    return state.fell and track.points[state.fell.node].distance or nil
end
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
        -- `exit_width` (Sprint 6 T04-T05): behind the end of the walls the last two legs already lie on the main road; who runs wide there has driven the route and keeps it.
        for i=2,#r.points do
            r.gates[i]=gate(r.points[i-1],r.points[i],r.exit_width and i>=#r.points-1 and r.exit_width or r.width,1)
        end
        -- A flared mouth can overlap the main road. Confirm at the first gate
        -- wholly beyond that road before applying route rewards or penalties.
        if r.kind=="corridor" and r.entry_width and not r.confirm_gate then
            for i=2,#r.gates do
                local g=r.gates[i]
                local node,_,distance=query.nearest(track,g.x,g.z,r.points[i].y)
                if distance>((track.points[node].width or track.width)+r.width)/2 then r.confirm_gate=i;break end
            end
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
    if r.points[leg].air then return best<=(r.width/2+3)^2,leg end
    local half=((wide and r.entry_width) or (r.exit_width and leg>=#r.points-2 and r.exit_width) or r.width)/2+.3
    -- A kart still in the air (the end of a jump over a gap) may be higher than the deck it is about to land on.
    return best<=half^2 and k.y>=deck-.35 and (k.y<=deck+2 or not k.grounded),leg
end
M.on_deck=on_deck
-- A validated lower deck is road; terrain underneath an air leg is still a fall.
function M.grounded_on_deck(k,state)
    local r=state and state.active
    if not r or not k.grounded then return false end
    local valid,leg=on_deck(r,k)
    return valid and not r.points[leg].air
end
-- Pit Dive style corridors: a hard wall hit while on the route costs speed and forfeits the route.
-- `wall_penalty.fast` ({speed, severity}, opt-in, the Glacier Cut): at `speed` and more along the wall the lower limit `severity` counts. A wall touched at a flat angle would else be a free brake: a kart that never lifted
-- leaves it with just the speed the bend behind it asks for.
function M.bind(session)
    local last={}
    events.on(session.bus,"wall_contact",function(d)
        local state=session.routes[d.driver_id]
        local r=state and state.active
        local penalty=r and r.wall_penalty
        if not penalty then return end
        local fast=penalty.fast
        local limit=fast and (d.tangent_speed or 0)>=fast.speed and fast.severity or penalty.min_severity
        if (d.impact_speed or 0)<limit then return end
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
    if d.finished then state.active,state.pending,state.fell=nil,nil,nil; return end
    if state.fell then forget_fall(session.track,state,k,d) end
    -- A route with `confirm_gate` shares its first metres with the main road: a kart on the safe loop crosses the flared
    -- mouth too. Such a mouth is pending and silent (no event, no route state) until the kart has crossed that gate on the narrow deck; leaving
    -- the deck before that drops it without a trace. Routes without the key announce the entry at the mouth as before.
    if state.pending then
        local r=state.pending
        state.time=state.time+dt
        if state.time>r.timeout or d.next_gate~=r.entry_gate then state.pending=nil
        elseif not on_deck(r,k,state.time<(r.entry_grace or 1.0)) then state.pending=nil; fell(state,r,d)
        elseif query.crossed(r.gates[state.next],ax,az,k.x,k.z) then
            state.next=state.next+1
            if state.next>r.confirm_gate then
                state.pending,state.active=nil,r
                events.emit(session.bus,"special_route_enter",{driver_id=id,route_id=r.id})
            end
        end
        return
    end
    if state.active then
        local r=state.active
        state.time=state.time+dt
        local reason=state.time>r.timeout and "timeout" or d.next_gate~=r.entry_gate and "gate"
            or not on_deck(r,k,state.time<(r.entry_grace or 1.0)) and "deck" or nil
        if reason then
            state.active=nil
            if reason=="deck" then fell(state,r,d) end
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
            state.next,state.time=2,0
            if r.confirm_gate then state.pending=r
            else
                state.active=r
                events.emit(session.bus,"special_route_enter",{driver_id=id,route_id=r.id})
            end
        end
    end
end
-- The road's own distance at a point (the racing line's nearest segment), what the progress score uses for a driver on the road.
local function road_distance(track,x,z,y)
    local node,along=query.nearest(track,x,z,y);local p=track.points[node]
    return p.distance+p.length*along
end
-- Map an active alternate corridor to the main route's distance, without granting gates. The mapping starts where the driver was on the
-- road a tick before the route became active (`k.track_distance`, the previous rank) and ends where the road takes the driver back (the route's
-- last point projected onto the racing line), so the progress score runs on without a step at either end (S5-26, O-107; before, the span was
-- `node` .. `exit_node`: up to 68 m ahead of the driver at the entry, 38 m away from the rejoin). A route that does not rejoin the road within
-- half a lap keeps the authored nodes.
function M.distance(track,k,state)
    local r=state and state.active
    if not r then if state then state.map=nil end return end
    local best,along,total=math.huge,0,0
    for i=1,#r.points-1 do
        local a,b=r.points[i],r.points[i+1];local dx,dz=b.x-a.x,b.z-a.z
        local length=math.sqrt(dx*dx+dz*dz)
        local u=util.clamp(((k.x-a.x)*dx+(k.z-a.z)*dz)/(length*length),0,1)
        local distance=(k.x-a.x-dx*u)^2+(k.z-a.z-dz*u)^2
        if distance<best then best,along=distance,total+u*length end
        total=total+length
    end
    local m=state.map
    if not m or m.route~=r then
        local last=r.points[#r.points]
        local from=k.track_distance or road_distance(track,k.x,k.z,k.y)
        local span=(road_distance(track,last.x,last.z,last.y)-from)%track.length
        m={route=r,along=along,from=from,span=span}
        if span<=0 or span>track.length/2 then
            m.from=track.points[r.node].distance;m.span=(track.points[r.exit_node].distance-m.from)%track.length;m.along=0
        end
        state.map=m
    end
    local fraction=util.clamp((along-m.along)/math.max(total-m.along,1),0,1)
    return (m.from+m.span*fraction)%track.length
end
return M
