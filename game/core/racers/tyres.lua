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
M.HAND_SMOKE=.85                    -- the rear smoke of a hand brake drift, against a locked brake (a drift is long: it stays a thinner veil)
M.HEAT_GAIN=.035                    -- heat per metre braked at full brake: a stop from top speed (about 12 m under full brake) takes the front discs to about .45
M.REAR_SHARE=.6                     -- the rear discs take this share of a brake's heat
M.HAND_HEAT=.09                     -- rear heat power per m/s of a hand brake drift (as metres braked per second): a drift alone stays below the glow
M.COOL_REST,M.COOL_AIR=.2,.012      -- cooling in 1/s: at rest, and per m/s of airflow
M.GLOW_FROM=.3                      -- the heat from which a disc starts to glow (ordinary braking and drifting stay under it)
local function clamp(v,low,high) return v<low and low or v>high and high or v end
-- `wheels` are the kart's wheel positions (racers.json: two front, then two rear, game axes); the smoke is emitted where the tyres touch the road.
function M.new(wheels)
    local t={lock_front=0,lock_rear=0,smoke_front=0,smoke_rear=0,heat_front=0,heat_rear=0,hard=false,hand=false,hold=0,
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
function M.reset(t)
    t.lock_front,t.lock_rear,t.smoke_front,t.smoke_rear,t.heat_front,t.heat_rear,t.hard,t.hand,t.hold=0,0,0,0,0,0,false,false,0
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
    t.lock_front=follow(t.lock_front,t.hard,dt)
    t.lock_rear=follow(t.lock_rear,t.hard or t.hand,dt)
    -- smoke follows the lock and the speed (a slow kart with locked wheels makes next to none)
    local amount=clamp((speed-M.SMOKE_FROM)/(M.SMOKE_FULL-M.SMOKE_FROM),0,1)
    local front=t.hard and amount or 0
    local rear=t.hard and amount or (t.hand and amount*M.HAND_SMOKE or 0)
    t.smoke_front=t.smoke_front+(front-t.smoke_front)*math.min(1,dt*(front>t.smoke_front and M.SMOKE_ON or M.SMOKE_OFF))
    t.smoke_rear=t.smoke_rear+(rear-t.smoke_rear)*math.min(1,dt*(rear>t.smoke_rear and M.SMOKE_ON or M.SMOKE_OFF))
end
return M
