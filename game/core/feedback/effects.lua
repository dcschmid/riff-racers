local events=require "game.core.audio.events"
local M={}
-- Shared human feedback: fixed 18-object opaque pool, no physics, no transparency.
-- The Garage preview builds a smaller pool of its own and drives it with spawn/advance (no race session).
function M.new(size)
    local state={pool={},cursor=0,interval=0,burst=0,players={}}
    for i=1,size or 18 do
        local id=factory.create("#spark_factory",vmath.vector3(0,-100,0))
        go.set(msg.url(nil,id,"model"),"concert",vmath.vector4(.5,0,1,0))
        state.pool[i]={id=id,time=0}
    end
    return state
end
function M.bind(state,session)
    state.burst=0;state.players={}
    for id=1,(session.mode=="coop" and 2 or 1) do state.players[id]={interval=0,burst=0} end
    for _,p in ipairs(state.pool) do p.time=0; go.set_position(vmath.vector3(0,-100,0),p.id) end
    for _,event in ipairs({"land","drift_boost","remix_activated","special_route_complete"}) do
        events.on(session.bus,event,function(data)
            if state.players[data.driver_id] then state.players[data.driver_id].burst=6 end
        end)
    end
end
function M.spawn(state,k,color,side)
    state.cursor=state.cursor%#state.pool+1
    local p=state.pool[state.cursor]
    p.time,p.life=state.life or .32,state.life or .32
    p.x=k.x-math.sin(k.yaw)*.8+math.cos(k.yaw)*side
    p.z=k.z-math.cos(k.yaw)*.8-math.sin(k.yaw)*side
    p.y=k.y+.3
    p.vx,p.vz=-k.vx*.12+math.cos(k.yaw)*side*2,-k.vz*.12-math.sin(k.yaw)*side*2
    go.set(msg.url(nil,p.id,"model"),"tint",color)
    go.set_rotation(vmath.quat_rotation_y(k.yaw),p.id)
    go.set_position(vmath.vector3(p.x,p.y,p.z),p.id)
    local scale=state.scale or 1 -- race pool: 1; the Garage preview pool is larger so a trail reads at menu distance
    go.set_scale(vmath.vector3(scale,scale,scale),p.id)
end
function M.step(state,session,dt)
    if session.race.paused then return end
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
        if session.appearance and session.appearance.color and k.boost_time>0 then
            local c=session.appearance.color;color=vmath.vector4(c[1],c[2],c[3],1)
        end
        if session.garage_look then
            local c=k.boost_time>0 and (session.garage_look.boost_effect or session.garage_look.cosmetic_trail) or session.garage_look.cosmetic_trail
            if c then color=vmath.vector4(c[1],c[2],c[3],1) end
        end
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
-- Moves and shrinks the live sparks; a spent spark is parked below the world.
function M.advance(state,dt)
    for _,p in ipairs(state.pool) do
        if p.time>0 then
            p.time=math.max(0,p.time-dt)
            p.x,p.z,p.y=p.x+p.vx*dt,p.z+p.vz*dt,p.y+dt*.9
            go.set_position(vmath.vector3(p.x,p.time>0 and p.y or -100,p.z),p.id)
            go.set_scale((state.scale or 1)*math.max(.01,p.time/p.life),p.id)
        end
    end
end
return M
