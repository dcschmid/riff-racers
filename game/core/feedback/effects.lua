local events=require "game.core.audio.events"
local hits=require "game.core.feedback.hits"
local data=require "game.content.foundation.vfx"
local M={}
-- Shared human feedback: fixed 18-object opaque pool, no physics, no transparency.
function M.new(size)
    local state={pool={},cursor=0,interval=0,burst=0,players={},seed=20261119,bursts=0}
    for i=1,size or 18 do
        local id=factory.create("#spark_factory",vmath.vector3(0,-100,0))
        go.set(msg.url(nil,id,"model"),"concert",vmath.vector4(.5,0,1,0))
        state.pool[i]={id=id,time=0,vx=0,vz=0,vy=.9,g=0,streak=false}
    end
    return state
end
function M.bind(state,session)
    state.burst=0;state.players={}
    for id=1,(session.mode=="coop" and 2 or 1) do state.players[id]={interval=0,burst=0} end
    for _,p in ipairs(state.pool) do p.time=0; go.set_position(vmath.vector3(0,-100,0),p.id) end
    -- One listener set per bus and state (the idiom of the racers view and the reaction controller): a Riff Rewind playback binds at its start, at every cut and again on the LIVE
    -- bus when it ends, and each of those calls used to add four more listeners to a bus that already had them. The reset above still runs every time.
    if state.hits then hits.reset(state.hits) end             -- every bind is a start or a cut: no cooldown and no previous frame of the old moment
    session.bus.bound=session.bus.bound or {}
    if session.bus.bound[state] then return end
    session.bus.bound[state]=true
    -- Sparks of hard contacts (AP-09): one set of listeners per bus like the four below; a restart or a Riff Rewind playback (an empty bus) never adds a second one.
    state.hits=hits.bind(session,function(request) M.burst(state,request) end)
    for _,event in ipairs({"land","drift_boost","remix_activated","special_route_complete"}) do
        events.on(session.bus,event,function(data)
            if state.players[data.driver_id] then state.players[data.driver_id].burst=6 end
        end)
    end
end
function M.spawn(state,k,color,side)
    -- A drift or boost spark never takes the place of a live contact spark (AP-09): a hit is a signal, the drift trail is decoration. If every entry holds a live contact spark the drift spark is skipped.
    local p
    for _=1,#state.pool do
        state.cursor=state.cursor%#state.pool+1
        local q=state.pool[state.cursor]
        if not (q.streak and q.time>0) then p=q;break end
    end
    if not p then return end
    p.time,p.life=state.life or .32,state.life or .32
    p.vy,p.g,p.streak=.9,0,false
    p.x=k.x-math.sin(k.yaw)*.8+math.cos(k.yaw)*side
    p.z=k.z-math.cos(k.yaw)*.8-math.sin(k.yaw)*side
    p.y=k.y+.3
    p.vx,p.vz=-k.vx*.12+math.cos(k.yaw)*side*2,-k.vz*.12-math.sin(k.yaw)*side*2
    go.set(msg.url(nil,p.id,"model"),"tint",color)
    go.set_rotation(vmath.quat_rotation_y(k.yaw),p.id)
    go.set_position(vmath.vector3(p.x,p.y,p.z),p.id)
end
function M.step(state,session,dt)
    if session.race.paused then return end
    -- A Riff Rewind playback has no events: the contacts are derived from the recorded kart states (hits.derive)
    if session.rewind_playback and state.hits then hits.derive(state.hits,session,dt) end
    -- Decorative spark spawn interval follows the quality spark density (1 = .055 s); drift tiers, boost and cues are unchanged.
    local interval=.055/math.max(.25,require("game.render.quality").current().sparks)
    for id,p in ipairs(state.players) do
        local k=session.karts[id]
        local active=session.race.phase=="racing" and not session.race.drivers[id].finished
        p.interval=p.interval+dt
        local color=k.drift_tier>=3 and vmath.vector4(1,.25,1,1)
            or k.drift_tier>=2 and vmath.vector4(.35,.8,1,1) or vmath.vector4(1,.8,.3,1)
        if k.remix_time>0 then color=vmath.vector4(1,.25,1,1)
        elseif not k.drifting and k.boost_time>0 then color=vmath.vector4(.35,.8,1,1) end
        if active and p.interval>=interval and ((k.drifting and k.grounded) or k.boost_time>0) then
            p.interval=0
            M.spawn(state,k,color,-.65); M.spawn(state,k,color,.65)
        end
        if active and p.burst>0 then
            for i=1,p.burst do M.spawn(state,k,color,(i-3.5)*.25) end
            p.burst=0
        end
    end
    M.advance(state,dt)
