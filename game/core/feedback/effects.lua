local events=require "game.core.audio.events"
local hits=require "game.core.feedback.hits"
local jumps=require "game.core.feedback.jumps"
local strikes=require "game.core.feedback.strikes"
local data=require "game.content.foundation.vfx"
local comfort=require "game.core.environment.comfort"
local M={}
-- Shared human feedback: fixed 18-object opaque pool, no physics, no transparency.
function M.new(size)
    local state={pool={},cursor=0,interval=0,burst=0,players={},seed=20261119,bursts=0,denied={0,0,0},celebrated={}}
    for i=1,size or 18 do
        local id=factory.create("#spark_factory",vmath.vector3(0,-100,0))
        go.set(msg.url(nil,id,"model"),"concert",vmath.vector4(.5,0,1,0))
        state.pool[i]={id=id,url=msg.url(nil,id,"model"),time=0,vx=0,vz=0,vy=.9,g=0,streak=false,tint=vmath.vector4(1,1,1,1),scale=vmath.vector3(1,1,1)}
    end
    return state
end
function M.bind(state,session)
    state.burst=0;state.players={};state.celebrated={}
    for id=1,(session.mode=="coop" and 2 or 1) do state.players[id]={interval=0,burst=0} end
    for _,p in ipairs(state.pool) do p.time=0; go.set_position(vmath.vector3(0,-100,0),p.id) end
    -- One listener set per bus and state (the idiom of the racers view and the reaction controller): a Riff Rewind playback binds at its start, at every cut and again on the LIVE
    -- bus when it ends, and each of those calls used to add four more listeners to a bus that already had them. The reset above still runs every time.
    if state.hits then hits.reset(state.hits) end             -- every bind is a start or a cut: no cooldown and no previous frame of the old moment
    if state.jumps then jumps.reset(state.jumps) end
    if state.strikes then strikes.reset(state.strikes) end
    session.bus.bound=session.bus.bound or {}
    if session.bus.bound[state] then return end
    session.bus.bound[state]=true
    -- Sparks of hard contacts (AP-09): one set of listeners per bus like the four below; a restart or a Riff Rewind playback (an empty bus) never adds a second one.
    state.hits=hits.bind(session,function(request) M.burst(state,request) end)
    -- Take-off and touch-down puffs (AP-10): the same idiom; a playback's derivation reaches them through the hooks of its hit state
    state.jumps=jumps.bind(session)
    jumps.attach(state.jumps,state.hits)
    -- Sparks where a press ram lands (AP-13): polled from the race clock, no listener of its own; the bind of a bus is the only place that creates it
    state.strikes=strikes.new(session)
    state.strike_emit=function(request) M.burst(state,request) end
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
    p.vy,p.g,p.streak,p.kind=.9,0,false,nil
    go.set_scale(1,p.id)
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
    M.celebrate(state,session)
    if state.strikes and not session.rewind_playback then strikes.step(state.strikes,session,state.strike_emit) end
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
-- Moves and shrinks the live sparks; a spent spark is parked below the world. A drift or boost spark rises slowly and stands upright (as ever); a contact spark (AP-09) flies on a ballistic arc and is gone when
-- it reaches the ground it was thrown from. How it is drawn (vfx.json sparks.look): a SPARK lies along its direction of flight, stretches with its speed and cools from its white-hot core through its colour
-- to an ember; a CHIP of stone or ice is a squat piece that tumbles end over end and keeps its colour.
local HALF_PI=math.pi/2
local function lerp(a,b,t) return a+(b-a)*t end
function M.advance(state,dt)
    local look=data.sparks.look
    for _,p in ipairs(state.pool) do
        if p.time>0 then
            p.time=math.max(0,p.time-dt)
            p.x,p.z,p.y=p.x+p.vx*dt,p.z+p.vz*dt,p.y+p.vy*dt
            local fade=1
            if p.streak then
                p.vy=p.vy-p.g*dt
                if p.y<p.floor then p.time=0 end
                local speed=math.sqrt(p.vx*p.vx+p.vz*p.vz+p.vy*p.vy)
                fade=math.max(.01,math.min(1,p.time/p.life*2.5))
                if p.time>0 and speed>.01 then
                    if p.kind=="chip" then
                        go.set_rotation(vmath.quat_rotation_y(p.yaw0)*vmath.quat_rotation_x(p.phase+p.spin*(p.life-p.time)),p.id)
                        p.scale.x,p.scale.y,p.scale.z=p.size*p.width*fade,p.size*p.length*fade,p.size*p.width*fade
                    else
                        local horizontal=math.sqrt(p.vx*p.vx+p.vz*p.vz)
                        local yaw=horizontal>.01 and (math.atan2 and math.atan2(p.vx,p.vz) or math.atan(p.vx,p.vz)) or 0
                        local elevation=math.atan2 and math.atan2(p.vy,horizontal) or math.atan(p.vy,horizontal)
                        go.set_rotation(vmath.quat_rotation_y(yaw)*vmath.quat_rotation_x(HALF_PI-elevation),p.id)
                        local s=look.stretch
                        local long=math.max(s.base,math.min(s.max,s.base+s.per_speed*speed))
                        p.scale.x,p.scale.y,p.scale.z=p.size*s.width*fade,p.size*long*fade,p.size*s.width*fade
                        -- white-hot at the start, its own colour a little later, an ember at the end
                        local f=1-p.time/p.life
                        local c,core,m=p.color,p.core,p.cool
                        local t=f<look.hot_until and f/look.hot_until or (f-look.hot_until)/(1-look.hot_until)
                        local tint=p.tint
                        if f<look.hot_until then
                            local g=lerp(look.glow,1,t)
                            tint.x,tint.y,tint.z=lerp(core[1],c[1],t)*g,lerp(core[2],c[2],t)*g,lerp(core[3],c[3],t)*g
                        else
                            t=t*t
                            tint.x,tint.y,tint.z=lerp(c[1],c[1]*m[1],t),lerp(c[2],c[2]*m[2],t),lerp(c[3],c[3]*m[3],t)
                        end
                        go.set(p.url,"tint",tint)
                    end
                    go.set_scale(p.scale,p.id)
                end
            else
                fade=math.max(.01,p.time/p.life)
                go.set_scale(fade,p.id)
            end
            go.set_position(vmath.vector3(p.x,p.time>0 and p.y or -100,p.z),p.id)
        end
    end
