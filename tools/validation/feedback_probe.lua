-- Sprint 5 S5-10: the visual reaction of the kart (weight transfer, lean, landing pitch), the chase camera, and what ONE physical event asks of every consumer (audio, effects, scoring, damage).
-- Pure Lua, no engine, no random numbers, fixed 60 Hz. Not part of validate (tests/feedback_sync.lua is the gate). Run (byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/feedback_probe.lua
-- The engine calls (vmath, go, msg, factory, model, sound, physics) are recorded stubs; the kart, the race runtime, the view, the camera and every listener are the real modules.
-- Units: s, m, m/s, degrees. Output lines start with FB (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = function(s) return s end
package.loaded["game.render.quality"] = {current = function() return {sparks = 1, smoke = 1, particles = 1, fire = 1, rain = 1} end}
local DEG = 180 / math.pi
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
-- ---- stubs ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local V = {}
V.__index = V
local function vec(x, y, z) return setmetatable({x = x or 0, y = y or 0, z = z or 0}, V) end
V.__add = function(a, b) return vec(a.x + b.x, a.y + b.y, a.z + b.z) end
V.__sub = function(a, b) return vec(a.x - b.x, a.y - b.y, a.z - b.z) end
V.__mul = function(a, b)
    if type(a) == "number" then return vec(a * b.x, a * b.y, a * b.z) end
    if type(b) == "number" then return vec(a.x * b, a.y * b, a.z * b) end
    return vec(a.x * b.x, a.y * b.y, a.z * b.z)
end
local camera_calls = {pos = nil, fov = nil}
vmath = {
    vector3 = function(x, y, z) return vec(x, y, z) end, vector4 = function(x, y, z, w) return {x = x, y = y, z = z, w = w} end,
    length = function(v) return math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z) end,
    lerp = function(t, a, b) return a + (b - a) * t end,
    matrix4_look_at = function() return {} end, inv = function(m) return m end, quat_matrix4 = function() return {} end,
    rad = math.rad,
}
local Q = {__mul = function() return setmetatable({}, getmetatable(vmath.quat_rotation_x(0))) end}
vmath.quat_rotation_x = function() return setmetatable({x = 0, y = 0, z = 0, w = 1}, Q) end
vmath.quat_rotation_y = vmath.quat_rotation_x
vmath.quat_rotation_z = vmath.quat_rotation_x
vmath.quat = function() return {x = 0, y = 0, z = 0, w = 1} end
msg = {url = function(_, id, c) return tostring(id) .. "#" .. tostring(c) end, post = function() end}
factory = {create = function() return "go" end}
model = {play_anim = function() end, get_go = function() return "bone" end}
physics = {raycast = function() return nil end}
go = {get_rotation = function() return {x = 0, y = 0, z = 0, w = 1} end,
    PLAYBACK_LOOP_FORWARD = "loop", PLAYBACK_ONCE_FORWARD = "once", set_parent = function() end, set_scale = function() end, set_rotation = function() end,
    set_position = function(p) camera_calls.pos = p end,
    set = function(url, property, value) if property == "fov" then camera_calls.fov = value end end,
}
local started = 0
sound = {set_group_gain = function() end, pause = function() end, play = function() started = started + 1; return started end, stop = function() end, set_gain = function() end, set_pan = function() end}

local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local util = require "game.core.math"
local chase = require "game.core.camera.chase"
local view = require "game.core.racers.view"
local definitions = require "game.core.racers.definitions"
local events = require "game.core.audio.events"
local DT = 1 / 60
local WORLD = {grip_multiplier = 1, speed_multiplier = 1}
local FLAT = {surface = function() return "road" end, ground = function() return 0, 0 end}
local function new_kart(x, z, yaw, speed)
    local k = controller.new({x = x, y = 0.28, z = z, yaw = yaw})
    k.vx, k.vz, k.speed = math.sin(yaw) * speed, math.cos(yaw) * speed, speed
    return k
end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end

-- FB-01 the weight transfer of the body (game/core/racers/view.lua): braking, then a steady speed, then full throttle, then a steady speed, through the REAL controller. The pitch the view adds is cosmetic
-- (the caller adds it to the controller's own pitch; physics and camera never read it). Peak dive, peak squat, the time to settle after each, a swing past the limit.
local function weight_transfer()
    local session = {race = {paused = false, drivers = {{finished = false, position = 1}}}, karts = {}, bus = events.new()}
    local k = new_kart(0, 0, 0, 25)
    session.karts[1] = k
    local pv = view.new({1, 1, 1, 1}, {definitions.data.entries[1]}, 1)
    local trace = {}
    local hold_speed
    for n = 1, 60 * 12 do
        local t = n * DT
        local input = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false}
        if t < 1 then input.throttle = math.max(0, math.min(1, (25 - forward_of(k)) * .6))
        elseif t < 1.5 then input.brake = 1
        elseif t < 5 then hold_speed = hold_speed or forward_of(k); input.throttle = math.max(0, math.min(1, (hold_speed - forward_of(k)) * .6))
        elseif t < 6.5 then input.throttle = 1
        else hold_speed = (t < 6.55) and forward_of(k) or hold_speed; input.throttle = math.max(0, math.min(1, (hold_speed - forward_of(k)) * .6)) end
        controller.step(k, input, tuning, WORLD, FLAT, DT, function() end)
        k.visual_steer = 0
        view.step(pv, session, DT)
        trace[n] = {t = t, pitch = view.pitch(pv, 1), speed = k.speed}
    end
    local dive, squat, t_dive, past = 0, 0, 0, 0
    for _, p in ipairs(trace) do
        if p.pitch > dive then dive, t_dive = p.pitch, p.t end
        if -p.pitch > squat then squat = -p.pitch end
        past = math.max(past, math.abs(p.pitch) - view.PITCH_GAIN)
    end
    local function settle(from, to)
        local last_big = from
        for _, p in ipairs(trace) do if p.t >= from and p.t < to and math.abs(p.pitch) > .003 then last_big = p.t end end
        return last_big - from
    end
    print(string.format("FB FB-01 weight_transfer brake 0.5 s from 25 m/s: peak_dive=%s deg at %ss (limit %s deg); full throttle 1.5 s: peak_squat=%s deg; swing_past_the_limit=%s deg", f(dive * DEG, 2), f(t_dive, 2), f(view.PITCH_GAIN * DEG, 2), f(squat * DEG, 2), f(math.max(0, past) * DEG, 3)))
    print(string.format("FB FB-01 weight_transfer time_to_settle (|pitch| under 0.17 deg, the kart holding a steady speed): after the brake ends at 1.5 s = %ss; after the throttle phase ends at 6.5 s = %ss; pitch_at_the_end=%s deg; response PITCH_RESPONSE=%s ACCEL_RESPONSE=%s (first order filters)", f(settle(1.5, 5), 2), f(settle(6.5, 12), 2), f(trace[#trace].pitch * DEG, 4), view.PITCH_RESPONSE, view.ACCEL_RESPONSE))
    view.reset(pv)
    print(string.format("FB FB-01 weight_transfer after view.reset pitch=%s", f(view.pitch(pv, 1), 4)))
end

-- FB-02 body lean and landing pitch (the controller's own cosmetic fields `roll` and `pitch`, controller.lua:140-144): the roll for the stick and the drift, the pitch in the air from the vertical speed
-- and back on the ground; the time to be level again after a landing; and the height the model drops at the touch-down (the kart is set on its ride height at once: there is no spring).
local function body()
    local k = new_kart(0, 0, 0, 20)
    for _ = 1, 90 do controller.step(k, {steer = 1, throttle = 1, brake = 0, drift = false, jump = false}, tuning, WORLD, FLAT, DT, function() end) end
    local roll_steer = k.roll
    k = new_kart(0, 0, 0, 20)
    for _ = 1, 90 do controller.step(k, {steer = 1, throttle = 1, brake = 0, drift = true, jump = false}, tuning, WORLD, FLAT, DT, function() end) end
    print(string.format("FB FB-02 roll stick 1 full lock: %s deg; in a drift: %s deg (limits: 0.06 rad = %s deg, 0.13 rad = %s deg)", f(roll_steer * DEG, 2), f(k.roll * DEG, 2), f(.06 * DEG, 2), f(.13 * DEG, 2)))
    for _, case in ipairs({{"small hop", 2.5, 0}, {"ramp jump", 0, 7}, {"drop from 3 m", 3, 0}}) do
        local kk = new_kart(0, 0, 0, 22)
        kk.y, kk.vy, kk.grounded = case[2] + .5, case[3], false
        local peak_air, land_pitch, t_land, y_before, y_after, level_at
        for n = 1, 60 * 3 do
            local was = kk.grounded
            local y0 = kk.y
            controller.step(kk, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}, tuning, WORLD, FLAT, DT, function() end)
            if not kk.grounded then peak_air = math.max(peak_air or 0, math.abs(kk.pitch)) end
            if kk.grounded and not was and not t_land then t_land = n * DT; land_pitch = kk.pitch; y_before, y_after = y0, kk.y end
            if t_land and not level_at and math.abs(kk.pitch) < .003 then level_at = n * DT - t_land end
        end
        print(string.format("FB FB-02 landing %s: pitch_in_the_air_peak=%s deg pitch_on_the_landing_tick=%s deg time_to_level_again=%ss drop_on_the_landing_tick=%s m (the kart snaps to its ride height) pitch_end=%s roll_end=%s",
            case[1], f((peak_air or 0) * DEG, 2), f((land_pitch or 0) * DEG, 2), level_at and f(level_at, 2) or "never", f((y_before or 0) - (y_after or 0), 2), f(kk.pitch, 4), f(kk.roll, 4)))
    end
end

-- FB-02b the landing spring of the model (game/core/racers/view.lua `landing_spring`, S5-10): the offset the view adds to the model's height after a landing, through the real controller.
local function landing_spring()
    local comfort = require "game.core.environment.comfort"
    for _, case in ipairs({{"small hop", 0, 1.6}, {"ramp jump", 7, .5}, {"drop from 3 m", 0, 3.5}}) do
        for _, reduced in ipairs({false, true}) do
            comfort.override(reduced and {motion = true} or nil)
            local sess = {race = {paused = false, drivers = {{finished = false, position = 1}}}, karts = {}, bus = events.new()}
            local kk = new_kart(0, 0, 0, 22)
            kk.y, kk.vy, kk.grounded = case[3], case[2], false
            sess.karts[1] = kk
            local lv = view.new({1, 1, 1, 1}, {definitions.data.entries[1]}, 1)
            local peak, low, landed, settled, drop = 0, 0, nil, nil, 0
            for n = 1, 180 do
                local y0, was = kk.y, kk.grounded
                controller.step(kk, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}, tuning, WORLD, FLAT, DT, function() end)
                kk.visual_steer = 0
                view.step(lv, sess, DT)
                local lift = view.lift(lv, 1)
                if kk.grounded and not was and not landed then landed = n; drop = y0 - kk.y end
                peak, low = math.max(peak, lift), math.min(low, lift)
                if landed and not settled and n > landed + 3 and math.abs(lift) < .002 then settled = (n - landed) * DT end
            end
            print(string.format("FB FB-02b landing_spring %s%s: snap_of_the_controller=%s m model_offset_peak=%s m compression_below_ride_height=%s m level_within=%ss", case[1], reduced and " (REDUCED MOTION)" or "", f(drop, 2), f(peak, 3), f(low, 3), settled and f(settled, 2) or "-"))
            comfort.override(nil)
        end
    end
end

-- FB-03 the chase camera (game/core/camera/chase.lua) with a stub of the engine's vectors: the kart is driven through the scenes the camera has to follow. Per scene: the largest camera speed
-- relative to the kart, the largest sideways offset, the largest camera acceleration, the largest change of the field of view per second.
local overlay = require "game.core.overlay"
local catalog = require "game.content.catalog"
local entry = catalog.track("iron_chorus")
local CAMERA = overlay.apply(catalog.world(entry.world_id).config, entry.overlay).camera      -- the camera config of the race (world data + the track's overlay: snap_distance 25)
local function camera_scene(label, drive, config)
    local k = new_kart(0, 0, 0, 20)
    local state = chase.new()
    local prev, prev_rel, prev_vel, prev_fov
    local worst_rel, worst_acc, worst_side, worst_fov, worst_world = 0, 0, 0, 0, 0
    for n = 1, 60 * 8 do
        local before_x, before_z = k.x, k.z
        drive(k, n * DT)
        chase.step(state, k, DT, config or CAMERA)
        local p = camera_calls.pos
        -- the camera position in the kart's own frame (forward, sideways, up): a steady follow distance is a constant, only a change of it is motion of the camera against the kart
        local dx, dz = p.x - k.x, p.z - k.z
        local rel = {x = dx * math.sin(k.yaw) + dz * math.cos(k.yaw), y = p.y - k.y, z = dx * math.cos(k.yaw) - dz * math.sin(k.yaw)}
        if n * DT < 3 then prev, prev_rel, prev_fov, prev_vel = p, rel, camera_calls.fov, nil
        else
            local v = {x = (p.x - prev.x) / DT, y = (p.y - prev.y) / DT, z = (p.z - prev.z) / DT}
            worst_rel = math.max(worst_rel, math.sqrt(((rel.x - prev_rel.x) / DT) ^ 2 + ((rel.y - prev_rel.y) / DT) ^ 2 + ((rel.z - prev_rel.z) / DT) ^ 2))
            if prev_vel then worst_acc = math.max(worst_acc, math.sqrt((v.x - prev_vel.x) ^ 2 + (v.y - prev_vel.y) ^ 2 + (v.z - prev_vel.z) ^ 2) / DT) end
            worst_world = math.max(worst_world, math.sqrt(v.x ^ 2 + v.z ^ 2) - 0)
            prev_vel = v
            worst_side = math.max(worst_side, math.abs(rel.z))
            worst_fov = math.max(worst_fov, math.abs(camera_calls.fov - prev_fov) / DT * DEG)
            prev, prev_rel, prev_fov = p, rel, camera_calls.fov
        end
    end
    print(string.format("FB FB-03 camera %s: max_motion_against_the_kart=%s m/s (in the kart's frame) max_world_acceleration=%s m/s^2 max_sideways_offset=%s m max_fov_change=%s deg/s", label, f(worst_rel, 2), f(worst_acc, 1), f(worst_side, 2), f(worst_fov, 2)))
end
local function cameras()
    local function plan(fn) return function(k, t) fn(k, t) end end
    local function step(k, input) controller.step(k, input, tuning, WORLD, FLAT, DT, function() end) end
    camera_scene("cruise 20 m/s straight", plan(function(k) step(k, {steer = 0, throttle = math.max(0, math.min(1, (20 - forward_of(k)) * .6)), brake = 0, drift = false, jump = false}) end))
    camera_scene("full brake from 20 m/s at 3 s", plan(function(k, t) step(k, {steer = 0, throttle = t < 3 and math.max(0, math.min(1, (20 - forward_of(k)) * .6)) or 0, brake = t >= 3 and 1 or 0, drift = false, jump = false}) end))
    camera_scene("drift 3 s .. 6 s (stick 0.7)", plan(function(k, t) step(k, {steer = (t >= 3 and t < 6) and .7 or 0, throttle = 1, brake = 0, drift = t >= 3 and t < 6, jump = false}) end))
    camera_scene("left-right at 20 m/s every 0.5 s from 3 s", plan(function(k, t) step(k, {steer = t < 3 and 0 or (math.floor(t / .5) % 2 == 0) and 1 or -1, throttle = math.max(0, math.min(1, (20 - forward_of(k)) * .6)), brake = 0, drift = false, jump = false}) end))
    camera_scene("a jump at 3 s", plan(function(k, t) step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = t > 3 and t < 3.03}) end))
    camera_scene("a wall stop at 3 s (speed to 0 in one tick)", plan(function(k, t) if t >= 3 and t < 3.02 then k.vx, k.vz, k.speed = 0, 0, 0 end step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}) end))
    camera_scene("a respawn teleport 40 m back at 3 s", plan(function(k, t) if t >= 3 and t < 3.02 then controller.reset(k, {x = k.x, z = k.z - 40, yaw = 0}) end step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}) end))
    camera_scene("boost (to 36 m/s) at 3 s", plan(function(k, t) if t >= 3 and t < 3.02 then controller.boost(k, 11, 1.65) end step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}) end))
