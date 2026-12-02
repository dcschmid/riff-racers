local util = require "game.core.math"
local M = {}
function M.new(spawn)
    return {x=spawn.x, y=spawn.y or 0.28, z=spawn.z, yaw=spawn.yaw,
        vx=0, vz=0, vy=0, speed=0, grounded=true, surface="road",
        drifting=false, charge=0, boost_time=0, boost_strength=0,
        pad=nil, ramp=nil, groove=0, stuck=0, pitch=0, roll=0,
        drift_tier=0, drift_exit=0, airtime=0, remix_time=0}
end
function M.boost(k, strength, duration)
    k.boost_strength = math.max(strength, k.boost_strength)
    k.boost_time = math.max(duration, k.boost_time)
end
function M.reset(k, spawn)
    k.x, k.y, k.z, k.yaw = spawn.x, spawn.y or 0.28, spawn.z, spawn.yaw
    k.vx, k.vz, k.vy, k.speed = 0, 0, 0, 0
    k.boost_time, k.boost_strength, k.charge, k.stuck = 0, 0, 0, 0
    k.drifting, k.grounded, k.pad, k.ramp = false, true, nil, nil
    k.drift_tier, k.drift_exit, k.airtime, k.pitch, k.roll = 0,0,0,0,0
    k.end_x, k.end_z = nil, nil     -- a respawn is a teleport: the next gate segment must not bridge it
    k.track_node=nil
