-- Sprint 5 S5-04: deterministic driving-feel baseline of the shared kart controller (pure Lua, no engine, no random numbers, flat ground, fixed 60 Hz step).
-- Not part of validate. Run (same command every time, output is byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/gameplay_baseline.lua            all 12 roster karts, world "metal"
--   python3 tools/validation/run_lua.py tools/validation/gameplay_baseline.lua hard_rock_kart   one kart
-- It drives game/core/kart/controller.lua exactly as game/main/runtime.lua does (same tuning merge, same step arguments), on a plane with ground at height 0 and
-- the surface "road". It measures what the controller does with ideal inputs; it says nothing about walls, ramps, traffic, tyres, weather or the AI.
-- Units: seconds, metres, metres per second; angles in radians. Output lines start with GB (one scene, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local DT = 1 / 60

local args = ARGS or {}
local world = catalog.world("metal").config
local env = {surface = function() return "road" end, ground = function() return 0, 0 end}

local function new_kart() local k = controller.new({x = 0, y = 0.28, z = 0, yaw = 0}); return k end
local function profile_of(kart_id) return definitions.profile({driver = "mika_blaze", kart = kart_id}, tuning, world.handling) end
-- One fixed step. `emit` records the controller's events with the time they happened.
local function runner(profile)
    local state = {t = 0, events = {}}
    local k = new_kart()
    state.k = k
    function state.step(input)
        controller.step(k, input, profile.tuning, profile.handling, env, DT, function(name, data)
            state.events[#state.events + 1] = {t = state.t, name = name, tier = data.tier, airtime = data.airtime, impact = data.impact_speed}
        end)
        state.t = state.t + DT
    end
    return state
end
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local IDLE = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false}
local function input(t) local i = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false}; for key, v in pairs(t) do i[key] = v end; return i end

-- G-01 start: full throttle from standstill
local function accel(kart_id, profile)
    local r = runner(profile)
    local marks, order = {}, {10, 15, 20}
    local at = {}
    local d5, d10
    for n = 1, 60 * 30 do
        r.step(input({throttle = 1}))
        for _, m in ipairs(order) do if not at[m] and r.k.speed >= m then at[m] = r.t end end
        if n == 5 * 60 then d5 = math.sqrt(r.k.x ^ 2 + r.k.z ^ 2) end
        if n == 10 * 60 then d10 = math.sqrt(r.k.x ^ 2 + r.k.z ^ 2) end
        if n == 20 * 60 then marks.top20 = r.k.speed end
    end
    local pct95
    local top = profile.tuning.maximum_speed * profile.handling.speed_multiplier
    local r2 = runner(profile)
    for _ = 1, 60 * 60 do
        r2.step(input({throttle = 1}))
        if not pct95 and r2.k.speed >= 0.95 * top then pct95 = r2.t end
    end
    print(string.format("GB G-01 start kart=%s t_to_10=%s t_to_15=%s t_to_20=%s t_to_95pct_top=%s speed_20s=%s top_cap=%s dist_5s=%s dist_10s=%s",
        kart_id, at[10] and f(at[10], 2) or "none", at[15] and f(at[15], 2) or "none", at[20] and f(at[20], 2) or "none", pct95 and f(pct95, 2) or "none",
        f(marks.top20, 2), f(top, 2), f(d5, 1), f(d10, 1)))
    return r.k.speed
end

-- G-02 braking: from the steady top speed (and from 15 m/s) with full brake, straight ahead
local function braking(kart_id, profile)
    for _, from in ipairs({0, 15}) do
        local r = runner(profile)
        for _ = 1, 60 * 30 do r.step(input({throttle = 1})) end
        local v0 = r.k.speed
        if from > 0 then r = runner(profile); r.k.vx, r.k.vz, r.k.speed = 0, from, from; v0 = from end
        local x0, z0, t0 = r.k.x, r.k.z, r.t
        local stop_t, stop_d
        for _ = 1, 60 * 20 do
            r.step(input({brake = 1}))
            local forward = r.k.vx * math.sin(r.k.yaw) + r.k.vz * math.cos(r.k.yaw)      -- the brake input reverses the kart after the stop: the stop is where the forward speed ends
            if forward <= 0.1 then stop_t, stop_d = r.t - t0, math.sqrt((r.k.x - x0) ^ 2 + (r.k.z - z0) ^ 2); break end
        end
        print(string.format("GB G-02 braking kart=%s from=%s time_to_stop=%s distance=%s", kart_id, f(v0, 2), stop_t and f(stop_t, 2) or "none", stop_d and f(stop_d, 1) or "none"))
    end
end

-- G-03 tight corner: full steering lock (no drift button) at 15 / 20 / 25 m/s held by a cruise control; radius = speed / heading change over the last second (the same
-- definition as tests/weather_handling_report.lua, whose dry row is the cross-check: r15 9.3, r20 13.2, r25 17.8 m for the starter kart)
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end
local function corner(kart_id, profile)
    for _, speed in ipairs({15, 20, 25}) do
        local r = runner(profile)
        r.k.vx, r.k.vz, r.k.speed = 0, speed, speed
        local turned, last = 0, r.k.yaw
        for n = 1, 60 * 3 do
            local forward = r.k.vx * math.sin(r.k.yaw) + r.k.vz * math.cos(r.k.yaw)
            local err = speed - forward
            r.step(input({steer = 1, throttle = math.max(0, math.min(1, err * 0.6)), brake = math.max(0, math.min(1, -err * 0.6))}))
            if n == 60 * 2 then turned = 0 end
            turned = turned + math.abs(wrap(r.k.yaw - last)); last = r.k.yaw
        end
        print(string.format("GB G-03 corner kart=%s held_speed=%s speed_end=%s heading_change_last_second=%s radius=%s", kart_id, f(speed, 1), f(r.k.speed, 2), f(turned, 3), f(r.k.speed / math.max(turned, 1e-6), 1)))
    end
end

-- G-04 drift: 20 m/s, drift button + full steer held for 4 s, released; boost and exit recorded
local function drift(kart_id, profile)
    local r = runner(profile)
    r.k.vx, r.k.vz, r.k.speed = 0, 20, 20
    for _ = 1, 60 * 1 do r.step(input({throttle = 1})) end
    local t_start = r.t
    for _ = 1, 60 * 4 do r.step(input({throttle = 1, steer = 1, drift = true})) end
    local speed_end_hold, charge = r.k.speed, r.k.charge
    local t_release = r.t
    for _ = 1, 60 * 2 do r.step(input({throttle = 1})) end
    local parts = {}
    for _, e in ipairs(r.events) do if e.name:sub(1, 5) == "drift" then parts[#parts + 1] = string.format("%s@%s%s", e.name, f(e.t - t_start, 2), e.tier and (":tier" .. e.tier) or "") end end
    print(string.format("GB G-04 drift kart=%s events=%s speed_at_release=%s charge=%s boost_time_left_2s_after=%s speed_2s_after=%s", kart_id, table.concat(parts, ","), f(speed_end_hold, 2), f(charge, 2), f(r.k.boost_time, 2), f(r.k.speed, 2)))
end

-- G-05 jump and landing on flat ground: the hop of the jump button, and a ramp launch with each authored ramp impulse (vy = ramp.impulse as game/main/runtime.lua sets it)
local function flight(kart_id, profile, label, vy, speed)
    local r = runner(profile)
    r.k.vx, r.k.vz, r.k.speed = 0, speed, speed
    local apex, ground_y = r.k.y, r.k.y
    if vy then r.k.vy, r.k.grounded = vy, false end
    local t0 = r.t
    local landed
    for n = 1, 60 * 12 do
        r.step(input({throttle = 1, jump = not vy and n == 1}))
        apex = math.max(apex, r.k.y)
        for _, e in ipairs(r.events) do if e.name == "land" and not landed then landed = e end end
        if landed then break end
    end
    print(string.format("GB G-05 flight kart=%s case=%s launch_speed=%s apex_height=%s airtime=%s impact_vy=%s landed=%s",
        kart_id, label, f(speed, 1), f(apex - ground_y, 2), landed and f(landed.airtime, 2) or "none", landed and f(landed.impact, 2) or "none", tostring(landed ~= nil)))
end

local function ramps(kart_id, profile)
    local seen = {}
    for _, id in ipairs(catalog.track_ids("metal")) do
        local item = catalog.track(id)
        local ok, track = pcall(require, item.runtime_module)
        if ok and type(track) == "table" then
            for _, ramp in ipairs(track.ramps or {}) do
                local key = item.id .. ":" .. tostring(ramp.id)
                if not seen[key] and ramp.impulse then seen[key] = true; flight(kart_id, profile, key .. "(impulse=" .. f(ramp.impulse, 1) .. ")", ramp.impulse, 20) end
            end
        end
    end
end

-- G-06 pit stop: one stop on the synthetic lane of tests/pitstop.lua (240 m straight, bays at 100 and 110 m, speed zone 30..180 m, merge 220 m, exit 236 m): the state and event times
local function pit_stop()
    local pitlane = require "game.core.track.pitlane"
    local manager = require "game.core.pit.manager"
    local events = require "game.core.audio.events"
    local points = {}
    for i = 1, 25 do points[i] = {x = (i - 1) * 10, z = 0, speed = 19, left = 7, right = 7} end
    local track = {points = {}, pitlane = {path_length = 240, entry_node = 35, exit_node = 2, width = 8, points = points,
        markers = {{kind = "entry", s = 0}, {kind = "speed_start", s = 30}, {kind = "speed_end", s = 180}, {kind = "merge", s = 220}, {kind = "exit", s = 236}},
        bays = {{s = 100, lane = {x = 100, z = 0}}, {s = 110, lane = {x = 110, z = 0}}}}}
    for i = 1, 40 do track.points[i] = {x = 0, z = 0, width = 10, yaw = 0, length = 10, speed = 24} end
    pitlane.prepare(track)
    local s = {track = track, pit = manager.session(track), clock = {time = 0}, seed = 7, weather = {gameplay = {dry = true}}, participants = {{type = "ai"}}, ai = {{}},
        karts = {{x = -30, z = 0, speed = 15}}, race = {track = {laps = 5}, drivers = {{laps = 1}}}, bus = events.new()}
    local log, last = {}, nil
    for _, n in ipairs({"pit_release", "tyres_fitted", "pit_stop_done"}) do events.on(s.bus, n, function(d) log[#log + 1] = string.format("%s@%s", n, f(s.clock.time, 2)) end) end
    local function step(x, speed)
        local k = s.karts[1]
        if x then k.x, k.z, k.speed = x, 0, speed end
        manager.step(s, 1, k, 1 / 60); s.clock.time = s.clock.time + 1 / 60
        if k.pit and k.pit.state ~= last then log[#log + 1] = string.format("%s@%s", k.pit.state, f(s.clock.time, 2)); last = k.pit.state end
    end
    manager.request(s, 1, s.karts[1])
    for x = -30, 96 do step(x, 15) end
    for x = 97, 100.4, 1 do step(x, 0.5) end
    for _ = 1, 8 * 60 do step() end
    for x = 101, 221 do step(x, 15) end
    print(string.format("GB G-06 pit_stop lane=synthetic final_state=%s pit_done=%s timeline=%s", s.karts[1].pit.state, tostring(s.ai[1].pit_done), table.concat(log, ",")))
end

local karts = {}
if args[1] then karts[1] = args[1] else
    local seen = {}
    for _, e in ipairs(definitions.data.race_entries) do if not seen[e.kart] then seen[e.kart] = true; karts[#karts + 1] = e.kart end end
end
print(string.format("GB header step_hz=60 world=metal karts=%d tuning.maximum_speed=%s lateral_grip=%s drift_grip=%s jump_impulse=%s", #karts, tuning.maximum_speed, tuning.lateral_grip, tuning.drift_grip, tuning.jump_impulse))
for index, kart_id in ipairs(karts) do
    local profile = profile_of(kart_id)
    accel(kart_id, profile); braking(kart_id, profile); corner(kart_id, profile); drift(kart_id, profile)
    flight(kart_id, profile, "hop(jump button)", nil, 20)
    if index == 1 then ramps(kart_id, profile) end        -- the ramp impulses are authored per track, not per kart: listed once, for the first kart
end
pit_stop()
