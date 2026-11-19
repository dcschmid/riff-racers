-- Cosmetic tyre and brake state of one kart: whether its wheels lock, how much tyre smoke they make and how hot its brake discs are.
-- Visual only: the racer view feeds it the kart once per frame and reads the result, the handling never sees it (no tyre physics, rule 8).
-- On a dry road a hard brake locks all four wheels and the hand brake (the drift button, `k.drifting`) locks the rear pair: they stop turning and
-- smoke, and the discs take heat. The discs cool while the kart rolls and glow (surface code .375 in lowpoly.fp, constant `heat`) once they are hot.
local M={}
M.BRAKE_LOCK=.7                     -- brake input (0..1) from which the wheels lock
M.LOCK_SPEED,M.RELEASE_SPEED=7,3.5  -- m/s: the wheels lock above the first and turn again below the second (a stopping kart does not flicker)
M.LOCK_RESPONSE,M.RELEASE_RESPONSE=40,9  -- 1/s: how fast a wheel stops turning, and how slowly it spins up again (a wheel has inertia)
M.LOCK_HOLD=.2                      -- s: a lock stays at least this long (the AI brakes in pulses of .03-.13 s: without it nobody would see them)
M.SMOKE_ON,M.SMOKE_OFF=14,5         -- 1/s: the smoke starts quickly and thins out a little slower
M.SMOKE_FROM,M.SMOKE_FULL=3,15      -- m/s: no smoke below the first, the full amount from the second
M.HAND_SMOKE=.85                    -- the rear smoke of a hand brake drift at its fullest (top tier, full slide, speed), against a locked brake (a drift is long: it stays a thinner veil)
-- The drift smoke follows the slide, not the button (AP-07). Measured on 182 AI drifts (five tracks, docs/engineering/vfx-sprint-3/03-driving-effects.md): the slide, |sideways speed| / speed, grows from .03 at
-- the start to .10-.17 after .8 s and is gone .05 s after the button is released, so the smoke starts thin, thickens with the slide and the boost tier, and runs out on its own.
M.DRIFT_SLIP_FROM,M.DRIFT_SLIP_FULL=.01,.08  -- slide (ratio) from which the drift smoke grows, and where it is full (the median drift peaks at .10-.14, one in ten stays below .05)
M.DRIFT_FLOOR=.45                   -- the share of the drift smoke the locked rear pair makes before the slide builds (a veil at the very start, and for a drift that hardly slides)
M.DRIFT_TIER={[0]=.7,.85,1,1}       -- gain by boost tier (k.drift_tier 0..3): the longer a drift is held, the thicker its smoke; from tier 2 on it is as dense as before AP-07 (HAND_SMOKE), never denser
M.DRIFT_ON,M.DRIFT_OFF=5,3.5        -- 1/s: the drift smoke thickens over about .4 s and thins out over about .3 s (time based, not frame based)
M.HAND_HOLD=.15                     -- s: a drift that flickers off and on again (the census saw gaps of .1 s) keeps its smoke
-- The smoke of a puff is decided when the puff is emitted (wx_smoke.vp): the kart keeps the last 1.75 s of its smoke values, sampled every .25 s, and the shader looks a puff's value up at its age.
M.TRAIL_N,M.TRAIL_STEP=8,.25
M.JUMP=7                            -- m: a kart that moves further than this in one step (respawn, replay cut) has not smoked on the way: the trail is cleared
M.HEAT_GAIN=.035                    -- heat per metre braked at full brake: a stop from top speed (about 12 m under full brake) takes the front discs to about .45
M.REAR_SHARE=.6                     -- the rear discs take this share of a brake's heat
M.HAND_HEAT=.09                     -- rear heat power per m/s of a hand brake drift (as metres braked per second): a drift alone stays below the glow
M.COOL_REST,M.COOL_AIR=.2,.012      -- cooling in 1/s: at rest, and per m/s of airflow
M.GLOW_FROM=.3                      -- the heat from which a disc starts to glow (ordinary braking and drifting stay under it)
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local REC,CAP=1/40,72                -- the trail's ring: one entry per 1/40 s, 72 of them cover the 1.75 s
local function smooth01(x) x=x<0 and 0 or x>1 and 1 or x return x*x*(3-2*x) end
local function new_trail() local a={} for i=1,M.TRAIL_N do a[i]=0 end return a end
local function new_ring() local r={} for i=1,CAP do r[i]=0 end return r end
-- `wheels` are the kart's wheel positions (racers.json: two front, then two rear, game axes); the smoke is emitted where the tyres touch the road.
function M.new(wheels)
    local t={lock_front=0,lock_rear=0,smoke_front=0,smoke_rear=0,heat_front=0,heat_rear=0,hard=false,hand=false,hold=0,
        brake_rear=0,drift_smoke=0,drift_hold=0,tier=0,
        trail_front=new_trail(),trail_rear=new_trail(),trail_peak=0,ring_front=new_ring(),ring_rear=new_ring(),head=0,acc=0,quiet=2,
        track=.7,front_x=.7,rear_x=.7,front_z=.8,rear_z=-.85}
    if wheels and #wheels>=4 then
        t.front_x=(math.abs(wheels[1][1])+math.abs(wheels[2][1]))/2
        t.rear_x=(math.abs(wheels[3][1])+math.abs(wheels[4][1]))/2
        t.track=(t.front_x+t.rear_x)/2
        t.front_z=(wheels[1][3]+wheels[2][3])/2
        t.rear_z=(wheels[3][3]+wheels[4][3])/2
    end
    return t
