-- Sprint 5 S5-06: steering of the shared kart controller and the input chain in front of it. Pure Lua, no engine, no random numbers, flat ground, fixed 60 Hz step like
-- fixed_update_frequency. Not part of validate (tests/steering_feel.lua is the gate). Run (byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/steering_probe.lua            starter kart (hard_rock_kart, Mika)
--   python3 tools/validation/run_lua.py tools/validation/steering_probe.lua iron_valkyrie   (any kart id of game/content/racers.json; its own driver)
-- It drives game/core/kart/controller.lua like game/main/runtime.lua does and the controls through the real game/core/kart/input.lua (+ input_preferences.lua), i.e. the path
-- on_input -> state -> read -> controller. It says nothing about the real devices, the engine's own gamepad driver, the display or the photon latency (NOT MEASURED).
-- Units: s, m, m/s, rad/s, degrees. Output lines start with SP (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = hash or function(v) return v end
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local input = require "game.core.kart.input"
local prefs_runtime = require "game.core.preferences.runtime"
local DT = 1 / 60
local args = ARGS or {}
local world = catalog.world("metal").config
local kart_id = args[1] or "hard_rock_kart"
local racers = require "game.content.racers"
local driver_id = "mika_blaze"
for _, entry in ipairs(racers.race_entries or {}) do if entry.kart == kart_id then driver_id = entry.driver end end
local profile = definitions.profile({driver = driver_id, kart = kart_id}, tuning, world.handling)
local T, H = profile.tuning, profile.handling
local env = {surface = function() return "road" end, ground = function() return 0, 0 end}
local DEG = 180 / math.pi

local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end
local function lateral_of(k) return k.vx * math.cos(k.yaw) - k.vz * math.sin(k.yaw) end
local function heading(k) return math.atan2(k.vx, k.vz) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end

local function new_kart(speed)
    local k = controller.new({x = 0, y = 0.28, z = 0, yaw = 0})
    k.vx, k.vz, k.speed = 0, speed or 0, speed or 0
    return k
end
-- One step with a speed-holding throttle (full below the wanted speed, none above), so the scene is a steady cruise.
local function step(k, steer, hold, extra)
    local inp = {steer = steer, throttle = (hold and forward_of(k) < hold) and 1 or 0, brake = 0, drift = false, jump = false}
    if extra then for key, v in pairs(extra) do inp[key] = v end end
    local yaw0, head0 = k.yaw, heading(k)
    controller.step(k, inp, T, H, env, DT, function() end)
    return wrap(k.yaw - yaw0) / DT, wrap(heading(k) - head0) / DT
end

-- ST-01 step response: a steady cruise, the stick goes to a fixed value at tick 1. Tick-1 yaw rate (the latency of the controller itself), the yaw rate it settles at, the turn
-- radius and lateral acceleration there, the slip between nose and path, and how long the PATH (the velocity direction) takes to catch up with the nose.
local function step_response()
    for _, v in ipairs({4, 8, 12, 18, 24}) do
        for _, s in ipairs({0.25, 0.5, 1}) do
            local k = new_kart(v)
            for _ = 1, 30 do step(k, 0, v) end                       -- settled cruise
            local first_yaw, first_path
            local yaw_rate, path_rate, t90
            for n = 1, 180 do
                yaw_rate, path_rate = step(k, s, v)
                if n == 1 then first_yaw, first_path = yaw_rate, path_rate end
                if not t90 and math.abs(path_rate) >= 0.9 * math.abs(yaw_rate) and n > 1 then t90 = n * DT end
            end
            local speed = k.speed
            local slip = wrap(k.yaw - heading(k)) * DEG
            print(string.format("SP ST-01 step_response kart=%s speed0=%s steer=%s yaw_rate_tick1=%s yaw_rate_steady=%s tick1_share=%s path_rate_tick1=%s path_90pct_s=%s speed_after=%s radius=%s lat_accel=%s slip_deg=%s",
                kart_id, f(v, 1), f(s, 2), f(first_yaw), f(yaw_rate), f(first_yaw / yaw_rate, 3), f(first_path), f(t90 or -1, 3), f(speed, 2), f(speed / math.abs(yaw_rate), 2), f(speed * math.abs(yaw_rate), 2), f(slip, 2)))
        end
    end
end

-- ST-02 steady state per speed at full lock: the yaw rate the formula gives, the one measured.
local function steady_state()
    for _, v in ipairs({2, 4, 8, 12, 18, 24}) do
        local ratio = math.min(1, v / T.maximum_speed)
        local curve = T.steering_low_speed + (T.steering_high_speed - T.steering_low_speed) * ratio
        local formula = T.steering_strength * curve * math.min(1, v / 3)
        local k = new_kart(v)
        local rate
        for _ = 1, 240 do rate = step(k, 1, v) end
        print(string.format("SP ST-02 steady kart=%s speed=%s formula_yaw_rate=%s measured_yaw_rate=%s radius=%s", kart_id, f(v, 1), f(formula, 3), f(rate, 3), f(k.speed / math.abs(rate), 2)))
    end
    local k = new_kart(0)
    for _ = 1, 60 do step(k, 1, 0) end
    print(string.format("SP ST-02 standstill kart=%s steer=1 yaw_after_1s_deg=%s (no spinning on the spot)", kart_id, f(k.yaw * DEG, 4)))
end

-- ST-03 reversal and neutral: at 20 m/s full right for 1.5 s, then full left; and full right then neutral.
local function reversal()
    local k = new_kart(20)
    for _ = 1, 30 do step(k, 0, 20) end
    for _ = 1, 90 do step(k, 1, 20) end
    local flipped, settled, peak_lat, t_lat, lat_at_release = nil, nil, 0, 0, math.abs(lateral_of(k))
    local lat_end
    for n = 1, 120 do
        local rate, path = step(k, -1, 20)
        if not flipped and rate < 0 then flipped = n end
        if not settled and path < 0 then settled = n end
        local lat = math.abs(lateral_of(k))
        if n <= 30 and lat > peak_lat then peak_lat, t_lat = lat, n * DT end
        lat_end = lat
    end
    print(string.format("SP ST-03 reversal kart=%s speed=20 yaw_rate_flips_at_tick=%s path_rate_flips_at_tick=%s lateral_velocity_before=%s peak_in_first_0.5s=%s at_s=%s lateral_velocity_after_2s=%s",
        kart_id, tostring(flipped), tostring(settled), f(lat_at_release, 2), f(peak_lat, 2), f(t_lat, 3), f(lat_end, 2)))
    k = new_kart(20)
    for _ = 1, 30 do step(k, 0, 20) end
    for _ = 1, 90 do step(k, 1, 20) end
    local yaw_at, head_at = k.yaw, heading(k)
    local rate1 = step(k, 0, 20)
    local lateral_release = math.abs(lateral_of(k))
    local t_clear
    for n = 2, 120 do step(k, 0, 20); if not t_clear and math.abs(lateral_of(k)) < 0.1 then t_clear = n * DT end end
    print(string.format("SP ST-03 neutral kart=%s speed=20 yaw_rate_tick1_after_release=%s lateral_velocity_at_release=%s lateral_below_0.1_after_s=%s path_turn_after_release_deg=%s nose_turn_after_release_deg=%s",
        kart_id, f(rate1), f(lateral_release, 3), f(t_clear or -1, 3), f(wrap(heading(k) - head_at) * DEG, 2), f(wrap(k.yaw - yaw_at) * DEG, 2)))
    -- the speed a held turn costs (nothing is scrubbed by steering)
    k = new_kart(20)
    for _ = 1, 30 do step(k, 0, 20) end
    local before = k.speed
    for _ = 1, 180 do step(k, 1, 20) end
    print(string.format("SP ST-03 turn_speed_cost kart=%s speed_before=%s speed_after_3s_full_lock=%s", kart_id, f(before, 3), f(k.speed, 3)))
end

-- ST-04 the analog chain: stick value -> game/core/kart/input.lua (+ input_preferences.lua) -> out.steer -> yaw rate at 12 m/s. Default preferences.
local function analog_chain()
    local function steer_of(x, controls)
        prefs_runtime.use({preferences = {controls = controls}})
        local state = input.new(true)
        input.event(state, hash("pad_left"), {value = x, gamepad = 0})
        local out = input.read(state, false)
        return out.steer
    end
    local rate_at_12 = function(steer)
        local ratio = math.min(1, 12 / T.maximum_speed)
        local curve = T.steering_low_speed + (T.steering_high_speed - T.steering_low_speed) * ratio
        return steer * T.steering_strength * curve
    end
    for _, response in ipairs({"LINEAR", "SMOOTH", "QUICK"}) do
        local row = {}
        for _, x in ipairs({0.05, 0.10, 0.15, 0.19, 0.20, 0.21, 0.25, 0.30, 0.40, 0.50, 0.60, 0.75, 0.90, 1.0}) do
            row[#row + 1] = f(x, 2) .. ":" .. f(steer_of(x, {steering_deadzone = 0.2, throttle_deadzone = 0, brake_deadzone = 0, sensitivity = 1, response = response}), 3)
        end
        print("SP ST-04 analog response=" .. response .. " deadzone=0.20 sensitivity=1.00 stick:steer " .. table.concat(row, " "))
    end
    for _, dz in ipairs({0, 0.1, 0.2, 0.3, 0.4}) do
        local first = nil
        for i = 1, 400 do
            local x = i / 400
            local s = steer_of(x, {steering_deadzone = dz, throttle_deadzone = 0, brake_deadzone = 0, sensitivity = 1, response = "LINEAR"})
            if s > 0 then first = {x = x, s = s}; break end
        end
        print(string.format("SP ST-04 deadzone_edge deadzone=%s first_stick_value_with_steering=%s steer_there=%s yaw_rate_there_at_12ms=%s of_full=%s", f(dz, 2), f(first.x, 4), f(first.s, 3), f(rate_at_12(first.s), 3), f(first.s, 3)))
    end
    for _, sens in ipairs({0.5, 1, 1.5}) do
        print(string.format("SP ST-04 sensitivity sens=%s stick0.5=%s stick1.0=%s (LINEAR, deadzone 0.20; full input is clamped)", f(sens, 2),
            f(steer_of(0.5, {steering_deadzone = 0.2, throttle_deadzone = 0, brake_deadzone = 0, sensitivity = sens, response = "LINEAR"}), 3),
            f(steer_of(1, {steering_deadzone = 0.2, throttle_deadzone = 0, brake_deadzone = 0, sensitivity = sens, response = "LINEAR"}), 3)))
    end
    prefs_runtime.use(nil)
end

-- ST-05 the chain in ticks: an event in one frame, the read of the same frame, the controller step: how many ticks between "the stick moved" and "the nose turned".
local function latency_chain()
    prefs_runtime.use(nil)
    local state = input.new(true)
    local k = new_kart(15)
    for _ = 1, 20 do step(k, 0, 15) end
    local yaw0 = k.yaw
    input.event(state, hash("pad_left"), {value = 1, gamepad = 0})        -- on_input of the frame
    local controls = input.read(state, true)                              -- fixed_update of the same frame
    local inp = {steer = controls.steer, throttle = 1, brake = 0, drift = false, jump = false}
    controller.step(k, inp, T, H, env, DT, function() end)
    print(string.format("SP ST-05 chain events_to_nose_ticks=%d steer_read=%s yaw_change_first_step_deg=%s (digital pad value 1.0)", math.abs(k.yaw - yaw0) > 0 and 0 or -1, f(controls.steer, 2), f((k.yaw - yaw0) * DEG, 4)))
    -- keyboard: one key press reaches full lock in the same read (no ramp)
    local kb = input.new(true)
    input.event(kb, hash("key_a"), {pressed = true, value = 1})
    local c = input.read(kb, true)
    print(string.format("SP ST-05 keyboard key_a_press steer_in_first_read=%s (digital: full lock at once)", f(c.steer, 2)))
    input.event(kb, hash("key_a"), {released = true, value = 0})
    c = input.read(kb, true)
    print(string.format("SP ST-05 keyboard key_a_release steer_in_first_read=%s", f(c.steer, 2)))
end

-- ST-06 limits: the air, a kart that is held at a bay, a respawn; and a held key across opposite keys.
local function limits()
    local k = new_kart(20)
    for _ = 1, 30 do step(k, 0, 20) end
    local ground_rate = step(k, 1, 20)
    local a = new_kart(20)
    for _ = 1, 30 do step(a, 0, 20) end
    a.grounded = false
    local air_rate
    do
        local inp = {steer = 1, throttle = 1, brake = 0, drift = false, jump = false}
        local yaw0 = a.yaw
        env.ground = function() return -50, 0 end                         -- nothing to land on: stay in the air for this step
        controller.step(a, inp, T, H, env, DT, function() end)
        env.ground = function() return 0, 0 end
        air_rate = wrap(a.yaw - yaw0) / DT
    end
    -- the path in the air: half a second at full lock from a straight cruise, nose and path
    local air = new_kart(20)
    for _ = 1, 30 do step(air, 0, 20) end
    local head0 = heading(air)
    env.ground = function() return -50, 0 end
    air.grounded = false
    for _ = 1, 30 do
        air.grounded = false
        controller.step(air, {steer = 1, throttle = 0, brake = 0, drift = false, jump = false}, T, H, env, DT, function() end)
    end
    env.ground = function() return 0, 0 end
    print(string.format("SP ST-06 air_half_second kart=%s nose_turn_deg=%s path_turn_deg=%s", kart_id, f(air.yaw * DEG, 2), f(wrap(heading(air) - head0) * DEG, 2)))
    print(string.format("SP ST-06 air kart=%s ground_yaw_rate=%s air_yaw_rate=%s share=%s air_steering=%s", kart_id, f(ground_rate, 3), f(air_rate, 3), f(air_rate / ground_rate, 3), f(T.air_steering, 2)))
    local r = new_kart(20)
    controller.reset(r, {x = 0, z = 0, yaw = 1})
    local rate = step(r, 1, 0)
    print(string.format("SP ST-06 respawn yaw_rate_with_stick_held_at_standstill=%s speed_after_reset=%s", f(rate, 4), f(r.speed, 3)))
    -- opposite keys at once cancel (no preference for one side)
    local kb = input.new(true)
    input.event(kb, hash("key_a"), {pressed = true, value = 1}); input.event(kb, hash("key_d"), {pressed = true, value = 1})
    print(string.format("SP ST-06 both_keys steer=%s", f(input.read(kb, false).steer, 2)))
    -- the damaged-set and weather multipliers touch the yaw only through k.yaw_scale (absent = 1)
    local y = new_kart(15)
    for _ = 1, 30 do step(y, 0, 15) end
    local full = step(y, 1, 15)
    local s = new_kart(15)
    for _ = 1, 30 do step(s, 0, 15) end
    s.yaw_scale = 0.9
    local scaled = step(s, 1, 15)
    print(string.format("SP ST-06 yaw_scale scale=0.9 ratio=%s", f(scaled / full, 3)))
end

step_response()
steady_state()
reversal()
analog_chain()
latency_chain()
limits()