end
-- env.ground(x,y,z) returns height, slope pitch; nil means no ground.
-- env.surface(x,z) returns road/offroad. All velocity is gameplay-owned.
-- Optional per-tick multipliers set by track zones (default 1): k.grip_scale, k.yaw_scale, k.charge_scale.
-- The weather adds more (core/weather/gameplay.lua, same for every kart, absent on a dry road): k.slide_scale (drift grip),
-- k.exit_scale / k.exit_time_scale (grip and duration of the drift exit), k.brake_scale, k.traction_scale, k.drift_steer_scale
-- (the steering it takes to start a drift), k.tyre_brake (the rubber's share of the braking force: above 1 on a fresh set, below 1 on a worn one; set by game/main/runtime.lua for karts with a tyre set, absent = 1), k.lat_limit (the lateral acceleration the surface allows in m/s^2, absent = unlimited) k.speed_scale (the road's drag on the top speed) and k.yaw_kick (an extra yaw rate in rad/s, from aquaplaning). A missing multiplier is 1
-- and a missing limit is none, so dry handling is unchanged.
function M.step(k, input, t, world, env, dt, emit)
    k.throttle=input.throttle
    k.brake=input.brake                      -- read by the racer view (locking wheels, glowing brake discs); handling never reads it back
    local fx, fz = math.sin(k.yaw), math.cos(k.yaw)
    local forward = k.vx*fx + k.vz*fz
    local previous_forward=forward
    local lateral = k.vx*fz - k.vz*fx
    k.surface = env.surface(k.x, k.z, k.y)
    local drift = input.drift and k.grounded and k.surface=="road"
        and forward > t.drift_min_speed
        and (k.drifting or math.abs(input.steer) > 0.18*(k.drift_steer_scale or 1))
    if k.drifting and not input.drift and k.grounded and k.surface=="road" then
        local tier = 0
        for i, threshold in ipairs(t.drift_tiers) do
            if k.charge >= threshold then tier = i end
        end
        if tier > 0 then
            M.boost(k, t.drift_boost_strength + tier*1.5, t.drift_boost_duration*tier)
            emit("drift_boost", {tier=tier})
        end
        k.drift_exit = t.drift_exit_duration*(k.exit_time_scale or 1)
    end
    if drift then
        k.charge = k.charge + dt*t.drift_charge_rate*(k.charge_scale or 1)
        local tier=0
        for i,threshold in ipairs(t.drift_tiers) do if k.charge>=threshold then tier=i end end
        if not k.drifting then emit("drift_start",{}) end
        if tier>k.drift_tier then emit("drift_charge",{tier=tier}) end
        k.drift_tier=tier
    else k.charge, k.drift_tier = 0,0 end
    k.drifting = drift
    local grip = (drift and t.drift_grip*(k.slide_scale or 1) or t.lateral_grip)*world.grip_multiplier*(k.grip_scale or 1)
    if k.drift_exit>0 and not drift then grip=t.drift_exit_grip*(k.exit_scale or 1) end
    k.drift_exit=math.max(0,k.drift_exit-dt)
    if not k.grounded then grip=grip*t.air_steering end
    lateral = lateral*math.exp(-grip*dt)
    -- The cap of this kart right now (its top speed, the road's drag, the grass, a boost). It is known before the pedals act, so the acceleration can ease out toward it.
    local maximum = t.maximum_speed*world.speed_multiplier*(k.speed_scale or 1)
    if k.surface == "offroad" then maximum = maximum*t.off_road_multiplier end
    if k.boost_time > 0 then maximum = maximum + k.boost_strength end
    maximum = math.min(maximum, t.maximum_boost_speed)
    -- S5-05: the last `top_speed_taper` m/s below the cap take a shrinking share of the acceleration, so the speed settles on the cap instead of hitting it (a step of the
    -- acceleration from about 13 m/s^2 to 0). 0 or absent = the old hard edge. Far from the cap the factor is exactly 1.
    local taper = (t.top_speed_taper or 0) > 0 and util.clamp((maximum-forward)/t.top_speed_taper,0,1) or 1
    if input.throttle > 0 then
        local curve=1-t.acceleration_falloff*util.clamp(forward/t.maximum_speed,0,1)
        forward = forward + t.acceleration*(k.traction_scale or 1)*curve*input.throttle*taper*dt
    end
    if input.brake > 0 then
        local pull = t.braking_force*(k.brake_scale or 1)*(k.tyre_brake or 1)*input.brake*dt      -- brake_scale is the road's (weather), tyre_brake the rubber's (core/pit/tyres.lua pace)
        if input.throttle > 0 then
            -- Both pedals: the brake holds the kart and stops it, it does not drive it backwards (the reverse is the brake alone, as the AI's recovery uses it).
            forward = forward > 0 and math.max(0, forward-pull) or math.min(0, forward+pull)
        else
            forward = math.max(-t.reverse_speed, forward - pull)
        end
    elseif input.throttle == 0 then
        local drag = t.coast_drag*dt
        forward = forward > 0 and math.max(0, forward-drag) or math.min(0, forward+drag)
    end
    if k.boost_time > 0 then
        k.boost_time = math.max(0, k.boost_time-dt)
        forward = forward + t.acceleration*1.5*(1-input.brake)*taper*dt
    else k.boost_strength = 0 end
    -- Ease down from a boost or onto offroad, without abrupt speed snaps.
    -- S5-06 follow-up (O-20): the ease-down is one deceleration of at most braking_force from the speed the step started at. It was `math.min(forward,previous_forward) - braking_force*dt`, which stacked on top
    -- of the brake that had already acted (a braking kart above its cap slowed at twice the force; worn rubber braked shorter from the top speed than a fresh set).
    if forward > maximum then forward = math.max(maximum, math.min(forward, previous_forward - t.braking_force*dt)) end
    forward = math.max(-t.reverse_speed, forward)
    local ratio = util.clamp(math.abs(forward)/t.maximum_speed, 0, 1)
    local curve = t.steering_low_speed + (t.steering_high_speed-t.steering_low_speed)*ratio
    local yaw_rate = input.steer*t.steering_strength*curve*math.min(1, math.abs(forward)/3)
    if forward < 0 then yaw_rate = -yaw_rate end
    if drift then yaw_rate = yaw_rate*t.drift_steering end
    yaw_rate = yaw_rate*(k.yaw_scale or 1)
    -- The surface's limit on cornering (set by the weather, core/weather/gameplay.lua; absent on a dry road): the lateral acceleration a kart can pull. A kart that
    -- turns in faster than the road allows does not turn any harder, it runs wide (understeer): the grip of a wet or snowy road matters to how fast a bend can be taken.
    k.lat_capped = false
    if k.lat_limit then
        local cap = k.lat_limit/math.max(math.abs(forward), 4)*(drift and t.drift_steering or 1)
        if yaw_rate > cap then yaw_rate,k.lat_capped = cap,true elseif yaw_rate < -cap then yaw_rate,k.lat_capped = -cap,true end
    end
    if k.yaw_kick then yaw_rate = yaw_rate + k.yaw_kick end      -- a disturbance, not steering (aquaplaning: the water pulls a kart toward its wetter side, core/weather/puddles.lua)
    if not k.grounded then yaw_rate = yaw_rate*t.air_steering end
    k.yaw = util.angle(k.yaw + yaw_rate*dt)
    -- Preserve momentum while yaw changes: drift leaves the velocity behind the nose.
    local new_fx, new_fz = math.sin(k.yaw), math.cos(k.yaw)
    local old_vx, old_vz = fx*forward+fz*lateral, fz*forward-fx*lateral
    local align = 1-math.exp(-grip*dt)
    k.vx = old_vx + (new_fx*forward-old_vx)*align
    k.vz = old_vz + (new_fz*forward-old_vz)*align
    k.speed = math.sqrt(k.vx*k.vx + k.vz*k.vz)
    k.x, k.z = k.x+k.vx*dt, k.z+k.vz*dt
    if input.jump and k.grounded then
        k.vy, k.grounded = t.jump_impulse, false
        emit("jump", {})
    end
    k.vy = k.vy - 9.81*t.gravity_multiplier*dt
    k.y = k.y + k.vy*dt
    if not k.grounded then k.airtime=k.airtime+dt end
    local height, pitch = env.ground(k.x, k.y, k.z, k.yaw)
    local was_grounded = k.grounded
    if height and k.vy <= 0 and k.y <= height+t.ride_height+t.ground_snap
        and k.y >= height-1 then
        local impact_speed=math.max(0,-k.vy)
        k.y, k.vy, k.grounded = height+t.ride_height, 0, true
        if not was_grounded then
            emit("land", {airtime=k.airtime,impact_speed=impact_speed})
            k.airtime=0
        end
    else k.grounded = false end
    local target_pitch = k.grounded and (pitch or 0) or util.clamp(-k.vy*0.02,-0.2,0.2)
    local smooth = 1-math.exp(-t.rotation_stabilization*dt)
    k.pitch = k.pitch+(target_pitch-k.pitch)*smooth
    k.roll = k.roll+(-input.steer*(drift and 0.13 or 0.06)-k.roll)*smooth
    if input.throttle > 0 and k.speed < 2 then k.stuck = k.stuck+dt else k.stuck = 0 end
end
function M.contact(k, nx, nz, depth, t)
    k.x, k.z = k.x+nx*depth, k.z+nz*depth
    local approach = k.vx*nx+k.vz*nz
    if approach < 0 then
        k.vx = (k.vx-nx*approach)*t.collision_recovery
        k.vz = (k.vz-nz*approach)*t.collision_recovery
    end
end
return M
