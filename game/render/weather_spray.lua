-- Wheel spray, snow powder and splashes for every kart (game/render/wx_spray.vp, wx_burst.vp): the constants.
-- One GPU particle field serves all twelve karts. Per frame this module only writes where each kart is, how fast it moves, which way it slides, how
-- hard it drifts and how much water or snow is under it into a few reused vectors; the vertex programs do the rest. Karts that are dry, slow,
-- behind the camera or far away get a power of 0 (their quads collapse), karts near the view get the full density, the rest a thinner one.
-- AP-08: a puff exists with the spray its wheel threw when the puff was EMITTED, so each kart keeps the last 1.75 s of its spray power (game/core/racers/trail.lua, eight samples .25 s apart,
-- `wx_hist_s`) and of the ground height under it (the tyre state's `trail_ground`, `wx_gy_s`): a landing, a take-off or the edge of the road starts or ends the cloud at the wheels.
-- Visual only: it reads the weather state and the karts and changes nothing in the simulation.
local quality=require "game.render.quality"
local puddles=require "game.core.weather.puddles"
local trail=require "game.core.racers.trail"
local M={KARTS=12,EVENTS=8}
local FADE_NEAR,FADE_FAR=34,78           -- metres from the followed kart: full density, none
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(low,high,x) local t=clamp((x-low)/(high-low),0,1) return t*t*(3-2*t) end
function M.new()
    local state={cfg=vmath.vector4(0,1,1,0),cam=vmath.vector4(0,0,0,0),slot=0,count=0,active=false,bursts_live=0,
        a={},b={},c={},ev_a={},ev_b={},power={},drift={},water={},slide={},trails={},hist={},gy={},px={},pz={},clock=nil}
    for i=1,M.KARTS*2 do state.hist[i]=vmath.vector4(0,0,0,0);state.gy[i]=vmath.vector4(0,0,0,0) end      -- per kart: samples 0-3 and 4-7
    for i=1,M.KARTS do
        state.trails[i]=trail.new()
        state.a[i]=vmath.vector4(0,-1000,0,0);state.b[i]=vmath.vector4(0,0,0,0);state.c[i]=vmath.vector4(0,0,0,0)
        state.power[i],state.drift[i],state.water[i],state.slide[i]=0,0,0,0
    end
    for i=1,M.EVENTS do state.ev_a[i]=vmath.vector4(0,0,0,-1000);state.ev_b[i]=vmath.vector4(0,0,0,0) end
    return state
end
function M.reset(state)
    for i=1,M.EVENTS do state.ev_a[i].w=-1000 end
    state.count=0
    state.clock=nil
    for i=1,M.KARTS do trail.clear(state.trails[i]);state.px[i]=nil;state.power[i]=0 end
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
M.power=power          -- exported for the tests and tools/vfx_surface_census.lua (the same function, not a copy)
local function put(arr,at,s)
    local a,b=arr[at+1],arr[at+2]
    a.x,a.y,a.z,a.w=s[1],s[2],s[3],s[4]
    b.x,b.y,b.z,b.w=s[5],s[6],s[7],s[8]
end
-- Once per frame, for every view alike: the kart data (the view dependent fade is applied in `apply`). `time` is the weather clock: it stands while the game is paused.
function M.sample(state,session,time)
    local w=session and session.weather
    local dt=state.clock and time-state.clock or 0
    if dt<0 then M.reset(state);dt=0 end         -- the clock went back: a new race
    if dt>.25 then dt=.25 end
    state.clock=time
    state.active=false
    if not (w and w.enabled) then
        for i=1,M.KARTS do if state.trails[i].peak>0 or state.power[i]>0 then trail.clear(state.trails[i]);state.power[i]=0 end end
        return
    end
    local live=false
    for i=1,M.EVENTS do if time-state.ev_a[i].w<1.6 then live=true end end
    state.bursts_live=live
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
        local p,drift,signed=0,0,0
        -- the road under THIS kart (k.road_local, S5-13: the racing line dries before its side, a roof stays drier), the very numbers its grip and its marks read; the global weather without a local surface
        local road=k.road_local or w
        if math.max(road.road_wetness,road.snow_amount)>=.03 or standing>0 then p,drift,signed=power(k,road,standing) end
        if drv and drv.finished then p=0 end
        local tr=state.trails[i]
        -- a kart that moved far in one step (respawn, replay cut) has not thrown spray on the way
        if state.px[i] and math.abs(k.x-state.px[i])+math.abs(k.z-state.pz[i])>7+(k.speed or 0)*dt*2 then trail.clear(tr) end
        state.px[i],state.pz[i]=k.x,k.z
        trail.push(tr,dt,p)
        state.power[i],state.drift[i],state.slide[i],state.water[i]=p,drift,signed,standing
        local a,b=state.a[i],state.b[i]
        a.x,a.y,a.z,a.w=k.x,k.y-(k.ride or .28),k.z,k.yaw
        b.x,b.y,b.z,b.w=k.vx,0,k.vz,signed
        if tr.peak>.003 then
            put(state.hist,(i-1)*2,tr.samples)
            local tyre=session.tyres and session.tyres[i]
            if tyre and tyre.trail_ground then put(state.gy,(i-1)*2,tyre.trail_ground)
            else local g=state.gy[(i-1)*2+1];local g2=state.gy[(i-1)*2+2];g.x,g.y,g.z,g.w=a.y,a.y,a.y,a.y;g2.x,g2.y,g2.z,g2.w=a.y,a.y,a.y,a.y end
        end
        if p>.01 or tr.peak>.01 then any=true end
    end
    for i=#session.karts+1,M.KARTS do state.power[i]=0;trail.clear(state.trails[i]) end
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
        if p>0 or state.trails[i].peak>.003 then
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
    sb.wx_cam=state.cam;sb.wx_cfg=state.cfg;sb.wx_kart_a=state.a;sb.wx_kart_b=state.b;sb.wx_kart_c=state.c;sb.wx_hist_s=state.hist;sb.wx_gy_s=state.gy
    local bb=buffers.burst
    bb.wx_cam=state.cam;bb.wx_ev_a=state.ev_a;bb.wx_ev_b=state.ev_b
    return drawn,state.bursts_live
end
return M