end
-- Forgets the smoke of the last 1.75 s (a restart, a respawn, a replay cut): nothing is left to trail behind a kart that did not smoke where it is now.
function M.clear_trail(t)
    for i=1,M.TRAIL_N do t.trail_front[i],t.trail_rear[i]=0,0 end
    for i=1,CAP do t.ring_front[i],t.ring_rear[i]=0,0 end
    t.trail_peak,t.head,t.acc,t.quiet=0,0,0,2
end
function M.reset(t)
    t.lock_front,t.lock_rear,t.smoke_front,t.smoke_rear,t.heat_front,t.heat_rear,t.hard,t.hand,t.hold=0,0,0,0,0,0,false,false,0
    t.brake_rear,t.drift_smoke,t.drift_hold,t.tier,t.px,t.pz=0,0,0,0,nil,nil
    M.clear_trail(t)
end
-- How dry the road is, 0..1 (1 = dry, also with the weather system off). A wet or snowy road locks no wheel and makes no tyre smoke:
-- there the spray (render/weather_spray.lua) takes over.
function M.dry(session)
    local w=session and session.weather
    if not (w and w.enabled) then return 1 end
    return clamp(1-math.max((w.road_wetness or 0)/.3,(w.snow_amount or 0)/.1),0,1)
end
-- The glow of a disc (0..1, the shader's `heat`) for a raw heat.
function M.glow(heat) return clamp((heat-M.GLOW_FROM)/(1-M.GLOW_FROM),0,1) end
local function follow(value,locked,dt)
    return value+((locked and 1 or 0)-value)*math.min(1,dt*(locked and M.LOCK_RESPONSE or M.RELEASE_RESPONSE))
end
-- The sideways slide of the kart: its velocity across the nose, as a share of the speed (0 below 3.5 m/s: a kart that crawls does not slide).
local function slip(k,speed)
    if speed<3.5 or not (k.vx and k.vz and k.yaw) then return 0 end
    return math.abs(k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw))/speed
end
-- Value of a ring `age` seconds ago (age >= the time since the newest entry), linear between the two entries around it; older than the ring: nothing.
local function ring_at(ring,head,acc,age)
    local pos=(age-acc)/REC
    local m=math.floor(pos)
    local frac=pos-m
    local a,b=0,0
    if m<CAP then local i=head-m if i<1 then i=i+CAP end a=ring[i] end
    if m+1<CAP then local i=head-m-1 if i<1 then i=i+CAP end b=ring[i] end
    return a+(b-a)*frac
end
-- Keeps the last 1.75 s of the smoke values and hands the renderer eight samples of them, `age 0` (now) first and then every TRAIL_STEP seconds back.
-- A kart that has not smoked for the whole ring costs one comparison.
local function trail(t,k,dt,speed)
    if k.x and k.z then
        if t.px and math.abs(k.x-t.px)+math.abs(k.z-t.pz)>M.JUMP+speed*dt*2 then
            M.clear_trail(t)
            t.smoke_front,t.smoke_rear,t.brake_rear,t.drift_smoke=0,0,0,0      -- the kart is somewhere else now: it has not been smoking there
        end
        t.px,t.pz=k.x,k.z
    end
    local f,r=t.smoke_front,t.smoke_rear
    if f<.003 and r<.003 then
        t.quiet=t.quiet+dt
        if t.quiet>2 then return end
    else t.quiet=0 end
    t.acc=t.acc+dt
    local pushed=0
    while t.acc>=REC do
        t.acc=t.acc-REC
        t.head=t.head%CAP+1
        t.ring_front[t.head],t.ring_rear[t.head]=f,r
        pushed=pushed+1
        if pushed>=CAP then t.acc=0 break end
    end
    local peak=f>r and f or r
    t.trail_front[1],t.trail_rear[1]=f,r
    for j=2,M.TRAIL_N do
        local age=(j-1)*M.TRAIL_STEP
        local a,b=ring_at(t.ring_front,t.head,t.acc,age),ring_at(t.ring_rear,t.head,t.acc,age)
        t.trail_front[j],t.trail_rear[j]=a,b
        if a>peak then peak=a end
        if b>peak then peak=b end
    end
    t.trail_peak=peak