end
-- Moves and shrinks the live sparks; a spent spark is parked below the world. A drift or boost spark rises slowly and stands upright (as ever); a contact spark (AP-09) flies on a ballistic arc,
-- lies along its direction of flight like a streak and is gone when it reaches the ground it was thrown from.
local HALF_PI=math.pi/2
function M.advance(state,dt)
    for _,p in ipairs(state.pool) do
        if p.time>0 then
            p.time=math.max(0,p.time-dt)
            p.x,p.z,p.y=p.x+p.vx*dt,p.z+p.vz*dt,p.y+p.vy*dt
            if p.streak then
                p.vy=p.vy-p.g*dt
                if p.y<p.floor then p.time=0 end
                local speed=math.sqrt(p.vx*p.vx+p.vz*p.vz+p.vy*p.vy)
                if p.time>0 and speed>.01 then
                    local horizontal=math.sqrt(p.vx*p.vx+p.vz*p.vz)
                    local yaw=horizontal>.01 and (math.atan2 and math.atan2(p.vx,p.vz) or math.atan(p.vx,p.vz)) or 0
                    local elevation=math.atan2 and math.atan2(p.vy,horizontal) or math.atan(p.vy,horizontal)
                    go.set_rotation(vmath.quat_rotation_y(yaw)*vmath.quat_rotation_x(HALF_PI-elevation),p.id)
                end
            end
            go.set_position(vmath.vector3(p.x,p.time>0 and p.y or -100,p.z),p.id)
            go.set_scale(p.streak and math.max(.01,p.size*math.min(1,p.time/p.life*2.5)) or math.max(.01,p.time/p.life),p.id)
        end
    end
end
-- A free pool entry; else a drift or boost spark (decoration) with the least time left; else a contact spark with the least time left (a burst takes what is about to die, decoration first).
local function claim(state)
    local drift,drift_left,hit,hit_left=nil,1e9,nil,1e9
    for _,p in ipairs(state.pool) do
        if p.time<=0 then return p end
        if p.streak then if p.time<hit_left then hit,hit_left=p,p.time end
        elseif p.time<drift_left then drift,drift_left=p,p.time end
    end
    return drift or hit
end
local function random(state)
    state.seed=(state.seed*1103515245+12345)%2147483648
    return state.seed/2147483648
end
-- A burst of contact sparks (AP-09): `request` comes from game/core/feedback/hits.lua. Deterministic (its own seed, never the race's random numbers: the race never sees it). The quality tier's `sparks` share thins the count.
function M.burst(state,request)
    local cfg=data.sparks
    if request.debris then                       -- chips of a stone or ice barrier: slower, heavier, a little longer lived, smaller
        local d=cfg.debris
        cfg={gravity=d.gravity,life=d.life,size=d.size}
    end
    local sparks=require("game.render.quality").current().sparks or 1
    local count=math.max(1,math.floor(request.count*math.min(1,sparks)+.5))
    state.bursts=state.bursts+1
    for _=1,count do
        local p=claim(state)
        local spread=(random(state)*2-1)*.9                 -- radians either side of the direction
        local c,s=math.cos(spread),math.sin(spread)
        local dx,dz=request.dx*c-request.dz*s,request.dx*s+request.dz*c
        local speed=request.speed*(.55+.7*random(state))
        p.vx,p.vz=dx*speed+request.vx,dz*speed+request.vz
        p.vy=request.up*(.5+random(state))
        p.g,p.streak=cfg.gravity,true
        p.life=(cfg.life[1]+(cfg.life[2]-cfg.life[1])*random(state))*(.7+.3*request.intensity)
        p.time=p.life
        p.size=cfg.size[1]+(cfg.size[2]-cfg.size[1])*random(state)
        p.x,p.y,p.z=request.x+(random(state)-.5)*.3,request.y,request.z+(random(state)-.5)*.3
        p.floor=request.y-.45
        local color=request.color
        go.set(msg.url(nil,p.id,"model"),"tint",vmath.vector4(color[1],color[2],color[3],1))
        go.set_position(vmath.vector3(p.x,p.y,p.z),p.id)
        go.set_scale(p.size*.4,p.id)
    end
end
return M