end
-- A free pool entry; else a drift or boost spark (decoration) with the least time left (not for a burst of a kart far from the player: it never takes the player's own decoration); else a contact spark of the
-- LEAST relevant kart (a burst never takes a spark of a kart that matters more, AP-11), the one with the least time left among those. nil: nothing to take, the spark is not drawn.
local function claim(state,rank,stamp)
    local drift,drift_left,hit,hit_rank,hit_left=nil,1e9,nil,4,1e9
    for _,p in ipairs(state.pool) do
        if p.time<=0 then return p end
        if p.stamp==stamp then
            -- a spark of this very burst: not taken back by the burst that threw it
        elseif p.streak then
            local r=p.rank or 3
            if r<=rank and (r<hit_rank or (r==hit_rank and p.time<hit_left)) then hit,hit_rank,hit_left=p,r,p.time end
        elseif p.time<drift_left then drift,drift_left=p,p.time end
    end
    if rank>=2 and drift then return drift end
    return hit
end
local function random(state)
    state.seed=(state.seed*1103515245+12345)%2147483648
    return state.seed/2147483648
end
-- A burst of contact sparks (AP-09): `request` comes from game/core/feedback/hits.lua. Deterministic (its own seed, never the race's random numbers: the race never sees it). The quality tier's `sparks` share thins the count.
function M.burst(state,request)
    local cfg=data.sparks
    local look=cfg.look
    local debris=request.debris
    if debris then                       -- chips of a stone or ice barrier: slower, heavier, a little longer lived, squat and tumbling
        local d=cfg.debris
        cfg={gravity=d.gravity,life=d.life,size=d.size}
    end
    local sparks=require("game.render.quality").current().sparks or 1
    local count=math.max(1,math.floor(request.count*math.min(1,sparks)+.5))
    state.bursts=state.bursts+1
    for n=1,count do
        local rank=request.rank or 3
        local p=claim(state,rank,state.bursts)
        if not p then state.denied[rank]=state.denied[rank]+(count-n+1);break end        -- every entry holds a spark of a kart that matters more (or of this burst)
        p.rank,p.stamp=rank,state.bursts
        local spread=(random(state)*2-1)*.9                 -- radians either side of the direction
        local c,s=math.cos(spread),math.sin(spread)
        local dx,dz=request.dx*c-request.dz*s,request.dx*s+request.dz*c
        local speed=request.speed*(.55+.7*random(state))
        p.vx,p.vz=dx*speed+request.vx,dz*speed+request.vz
        p.vy=request.up*(.5+random(state))
        p.g,p.streak=cfg.gravity,true
        p.life=(cfg.life[1]+(cfg.life[2]-cfg.life[1])*random(state))*(.7+.3*request.intensity)*(request.life or 1)       -- `life` and `scale` of a request (AP-13: a press strike is seen from far down the road) default to 1
        p.time=p.life
        p.size=(cfg.size[1]+(cfg.size[2]-cfg.size[1])*random(state))*(request.scale or 1)
        p.x,p.y,p.z=request.x+(random(state)-.5)*.3,request.y,request.z+(random(state)-.5)*.3
        p.floor=request.y-.45
        local color=request.color
        if debris then
            local d=data.sparks.debris
            if request.accent and random(state)<(request.accent_share or 0) then color=request.accent end
            local shade=d.shade[1]+(d.shade[2]-d.shade[1])*random(state)       -- every piece has its own tone
            p.kind,p.width,p.length=("chip"),d.width,d.length
            p.yaw0=math.atan2 and math.atan2(p.vx,p.vz) or math.atan(p.vx,p.vz)
            p.phase=random(state)*math.pi*2
            p.spin=(d.tumble[1]+(d.tumble[2]-d.tumble[1])*random(state))*(random(state)<.5 and -1 or 1)
            p.tint.x,p.tint.y,p.tint.z=math.min(1,color[1]*shade),math.min(1,color[2]*shade),math.min(1,color[3]*shade)
            p.scale.x,p.scale.y,p.scale.z=p.size*p.width*.4,p.size*p.length*.4,p.size*p.width*.4
        else
            p.kind,p.color,p.cool=("spark"),color,request.cool or look.cooling.warm
            local mix=look.core_mix
            p.core=p.core or {}
            p.core[1],p.core[2],p.core[3]=color[1]+(1-color[1])*mix,color[2]+(1-color[2])*mix,color[3]+(1-color[3])*mix
            p.tint.x,p.tint.y,p.tint.z=p.core[1],p.core[2],p.core[3]
            p.scale.x,p.scale.y,p.scale.z=p.size*.4,p.size*.4,p.size*.4
        end
        go.set(p.url,"tint",p.tint)
        go.set_position(vmath.vector3(p.x,p.y,p.z),p.id)
        go.set_scale(p.scale,p.id)
    end
end
-- Confetti over a human kart that takes the flag (Sprint 3, AP-12): flakes in the arena's palette rise and float down over the kart, as many as `count` of the track's profile (vfx.json
-- `tracks.<id>.atmosphere.confetti`). The same pool and the same flat tumbling piece as the chips of a stone wall; the rank is the player's own (a burst of a far kart can never take them) and they leave the
-- scene (they shrink away) before they land. A track without the profile has none. `request`: x, y, z, yaw, vx, vz of the kart, floor = the ground under it, profile.
function M.confetti(state,request)
    local c=request.profile
    local quality=require("game.render.quality").current().particles or 1
    -- (AP-20) REDUCED MOTION keeps half of the confetti: it is decoration, the finish banner and the result are unchanged
    local count=math.max(1,math.floor(c.count*math.min(1,quality)*comfort.particle_share()+.5))
    state.bursts=state.bursts+1
    local fx,fz=math.sin(request.yaw),math.cos(request.yaw)
    local sx,sz=fz,-fx                                          -- across the kart
    for n=1,count do
        local p=claim(state,3,state.bursts)
        if not p then state.denied[3]=state.denied[3]+(count-n+1);break end
        p.rank,p.stamp=3,state.bursts
        -- to both sides of the line the kart drives and never over it: the middle of the picture belongs to the finish banner and the kart
        local lateral=(c.gap+random(state)*(c.spread-c.gap))*(random(state)<.5 and -1 or 1)
        local ahead=c.ahead+(random(state)-.5)*3
        local height=c.height[1]+(c.height[2]-c.height[1])*random(state)
        p.x,p.y,p.z=request.x+fx*ahead+sx*lateral,request.y+height,request.z+fz*ahead+sz*lateral
        local sp=c.speed[1]+(c.speed[2]-c.speed[1])*random(state)
        local a=random(state)*2*math.pi
        p.vx,p.vz=request.vx*c.inherit+math.cos(a)*sp,request.vz*c.inherit+math.sin(a)*sp
        p.vy=c.up[1]+(c.up[2]-c.up[1])*random(state)
        p.g,p.streak,p.kind=c.gravity,true,"chip"
        p.life=c.life[1]+(c.life[2]-c.life[1])*random(state)
        p.time=p.life
        p.size=c.size[1]+(c.size[2]-c.size[1])*random(state)
        p.width,p.length=c.width,c.length
        p.floor=request.floor
        p.yaw0=random(state)*2*math.pi
        p.phase=random(state)*math.pi*2
        p.spin=(c.tumble[1]+(c.tumble[2]-c.tumble[1])*random(state))*(random(state)<.5 and -1 or 1)
        local color=c.palette[math.floor(random(state)*#c.palette)+1]
        local shade=c.shade[1]+(c.shade[2]-c.shade[1])*random(state)
        p.tint.x,p.tint.y,p.tint.z=math.min(1,color[1]*shade),math.min(1,color[2]*shade),math.min(1,color[3]*shade)
        p.scale.x,p.scale.y,p.scale.z=p.size*p.width*.4,p.size*p.length*.4,p.size*p.width*.4
        go.set(p.url,"tint",p.tint)
        go.set_position(vmath.vector3(p.x,p.y,p.z),p.id)
        go.set_scale(p.scale,p.id)
    end
end
-- Once per frame: a human kart that has taken the flag gets its confetti (once). Read from the race state, no listener; nothing is written to the race.
function M.celebrate(state,session)
    local track=session.track and data.tracks[session.track.id or ""]
    local profile=track and track.atmosphere and track.atmosphere.confetti
    local humans=session.humans
    if not profile or not humans or session.rewind_playback then return end
    for _,h in pairs(humans) do
        local id=h.entrant_id or 1
        local d=session.race.drivers[id]
        local k=session.karts[id]
        if d and k and d.finished and not state.celebrated[id] then
            state.celebrated[id]=true
            M.confetti(state,{profile=profile,x=k.x,y=k.y or 0,z=k.z,yaw=k.yaw or 0,vx=k.vx or 0,vz=k.vz or 0,floor=(k.y or 0)-(k.ride or .28)})
        end
    end
end
return M