end
function M.step(t,k,dt,dry)
    local speed=k.speed or 0
    local forward=speed
    if k.vx and k.vz and k.yaw then forward=k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
    local rolling=forward>0
    local brake=(k.grounded and rolling) and clamp(k.brake or 0,0,1) or 0
    local hand=k.grounded and rolling and k.drifting and true or false
    -- heat: braking and the hand brake put it in, airflow and time take it out (a kart that stands keeps its discs hot for seconds)
    local cool=M.COOL_REST+M.COOL_AIR*speed
    local power=brake*speed
    t.heat_front=clamp(t.heat_front+(M.HEAT_GAIN*power-cool*t.heat_front)*dt,0,1)
    t.heat_rear=clamp(t.heat_rear+(M.HEAT_GAIN*(power*M.REAR_SHARE+(hand and M.HAND_HEAT*speed or 0))-cool*t.heat_rear)*dt,0,1)
    -- lock: only on a dry road, with grip enough to lock (the same latch up and down keeps a stopping kart from flickering)
    local grip=k.grounded and k.surface=="road" and (dry or 1)>=.5
    local wants=grip and rolling and brake>=M.BRAKE_LOCK and speed>(t.hard and M.RELEASE_SPEED or M.LOCK_SPEED) or false
    if wants then t.hold=M.LOCK_HOLD else t.hold=math.max(0,t.hold-dt) end
    t.hard=wants or (t.hold>0 and grip and rolling and speed>M.RELEASE_SPEED) or false
    t.hand=grip and hand and speed>M.RELEASE_SPEED or false
    -- smoke follows the lock and the speed (a slow kart with locked wheels makes next to none)
    local amount=clamp((speed-M.SMOKE_FROM)/(M.SMOKE_FULL-M.SMOKE_FROM),0,1)
    local front=t.hard and amount or 0
    t.lock_front=follow(t.lock_front,t.hard,dt)
    t.lock_rear=follow(t.lock_rear,t.hard or t.hand,dt)
    t.smoke_front=t.smoke_front+(front-t.smoke_front)*math.min(1,dt*(front>t.smoke_front and M.SMOKE_ON or M.SMOKE_OFF))
    -- the rear pair has two sources with their own envelope, the brake (as before) and the drift (AP-07); the renderer sees the thicker one
    local rear=t.hard and amount or 0
    t.brake_rear=t.brake_rear+(rear-t.brake_rear)*math.min(1,dt*(rear>t.brake_rear and M.SMOKE_ON or M.SMOKE_OFF))
    if t.hand then t.drift_hold,t.tier=M.HAND_HOLD,k.drift_tier or 0 else t.drift_hold=math.max(0,t.drift_hold-dt) end
    local drifting=t.hand or (t.drift_hold>0 and grip and rolling and speed>M.RELEASE_SPEED)
    local drift=0
    if drifting then
        local slide=smooth01((slip(k,speed)-M.DRIFT_SLIP_FROM)/(M.DRIFT_SLIP_FULL-M.DRIFT_SLIP_FROM))
        drift=amount*M.HAND_SMOKE*(M.DRIFT_TIER[t.tier] or 1)*(M.DRIFT_FLOOR+(1-M.DRIFT_FLOOR)*slide)
    end
    -- (a kart in the air stops smoking at the old rate: its wheels have left the road)
    local rate=drift>t.drift_smoke and M.DRIFT_ON or k.grounded and M.DRIFT_OFF or M.SMOKE_OFF
    t.drift_smoke=t.drift_smoke+(drift-t.drift_smoke)*(1-math.exp(-rate*dt))
    t.smoke_rear=math.max(t.brake_rear,t.drift_smoke)
    trail(t,k,dt,speed)
end
return M
