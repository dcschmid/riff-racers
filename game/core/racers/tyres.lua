-- Cosmetic tyre and brake state of one kart: whether its wheels lock, how much tyre smoke they make and how hot its brake discs are.
-- Visual only: the racer view feeds it the kart once per frame and reads the result, the handling never sees it (no tyre physics, rule 8).
-- On a dry road a hard brake locks all four wheels and the hand brake (the drift button, `k.drifting`) locks the rear pair: they stop turning and
-- smoke, and the discs take heat. The discs cool while the kart rolls and glow (surface code .375 in lowpoly.fp, constant `heat`) once they are hot.
local trail=require "game.core.racers.trail"
local ground_material=require "game.core.track.material"
local vfx=require "game.content.foundation.vfx"      -- the puff design data (foundation/vfx.json "jumps")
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
-- The smoke of a puff is decided when the puff is emitted (wx_smoke.vp): the kart keeps the last 1.75 s of its smoke values, sampled every .25 s (game/core/racers/trail.lua), and the shader looks a
-- puff's value up at its age.
M.TRAIL_N,M.TRAIL_STEP=trail.N,trail.STEP
M.JUMP=7                            -- m: a kart that moves further than this in one step (respawn, replay cut) has not smoked on the way: the trail is cleared
-- Dust (AP-08): a kart on the GROUND (the arena floor beside the road: game/core/track/material.lua) throws dust, on the shoulder deck of an elevated run a lighter grit (material.dust_share), on the kerb and
-- the road none; from the same wheels and the same GPU field as the smoke, in the colour of the track's dust (material.dust_color). Nothing on a wet or snowy ground (the game has no mud, and a snow bank is not dust), nothing in the air.
M.DUST_FROM,M.DUST_FULL=4,16        -- m/s: no dust below the first, the full amount from the second
M.DUST_SLIDE=.35                    -- a kart that slides sideways on loose ground throws up to this much more
M.DUST_PEAK=.8                      -- the densest dust (the tyre smoke goes to .85)
M.DUST_ON,M.DUST_OFF=4.5,3.5        -- 1/s: the dust thickens over about .3 s and settles over about .4 s
-- Puffs of a take-off and a touch-down (AP-10, game/core/feedback/jumps.lua asks for them): a short burst of the same smoke / dust, thrown from all four wheels. They have their OWN envelopes (puff_front,
-- puff_rear, puff_dust): the audio reads `smoke_front` / `smoke_rear` as the squeal of the tyres (game/core/audio/tyres.lua), and a landing must not squeal. The trails and the renderer take the larger of both.
M.PUFF_AIR_OFF=30                   -- 1/s: a puff in the AIR (past the short hold of a take-off) is cut at once: wheels that have left the ground throw nothing, the flight has no trail
M.PUFF_OFF=3                        -- 1/s: a puff dies away over about a second (the smoke of a locked wheel runs out at 5/s; a puff is a single event, so it is let to hang a little longer to be seen)
M.HEAT_GAIN=.035                    -- heat per metre braked at full brake: a stop from top speed (about 12 m under full brake) takes the front discs to about .45
M.REAR_SHARE=.6                     -- the rear discs take this share of a brake's heat
M.HAND_HEAT=.09                     -- rear heat power per m/s of a hand brake drift (as metres braked per second): a drift alone stays below the glow
M.COOL_REST,M.COOL_AIR=.2,.012      -- cooling in 1/s: at rest, and per m/s of airflow
M.GLOW_FROM=.3                      -- the heat from which a disc starts to glow (ordinary braking and drifting stay under it)
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth01(x) x=x<0 and 0 or x>1 and 1 or x return x*x*(3-2*x) end
-- `wheels` are the kart's wheel positions (racers.json: two front, then two rear, game axes); the smoke is emitted where the tyres touch the road.
function M.new(wheels)
    local t={lock_front=0,lock_rear=0,smoke_front=0,smoke_rear=0,heat_front=0,heat_rear=0,hard=false,hand=false,hold=0,
        brake_rear=0,drift_smoke=0,drift_hold=0,tier=0,dust=0,puff_in=0,puff_air=false,puff_front=0,puff_rear=0,puff_dust=0,puff_hold=0,
        trail_peak=0,track=.7,front_x=.7,rear_x=.7,front_z=.8,rear_z=-.85}
    if wheels and #wheels>=4 then
        t.front_x=(math.abs(wheels[1][1])+math.abs(wheels[2][1]))/2
        t.rear_x=(math.abs(wheels[3][1])+math.abs(wheels[4][1]))/2
        t.track=(t.front_x+t.rear_x)/2
        t.front_z=(wheels[1][3]+wheels[2][3])/2
        t.rear_z=(wheels[3][3]+wheels[4][3])/2
    end
    t.tf,t.tr,t.td,t.tg=trail.new(),trail.new(),trail.new(),trail.new(true)          -- front smoke, rear smoke, dust, ground height: the renderer reads the samples
    t.trail_front,t.trail_rear,t.trail_dust,t.trail_ground=t.tf.samples,t.tr.samples,t.td.samples,t.tg.samples
    return t
end
-- Forgets the smoke of the last 1.75 s (a restart, a respawn, a replay cut): nothing is left to trail behind a kart that did not smoke where it is now.
function M.clear_trail(t)
    trail.clear(t.tf);trail.clear(t.tr);trail.clear(t.td);trail.clear(t.tg)
    t.trail_peak=0
