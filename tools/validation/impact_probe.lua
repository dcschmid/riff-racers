-- Sprint 5 S5-09: contacts, landings and getting stuck, as the shared kart controller handles them. Pure Lua, no engine, no random numbers, fixed 60 Hz step. Not part of validate
-- (tests/impact_feel.lua is the gate). Run (byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/impact_probe.lua            starter kart
-- A wall is an analytic plane that pushes the kart out the way game/core/kart/body.script does (controller.contact with the residual penetration, every tick the kart overlaps); a kart-kart
-- contact is game/core/race/contact.lua on two karts. The Bullet walls, the real geometry and tunnelling are judged by the engine (tools/validation/collision_probe.py), not here.
-- Units: s, m, m/s, degrees. Output lines start with IP (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = hash or function(v) return v end
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local events = require "game.core.audio.events"
local contacts = require "game.core.race.contact"
local DT = 1 / 60
local DEG = 180 / math.pi
local world = catalog.world("metal").config
local profile = definitions.profile({driver = "mika_blaze", kart = "hard_rock_kart"}, tuning, world.handling)
local T, H = profile.tuning, profile.handling
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end
local function lateral_of(k) return k.vx * math.cos(k.yaw) - k.vz * math.sin(k.yaw) end
local function path_of(k) return math.atan2(k.vx, k.vz) end
local ENV = {surface = function() return "road" end, ground = function() return 0, 0 end}
local function new_kart(x, z, yaw, speed)
    local k = controller.new({x = x, y = 0.28, z = z, yaw = yaw})
    k.vx, k.vz, k.speed = math.sin(yaw) * speed, math.cos(yaw) * speed, speed
    return k
end

-- IP-01 a wall: the plane z = 10 (the kart comes from z < 10, the normal points back at it). Approach angle = the heading against the wall's normal (0 = head on, 90 = parallel).
-- throttle 1 and the stick as given: 0 = straight, +/-1 into / away from the wall. Contact each tick the centre is closer than the kart's radius.
local function wall_run(approach_deg, speed, steer_fn, seconds, throttle)
    local yaw = approach_deg / DEG
    local k = new_kart(0, 10 - T.radius - 6, yaw, speed)
    local first_contact, contact_ticks, max_depth, crossed = nil, 0, 0, false
    local speed_at, path0, nose0 = {}, path_of(k), k.yaw
    local before_speed, max_rate = speed, 0
    for n = 1, math.floor(seconds * 60) do
        local yaw0 = k.yaw
        local steer = steer_fn and steer_fn(n * DT, k) or 0
        local hold = throttle or math.max(0, math.min(1, (speed - forward_of(k)) * .6))
        controller.step(k, {steer = steer, throttle = hold, brake = 0, drift = false, jump = false}, T, H, ENV, DT, function() end)
        max_rate = math.max(max_rate, math.abs(wrap(k.yaw - yaw0)) / DT)
        local depth = k.z - (10 - T.radius)
        if depth > 0 then
            if not first_contact then first_contact = n * DT; before_speed = k.speed; k.contact_t = n * DT end
            contact_ticks = contact_ticks + 1
            max_depth = math.max(max_depth, depth)
            controller.contact(k, 0, -1, depth, T)
        end
        if k.z > 10 then crossed = true end
        if first_contact then
            local since = n * DT - first_contact
            for _, mark in ipairs({0.1, 0.5, 1.0}) do if not speed_at[mark] and since >= mark - 1e-9 then speed_at[mark] = k.speed end end
        end
    end
    return {first = first_contact, before = before_speed, s01 = speed_at[0.1], s05 = speed_at[0.5], s10 = speed_at[1.0], ticks = contact_ticks, depth = max_depth, crossed = crossed,
        path_turn = wrap(path_of(k) - path0) * DEG, nose_turn = wrap(k.yaw - nose0) * DEG, end_speed = k.speed, rate = max_rate, k = k}
end
local function wall_scenes()
    -- graze = the angle between the heading and the wall's surface (90 = head on, 0 = parallel); the heading is held by a speed-keeping throttle, the stick is centred
    for _, graze in ipairs({90, 60, 30, 20, 10, 5}) do
        for _, v in ipairs({5, 10, 15, 25}) do
            local r = wall_run(90 - graze, v, nil, 4)
            if r.first then
                print(string.format("IP IP-01 wall graze=%d speed=%s contact_at=%ss speed_before=%s after_0.1s=%s after_0.5s=%s after_1.0s=%s contact_ticks=%d max_penetration=%s crossed=%s path_turn=%s nose_turn=%s",
                    graze, f(v, 0), f(r.first, 2), f(r.before, 2), f(r.s01 or -1, 2), f(r.s05 or -1, 2), f(r.s10 or -1, 2), r.ticks, f(r.depth, 3), tostring(r.crossed), f(r.path_turn, 1), f(r.nose_turn, 1)))
            else
                print(string.format("IP IP-01 wall graze=%d speed=%s no contact in 4 s", graze, f(v, 0)))
            end
        end
    end
    -- the stick: a 10 degree graze at 25 m/s (the heading is 10 degrees into the wall). Positive steer turns the nose away from this wall (the yaw grows toward the wall's tangent and beyond).
    for _, case in ipairs({{"stick centred", function() return 0 end}, {"stick away for 0.25 s from the first contact, then centred", function(t, k) return (k.contact_t and t - k.contact_t < .25) and 1 or 0 end},
        {"stick away for 0.1 s from the first contact", function(t, k) return (k.contact_t and t - k.contact_t < .1) and 1 or 0 end}, {"stick into the wall", function() return -1 end}}) do
        local r = wall_run(80, 25, case[2], 4)
        print(string.format("IP IP-01 scrape 10 degrees at 25 m/s %s: speed_before=%s after_0.5s=%s after_1.0s=%s end_4s=%s contact_ticks=%d crossed=%s", case[1], f(r.before, 1), f(r.s05 or -1, 1), f(r.s10 or -1, 1), f(r.end_speed, 1), r.ticks, tostring(r.crossed)))
    end
    -- a boost speed head on and at 60 degrees (what the engine probe's --boost trials do)
    for _, case in ipairs({{"head on", 0, 36}, {"60 degrees off the normal", 60, 36}}) do
        local r = wall_run(case[2], case[3], nil, 2)
        print(string.format("IP IP-01 boost speed %s at %d m/s: max_penetration=%s crossed=%s (one tick moves %s m)", case[1], case[3], f(r.depth, 2), tostring(r.crossed), f(case[3] * DT, 2)))
    end
    -- getting out after a head-on stop: the brake alone reverses, the throttle alone does not move a kart that is pressed against the wall
    local out_throttle = wall_run(0, 15, nil, 6, 1)
    local back = new_kart(0, 10 - T.radius - 0.05, 0, 0)
    local got_out
    for n = 1, 60 * 4 do
        controller.step(back, {steer = 0, throttle = 0, brake = 1, drift = false, jump = false}, T, H, ENV, DT, function() end)
        local depth = back.z - (10 - T.radius)
        if depth > 0 then controller.contact(back, 0, -1, depth, T) end
        if not got_out and back.z < 10 - T.radius - 1 then got_out = n * DT end
    end
    print(string.format("IP IP-01 stopped head on: throttle held 6 s -> stuck=%s speed=%s; the brake alone backs the kart 1 m off the wall in %ss", f(out_throttle.k.stuck, 2), f(out_throttle.k.speed, 2), got_out and f(got_out, 2) or "never"))
end

-- IP-02 kart against kart (game/core/race/contact.lua on two karts with the same weight): a parallel graze, a rear bump, a side swipe, a head-on. Per scene: speeds before and after, the heading change,
-- the number of ticks the two overlap, the events emitted (the resolver emits one per kart every overlapping tick), the largest overlap and the time to be clear.
local function pair_run(label, a, b, plan, seconds)
    local session = {karts = {a, b}, race = {drivers = {{}, {}}}, profiles = {{weight = 1}, {weight = 1}}, bus = events.new()}
    local n_events, overlap_ticks, deepest, clear_at = 0, 0, 0, nil
    events.on(session.bus, "significant_collision", function() n_events = n_events + 1 end)
    local sa, sb = a.speed, b.speed
    local yaw_a, yaw_b = a.yaw, b.yaw
    local first
    for n = 1, math.floor(seconds * 60) do
        local ia, ib = plan(n * DT)
        local function drive(k, i, hold)
            local throttle = i.throttle
            if throttle == nil then throttle = math.max(0, math.min(1, (hold - forward_of(k)) * .6)) end
            controller.step(k, {steer = i.steer or 0, throttle = throttle, brake = 0, drift = false, jump = false}, T, H, ENV, DT, function() end)
        end
        drive(a, ia, sa); drive(b, ib, sb)
        local dx, dz = a.x - b.x, a.z - b.z
        local d = math.sqrt(dx * dx + dz * dz)
        if d < T.radius * 2 then
            overlap_ticks = overlap_ticks + 1; first = first or n * DT
            deepest = math.max(deepest, T.radius * 2 - d)
        elseif first and not clear_at then clear_at = n * DT - first end
        contacts.step(session)
    end
    print(string.format("IP IP-02 pair %s: speeds before %s / %s after %s / %s heading change %s / %s deg overlap_ticks=%d events=%d (%s per overlapping tick) max_overlap=%s time_to_clear=%s", label,
        f(sa, 1), f(sb, 1), f(a.speed, 1), f(b.speed, 1), f(wrap(a.yaw - yaw_a) * DEG, 1), f(wrap(b.yaw - yaw_b) * DEG, 1), overlap_ticks, n_events, overlap_ticks > 0 and f(n_events / overlap_ticks, 1) or "-", f(deepest, 3), clear_at and f(clear_at, 2) or "overlap"))
end
local function pairs_scenes()
    -- both facing +z. a is on the left (x = -1.6), b on the right (x = 0); a steers right 0.2 s so the two touch at the sides
    pair_run("side graze (parallel at 20 m/s, 0.25 m lateral overlap)", new_kart(-1.45, 0, 0, 20), new_kart(0, 0, 0, 20), function() return {}, {} end, 1.5)
    pair_run("side swipe (a steers into b for 0.3 s at 20 m/s)", new_kart(-1.9, 0, 0, 20), new_kart(0, 0, 0, 20), function(t) return {steer = t < .3 and 1 or 0}, {} end, 2)
    pair_run("rear bump (a at 25 behind b at 18)", new_kart(0, -6, 0, 25), new_kart(0, 0, 0, 18), function() return {}, {} end, 2)
    pair_run("head-on (a 15 / b -15 facing each other)", new_kart(0, -6, 0, 15), new_kart(0, 6, math.pi, 15), function() return {throttle = 0}, {throttle = 0} end, 2)
    pair_run("two karts spawned on the same spot", new_kart(0, 0, 0, 0), new_kart(0, 0, 0, 0), function() return {throttle = 0}, {throttle = 0} end, 1)
end

-- IP-03 landings: a kart in the air over flat ground, vertical speed and heading given. Before and after: the forward speed, the angle between the nose and the direction of travel, the pitch and roll;
-- how quickly the angle is gone (grip returns), the events (one `land`), and what a stick does on the landing tick.
local function landing(label, vy0, speed, nose_vs_path_deg, steer_after)
    local yaw = nose_vs_path_deg / DEG
    local k = new_kart(0, 0, 0, speed)
    k.yaw = yaw                      -- the nose points off the direction of travel
    k.y, k.vy, k.grounded = 1.5, vy0, false
    local lands, airtime, impact = 0, 0, 0
    local env = {surface = function() return "road" end, ground = function() return 0, 0 end}
    local landed_n
    local before_speed, before_slip, after_speed, slip_after = nil, nil, nil, {}
    local ticks_air = 0
    for n = 1, 240 do
        if not k.grounded and not before_speed then before_speed = k.speed end
        controller.step(k, {steer = (landed_n and steer_after) or 0, throttle = 1, brake = 0, drift = false, jump = false}, T, H, env,
            DT, function(name, data) if name == "land" then lands = lands + 1; airtime = data.airtime; impact = data.impact_speed; landed_n = landed_n or n end end)
        if not landed_n then ticks_air = n end
        if landed_n then
            local slip = wrap(path_of(k) - k.yaw) * DEG
            slip_after[#slip_after + 1] = math.abs(slip)
            if n == landed_n then after_speed = k.speed end
        end
    end
    local t2
    for i, s in ipairs(slip_after) do if s < 2 then t2 = i * DT; break end end
    print(string.format("IP IP-03 landing %s: airtime=%s impact_speed=%s land_events=%d speed_before=%s speed_at_landing=%s slip_at_landing=%s deg slip_2_ticks_later=%s time_to_under_2deg=%s end_grounded=%s pitch_end=%s roll_end=%s", label, f(airtime, 2), f(impact, 2), lands,
        f(before_speed or 0, 2), f(after_speed or 0, 2), f(slip_after[1] or 0, 1), f(slip_after[3] or 0, 1), t2 and f(t2, 2) or "never", tostring(k.grounded), f(k.pitch, 3), f(k.roll, 3)))
    return k
end
local function landings()
    landing("normal (nose with the path, vy 0 start)", 0, 20, 0, 0)
    landing("normal after a ramp jump (vy 7)", 7, 20, 0, 0)
    landing("slanted 20 deg", 0, 20, 20, 0)
    landing("slanted 40 deg", 0, 20, 40, 0)
    landing("slanted 70 deg", 0, 22, 70, 0)
    landing("slanted 40 deg, stick 1 after the landing", 0, 20, 40, 1)
    landing("sideways 90 deg", 0, 22, 90, 0)
    -- the input on the landing tick: the yaw rate of the first grounded tick against the same steer on the ground
    local a = new_kart(0, 0, 0, 20); a.y, a.vy, a.grounded = 1.0, 0, false
    local landed
    for n = 1, 120 do
        local yaw0 = a.yaw
        controller.step(a, {steer = 1, throttle = 1, brake = 0, drift = false, jump = false}, T, H, ENV, DT, function(name) if name == "land" then landed = landed or n end end)
        if landed == n - 1 then
            local g = new_kart(0, 0, 0, a.speed); local y0 = g.yaw
            controller.step(g, {steer = 1, throttle = 1, brake = 0, drift = false, jump = false}, T, H, ENV, DT, function() end)
            print(string.format("IP IP-03 input_on_landing: yaw rate in the first tick after the landing %s rad/s, on the ground %s rad/s (the flight steering is %.0f %% of the ground)", f(wrap(a.yaw - yaw0) / DT, 3), f(wrap(g.yaw - y0) / DT, 3), T.air_steering * 100))
            break
        end
    end
end

-- IP-04 stuck: a kart pressed against a wall with the throttle held: when does the stuck timer reach the recovery limit (tuning.recovery_timeout), and what resets it.
local function stuck()
    local r = wall_run(0, 12, nil, 6, 1)
    print(string.format("IP IP-04 stuck head on, throttle held: stuck_timer_after_6_s=%s (limit %s s: the shared recovery triggers for the AI always and for a human with the assist AUTO RECOVERY)", f(r.k.stuck, 2), f(T.recovery_timeout, 1)))
    local k = new_kart(0, 0, 0, 0)
    for _ = 1, 60 do controller.step(k, {steer = 0, throttle = 1, brake = 0, drift = false, jump = false}, T, H, ENV, DT, function() end) end
    print(string.format("IP IP-04 stuck free standing start: stuck_timer=%s speed=%s (a start is not stuck: the timer needs speed under 2 m/s with the throttle held, and the kart leaves 2 m/s within %s s)", f(k.stuck, 3), f(k.speed, 1), "0.2"))
    k = new_kart(0, 0, 0, 0)
    for _ = 1, 120 do controller.step(k, {steer = 1, throttle = 0, brake = 0, drift = false, jump = false}, T, H, ENV, DT, function() end) end
    print(string.format("IP IP-04 standing with the stick only: yaw=%s deg (nothing turns on the spot, the stuck timer is %s)", f(k.yaw * DEG, 2), f(k.stuck, 2)))
end

wall_scenes()
pairs_scenes()
landings()
stuck()
