-- Wheel spray, snow powder and splashes for every kart (game/render/wx_spray.vp, wx_burst.vp): the constants.
-- One GPU particle field serves all twelve karts. Per frame this module only writes where each kart is, how fast it moves, which way it slides, how
-- hard it drifts and how much water or snow is under it into a few reused vectors; the vertex programs do the rest. Karts that are dry, slow,
-- behind the camera or far away get a power of 0 (their quads collapse), karts near the view get the full density, the rest a thinner one.
-- Visual only: it reads the weather state and the karts and changes nothing in the simulation.
local quality=require "game.render.quality"
local puddles=require "game.core.weather.puddles"
local M={KARTS=12,EVENTS=8}
local FADE_NEAR,FADE_FAR=34,78           -- metres from the followed kart: full density, none
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(low,high,x) local t=clamp((x-low)/(high-low),0,1) return t*t*(3-2*t) end
function M.new()
    local state={cfg=vmath.vector4(0,1,1,0),cam=vmath.vector4(0,0,0,0),slot=0,count=0,active=false,bursts_live=0,
        a={},b={},c={},ev_a={},ev_b={},power={},drift={},water={},slide={}}
    for i=1,M.KARTS do
        state.a[i]=vmath.vector4(0,-1000,0,0);state.b[i]=vmath.vector4(0,0,0,0);state.c[i]=vmath.vector4(0,0,0,0)
        state.power[i],state.drift[i],state.water[i],state.slide[i]=0,0,0,0
    end
    for i=1,M.EVENTS do state.ev_a[i]=vmath.vector4(0,0,0,-1000);state.ev_b[i]=vmath.vector4(0,0,0,0) end
    return state
end
function M.reset(state)
    for i=1,M.EVENTS do state.ev_a[i].w=-1000 end
    state.count=0
end
-- A splash at (x, y, z) thrown by a kart moving at (vx, vz); strength 0..1, snow = true for a snowbank. `time` is the weather clock (weather_fx.time).
function M.burst(state,time,x,y,z,vx,vz,strength,snow)
    state.count=state.count+1
    local slot=(state.count-1)%M.EVENTS+1
    local a,b=state.ev_a[slot],state.ev_b[slot]
    a.x,a.y,a.z,a.w=x,y,z,time
    b.x,b.y,b.z,b.w=vx,clamp(strength,0,1),vz,snow and 1 or 0
end
-- How hard one kart throws spray this frame (0..1) and what is under it. Speed first: a slow kart throws almost nothing (a little only in a puddle),
-- a fast one a long fan; a drift or a slide adds to it. Nothing in the air and nothing off the road.
-- Snow and water together (the same blend as the grip, game/core/weather/gameplay.lua): 0 dry snow .. 1 slush.
local function slush_of(w)
    if w.snow_amount<=0 then return 0 end
    return smooth(.12,.5,w.road_wetness)*math.min(1,w.snow_amount/.3)
end
local function power(k,w,standing)
    if not k.grounded or k.surface=="offroad" then return 0,0,0 end
    local speed=clamp((k.speed-2.5)/17,0,1)
    if speed<=0 then return 0,0,0 end
    local slide,signed=0,0
    if k.speed>3.5 then
        local sx,sz=math.sin(k.yaw),math.cos(k.yaw)
        signed=(k.vx*sz-k.vz*sx)/k.speed
        slide=clamp(math.abs(signed)*5,0,1)
    end
    local drift=k.drifting and 1 or 0
    local wet=math.max(w.road_wetness^.8,(standing or 0)*1.1)
    local packed=(w.snow_packed or 0)*(1-slush_of(w))
    local powder=w.snow_amount^.8*.9*(1-.45*packed)             -- a packed cover throws less powder
    local amount=math.max(wet,powder)
    local p=clamp(amount*speed^.85*(1+.55*drift+.4*slide)*(1+.7*slush_of(w)),0,1)         -- slush throws more than either of its parts: heavy and wet
    return p,clamp(math.max(drift,slide*.8),0,1),clamp(signed*4,-1,1)
end
-- Once per frame, for every view alike: the kart data (the view dependent fade is applied in `apply`).
function M.sample(state,session,time)
    local w=session and session.weather
    state.active=false
    if not (w and w.enabled) then return end
    local amount=math.max(w.road_wetness,w.snow_amount)
    local live=false
    for i=1,M.EVENTS do if time-state.ev_a[i].w<1.6 then live=true end end
    state.bursts_live=live
    if amount<.03 and not live then
        for i=1,M.KARTS do state.power[i]=0 end
        return
    end
    -- powder (1) .. water (0): by what the tyres find on the road; snow with water on it is slush: in between, heavy and grey
    local powder=w.snow_amount*.9
    local slush=slush_of(w)
    local both=powder+w.road_wetness
    state.cfg.x=both>0 and clamp(powder/both*(1-.55*slush),0,1) or 0
    state.cfg.w=slush
    state.cfg.y=clamp(math.max(.45,quality.current().particles or 1),.45,1.25)
    state.cfg.z=1
    local any=false
    for i,k in ipairs(session.karts) do
        if i>M.KARTS then break end
        local drv=session.race.drivers[i]
        local standing=session.puddle_state and session.puddle_state[i] and session.puddle_state[i].depth or 0
        local p,drift,signed=power(k,w,standing)
        if drv and drv.finished then p=0 end
        state.power[i],state.drift[i],state.slide[i],state.water[i]=p,drift,signed,standing
        local a,b=state.a[i],state.b[i]
        a.x,a.y,a.z,a.w=k.x,k.y-(k.ride or .28),k.z,k.yaw
        b.x,b.y,b.z,b.w=k.vx,0,k.vz,signed
        if p>.01 then any=true end
    end
    for i=#session.karts+1,M.KARTS do state.power[i]=0 end
    state.active=any
end
-- Per view: the camera and the kart it follows decide how much of each kart's spray is drawn (full near the view, thinner far away, nothing behind
-- the camera). Returns whether the wheel spray / the splashes have to be drawn for this view.
function M.apply(state,buffers,cam,time,focus,session)
    if not (state.active or state.bursts_live) then return false,false end
    local fwx,fwz=0,1
    local fx,fz=cam.x,cam.z
    if focus then fwx,fwz=math.sin(focus.yaw),math.cos(focus.yaw);fx,fz=focus.x,focus.z end
    local drawn=false
    for i=1,M.KARTS do
        local c=state.c[i]
        local p=state.power[i]
        if p>0 then
            local k=session.karts[i]
            local dx,dz=k.x-fx,k.z-fz
            local d=math.sqrt(dx*dx+dz*dz)
            local ahead=dx*fwx+dz*fwz
            local fade=1-smooth(FADE_NEAR,FADE_FAR,d)
            if ahead<-9 then fade=0 end
            if focus==k then fade=1 end
            c.x,c.y,c.z,c.w=p,state.drift[i],fade,state.water[i]
            if fade>.01 then drawn=true end
        else
            c.x,c.z=0,0
        end
    end
    state.cam.x,state.cam.y,state.cam.z,state.cam.w=cam.x,cam.y,cam.z,time
    local sb=buffers.spray
    sb.wx_cam=state.cam;sb.wx_cfg=state.cfg;sb.wx_kart_a=state.a;sb.wx_kart_b=state.b;sb.wx_kart_c=state.c
    local bb=buffers.burst
    bb.wx_cam=state.cam;bb.wx_ev_a=state.ev_a;bb.wx_ev_b=state.ev_b
    return drawn,state.bursts_live
end
return M