end
function M.reset(t)
    t.lock_front,t.lock_rear,t.smoke_front,t.smoke_rear,t.heat_front,t.heat_rear,t.hard,t.hand,t.hold=0,0,0,0,0,0,false,false,0
    t.brake_rear,t.drift_smoke,t.drift_hold,t.tier,t.dust,t.px,t.pz=0,0,0,0,0,nil,nil
    t.puff_in,t.puff_air,t.puff_front,t.puff_rear,t.puff_dust,t.puff_hold=0,false,0,0,0,0
    M.clear_trail(t)
end
-- How dry the road is, 0..1 (1 = dry, also with the weather system off). A wet or snowy road locks no wheel and makes no tyre smoke:
-- there the spray (render/weather_spray.lua) takes over.
-- With a kart, the road under THAT kart (its band of the local surface, k.road_local: the racing line dries before its side, a roof stays drier): the numbers the grip and the spray read.
function M.dry(session,kart)
    local w=session and session.weather
    if not (w and w.enabled) then return 1 end
    w=kart and kart.road_local or w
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
-- Keeps the last 1.75 s of the smoke and dust values (game/core/racers/trail.lua) for the renderer; a kart that has not thrown anything for the whole ring costs three comparisons.
local function keep_trail(t,k,dt,speed)
    if k.x and k.z then
        if t.px and math.abs(k.x-t.px)+math.abs(k.z-t.pz)>M.JUMP+speed*dt*2 then
            M.clear_trail(t)
            t.smoke_front,t.smoke_rear,t.brake_rear,t.drift_smoke,t.dust=0,0,0,0,0      -- the kart is somewhere else now: it has not been smoking there
            t.puff_in,t.puff_air,t.puff_front,t.puff_rear,t.puff_dust,t.puff_hold=0,false,0,0,0,0
        end
        t.px,t.pz=k.x,k.z
    end
    trail.push(t.tf,dt,t.smoke_front>t.puff_front and t.smoke_front or t.puff_front)
    trail.push(t.tr,dt,t.smoke_rear>t.puff_rear and t.smoke_rear or t.puff_rear)
    trail.push(t.td,dt,t.dust>t.puff_dust and t.dust or t.puff_dust)
    trail.push(t.tg,dt,k.y and k.y-(k.ride or .28) or 0)          -- the ground under the kart: a puff of the past stands on the ground of its time (a slope, a crest, a ramp)
    local peak=t.tf.peak
    if t.tr.peak>peak then peak=t.tr.peak end
    if t.td.peak>peak then peak=t.td.peak end
    t.trail_peak=peak
end
-- Asks for a puff of `amount` (0..1) from the wheels on the next step: what it is (smoke, dust, none) depends on the material under the kart, and a wet or snowy road throws none (the spray is its own).
-- `airborne`: the kart has just left the ground (a take-off): its wheels keep emitting for `jumps.takeoff.hold` seconds so that the kick is seen at the lip of the ramp. Visual only.
function M.puff(t,amount,airborne)
    if amount>t.puff_in then t.puff_in=amount end
    if airborne then t.puff_air=true end
end
local function apply_puff(t,dry,material)
    local cfg=vfx.jumps
    local amount=t.puff_in
    t.puff_in=0
    local air=t.puff_air
    t.puff_air=false
    local kind=cfg.contact[material or "asphalt"] or "smoke"
    if kind=="none" or (dry or 1)<.5 then return end
    if kind=="dust" then
        local v=amount*ground_material.dust_share(material)
        if v>t.puff_dust then t.puff_dust=v end
    else
        local f=amount*cfg.front_share
        if f>t.puff_front then t.puff_front=f end
        if amount>t.puff_rear then t.puff_rear=amount end
    end
    if air then t.puff_hold=cfg.takeoff.hold end
end
-- `material` (optional, game/core/track/material.lua) is what lies under the kart; its dust share says how much dust it throws. Without it any off-road kart counts as ground (the generic default of AP-08).
function M.step(t,k,dt,dry,material)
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
    -- dust: a kart rolling on the ground beside the road, on dry ground (a wet or snowy road locks no wheel and makes no smoke, and here no dust either)
    local share=material==nil and (k.surface=="offroad" and 1 or 0) or ground_material.dust_share(material)
    local loose=k.grounded and rolling and share>0 and (dry or 1)>=.5 and speed>M.DUST_FROM
    local dust=0
    if loose then dust=share*M.DUST_PEAK*clamp((speed-M.DUST_FROM)/(M.DUST_FULL-M.DUST_FROM),0,1)*(1+M.DUST_SLIDE*clamp(slip(k,speed)/M.DRIFT_SLIP_FULL,0,1))/(1+M.DUST_SLIDE) end
    t.dust=t.dust+(dust-t.dust)*(1-math.exp(-(dust>t.dust and M.DUST_ON or M.DUST_OFF)*dt))
    -- a puff of a take-off or a touch-down: set at once, dies away on its own (it is over when the wheels have nothing more to throw)
    if t.puff_in>0 then apply_puff(t,dry,material) end
    local fade=math.exp(-((k.grounded or t.puff_hold>0) and M.PUFF_OFF or M.PUFF_AIR_OFF)*dt)
    t.puff_front,t.puff_rear,t.puff_dust=t.puff_front*fade,t.puff_rear*fade,t.puff_dust*fade
    if t.puff_hold>0 then t.puff_hold=t.puff_hold-dt end
    keep_trail(t,k,dt,speed)
end
return M
