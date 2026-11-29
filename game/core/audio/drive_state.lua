-- Read-only driving-state adapter for audio (Sprint 4, S4-10).
-- The kart table belongs to gameplay. This module only READS it: it keeps its own snapshot, derives what the game does not store (acceleration, yaw rate, sideslip), clamps every
-- value to a plausible range, turns missing or broken values into a safe fallback and raises one-frame edge flags. It never writes to the kart, never calls the audio service and
-- never feeds a value back to the simulation. Contract: docs/engineering/audio-sprint-4/audio-state-contract.md. Plain Lua 5.1 (LuaJIT in the engine) and 5.4 (tests).
local M={}

-- Plausibility limits. The game's own bounds (game/core/kart/tuning.lua): maximum_speed 25, maximum_boost_speed 38, reverse_speed 7, with per-kart multipliers.
M.LIMITS={
    speed=80,          -- m/s: far above the fastest boosted kart (38 x multipliers); anything beyond is a bad value, not a fast kart
    speed_norm=1.25,   -- speed / the kart's maximum, the same 1.2 headroom engine.lua uses plus a margin
    accel=60,          -- m/s^2
    yaw_rate=12,       -- rad/s
    slip=40,           -- m/s of sideways velocity
    airtime=10, boost_time=10, boost_strength=20, charge=10,
    groove=1000,       -- the groove meter is world data (metal: maximum 100); the adapter only rejects the absurd and leaves the scaling to the reader
    drift_tier=3,
    dt_max=.25,        -- a longer step is a stall (window drag, debugger): derivatives are skipped for that step
    hold=.25,          -- seconds a missing value is held at its last good value before the neutral fallback takes over
    teleport_floor=4,  -- m: a position jump below this is never a teleport
    teleport_factor=4, -- a jump larger than this many times the distance the speed explains is a teleport (respawn, pit warp, replay clip change)
    smoothing=.08,     -- s: time constant of the acceleration estimate
    default_maximum=25,
}
local L=M.LIMITS
local NEUTRAL={speed=0,throttle=0,brake=0,grounded=true,airtime=0,surface="road",drifting=false,drift_tier=0,charge=0,boost_time=0,boost_strength=0,groove=0}

local function num(v) return type(v)=="number" and v==v and v~=math.huge and v~=-math.huge end
local function clamp(v,lo,hi) if v<lo then return lo,true elseif v>hi then return hi,true end return v,false end
local function wrap(a) while a>math.pi do a=a-2*math.pi end while a<-math.pi do a=a+2*math.pi end return a end

-- opts.log: optional function(message), called at most once per field per adapter; without it the adapter is silent (counters still count).
function M.new(opts)
    local a={
        log=opts and opts.log,
        s={valid=false,fresh=false,phase="racing",driving=true,paused=false,replay=false,
            speed=0,speed_norm=0,throttle=0,brake=0,has_input=false,grounded=true,airtime=0,surface="road",
            drifting=false,drift_tier=0,charge=0,boost=false,boost_time=0,boost_strength=0,groove=0,
            accel=0,yaw_rate=0,slip=0,reverse=false,forward_speed=0,touchdown_speed=0,
            edge={drift_start=false,drift_stop=false,liftoff=false,touchdown=false,boost_start=false,boost_stop=false,surface_change=false,discontinuity=false}},
        health={updates=0,missing={},clamped={},discontinuities=0,bad_dt=0,not_a_kart=0},
        last={},age={},warned={},prev=nil,resume=false,ctx_paused=false,
    }
    return a
end

local function issue(a,field,what)
    local h=a.health[what]
    h[field]=(h[field] or 0)+1
    if a.log and not a.warned[field] and not a.s.replay then
        a.warned[field]=true
        a.log("audio drive state: "..what.." value for '"..field.."' (further occurrences are only counted)")
    end
end

-- One numeric field: valid -> clamped; missing -> held for L.hold seconds, then the neutral value. Never raises.
local function number(a,kart,field,lo,hi,dt)
    local raw=kart[field]
    if num(raw) then
        local v,hit=clamp(raw,lo,hi)
        if hit then issue(a,field,"clamped") end
        a.last[field]=v;a.age[field]=0
        return v,true
    end
    issue(a,field,"missing")
    a.age[field]=(a.age[field] or 0)+dt
    local last=a.last[field]
    if last~=nil and a.age[field]<=L.hold then return last,false end
    return NEUTRAL[field] or 0,false
