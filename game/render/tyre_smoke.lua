-- Tyre smoke of locked wheels for every kart (game/render/wx_smoke.vp): the constants. Same scheme as the wheel spray (weather_spray.lua): one GPU particle
-- field for all twelve karts, and per frame this module only writes where each kart is, how fast it moves and how much its front and rear pair smoke
-- (the cosmetic state of game/core/racers/tyres.lua, published by the racer view as session.tyres) into a few reused vectors; the vertex program does the rest.
-- AP-07: the smoke of a puff is decided when the puff is emitted, so each kart also hands over the last 1.75 s of its smoke values (tyres.lua `trail_*`, eight samples .25 s apart,
-- front and rear pair): a drift's smoke grows from the wheels backwards and runs out behind the kart instead of appearing and vanishing along the whole trail at once.
-- AP-08: the same field throws DUST for a kart on the ground beside the road (a tan puff, the trail `trail_dust`), and every puff stands on the ground height of the moment it was emitted
-- (`trail_ground`), so a trail follows a slope or a crest instead of hanging at the height under the kart now.
-- Karts that are far away or behind the camera get a thinner smoke or none. It works on a dry road with the weather system on or off.
-- Visual only: it reads the karts and their tyre state and changes nothing in the simulation.
local quality=require "game.render.quality"
local material=require "game.core.track.material"
local M={KARTS=12}
local FADE_NEAR,FADE_FAR=34,78           -- metres from the followed kart: full density, none
M.FADE_NEAR,M.FADE_FAR=FADE_NEAR,FADE_FAR   -- (read by the development census, game/main/devcap.lua)
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(low,high,x) local t=clamp((x-low)/(high-low),0,1) return t*t*(3-2*t) end
function M.new()
    local state={cfg=vmath.vector4(1,1,0,0),cam=vmath.vector4(0,0,0,0),time=0,active=false,a={},b={},skid={},wheels={},front={},rear={},slide={},hist={},tail={},hist_live={},dust={},gy={},dust_tint=vmath.vector4(.74,.63,.48,.85),tint_track=nil}
    for i=1,M.KARTS*4 do state.hist[i]=vmath.vector4(0,0,0,0) end         -- per kart: front samples 0-3, front 4-7, rear 0-3, rear 4-7
    for i=1,M.KARTS*2 do state.dust[i]=vmath.vector4(0,0,0,0);state.gy[i]=vmath.vector4(0,0,0,0) end      -- per kart: the dust (AP-08) and the ground height of the same eight moments, samples 0-3 and 4-7
    for i=1,M.KARTS do
        state.a[i]=vmath.vector4(0,-1000,0,0);state.b[i]=vmath.vector4(0,0,0,0)
        state.skid[i]=vmath.vector4(0,0,0,0);state.wheels[i]=vmath.vector4(.7,.8,-.85,0)
        state.front[i],state.rear[i],state.slide[i],state.tail[i]=0,0,0,0
    end
    return state
end
local function put(hist,at,s)
    local a,b=hist[at+1],hist[at+2]
    a.x,a.y,a.z,a.w=s[1],s[2],s[3],s[4]
    b.x,b.y,b.z,b.w=s[5],s[6],s[7],s[8]
end
local function clear_hist(state,i)
    local base=(i-1)*4
    for n=1,4 do local v=state.hist[base+n];v.x,v.y,v.z,v.w=0,0,0,0 end
    for n=1,2 do local v=state.dust[(i-1)*2+n];v.x,v.y,v.z,v.w=0,0,0,0 end
    state.hist_live[i]=false;state.tail[i]=0
end
-- Once per frame, for every view alike: the kart data (the view dependent fade is applied in `apply`). The clock stops while the game is paused.
function M.sample(state,session,dt)
    local paused=session and session.race and session.race.paused
    if session and session.rewind_playback then state.time=session.clock.time%20000
    elseif not paused then state.time=(state.time+dt)%20000 end
    state.active=false
    if not (session and session.tyres) then return end
    if session.track and state.tint_track~=session.track then       -- the dust of this track: the colour of its floor (game/core/track/material.lua dust_color)
        local c=material.dust_color(session.track)
        state.dust_tint.x,state.dust_tint.y,state.dust_tint.z=c[1],c[2],c[3]
        state.tint_track=session.track
    end
    state.cfg.x=clamp(math.max(.45,quality.current().particles or 1),.45,1.25)
    for i,k in ipairs(session.karts) do
        if i>M.KARTS then break end
        local t=session.tyres[i]
        local drv=session.race.drivers[i]
        local front,rear=0,0
        -- (AP-10: the puff of a take-off or touch-down is its own envelope, so the audio's squeal never hears it; a kart that has just left a ramp keeps emitting for a moment: the kick is seen at the lip)
        if t and not (drv and drv.finished) and (k.grounded or (t.puff_hold or 0)>0) then
            front,rear=t.smoke_front,t.smoke_rear
            if (t.puff_front or 0)>front then front=t.puff_front end
            if (t.puff_rear or 0)>rear then rear=t.puff_rear end
        end
        state.front[i],state.rear[i]=front,rear
        -- the trail goes on while the kart is airborne (the puffs already in the air stay); a finished racer's smoke is dropped
        if t and t.trail_peak and t.trail_peak>.003 and not (drv and drv.finished) then
            put(state.hist,(i-1)*4,t.trail_front);put(state.hist,(i-1)*4+2,t.trail_rear)
            put(state.dust,(i-1)*2,t.trail_dust);put(state.gy,(i-1)*2,t.trail_ground)
            state.hist_live[i]=true;state.tail[i]=t.trail_peak
        elseif state.hist_live[i] then clear_hist(state,i) else state.tail[i]=0 end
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
        if front>.01 or rear>.01 or state.tail[i]>.01 then state.active=true end
    end
    for i=#session.karts+1,M.KARTS do state.front[i],state.rear[i]=0,0;if state.hist_live[i] then clear_hist(state,i) end end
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
        if front>.01 or rear>.01 or state.tail[i]>.01 then
            local k=session.karts[i]
            local dx,dz=k.x-fx,k.z-fz
            local fade=1-smooth(FADE_NEAR,FADE_FAR,math.sqrt(dx*dx+dz*dz))
            if dx*fwx+dz*fwz<-9 then fade=0 end
            if focus==k then fade=1 end
            s.z,s.w=fade,state.slide[i]
            if fade>.01 then drawn=true end
        else
            s.z=0
        end
    end
    state.cam.x,state.cam.y,state.cam.z,state.cam.w=cam.x,cam.y,cam.z,state.time
    buffer.wx_cam=state.cam;buffer.wx_cfg=state.cfg;buffer.wx_kart_a=state.a;buffer.wx_kart_b=state.b;buffer.wx_skid=state.skid;buffer.wx_wheels=state.wheels;buffer.wx_hist=state.hist;buffer.wx_dust=state.dust;buffer.wx_gy=state.gy;buffer.wx_dust_tint=state.dust_tint
    return drawn
end
return M