end

-- the SPEED CAMERA setting (gameplay.speed_effects OFF / LOW / FULL) scales the field-of-view expansion only; the tracking, the lag and the cut after a respawn are the same
local function speed_camera()
    local prefs = require "game.core.preferences.runtime"
    for _, mode in ipairs({"FULL", "LOW", "OFF"}) do
        prefs.use({preferences = {gameplay = {speed_effects = mode}}})
        local function boost_run(k, t)
            if t >= 3 and t < 3.02 then controller.boost(k, 11, 1.65) end
            controller.step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}, tuning, WORLD, FLAT, DT, function() end)
        end
        local k = new_kart(0, 0, 0, 20)
        local state = chase.new()
        local lo, hi = 1e9, -1e9
        for n = 1, 60 * 8 do
            boost_run(k, n * DT)
            chase.step(state, k, DT, CAMERA)
            lo, hi = math.min(lo, camera_calls.fov), math.max(hi, camera_calls.fov)
        end
        print(string.format("FB FB-03 speed_camera %s: field of view over a boost run %s .. %s deg (range %s deg); the camera position tracking is the same in every mode", mode, f(lo * DEG, 2), f(hi * DEG, 2), f((hi - lo) * DEG, 2)))
    end
    prefs.use({preferences = {gameplay = {speed_effects = "FULL"}}})
    local comfort = require "game.core.environment.comfort"
    comfort.override({motion = true})
    local k = new_kart(0, 0, 0, 20)
    local state = chase.new()
    local lo, hi = 1e9, -1e9
    for n = 1, 60 * 8 do
        if n == 180 then controller.boost(k, 11, 1.65) end
        controller.step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}, tuning, WORLD, FLAT, DT, function() end)
        chase.step(state, k, DT, CAMERA)
        lo, hi = math.min(lo, camera_calls.fov), math.max(hi, camera_calls.fov)
    end
    comfort.override(nil)
    print(string.format("FB FB-03 speed_camera FULL under REDUCED MOTION: field of view over a boost run %s .. %s deg (range %s deg: the same as LOW)", f(lo * DEG, 2), f(hi * DEG, 2), f((hi - lo) * DEG, 2)))
    prefs.use(nil)