end

local function flag(a,kart,field)
    local raw=kart[field]
    if type(raw)=="boolean" then a.last[field]=raw;a.age[field]=0;return raw,true end
    issue(a,field,"missing")
    local last=a.last[field]
    if last~=nil then return last,false end
    return NEUTRAL[field],false
end

local function clear_edges(e) for k in pairs(e) do e[k]=false end end

-- Update the adapter's snapshot from the kart (read-only) and the context
--   ctx.paused  the race is paused: the snapshot freezes, nothing is derived, the next step starts the derivatives afresh
--   ctx.phase   "ready" | "countdown" | "racing" | "finished" (race.phase); anything else counts as racing
--   ctx.replay  the values come from a recorded clip (Riff Rewind): a missing field is normal and not reported
--   ctx.maximum the kart's top speed for speed_norm (engine.lua uses tuning.maximum_speed * handling.speed_multiplier)
-- Returns the snapshot (the adapter's own table, overwritten by every update).
function M.update(a,kart,ctx,dt)
    local s,e,h=a.s,a.s.edge,a.health
    clear_edges(e)
    ctx=ctx or {}
    h.updates=h.updates+1
    s.replay=ctx.replay==true
    s.phase=type(ctx.phase)=="string" and ctx.phase or "racing"
    s.driving=s.phase=="racing" or s.phase=="finished"
    if ctx.paused==true then
        s.paused=true;a.resume=true
        return s
    end
    s.paused=false
    local step=dt
    if not num(step) or step<=0 or step>L.dt_max then
        if not num(step) or step<0 or step>L.dt_max then h.bad_dt=h.bad_dt+1 end         -- a zero step is legal (nothing to derive), a negative, huge or non-numeric one is counted
        step=0
    end
    if type(kart)~="table" then
        h.not_a_kart=h.not_a_kart+1
        s.valid=false;s.fresh=false
        a.prev=nil
        for field,v in pairs(NEUTRAL) do if s[field]~=nil then s[field]=v end end
        s.speed_norm,s.boost,s.accel,s.yaw_rate,s.slip,s.reverse,s.forward_speed,s.touchdown_speed,s.has_input=0,false,0,0,0,false,0,0,false
        return s
    end
    local fresh=true
    local ok
    local speed
    speed,ok=number(a,kart,"speed",-L.speed,L.speed,step)
    if not ok and num(kart.vx) and num(kart.vz) then speed=math.sqrt(kart.vx*kart.vx+kart.vz*kart.vz);speed,ok=clamp(speed,0,L.speed),true end   -- speed is stored every step; the velocity is a second source
    fresh=fresh and ok
    local throttle,t_ok=number(a,kart,"throttle",0,1,step)
    local brake,b_ok=number(a,kart,"brake",0,1,step)
    s.has_input=t_ok or b_ok
    local grounded,g_ok=flag(a,kart,"grounded")
    local airtime=number(a,kart,"airtime",0,L.airtime,step)
    local drifting=flag(a,kart,"drifting")
    local tier=number(a,kart,"drift_tier",0,L.drift_tier,step)
    local charge=number(a,kart,"charge",0,L.charge,step)
    local boost_time=number(a,kart,"boost_time",0,L.boost_time,step)
    local boost_strength=number(a,kart,"boost_strength",0,L.boost_strength,step)
    local groove=number(a,kart,"groove",0,L.groove,step)
    local surface=kart.surface
    if type(surface)~="string" or surface=="" or #surface>24 then
        issue(a,"surface","missing");surface=a.last.surface or "road"
    else a.last.surface=surface end
    fresh=fresh and g_ok
    local x,y,z,yaw=kart.x,kart.y,kart.z,kart.yaw
    local located=num(x) and num(y) and num(z) and num(yaw)
    -- The game stores speed as a magnitude (sqrt(vx^2+vz^2)); whether the kart reverses is the sign of the velocity along its heading. A negative speed (another source) counts as reverse too.
    local signed=speed
    if located and num(kart.vx) and num(kart.vz) then signed=clamp(kart.vx*math.sin(yaw)+kart.vz*math.cos(yaw),-L.speed,L.speed) end
    if speed<0 then speed=-speed;signed=-speed end
    s.reverse=signed<-.5
    s.forward_speed=signed
    local slip=0
    if located and num(kart.vx) and num(kart.vz) then
        local hit
        slip,hit=clamp(math.abs(kart.vx*math.cos(yaw)-kart.vz*math.sin(yaw)),0,L.slip)     -- lateral velocity: vx*fz - vz*fx with f = (sin yaw, cos yaw)
        if hit then issue(a,"slip","clamped") end
    end
    -- derivatives and edges only from a continuous history
    local prev=a.prev
    local continuous=false
    if prev and located and prev.located and step>0 and not a.resume then
        local dx,dy,dz=x-prev.x,y-prev.y,z-prev.z
        local jump=math.sqrt(dx*dx+dy*dy+dz*dz)
        local explained=(prev.speed+speed)*.5*step*L.teleport_factor+2
        if jump>math.max(L.teleport_floor,explained) then
            h.discontinuities=h.discontinuities+1
            e.discontinuity=true
        else continuous=true end
    elseif prev and a.resume then continuous=false end
    if continuous then
        local raw=(speed-prev.speed)/step
        local k=1-math.exp(-step/L.smoothing)
        local hit
        s.accel,hit=clamp(s.accel+(raw-s.accel)*k,-L.accel,L.accel)
        if hit then issue(a,"accel","clamped") end
        s.yaw_rate,hit=clamp(wrap(yaw-prev.yaw)/step,-L.yaw_rate,L.yaw_rate)
        if hit then issue(a,"yaw_rate","clamped") end
        e.drift_start=drifting and not prev.drifting
        e.drift_stop=prev.drifting and not drifting
        e.liftoff=prev.grounded and not grounded
        e.touchdown=(not prev.grounded) and grounded
        if e.touchdown then s.touchdown_speed=clamp(math.abs(prev.vy or 0),0,L.speed) else s.touchdown_speed=0 end
        e.boost_start=boost_time>0 and not (prev.boost_time>0)
        e.boost_stop=prev.boost_time>0 and not (boost_time>0)
        e.surface_change=surface~=prev.surface
    else
        s.accel,s.yaw_rate,s.touchdown_speed=0,0,0
    end
    a.resume=false
    local maximum=num(ctx.maximum) and ctx.maximum>0 and ctx.maximum or L.default_maximum
    s.valid,s.fresh=true,fresh
    s.speed=speed;s.speed_norm=clamp(speed/maximum,0,L.speed_norm)
    s.throttle,s.brake=throttle,brake
    s.grounded,s.airtime=grounded,airtime
    s.surface=surface
    s.drifting,s.drift_tier,s.charge=drifting,math.floor(tier),charge
    s.boost,s.boost_time,s.boost_strength=boost_time>0,boost_time,boost_strength
    s.groove,s.slip=groove,slip
    if prev then
        prev.x,prev.y,prev.z,prev.yaw,prev.speed=located and x or prev.x,located and y or prev.y,located and z or prev.z,located and yaw or prev.yaw,speed
        prev.located=located
    else prev={x=x,y=y,z=z,yaw=yaw,speed=speed,located=located};a.prev=prev end
    prev.drifting,prev.grounded,prev.boost_time,prev.surface=drifting,grounded,boost_time,surface
    prev.vy=num(kart.vy) and kart.vy or 0
    return s
end

-- The context a race session offers, read-only. `paused`/`phase` come from the race, `maximum` from the kart's tuning (the caller passes it: the adapter knows no profiles).
function M.context(into,session,maximum,replay)
    into=into or {}
    local race=type(session)=="table" and session.race
    into.paused=type(race)=="table" and race.paused==true or false
    into.phase=type(race)=="table" and race.phase or nil
    into.replay=replay==true or (type(session)=="table" and session.replay==true)
    into.maximum=maximum
    return into
end

return M
