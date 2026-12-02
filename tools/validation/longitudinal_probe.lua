-- Sprint 5 S5-05: longitudinal feel of the shared kart controller (acceleration, braking, throttle/brake changes, landing). Pure Lua, no engine, no random numbers,
-- flat ground, fixed 60 Hz step like fixed_update_frequency. Not part of validate. Run (byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/longitudinal_probe.lua            starter kart
--   python3 tools/validation/run_lua.py tools/validation/longitudinal_probe.lua hard_rock_kart
-- It drives game/core/kart/controller.lua exactly as game/main/runtime.lua does (same tuning merge, same per-tick multiplier slots from the weather and the tyres, same step
-- arguments) and measures what the controller does with ideal inputs. It says nothing about walls, traffic, the AI or the real input devices.
-- Units: s, m, m/s, m/s^2. Output lines start with LP (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local weather = require "game.core.weather.gameplay"
local tyres = require "game.core.pit.tyres"
local DT = 1 / 60
local args = ARGS or {}
local world = catalog.world("metal").config
local kart_id = args[1] or "hard_rock_kart"
local profile = definitions.profile({driver = "mika_blaze", kart = kart_id}, tuning, world.handling)
local T, H = profile.tuning, profile.handling
local ground_y = 0
local env = {surface = function() return "road" end, ground = function() return ground_y, 0 end}

local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function input(t) local i = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false}; for key, v in pairs(t) do i[key] = v end; return i end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end

-- A road: nil = dry; {wet=...} as in tests/weather_handling_report.lua. Tyres: nil or {condition=, compound=}. Both reach the kart the way game/main/runtime.lua does it.
local function road_of(spec)
    local w = {road_wetness = spec and spec.wet or 0, snow_amount = 0, rain_intensity = 0, snow_intensity = 0, snow_packed = 0, wet_cap = 0, snow_cap = 0, cloud_amount = .8, gameplay = weather.new()}
    weather.update(w)
    return w.gameplay
end
local function sim(spec)
    local s = {k = controller.new({x = 0, y = 0.28, z = 0, yaw = 0}), t = 0, events = {}, road = road_of(spec and spec.road), set = nil, log = {}}
    if spec and spec.tyre then s.set = tyres.new(spec.tyre.compound or "dry"); s.set.condition = spec.tyre.condition end
    function s.step(inp)
        local k = s.k
        k.grip_scale, k.yaw_scale, k.speed_scale, k.traction_scale, k.tyre_brake = nil, nil, nil, nil, nil
        weather.apply(k, s.road)
        if s.set then
            k.grip_scale = (k.grip_scale or 1) * tyres.scale(s.set, s.road)
            local fast, traction, stopping = tyres.pace(s.set, s.road)
            if fast < 1 then k.speed_scale, k.traction_scale = (k.speed_scale or 1) * fast, (k.traction_scale or 1) * traction end
            k.tyre_brake = stopping
        end
        local before = forward_of(k)
        controller.step(k, inp, T, H, env, DT, function(name, data) s.events[#s.events + 1] = {t = s.t, name = name, data = data} end)
        s.t = s.t + DT
        s.last_dv = forward_of(k) - before
    end
    function s.speed(v) s.k.vx, s.k.vz, s.k.speed = 0, v, v end
    return s
end

-- L-01 acceleration in speed windows: full throttle for 1 s from a steady speed. Instantaneous acceleration at the first and the last step of the window.
local function acceleration()
    local prev_a
    for _, v0 in ipairs({0, 5, 10, 15, 20, 23, 24.5}) do
        local s = sim(); s.speed(v0)
        local a_first, a_last
        for n = 1, 60 do
            s.step(input({throttle = 1}))
            if n == 1 then a_first = s.last_dv / DT end
            a_last = s.last_dv / DT
        end
        local formula = T.acceleration * (1 - T.acceleration_falloff * math.min(1, v0 / T.maximum_speed))
        print(string.format("LP L-01 accel_window kart=%s from=%s dv_1s=%s mean_accel=%s accel_first_step=%s accel_last_step=%s formula_at_from=%s speed_end=%s", kart_id, f(v0, 1), f(forward_of(s.k) - v0, 2),
            f(forward_of(s.k) - v0, 2), f(a_first, 2), f(a_last, 2), f(formula, 2), f(forward_of(s.k), 2)))
    end
    -- analog throttle: the acceleration must follow the pedal
    for _, p in ipairs({0.25, 0.5, 0.75, 1}) do
        local s = sim(); s.speed(10)
        s.step(input({throttle = p}))
        print(string.format("LP L-01 analog_throttle kart=%s pedal=%s accel_at_10=%s ratio_to_full=%s", kart_id, f(p, 2), f(s.last_dv / DT, 2), f(s.last_dv / DT / (T.acceleration * (1 - T.acceleration_falloff * 10 / T.maximum_speed)), 3)))
    end
    -- the end of the acceleration: is there a hard edge when the top speed is reached?
    local s = sim()
    local top = T.maximum_speed * H.speed_multiplier
    local before_cap, at_cap
    for n = 1, 60 * 30 do
        s.step(input({throttle = 1}))
        local a = s.last_dv / DT
        if forward_of(s.k) < top - 1e-6 then before_cap = a else at_cap = at_cap or {t = s.t, a = a, v = forward_of(s.k)}; if at_cap then break end end
    end
    print(string.format("LP L-01 top_edge kart=%s top=%s accel_last_step_below_cap=%s first_step_at_cap_t=%s accel_there=%s", kart_id, f(top, 2), f(before_cap or 0, 3), f(at_cap and at_cap.t or -1, 2), f(at_cap and at_cap.a or 0, 3)))
end

-- L-02 braking: full and half brake from 15 and 25 m/s on a dry road, a wet road (0.85) and a heavy-rain road (1.0), with new, worn (0.3) and spent (0) tyres.
local function stop_of(spec, from, pedal)
    local s = sim(spec); s.speed(from)
    local x0, z0, t0 = s.k.x, s.k.z, s.t
    for _ = 1, 60 * 20 do
        s.step(input({brake = pedal}))
        if forward_of(s.k) <= 0.1 then return s.t - t0, math.sqrt((s.k.x - x0) ^ 2 + (s.k.z - z0) ^ 2), s end
    end
end
local function braking()
    local cases = {
        {"dry", nil}, {"wet0.85", {road = {wet = .85}}}, {"rain1.0", {road = {wet = 1}}},
        {"dry+tyre1.0", {tyre = {condition = 1}}}, {"dry+tyre0.3", {tyre = {condition = .3}}}, {"dry+tyre0.0", {tyre = {condition = 0}}}, {"rain1.0+tyre0.3", {road = {wet = 1}, tyre = {condition = .3, compound = "wet"}}},
    }
    for _, c in ipairs(cases) do
        for _, from in ipairs({15, 20, 25}) do
            for _, pedal in ipairs({1, 0.5}) do
                local time, dist, s = stop_of(c[2], from, pedal)
                local k = s and s.k
                print(string.format("LP L-02 braking kart=%s case=%s from=%s pedal=%s time_to_stop=%s distance=%s decel_mean=%s brake_scale=%s", kart_id, c[1], f(from, 1), f(pedal, 1),
                    time and f(time, 2) or "none", dist and f(dist, 1) or "none", time and f(from / time, 2) or "none", f(k and k.brake_scale or 1, 3)))
            end
        end
    end
    -- the same stop as a function of the tyre: does the set change the braking? (brake_scale is the only slot braking reads)
    for _, from in ipairs({20, 25}) do        -- 20 m/s is below the cap of every worn set (so no ease-down), 25 m/s is above the cap of a worn set
        local dry = select(2, stop_of(nil, from, 1))
        for _, c in ipairs({{"tyre1.0", 1}, {"tyre0.85", .85}, {"tyre0.7", .7}, {"tyre0.5", .5}, {"tyre0.3", .3}, {"tyre0.0", 0}}) do
            local spent, set = select(2, stop_of({tyre = {condition = c[2]}}, from, 1))
            print(string.format("LP L-02 tyre_effect kart=%s from=%s tyre=%s dist_no_tyre_model=%s dist_with_set=%s difference=%s tyre_brake=%s", kart_id, f(from, 0), c[1], f(dry, 2), f(spent, 2), f(spent - dry, 3), f(set.k.tyre_brake or 1, 3)))
        end
    end
end

-- L-03 pedal changes: no jump in speed at the switch, and the cases of both pedals at once.
local function transitions()
    local function series(name, v0, plan)
        local s = sim(); s.speed(v0)
        local worst, worst_t, prev = 0, 0, forward_of(s.k)
        local accels = {}
        for n = 1, 60 * 3 do
            s.step(input(plan(n)))
            local v = forward_of(s.k)
            if math.abs(v - prev) > worst then worst, worst_t = math.abs(v - prev), s.t end
            prev = v
            accels[#accels + 1] = s.last_dv / DT
        end
        local max_jerk, jerk_t = 0, 0
        for i = 2, #accels do if math.abs(accels[i] - accels[i - 1]) / DT > max_jerk then max_jerk, jerk_t = math.abs(accels[i] - accels[i - 1]) / DT, i * DT end end
        print(string.format("LP L-03 %s kart=%s from=%s max_speed_step=%s at_t=%s (limit_by_force=%s) max_accel_change_per_s=%s at_t=%s speed_end=%s", name, kart_id, f(v0, 1), f(worst, 3), f(worst_t, 2),
            f(math.max(T.braking_force, T.acceleration) * DT, 3), f(max_jerk, 0), f(jerk_t, 2), f(forward_of(s.k), 2)))
    end
    series("gas_to_brake", 20, function(n) if n <= 60 then return {throttle = 1} else return {brake = 1} end end)
    series("brake_to_gas", 20, function(n) if n <= 60 then return {brake = 1} else return {throttle = 1} end end)
    series("toggle_0.1s", 15, function(n) if math.floor((n - 1) / 6) % 2 == 0 then return {throttle = 1} else return {brake = 1} end end)
    series("both_pedals_from_20", 20, function() return {throttle = 1, brake = 1} end)
    series("both_pedals_from_0", 0, function() return {throttle = 1, brake = 1} end)
    series("gas_full_brake_half_from_20", 20, function() return {throttle = 1, brake = 0.5} end)
    series("lift_off_coast", 20, function(n) if n <= 60 then return {throttle = 1} else return {} end end)
    series("hold_brake_after_stop", 10, function() return {brake = 1} end)
    -- the kart that stands still with both pedals: does the "stuck" timer run? (the AI's recovery reads it)
    local s = sim(); s.speed(0)
    for _ = 1, 60 * 3 do s.step(input({throttle = 1, brake = 1})) end
    print(string.format("LP L-03 both_pedals_stuck_timer kart=%s stuck_after_3s=%s speed=%s forward=%s", kart_id, f(s.k.stuck, 2), f(s.k.speed, 2), f(forward_of(s.k), 2)))
end

-- L-04 landing: the pedals in the air and in the steps after the landing; the speed through the landing step.
local function landing()
    for _, case in ipairs({{"gas", {throttle = 1}}, {"brake", {brake = 1}}, {"coast", {}}, {"gas_then_brake_at_landing", "switch"}}) do
        local s = sim(); s.speed(12)
        s.k.y, s.k.vy, s.k.grounded = 3.0, 0, false
        local landed_n, v_before, v_after, v_series = nil, nil, nil, {}
        for n = 1, 60 * 3 do
            local inp = case[2] == "switch" and (landed_n and input({brake = 1}) or input({throttle = 1})) or input(case[2])
            v_before = forward_of(s.k)
            s.step(inp)
            for _, e in ipairs(s.events) do if e.name == "land" and not landed_n then landed_n = n; v_after = forward_of(s.k); s.landing_v_before = v_before end end
            if landed_n and n <= landed_n + 30 then v_series[#v_series + 1] = forward_of(s.k) end
        end
        local d_land = landed_n and (v_after - s.landing_v_before) or 0
        local expect = case[2] == "switch" and 0 or (case[2].throttle and T.acceleration * (1 - T.acceleration_falloff * 20 / T.maximum_speed) * DT or case[2].brake and -T.braking_force * DT or -T.coast_drag * DT)
        local first_after = v_series[1] and v_series[2] and (v_series[2] - v_series[1]) or 0
        print(string.format("LP L-04 landing kart=%s pedals=%s landed_step=%s speed_before=%s speed_after=%s dv_landing_step=%s dv_expected_for_pedal=%s dv_next_step=%s", kart_id, case[1], landed_n or "none",
            f(s.landing_v_before or 0, 3), f(v_after or 0, 3), f(d_land, 4), f(expect, 4), f(first_after, 4)))
    end
    -- after a ramp jump with the gas held: the speed trace one second before and after the landing
    local s = sim(); s.speed(12)
    s.k.vy, s.k.grounded = 8.0, false
    local trace, landed_t = {}, nil
    for n = 1, 60 * 6 do
        s.step(input({throttle = 1}))
        for _, e in ipairs(s.events) do if e.name == "land" and not landed_t then landed_t = s.t end end
        trace[#trace + 1] = {t = s.t, v = forward_of(s.k), a = s.last_dv / DT}
    end
    local lo, hi = 1e9, -1e9
    for _, r in ipairs(trace) do if landed_t and r.t >= landed_t - 0.05 and r.t <= landed_t + 1 then lo = math.min(lo, r.a); hi = math.max(hi, r.a) end end
    print(string.format("LP L-04 ramp_jump_gas kart=%s landed_t=%s accel_min_around_landing=%s accel_max_around_landing=%s speed_end=%s", kart_id, landed_t and f(landed_t, 2) or "none", f(lo, 3), f(hi, 3), f(trace[#trace].v, 2)))
end

-- L-05 limits: every cap the controller puts on the longitudinal speed, as numbers.
local function limits()
    local top = T.maximum_speed * H.speed_multiplier
    print(string.format("LP L-05 limits kart=%s maximum_speed=%s speed_multiplier=%s top=%s offroad=%s boost_cap=%s reverse=%s acceleration=%s falloff=%s braking_force=%s coast_drag=%s", kart_id, f(T.maximum_speed, 2), f(H.speed_multiplier, 3),
        f(top, 2), f(top * T.off_road_multiplier, 2), f(T.maximum_boost_speed, 1), f(T.reverse_speed, 1), f(T.acceleration, 1), f(T.acceleration_falloff, 2), f(T.braking_force, 1), f(T.coast_drag, 2)))
    -- the top speed reached, per surface (dry / wet / rain) and tyre
    for _, c in ipairs({{"dry", nil}, {"wet0.85", {road = {wet = .85}}}, {"rain1.0", {road = {wet = 1}}}, {"dry+tyre0.3", {tyre = {condition = .3}}}, {"dry+tyre0.0", {tyre = {condition = 0}}}}) do
        local s = sim(c[2])
        local t95
        for _ = 1, 60 * 40 do s.step(input({throttle = 1})); if not t95 and forward_of(s.k) >= 0.95 * top then t95 = s.t end end
        print(string.format("LP L-05 top_by_condition kart=%s case=%s speed_40s=%s traction_scale=%s speed_scale=%s t_to_95pct_of_dry_top=%s", kart_id, c[1], f(forward_of(s.k), 2), f(s.k.traction_scale or 1, 3), f(s.k.speed_scale or 1, 3), t95 and f(t95, 2) or "never"))
    end
    -- boost: the pad adds speed to the cap and acceleration; braking under a boost
    local s = sim(); s.speed(25)
    controller.boost(s.k, 8, 1.0)
    local peak = 0
    for _ = 1, 60 do s.step(input({throttle = 1})); peak = math.max(peak, forward_of(s.k)) end
    local sb = sim(); sb.speed(25); controller.boost(sb.k, 8, 1.0)
    for _ = 1, 30 do sb.step(input({brake = 1})) end
    print(string.format("LP L-05 boost kart=%s peak_speed_1s=%s speed_after_0.5s_brake_under_boost=%s", kart_id, f(peak, 2), f(forward_of(sb.k), 2)))
end

-- L-06 braking above the kart's own top speed (after a boost, onto the grass, with worn rubber, at the pit lane's pace): the controller eases a kart down to its cap at the
-- braking force (the line `if forward > maximum`) and the pedal brakes on top. Current controller against a variant in which the ease-down floor is taken from the speed before the
-- pedal (one expression changed, loaded from the source text; the file on disk is not touched). Since O-20 the file holds the fixed form and the variant is the old one.
-- S5-06 follow-up (O-20): the controller now holds the `b` form; "variant" is then the OLD form (ease-down stacked on the pedal), so the scene shows what the fix changed.
local function variant_controller()
    local file = assert(io.open("game/core/kart/controller.lua", "r")); local src = file:read("a"); file:close()
    local a = "forward = math.max(maximum, math.min(forward,previous_forward) - t.braking_force*dt)"
    local b = "forward = math.max(maximum, math.min(forward, previous_forward - t.braking_force*dt))"
    local from, to = a, b
    local i, j = src:find(from, 1, true)
    if not i then from, to = b, a; i, j = src:find(from, 1, true) end
    if not i then return nil end
    return assert(load(src:sub(1, i - 1) .. to .. src:sub(j + 1), "controller_variant"))()
end
local variant = variant_controller()
local function above_cap(label, setup, plan, which)
    local out = {}
    for _, name in ipairs({"current", "variant"}) do
        local ctl = name == "current" and controller or variant
        local s = sim(); s.k = ctl.new({x = 0, y = 0.28, z = 0, yaw = 0})
        local offroad = setup.offroad
        local e = {surface = function() return offroad and "offroad" or "road" end, ground = function() return ground_y, 0 end}
        setup.init(s)
        local x0, z0, t0 = s.k.x, s.k.z, s.t
        local stop_t, stop_d
        local v_at = {}
        for n = 1, 60 * 12 do
            local inp = plan(n)
            s.k.grip_scale, s.k.yaw_scale, s.k.speed_scale, s.k.traction_scale, s.k.tyre_brake = nil, nil, nil, nil, nil
            weather.apply(s.k, s.road)
            if setup.speed_scale then s.k.speed_scale = setup.speed_scale end
            if setup.tyre then local fast, traction, stopping = tyres.pace(setup.tyre, s.road); s.k.speed_scale, s.k.traction_scale, s.k.tyre_brake = fast, traction, stopping end
            ctl.step(s.k, inp, T, H, e, DT, function() end)
            s.t = s.t + DT
            if n == 30 then v_at.half = forward_of(s.k) end
            if not stop_t and forward_of(s.k) <= (which == "stop" and 0.1 or setup.target or 0.1) then stop_t, stop_d = s.t - t0, math.sqrt((s.k.x - x0) ^ 2 + (s.k.z - z0) ^ 2) end
        end
        out[name] = {stop_t, stop_d, v_at.half}
    end
    print(string.format("LP L-06 above_cap case=%s current_time=%s current_dist=%s current_v_0.5s=%s variant_time=%s variant_dist=%s variant_v_0.5s=%s", label,
        out.current[1] and f(out.current[1], 2) or "none", out.current[2] and f(out.current[2], 1) or "none", f(out.current[3] or 0, 2),
        out.variant[1] and f(out.variant[1], 2) or "none", out.variant[2] and f(out.variant[2], 1) or "none", f(out.variant[3] or 0, 2)))
end
local function above()
    if not variant then print("LP L-06 above_cap variant not available (source line changed)"); return end
    local worn = tyres.new("dry"); worn.condition = 0
    local pedal = function(p) return function() return input(p) end end
    above_cap("offroad_from_25_brake", {offroad = true, init = function(s) s.speed(25) end}, pedal({brake = 1}), "stop")
    above_cap("offroad_from_25_coast", {offroad = true, init = function(s) s.speed(25) end, target = 15.6}, pedal({}), "target")
    above_cap("offroad_from_25_gas", {offroad = true, init = function(s) s.speed(25) end, target = 15.6}, pedal({throttle = 1}), "target")
    above_cap("spent_tyres_from_25_brake", {tyre = worn, init = function(s) s.speed(25) end}, pedal({brake = 1}), "stop")
    above_cap("spent_tyres_from_25_coast", {tyre = worn, init = function(s) s.speed(25) end, target = 20.4}, pedal({}), "target")
    above_cap("pit_pace_16_from_25_brake", {speed_scale = 16 / 25, init = function(s) s.speed(25) end}, pedal({brake = 1}), "stop")
    above_cap("pit_pace_16_from_25_coast", {speed_scale = 16 / 25, init = function(s) s.speed(25) end, target = 16.1}, pedal({}), "target")
    above_cap("after_boost_33_brake", {init = function(s) s.speed(33) end}, pedal({brake = 1}), "stop")
    above_cap("after_boost_33_coast", {init = function(s) s.speed(33) end, target = 25.1}, pedal({}), "target")
    above_cap("dry_from_25_brake", {init = function(s) s.speed(25) end}, pedal({brake = 1}), "stop")
end

-- L-07 after a wall contact (controller.contact, as game/main/runtime.lua applies it): the speed the push leaves, and the acceleration of the steps that follow with the gas held.
local function after_contact()
    for _, c in ipairs({{"glancing_15deg_incidence", math.cos(math.rad(15)), -math.sin(math.rad(15))}, {"oblique_45deg_incidence", math.cos(math.rad(45)), -math.sin(math.rad(45))}, {"head_on", 0, -1}}) do
        local s = sim(); s.speed(20)
        local before = s.k.speed
        controller.contact(s.k, c[2], c[3], 0.05, T)
        s.k.speed = math.sqrt(s.k.vx ^ 2 + s.k.vz ^ 2)
        local after = s.k.speed
        local a_first, v_prev = nil, forward_of(s.k)
        local worst_low = 1e9
        for n = 1, 60 do
            s.step(input({throttle = 1}))
            local a = s.last_dv / DT
            a_first = a_first or a
            if forward_of(s.k) < T.maximum_speed - 1 then worst_low = math.min(worst_low, a) end
        end
        print(string.format("LP L-07 contact kart=%s case=%s speed_before=%s speed_after_push=%s accel_first_step_gas=%s accel_min_during_1s_gas=%s speed_after_1s=%s", kart_id, c[1], f(before, 2), f(after, 2), f(a_first, 2), f(worst_low, 2), f(forward_of(s.k), 2)))
    end
end

acceleration(); braking(); transitions(); landing(); limits(); above(); after_contact()
