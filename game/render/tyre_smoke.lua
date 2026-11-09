-- Tyre smoke of locked wheels for every kart (game/render/wx_smoke.vp): the constants. Same scheme as the wheel spray (weather_spray.lua): one GPU particle
-- field for all twelve karts, and per frame this module only writes where each kart is, how fast it moves and how much its front and rear pair smoke
-- (the cosmetic state of game/core/racers/tyres.lua, published by the racer view as session.tyres) into a few reused vectors; the vertex program does the rest.
-- Karts that are far away or behind the camera get a thinner smoke or none. It works on a dry road with the weather system on or off.
-- Visual only: it reads the karts and their tyre state and changes nothing in the simulation.
local quality=require "game.render.quality"
local M={KARTS=12}
local FADE_NEAR,FADE_FAR=34,78           -- metres from the followed kart: full density, none
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(low,high,x) local t=clamp((x-low)/(high-low),0,1) return t*t*(3-2*t) end
function M.new()
    local state={cfg=vmath.vector4(1,1,0,0),cam=vmath.vector4(0,0,0,0),time=0,active=false,a={},b={},skid={},wheels={},front={},rear={},slide={}}
    for i=1,M.KARTS do
        state.a[i]=vmath.vector4(0,-1000,0,0);state.b[i]=vmath.vector4(0,0,0,0)
        state.skid[i]=vmath.vector4(0,0,0,0);state.wheels[i]=vmath.vector4(.7,.8,-.85,0)
        state.front[i],state.rear[i],state.slide[i]=0,0,0
    end
    return state
end
-- Once per frame, for every view alike: the kart data (the view dependent fade is applied in `apply`). The clock stops while the game is paused.
function M.sample(state,session,dt)
    local paused=session and session.race and session.race.paused
    if session and session.rewind_playback then state.time=session.clock.time%20000
    elseif not paused then state.time=(state.time+dt)%20000 end
    state.active=false
    if not (session and session.tyres) then return end
    state.cfg.x=clamp(math.max(.45,quality.current().particles or 1),.45,1.25)
    for i,k in ipairs(session.karts) do
        if i>M.KARTS then break end
        local t=session.tyres[i]
        local drv=session.race.drivers[i]
        local front,rear=0,0
        if t and not (drv and drv.finished) and k.grounded then front,rear=t.smoke_front,t.smoke_rear end
        state.front[i],state.rear[i]=front,rear
        local sx,sz=math.sin(k.yaw),math.cos(k.yaw)
        local slide=k.speed>3.5 and clamp(math.abs((k.vx*sz-k.vz*sx)/k.speed)*5,0,1) or 0
        state.slide[i]=slide
        local a,b=state.a[i],state.b[i]
        a.x,a.y,a.z,a.w=k.x,k.y-(k.ride or .28),k.z,k.yaw
        b.x,b.y,b.z=k.vx,0,k.vz
        if t then
            local w=state.wheels[i]
            w.x,w.y,w.z=t.track,t.front_z,t.rear_z
        end
        if front>.01 or rear>.01 then state.active=true end
    end
    for i=#session.karts+1,M.KARTS do state.front[i],state.rear[i]=0,0 end
end
-- Per view: the camera and the kart it follows decide how much of each kart's smoke is drawn (full near the view, thinner far away, nothing behind
-- the camera). Returns whether the smoke has to be drawn for this view.
function M.apply(state,buffer,cam,focus,session)
    if not state.active then return false end
    local fwx,fwz=0,1
    local fx,fz=cam.x,cam.z
    if focus then fwx,fwz=math.sin(focus.yaw),math.cos(focus.yaw);fx,fz=focus.x,focus.z end
    local drawn=false
    for i=1,M.KARTS do
        local s=state.skid[i]
        local front,rear=state.front[i],state.rear[i]
        if front>.01 or rear>.01 then
            local k=session.karts[i]
            local dx,dz=k.x-fx,k.z-fz
            local fade=1-smooth(FADE_NEAR,FADE_FAR,math.sqrt(dx*dx+dz*dz))
            if dx*fwx+dz*fwz<-9 then fade=0 end
            if focus==k then fade=1 end
            s.x,s.y,s.z,s.w=front,rear,fade,state.slide[i]
            if fade>.01 then drawn=true end
        else
            s.x,s.y,s.z=0,0,0
        end
    end
    state.cam.x,state.cam.y,state.cam.z,state.cam.w=cam.x,cam.y,cam.z,state.time
    buffer.wx_cam=state.cam;buffer.wx_cfg=state.cfg;buffer.wx_kart_a=state.a;buffer.wx_kart_b=state.b;buffer.wx_skid=state.skid;buffer.wx_wheels=state.wheels
    return drawn
end
return M