end

-- FB-04 what ONE physical event asks of every consumer. A real race session (Iron Chorus, one human racer on the line, the field parked), the real listeners bound as the race binds them: the audio of the
-- player (game/core/audio/feedback.lua), the contact and take-off/landing effects (game/core/feedback/hits.lua, jumps.lua), counted per scene. The audio service records every cue it is asked for.
local audio = require "game.core.audio.service"
local feedback = require "game.core.audio.feedback"
local hits = require "game.core.feedback.hits"
local jumps = require "game.core.feedback.jumps"
local runtime = require "game.main.runtime"
local manager = require "game.core.race.manager"
local harness = require "tests.lap_harness"
local plays = {}
local original_play = audio.play_sfx
audio.play_sfx = function(sound, options) plays[#plays + 1] = {sound = sound, owner = options and options.owner} return original_play(sound, options) end
local function scene(label, seconds, plan, setup)
    plays = {}
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local track = entry.runtime
    local session = runtime.new(world, track, harness.environment(track), {difficulty = "headliner", seed = 731, humans = {{player_slot = 1}}})
    for i = 2, #session.karts do session.race.drivers[i].finished = true; session.karts[i].x = 2000 + i * 20; session.karts[i].z = 2000 end
    manager.start(session.race)
    local counts = {}
    local function count(name) events.on(session.bus, name, function(d) if d.driver_id == 1 then counts[name] = (counts[name] or 0) + 1 end end) end
    for _, name in ipairs({"jump", "land", "jump_landing", "drift_start", "drift_charge", "drift_boost", "wall_contact", "significant_collision", "recovery"}) do count(name) end
    events.on(session.bus, "recovery", function(d) if d.driver_id == 1 and os.getenv("FB_DEBUG") then print("  recovery reason=" .. tostring(d.reason) .. " speed=" .. tostring(d.speed)) end end)
    local tyre_visual = require "game.core.racers.tyres"
    session.tyres = {}
    for i = 1, #session.karts do session.tyres[i] = tyre_visual.new(); session.tyres[i].material = "asphalt" end      -- what the engine view keeps per racer (the puffs go into it)
    local fx = {requests = {}}
    local hs = hits.bind(session, function(request) fx.requests[#fx.requests + 1] = request.kind or request.cue or "?" end)
    local js = jumps.bind(session)
    jumps.attach(js, hs)
    local audio_state = feedback.bind(session, 1)
    local idle = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false, recover = false}
    for _ = 1, 60 * 4 do runtime.step(session, idle, DT, false) end            -- the countdown
    local k = session.karts[1]
    if setup then setup(session, k) end
    plays = {}
    local cpu, worst, total_ticks = 0, 0, 0
    local denied0 = audio.voices.denied.category_full + audio.voices.denied.same_sound
    audio.voices.peak_by_category.sfx = audio.voices.count("sfx")
    for n = 1, math.floor(seconds * 60) do
        local controls = plan(n * DT, k, session)
        local c0 = os.clock()
        runtime.step(session, controls, DT, false)
        feedback.step(audio_state, session, DT, nil)
        local used = os.clock() - c0
        cpu = cpu + used; worst = math.max(worst, used); total_ticks = total_ticks + 1
    end
    local by = {}
    for _, p in ipairs(plays) do if p.sound ~= "go" then by[p.sound] = (by[p.sound] or 0) + 1 end end      -- `go` is the start horn the feedback plays when it first sees the green phase
    local keys = {}
    for name in pairs(by) do keys[#keys + 1] = name end
    table.sort(keys)
    local list = {}
    for _, name in ipairs(keys) do list[#list + 1] = name .. "=" .. by[name] end
    local ev = {}
    for _, name in ipairs({"jump", "land", "jump_landing", "drift_start", "drift_charge", "drift_boost", "wall_contact", "significant_collision", "recovery"}) do if counts[name] then ev[#ev + 1] = name .. "=" .. counts[name] end end
    local kinds = {}
    for _, kind in ipairs(fx.requests) do kinds[kind] = (kinds[kind] or 0) + 1 end
    local klist = {}
    for kind, n in pairs(kinds) do klist[#klist + 1] = kind .. "=" .. n end
    table.sort(klist)
    local denied = audio.voices.denied.category_full + audio.voices.denied.same_sound
    print(string.format("FB FB-04 %s: events {%s} audio cues {%s} spark requests {%s} jump puffs=%d voices_sfx_peak=%d starts_refused=%d race_step_cpu_mean=%sms worst_tick=%sms", label, table.concat(ev, " "), table.concat(list, " "), table.concat(klist, " "), js.requests or 0, audio.voices.peak_by_category.sfx, denied - denied0, f(cpu / total_ticks * 1000, 2), f(worst * 1000, 2)))
    return session, counts, by, fx
end
local function runup(k, v) return math.max(0, math.min(1, (v - (k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw))) * .6)) end
local function events_probe()
    local function place(session, k, speed)
        local p = entry.runtime.points[2]
        k.x, k.z, k.y, k.yaw = p.x, p.z, .28, p.yaw
        k.vx, k.vz, k.speed = math.sin(p.yaw) * speed, math.cos(p.yaw) * speed, speed
        session.race.drivers[1].node = 2
    end
    scene("a jump at 22 m/s on the road", 3, function(t, k) return {steer = 0, throttle = runup(k, 22), brake = 0, drift = false, jump = t > .5 and t < .52, recover = false} end, function(s, k) place(s, k, 22) end)
    scene("a drift held 2.2 s and released", 5, function(t, k) return {steer = (t > .3 and t < .4) and .25 or 0, throttle = runup(k, 22), brake = 0, drift = t > .3 and t < 2.5, jump = false, recover = false} end, function(s, k) place(s, k, 22) end)
    for _, hz in ipairs({5, 10, 30}) do
        scene("the drift button toggled at " .. hz .. " Hz for 2 s", 3, function(t, k, s) local on = t < 2 and (math.floor(t * hz * 2) % 2 == 0) return {steer = on and .25 or 0, throttle = runup(k, 22), brake = 0, drift = on, jump = false, recover = false} end, function(s, k) place(s, k, 22) end)
    end
    scene("full brake from 22 m/s, then full throttle", 5, function(t, k) return {steer = 0, throttle = t > 2 and 1 or 0, brake = (t > .3 and t < 2) and 1 or 0, drift = false, jump = false, recover = false} end, function(s, k) place(s, k, 22) end)
    -- a wall hit: the payload of game/core/kart/body.script, three contact messages in the frame of the impact and two a frame for a scrape of 1 s afterwards
    scene("one wall impact (3 contact messages in a frame) and a scrape of 1 s (2 per frame)", 3, function(t, k, s)
        local function contact(speed, tangent) events.emit(s.bus, "wall_contact", {driver_id = 1, kind = "barrier", contact_id = "wall", impact_speed = speed, tangent_speed = tangent, px = k.x, py = k.y, pz = k.z, nx = 1, nz = 0}) end
        local n = math.floor(t * 60 + .5)
        if n == 30 then for _ = 1, 3 do contact(12, 6) end
            events.emit(s.bus, "significant_collision", {driver_id = 1, kind = "barrier", impact_speed = 12, severity = 12, px = k.x, py = k.y, pz = k.z, nx = 1, nz = 0}) end
        if n > 30 and n <= 90 then contact(0, 9); contact(0, 9) end
        return {steer = 0, throttle = 0, brake = 0, drift = false, jump = false, recover = false}
    end, function(s, k) place(s, k, 0) end)
    -- a kart contact: the AI kart 2 is put on the human's kart; the race's own resolver (game/core/race/contact.lua) runs
    scene("a kart contact of two racers (the resolver emits one event per kart and overlapping tick)", 2, function(t, k, s)
        local o = s.karts[2]
        if math.floor(t * 60 + .5) == 20 then s.race.drivers[2].finished = false; o.x, o.z, o.y = k.x + 1.2, k.z + 0.3, k.y; o.vx, o.vz, o.speed = -12, 0, 12 end
        return {steer = 0, throttle = 0, brake = 0, drift = false, jump = false, recover = false}
    end, function(s, k) place(s, k, 0) end)
end

weight_transfer()
body()
landing_spring()
cameras()
speed_camera()
events_probe()
