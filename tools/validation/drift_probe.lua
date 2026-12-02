-- Sprint 5 S5-08: drift entry, hold and exit of the shared kart controller. Pure Lua, no engine, no random numbers, flat ground, fixed 60 Hz step. Not part of validate
-- (tests/drift_feel.lua is the gate). Run (byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/drift_probe.lua            starter kart
-- It drives game/core/kart/controller.lua with the multipliers the way game/main/runtime.lua sets them for EVERY kart (weather table, tyre set), and records the events the controller emits
-- (drift_start, drift_charge, drift_boost) and the state flanks the other systems derive (k.drifting on / off). It says nothing about the engine, the effects or the sound.
-- Units: s, m, m/s, degrees. Output lines start with DP (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = hash or function(v) return v end
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local weather = require "game.core.weather.gameplay"
local tyres = require "game.core.pit.tyres"
local DT = 1 / 60
local world = catalog.world("metal").config
local profile = definitions.profile({driver = "mika_blaze", kart = "hard_rock_kart"}, tuning, world.handling)
local T, H = profile.tuning, profile.handling
local DEG = 180 / math.pi
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end
local function lateral_of(k) return k.vx * math.cos(k.yaw) - k.vz * math.sin(k.yaw) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end
local function slip_of(k) return k.speed < 1 and 0 or wrap(math.atan2(k.vx, k.vz) - k.yaw) * DEG end      -- + = the path is left of the nose (yaw positive = turning right)

local function road(spec)
    spec = spec or {}
    local w = {road_wetness = spec.wet or 0, snow_amount = spec.snow or 0, snow_packed = spec.packed or 0, rain_intensity = spec.rain or 0, snow_intensity = 0, wet_cap = 0, snow_cap = 0, cloud_amount = .8, gameplay = weather.new()}
    weather.update(w)
    return w.gameplay
end
local function sim(spec)
    spec = spec or {}
    local s = {k = controller.new({x = 0, y = 0.28, z = 0, yaw = 0}), t = 0, g = spec.road or road(), events = {}, flanks = {}, set = nil, offroad = false, air = false}
    if spec.tyre then s.set = tyres.new(spec.tyre.compound or "dry"); s.set.condition = spec.tyre.condition end
    s.env = {surface = function() return s.offroad and "offroad" or "road" end, ground = function() return s.air and -50 or 0, 0 end}
    function s.step(inp)
        local k = s.k
        k.grip_scale, k.yaw_scale = nil, nil
        weather.apply(k, s.g)
        k.tyre_brake = nil
        if s.set then
            k.grip_scale = (k.grip_scale or 1) * tyres.scale(s.set, s.g)
            local fast, traction, stopping = tyres.pace(s.set, s.g)
            if fast < 1 then k.speed_scale, k.traction_scale = (k.speed_scale or 1) * fast, (k.traction_scale or 1) * traction end
            k.tyre_brake = stopping
            local slide, steer = tyres.damage_scales(s.set)
            if slide < 1 then k.slide_scale, k.yaw_scale = (k.slide_scale or 1) * slide, (k.yaw_scale or 1) * steer end
        end
        if s.air then k.grounded = false end
        local i = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false}
        for key, v in pairs(inp) do i[key] = v end
        local was = k.drifting
        controller.step(k, i, T, H, s.env, DT, function(name, data) s.events[#s.events + 1] = {t = s.t, name = name, tier = data and data.tier} end)
        if k.drifting ~= was then s.flanks[#s.flanks + 1] = {t = s.t, on = k.drifting} end
        s.t = s.t + DT
    end
    function s.speed(v) s.k.vx, s.k.vz, s.k.speed = 0, v, v end
    function s.count(name) local n = 0; for _, e in ipairs(s.events) do if e.name == name then n = n + 1 end end; return n end
    return s
end
-- hold the speed with the throttle (a cruise) and apply the steering / drift button of the plan
local function plan_run(s, v, seconds, plan, cruise)
    s.speed(v)
    local trace = {}
    for n = 1, math.floor(seconds * 60) do
        local p = plan(n * DT, n)
        local err = v - forward_of(s.k)
        local i = {steer = p.steer or 0, drift = p.drift or false, throttle = p.throttle, brake = p.brake or 0}
        if i.throttle == nil then i.throttle = cruise == false and 0 or math.max(0, math.min(1, err * .6)) end
        s.step(i)
        trace[n] = {t = n * DT, slip = slip_of(s.k), speed = s.k.speed, lat = lateral_of(s.k), drifting = s.k.drifting, charge = s.k.charge, yaw = s.k.yaw}
    end
    return trace
end

-- DP-01 entry: does the button start a drift, and when. Speed x steer, button pressed with the steer at tick 1. The threshold is 0.18 x drift_steer_scale and the speed must pass drift_min_speed.
local function entry()
    for _, v in ipairs({7, 8.5, 12, 18, 24}) do
        local row = {}
        for _, steer in ipairs({0, 0.15, 0.19, 0.3, 0.6, 1.0}) do
            local s = sim(); local tr = plan_run(s, v, 0.5, function() return {steer = steer, drift = true} end)
            row[#row + 1] = f(steer, 2) .. ":" .. (s.count("drift_start") > 0 and "drift" or "none")
        end
        print(string.format("DP DP-01 entry speed=%s threshold_steer=%s min_speed=%s start_by_steer %s", f(v, 1), f(0.18, 2), f(T.drift_min_speed, 1), table.concat(row, " ")))
    end
end

-- DP-02 development: slip angle, sideways speed and speed over a held drift (steer 0.7, 20 m/s cruise throttle held at full): peak slip, time to a steady slip (within 0.5 deg of the value at 3 s), speed lost.
local function hold()
    for _, v in ipairs({12, 16, 20, 24}) do
        for _, steer in ipairs({0.4, 0.7, 1.0}) do
            local s = sim(); local tr = plan_run(s, v, 3, function() return {steer = steer, drift = true, throttle = 1} end, true)
            local peak, steady = 0, tr[#tr].slip
            local settle
            for _, p in ipairs(tr) do peak = math.max(peak, math.abs(p.slip)) end
            for i = #tr, 1, -1 do if math.abs(tr[i].slip - steady) > .5 then settle = tr[math.min(#tr, i + 1)].t; break end end
            print(string.format("DP DP-02 hold speed0=%s steer=%s peak_slip=%s steady_slip=%s settle_s=%s speed_end=%s turned_deg=%s charge_end=%s tier_events=%d", f(v, 1), f(steer, 1), f(peak, 1), f(steady, 1), f(settle or 0, 2), f(tr[#tr].speed, 2), f(tr[#tr].yaw * DEG, 0), f(tr[#tr].charge, 2), s.count("drift_charge")))
        end
    end
    local s = sim(); local tr = plan_run(s, 20, 3.2, function() return {steer = 0, drift = true, throttle = 1} end, true)
    print(string.format("DP DP-02 straight_hold speed0=20 steer=0 drift button held 3.2 s: drift_start=%d slip=%s charge=%s tier_events=%d (the steering threshold applies only to the start)", s.count("drift_start"), f(tr[#tr].slip, 2), f(tr[#tr].charge, 2), s.count("drift_charge")))
    local s2 = sim(); local tr2 = plan_run(s2, 20, 3.4, function(t) return {steer = t < 3.2 and 0 or 0, drift = t < 3.2, throttle = 1} end, true)
    -- the same straight line: a drift started with the stick (0.3 for 0.1 s) and then centred, button held, then released
    local s3 = sim(); plan_run(s3, 20, 3.4, function(t) return {steer = t < .1 and .3 or 0, drift = t < 3.2, throttle = 1} end, true)
    print(string.format("DP DP-02 straight_charge: stick 0.3 for 0.1 s, then centred, button held 3.2 s, released: drift_boost tiers=%s (a boost from a drift that never turned)", (function() local t = {} for _, e in ipairs(s3.events) do if e.name == "drift_boost" then t[#t + 1] = e.tier end end return #t > 0 and table.concat(t, ",") or "none" end)()))
end

-- DP-03 exit: release after a held drift (steer 0.7, 20 m/s, 1.5 s): time until the slip is under 2 degrees, the slip 0.1 s after the release, speed after 1 s, the boost, and the exit grip window.
local function exit_scenes()
    for _, hold_time in ipairs({0.3, 0.7, 1.0, 1.5, 2.2, 3.0}) do
        local s = sim()
        local tr = plan_run(s, 20, hold_time + 1.6, function(t) return {steer = t < hold_time and .7 or 0, drift = t < hold_time, throttle = 1} end, true)
        local n0 = math.floor(hold_time * 60)
        local slip0 = tr[n0].slip
        local t_clear
        for i = n0 + 1, #tr do if math.abs(tr[i].slip) < 2 then t_clear = tr[i].t - hold_time; break end end
        local tiers = {}
        for _, e in ipairs(s.events) do if e.name == "drift_boost" then tiers[#tiers + 1] = e.tier end end
        print(string.format("DP DP-03 exit hold=%ss slip_at_release=%s slip_0.1s_later=%s time_to_under_2deg=%s speed_at_release=%s speed_1s_later=%s boost_tier=%s charge_at_release=%s", f(hold_time, 1), f(slip0, 1), f(tr[n0 + 6].slip, 1),
            t_clear and f(t_clear, 2) or "never", f(tr[n0].speed, 2), f(tr[math.min(#tr, n0 + 60)].speed, 2), #tiers > 0 and table.concat(tiers, ",") or "none", f(tr[n0].charge, 2)))
    end
    -- counter-steer: during the drift (steer 0.7 right) the stick goes the other way for 0.3 s before the release
    for _, counter in ipairs({0, -0.3, -0.6, -1.0}) do
        local s = sim()
        local tr = plan_run(s, 20, 3.2, function(t) local st = t < 1.5 and .7 or (t < 1.8 and counter or 0); return {steer = st, drift = t < 1.8, throttle = 1} end, true)
        local n0 = math.floor(1.8 * 60)
        local t_clear
        for i = n0 + 1, #tr do if math.abs(tr[i].slip) < 2 then t_clear = tr[i].t - 1.8; break end end
        local peak = 0
        for i = math.floor(1.5 * 60), #tr do peak = math.max(peak, math.abs(tr[i].slip)) end
        print(string.format("DP DP-03 counter_steer stick %s for 0.3 s before the release at 1.8 s: peak_slip=%s slip_at_release=%s time_to_under_2deg_after=%s speed_1s_after=%s", f(counter, 1), f(peak, 1), f(tr[n0].slip, 1), t_clear and f(t_clear, 2) or "never", f(tr[math.min(#tr, n0 + 60)].speed, 2)))
    end
    -- the load change: lift or brake inside the drift (the brake is held until the kart is nearly stopped, as a reverse after that is the brake alone: not part of the drift)
    for _, case in ipairs({{"full throttle", 1, 0}, {"lift", 0, 0}, {"brake 0.5", 0, .5}, {"brake 1.0", 0, 1}}) do
        local s = sim()
        local peak, slip_end = 0, 0
        s.speed(20)
        for n = 1, 150 do
            local t = n * DT
            local err = 20 - forward_of(s.k)
            local i = {steer = .7, drift = true, throttle = t < 1 and math.max(0, math.min(1, err * .6)) or case[2], brake = t < 1 and 0 or case[3]}
            if forward_of(s.k) < 1.5 and t > 1 then i.brake = 0 end
            s.step(i)
            if t >= 1 and forward_of(s.k) > 2 then peak = math.max(peak, math.abs(slip_of(s.k))); slip_end = slip_of(s.k) end
        end
        print(string.format("DP DP-03 load_change after 1 s of drift: %s peak_slip_while_moving=%s speed_after_2.5s=%s drift_ended=%s", case[1], f(peak, 1), f(s.k.speed, 2), tostring(not s.k.drifting)))
    end
end

-- DP-04 abort right after the start: the button is released after 0.05 .. 0.5 s: the boost, the charge, the state, the exit grip.
local function aborts()
    for _, hold_time in ipairs({0.02, 0.05, 0.1, 0.2, 0.4, 0.65, 0.7}) do
        local s = sim()
        local tr = plan_run(s, 18, hold_time + 1, function(t) return {steer = .8, drift = t < hold_time, throttle = 1} end, true)
        local tiers = {}
        for _, e in ipairs(s.events) do if e.name == "drift_boost" then tiers[#tiers + 1] = e.tier end end
        print(string.format("DP DP-04 abort hold=%ss drift_start=%d boost=%s flanks=%d final_slip=%s speed_end=%s still_drifting=%s", f(hold_time, 2), s.count("drift_start"), #tiers > 0 and table.concat(tiers, ",") or "none", #s.flanks, f(tr[#tr].slip, 1), f(tr[#tr].speed, 2), tostring(tr[#tr].drifting)))
    end
end

-- DP-05 wet and worn: the same drift (20 m/s, steer 0.7, 1.5 s) on every road and tyre set, one factor at a time. slip, turn rate, speed, time to straighten after the release, and the largest slip (a spin).
local function conditions()
    local ROADS = {{"dry", {}}, {"wet 0.50", {wet = .5}}, {"wet 0.85", {wet = .85}}, {"rain 1.0 + wet 1.0", {wet = 1, rain = 1}}, {"loose snow 0.75", {snow = .75}}, {"packed snow 0.75", {snow = .75, packed = 1}}, {"slush", {snow = .75, wet = .65}}}
    local SETS = {{"none", nil}, {"fresh dry", {compound = "dry", condition = 1}}, {"half dry", {compound = "dry", condition = .5}}, {"spent dry", {compound = "dry", condition = 0}}, {"fresh wet", {compound = "wet", condition = 1}}}
    for _, r in ipairs(ROADS) do
        for _, ty in ipairs(SETS) do
            local s = sim({road = road(r[2]), tyre = ty[2]})
            local tr = plan_run(s, 20, 3.1, function(t) return {steer = t < 1.5 and .7 or 0, drift = t < 1.5, throttle = 1} end, true)
            local n0 = 90
            local peak, turned = 0, wrap(tr[n0].yaw) * DEG
            for i = 1, #tr do peak = math.max(peak, math.abs(tr[i].slip)) end
            local t_clear
            for i = n0 + 1, #tr do if math.abs(tr[i].slip) < 2 then t_clear = tr[i].t - 1.5; break end end
            local started = s.count("drift_start") > 0
            print(string.format("DP DP-05 conditions road=%q tyre=%q drift_started=%s peak_slip=%s turned_deg_in_1.5s=%s speed_at_release=%s time_to_under_2deg=%s boost=%s", r[1], ty[1], tostring(started), f(peak, 1), f(turned, 0), f(tr[n0].speed, 1), t_clear and f(t_clear, 2) or "never", s.count("drift_boost") > 0 and "yes" or "no"))
        end
    end
    -- the entry threshold scales with the road (k.drift_steer_scale): the stick value that still starts a drift
    for _, r in ipairs(ROADS) do
        local g = road(r[2])
        local first
        for i = 1, 100 do
            local s = sim({road = g}); plan_run(s, 18, 0.3, function() return {steer = i / 100, drift = true} end)
            if s.count("drift_start") > 0 then first = i / 100; break end
        end
        print(string.format("DP DP-05 entry_threshold road=%q smallest_stick_that_starts_a_drift=%s (0.18 x drift_steer_scale %s)", r[1], f(first or -1, 2), f(g.drift_steer or 1, 3)))
    end
end

-- DP-06 flanks: sequences that could duplicate an event. Every scene lists the events and the state flanks.
local function flanks()
    local function report(label, s)
        local starts, charges, boosts, on, off = s.count("drift_start"), s.count("drift_charge"), s.count("drift_boost"), 0, 0
        for _, fl in ipairs(s.flanks) do if fl.on then on = on + 1 else off = off + 1 end end
        print(string.format("DP DP-06 flanks %s drift_start=%d state_on=%d state_off=%d drift_charge=%d drift_boost=%d", label, starts, on, off, charges, boosts))
    end
    -- rapid button toggles at 10 Hz and 30 Hz with the stick held
    for _, hz in ipairs({5, 10, 30}) do
        local s = sim(); plan_run(s, 18, 2, function(_, n) return {steer = .7, drift = (math.floor(n / (60 / hz / 2)) % 2) == 0, throttle = 1} end, true); report("button toggled at " .. hz .. " Hz for 2 s", s)
    end
    -- the speed crosses the minimum while the button is held (a kart braking through 8 m/s)
    local s = sim(); plan_run(s, 14, 2.5, function() return {steer = .7, drift = true, brake = 1, throttle = 0} end, false); report("braking through the minimum speed with the button held", s)
    -- airborne chatter: the grounded flag flips every 3 ticks (bumpy ramp edge) with the button held
    s = sim(); s.speed(18)
    for n = 1, 120 do s.air = (math.floor(n / 3) % 2) == 0; s.step({steer = .7, drift = true, throttle = 1}) end
    report("grounded flag flipping every 3 ticks with the button held", s)
    -- onto the grass and back with the button held
    s = sim(); s.speed(18)
    for n = 1, 150 do s.offroad = n > 40 and n < 80; s.step({steer = .7, drift = true, throttle = 1}) end
    report("off the road for 0.67 s and back with the button held", s)
    -- a single clean drift for reference
    s = sim(); plan_run(s, 18, 2.5, function(t) return {steer = .7, drift = t < 2, throttle = 1} end, true); report("one clean 2 s drift", s)
    -- tier events: each tier once, in order
    local tiers = {}
    for _, e in ipairs(s.events) do if e.name == "drift_charge" then tiers[#tiers + 1] = e.tier end end
    print(string.format("DP DP-06 tiers one clean 2 s drift: drift_charge tiers in order = %s; drift_boost tier = %s", table.concat(tiers, ","), (function() for _, e in ipairs(s.events) do if e.name == "drift_boost" then return tostring(e.tier) end end return "none" end)()))
end

-- DP-07 continuity: the largest per-tick change of the nose turn rate and of the direction of travel around the entry and the exit, against ordinary steering without a drift.
local function continuity()
    local function scene(label, plan)
        local s = sim(); s.speed(20)
        local prev_rate, prev_path, worst_rate, worst_path, worst_vel = nil, nil, 0, 0, 0
        local pvx, pvz
        for n = 1, 240 do
            local p = plan(n * DT)
            local yaw0 = s.k.yaw
            local err = 20 - forward_of(s.k)
            s.step({steer = p.steer, drift = p.drift, throttle = math.max(0, math.min(1, err * .6))})
            local rate = wrap(s.k.yaw - yaw0) / DT
            local path = math.atan2(s.k.vx, s.k.vz)
            if prev_rate and n > 20 then
                worst_rate = math.max(worst_rate, math.abs(rate - prev_rate))
                worst_path = math.max(worst_path, math.abs(wrap(path - prev_path)) / DT)
                worst_vel = math.max(worst_vel, math.sqrt((s.k.vx - pvx) ^ 2 + (s.k.vz - pvz) ^ 2) / DT)
            end
            prev_rate, prev_path, pvx, pvz = rate, path, s.k.vx, s.k.vz
        end
        print(string.format("DP DP-07 continuity %s: max_change_of_nose_rate_per_tick=%s rad/s max_path_turn_rate=%s rad/s max_acceleration=%s m/s^2", label, f(worst_rate, 2), f(worst_path, 2), f(worst_vel, 1)))
    end
    scene("steering only (stick 0 -> 0.7 at 1 s, no drift)", function(t) return {steer = t < 1 and 0 or .7, drift = false} end)
    scene("entry (stick 0.7 and the button at 1 s)", function(t) return {steer = t < 1 and 0 or .7, drift = t >= 1} end)
    scene("exit (drift held 1 s, button released at 2 s, stick centred)", function(t) return {steer = (t >= 1 and t < 2) and .7 or 0, drift = t >= 1 and t < 2} end)
    scene("exit with the stick held (button released at 2 s)", function(t) return {steer = t >= 1 and .7 or 0, drift = t >= 1 and t < 2} end)
end

entry()
hold()
exit_scenes()
aborts()
conditions()
flanks()
continuity()
