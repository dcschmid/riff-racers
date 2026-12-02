-- Sprint 5 S5-12: tyre damage (game/core/pit/damage.lua, data foundation/pitstop.json `damage`). Pure Lua, no engine, no random numbers. Not part of validate (tests/damage_causes.lua is the gate). Run:
--   python3 tools/validation/run_lua.py tools/validation/damage_probe.lua [quick]       "quick" leaves out the field races
-- Per scene: the formulas of every cause, the damage of a clean field race against the events that caused it (an orphan is a damage without an origin), the quiet gap (cooldown) between two damages,
-- what a damaged set does to the kart, and the repair by a change of set. Units: s, m, m/s, degrees. Output lines start with DM (one scene each).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = function(s) return s end
local QUICK = (ARGS or {})[1] == "quick"
local events = require "game.core.audio.events"
local damage = require "game.core.pit.damage"
local tyres = require "game.core.pit.tyres"
local weather = require "game.core.weather.gameplay"
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local field = require "tests.weather_field"
local harness = require "tests.lap_harness"
local data = require "game.content.foundation.pitstop"
local D = data.damage
local DT = 1 / 60
local DEG = 180 / math.pi
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end

-- DM-01 the causes and their formulas (all from the data; no die is rolled anywhere).
local function formulas()
    print(string.format("DM DM-01 causes collision(min %s full %s gain %s, wall x%s kart x%s) landing(min %s full %s gain %s) hazard %s failed_shortcut %s scrub(rate %s/s cap %s after %ss on rough ground at 14+ m/s) overload(below %s rate %s/s cap %s) cooldown %ss max %s warn %s serious %s pit_threshold %s",
        f(D.collision_min, 1), f(D.collision_full, 1), f(D.collision_gain, 2), f(D.barrier_scale, 2), f(D.kart_scale, 2), f(D.landing_min, 1), f(D.landing_full, 1), f(D.landing_gain, 2), f(D.hazard_gain, 2), f(D.route_fail_gain, 2),
        f(D.scrub_rate, 3), f(D.scrub_cap, 2), f(D.scrub_grace, 1), f(D.overload_below, 2), f(D.overload_rate, 3), f(D.overload_cap, 2), f(D.cooldown, 1), f(D.max, 1), f(D.warn, 2), f(D.serious, 2), f(D.pit_threshold, 2)))
    local row = {}
    for _, v in ipairs({8, 10.9, 11, 14, 18, 22, 25}) do row[#row + 1] = string.format("%s:wall %s kart %s", f(v, 1), f(damage.collision(v, D.barrier_scale), 3), f(damage.collision(v, D.kart_scale), 3)) end
    print("DM DM-01 collision damage by closing speed (m/s): " .. table.concat(row, " | "))
    row = {}
    for _, v in ipairs({9.2, 15.9, 17.4, 17.5, 20, 24, 30}) do row[#row + 1] = string.format("%s:%s", f(v, 1), f(damage.landing(v), 3)) end
    print("DM DM-01 landing damage by vertical speed (m/s; authored risk-ramp landings measured 9.2..15.9): " .. table.concat(row, " | "))
    print(string.format("DM DM-01 hits to the levels: wall at 22 m/s %s (serious from %s), wall at 18 m/s %s, kart at 22 m/s %s, kart at 18 m/s %s; the warning is %s, the AI asks for a stop from %s", f(damage.collision(22, D.barrier_scale), 3), f(D.serious, 2),
        f(damage.collision(18, D.barrier_scale), 3), f(damage.collision(22, D.kart_scale), 3), f(damage.collision(18, D.kart_scale), 3), f(D.warn, 2), f(D.pit_threshold, 2)))
end

-- A bare session for the listeners (what tests/tyre_damage.lua uses): a racer with a set, a bus, a clock.
local function session()
    local s = {bus = events.new(), clock = {time = 10}, karts = {}, routes = {}, race = {phase = "racing", drivers = {{laps = 1, position = 4, finished = false}, {laps = 1, position = 5, finished = false}}}}
    for i = 1, 2 do s.karts[i] = {tyres = tyres.new("dry"), speed = 22, grounded = true, surface = "road"} end
    damage.bind(s)
    s.log = {}
    events.on(s.bus, "tyre_damage", function(d) s.log[#s.log + 1] = d end)
    return s
end
local function wall(s, speed) events.emit(s.bus, "significant_collision", {driver_id = 1, kind = "barrier", impact_speed = speed}) end

-- DM-02 a clean field race: every damage against the event that caused it. Origin events: significant_collision (collision), land (heavy landing), hazard_hit, special_route_failed; the two gradual causes
-- (rough ground, worn out) need a state, not an event. An orphan is a damage without an origin; a repeat is a second damage inside the quiet gap from the same racer that is no gradual one.
local function field_race()
    if QUICK then return end
    for _, id in ipairs({"iron_chorus", "razorline_riot"}) do
        local entry = catalog.track(id)
        local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
        local origins, damages, orphans, repeats, causes = {}, 0, 0, 0, {}
        local last, pending = {}, {}
        local tick_now = 0
        -- the damage listener of the session runs BEFORE this probe's origin listener on the same emit, so a damage is judged at the start of the next tick: an origin event of the same tick must exist
        local function judge()
            for _, d in ipairs(pending) do
                if not origins[d.id .. ":" .. d.own .. ":" .. d.tick] then orphans = orphans + 1 end
            end
            pending = {}
        end
        field.run({world = world, track = entry.runtime, difficulty = "headliner", seed = 731, laps = 3, max_seconds = 3 * 200, telemetry = false, on_tick = function(session, tick)
            judge()
            tick_now = tick
            if tick == 1 then
                local function origin(name, key) events.on(session.bus, name, function(d) if d.driver_id then origins[d.driver_id .. ":" .. key .. ":" .. tick_now] = true end end) end
                origin("significant_collision", "collision");origin("land", "land");origin("hazard_hit", "hazard");origin("special_route_failed", "route")
                events.on(session.bus, "tyre_damage", function(d)
                    damages = damages + 1
                    causes[d.cause] = (causes[d.cause] or 0) + 1
                    local own = ({["wall hit"] = "collision", collision = "collision", ["heavy landing"] = "land", ["track hazard"] = "hazard", ["failed shortcut"] = "route"})[d.cause]
                    if own then
                        pending[#pending + 1] = {id = d.driver_id, own = own, tick = tick_now}
                        if last[d.driver_id] and session.clock.time - last[d.driver_id] < D.cooldown - 1e-6 then repeats = repeats + 1 end
                        last[d.driver_id] = session.clock.time
                    end
                end)
            end
        end})
        judge()
        local list = {}
        for cause, n in pairs(causes) do list[#list + 1] = cause .. "=" .. n end
        table.sort(list)
        print(string.format("DM DM-02 field race %s (12 AI, 3 laps, headliner, seed 731): damage events %d {%s}, orphans (no origin event) %d, repeats inside the quiet gap %d", id, damages, table.concat(list, " "), orphans, repeats))
    end
end

-- DM-03 the quiet gap: one contact is one damage; what the gap swallows. A: a hit while the set is being overloaded; B: the same hit without; C: 0.5 s after rough ground; D: a wall hit, a heavy landing 1 s later;
-- E: two hits 1.6 s apart.
local function quiet_gap()
    local s = session(); local k = s.karts[1]; k.tyres.condition = .1
    for _ = 1, 60 do damage.step(s, 1, k, DT); s.clock.time = s.clock.time + DT end
    local before = k.tyres.damage
    wall(s, 22)
    print(string.format("DM DM-03 A a 22 m/s wall hit while the worn-out set is being overloaded (condition 0.10, 1 s of overload before): gain %s", f(k.tyres.damage - before, 3)))
    local s2 = session(); local k2 = s2.karts[1]; k2.tyres.condition = .1
    wall(s2, 22)
    print(string.format("DM DM-03 B the same hit with no overload running: gain %s", f(k2.tyres.damage, 3)))
    local s3 = session(); local k3 = s3.karts[1]; k3.surface = "offroad"; k3.speed = 22
    for _ = 1, 120 do damage.step(s3, 1, k3, DT); s3.clock.time = s3.clock.time + DT end
    k3.surface = "road"
    local b3 = k3.tyres.damage
    s3.clock.time = s3.clock.time + .5
    wall(s3, 22)
    print(string.format("DM DM-03 C a 22 m/s wall hit 0.5 s after 2 s on rough ground: gain %s", f(k3.tyres.damage - b3, 3)))
    local s4 = session()
    wall(s4, 22)
    local d4 = s4.karts[1].tyres.damage
    s4.clock.time = s4.clock.time + 1
    events.emit(s4.bus, "land", {driver_id = 1, impact_speed = 24})
    print(string.format("DM DM-03 D a wall hit (%s) and a 24 m/s landing 1 s later: landing gain %s", f(d4, 3), f(s4.karts[1].tyres.damage - d4, 3)))
    local s5 = session()
    wall(s5, 22); local d5 = s5.karts[1].tyres.damage
    for _ = 1, 30 do wall(s5, 22) end
    local same = s5.karts[1].tyres.damage - d5
    s5.clock.time = s5.clock.time + D.cooldown + .1
    wall(s5, 22)
    print(string.format("DM DM-03 E thirty more ticks of the same contact: gain %s; the next hit %ss later: gain %s", f(same, 3), f(D.cooldown + .1, 1), f(s5.karts[1].tyres.damage - d5, 3)))
    -- G: two contacts of one racer in the same tick (a kart and a wall), in both orders: one incident, the graver cause counts in full (the milder one is topped up, never added)
    local ga = session()
    events.emit(ga.bus, "significant_collision", {driver_id = 1, other_id = 2, kind = "kart", impact_speed = 14})
    wall(ga, 22)
    local gb = session()
    wall(gb, 22)
    events.emit(gb.bus, "significant_collision", {driver_id = 1, other_id = 2, kind = "kart", impact_speed = 14})
    print(string.format("DM DM-03 G a kart contact (14 m/s) and a wall hit (22 m/s) of one racer in the same tick: kart first %s (%d events, cause %s), wall first %s (%d event, cause %s)", f(ga.karts[1].tyres.damage, 3), #ga.log, ga.karts[1].tyres.damage_cause, f(gb.karts[1].tyres.damage, 3), #gb.log, gb.karts[1].tyres.damage_cause))
    -- H: a wall hit on an authorised shortcut: the contact first fails the shortcut (routes.lua wall_penalty from 6 m/s), the wall damage follows in the same tick
    for _, speed in ipairs({8, 14, 22}) do
        local ha = session()
        events.emit(ha.bus, "special_route_failed", {driver_id = 1, route_id = "r", reason = "wall", impact = speed})
        wall(ha, speed)
        local hb = session()
        wall(hb, speed)
        events.emit(hb.bus, "special_route_failed", {driver_id = 1, route_id = "r", reason = "wall", impact = speed})
        print(string.format("DM DM-03 H wall hit at %s m/s on a shortcut: failed shortcut first %s (%d events, cause %s), wall first %s (%d events, cause %s); a wall without shortcut %s", f(speed, 0), f(ha.karts[1].tyres.damage, 3), #ha.log, ha.karts[1].tyres.damage_cause, f(hb.karts[1].tyres.damage, 3), #hb.log, hb.karts[1].tyres.damage_cause, f(damage.collision(speed, D.barrier_scale), 3)))
    end
    local s6 = session(); local k6 = s6.karts[1]
    local ev = 0
    events.on(s6.bus, "tyre_damage", function() ev = ev + 1 end)
    events.emit(s6.bus, "significant_collision", {driver_id = 1, other_id = 2, kind = "kart", impact_speed = 20})
    events.emit(s6.bus, "significant_collision", {driver_id = 2, other_id = 1, kind = "kart", impact_speed = 20})
    print(string.format("DM DM-03 F a kart contact of two racers (one event for each, the same tick): both are damaged once: %s / %s, tyre_damage events %d", f(s6.karts[1].tyres.damage, 3), f(s6.karts[2].tyres.damage, 3), ev))
end

-- DM-04 what damage does to the kart: grip, slide and steering (tyres.scale / damage_scales), the wear, and what that means for the braking distance, the circle and the drift (the real controller).
local world_cfg = catalog.world("metal").config
local profile = definitions.profile({driver = "mika_blaze", kart = "hard_rock_kart"}, tuning, world_cfg.handling)
local TT, HH = profile.tuning, profile.handling
local FLAT = {surface = function() return "road" end, ground = function() return 0, 0 end}
local function new_kart(speed) local k = controller.new({x = 0, y = .28, z = 0, yaw = 0}); k.vx, k.vz, k.speed = 0, speed, speed; return k end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end
local function with_set(k, set)
    k.grip_scale, k.yaw_scale, k.speed_scale, k.traction_scale, k.tyre_brake, k.slide_scale = nil, nil, nil, nil, nil, nil
    local g = weather.new()
    k.grip_scale = tyres.scale(set, g)
    local fast, traction, stopping = tyres.pace(set, g)
    if fast < 1 then k.speed_scale, k.traction_scale = fast, traction end
    k.tyre_brake = stopping
    local slide, steer = tyres.damage_scales(set)
    if slide < 1 then k.slide_scale, k.yaw_scale = slide, steer end
end
local function effects()
    for _, d in ipairs({0, D.warn, D.pit_threshold, D.serious, .6, 1}) do
        local set = tyres.new("dry"); set.damage = d
        local g = weather.new()
        local slide, steer = tyres.damage_scales(set)
        local fast, traction = tyres.pace(set, g)
        local kb = new_kart(25)
        local x0, z0 = 0, 0
        for _ = 1, 600 do
            with_set(kb, set)
            controller.step(kb, {steer = 0, throttle = 0, brake = 1, drift = false, jump = false}, TT, HH, FLAT, DT, function() end)
            if forward_of(kb) <= .1 then break end
        end
        local kd = new_kart(20)
        local peak = 0
        for _ = 1, 90 do
            with_set(kd, set)
            controller.step(kd, {steer = .7, throttle = 1, brake = 0, drift = true, jump = false}, TT, HH, FLAT, DT, function() end)
            if kd.speed > 1 then peak = math.max(peak, math.abs(wrap(math.atan2(kd.vx, kd.vz) - kd.yaw)) * DEG) end
        end
        local kc = new_kart(20)
        local rate_sum, n = 0, 0
        for i = 1, 180 do
            with_set(kc, set)
            local y0 = kc.yaw
            controller.step(kc, {steer = 1, throttle = math.max(0, math.min(1, (20 - forward_of(kc)) * .6)), brake = 0, drift = false, jump = false}, TT, HH, FLAT, DT, function() end)
            if i > 120 then rate_sum = rate_sum + math.abs(wrap(kc.yaw - y0)) / DT; n = n + 1 end
        end
        local wear = tyres.new("dry"); wear.damage = d
        for _ = 1, 600 do tyres.step(wear, {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, g, DT) end
        print(string.format("DM DM-04 effects damage %s (%s): grip x%s slide x%s steer x%s | top speed x%s traction x%s | stop from 25 m/s %s m | drift peak %s deg | yaw rate at full lock %s rad/s | wear per 86 s lap %s",
            f(d, 2), damage.level(set) or "healthy", f(tyres.scale(set, g), 3), f(slide, 3), f(steer, 3), f(fast, 3), f(traction, 3), f(math.sqrt(kb.x ^ 2 + kb.z ^ 2), 1), f(peak, 1), f(rate_sum / n, 3), f((1 - wear.condition) / 10 * 86, 4)))
    end
end

-- DM-05 the repair: a change of set (tyres.reset) takes the damage, its cause and its time, the scrub and the overload, and a hit right after is a hit like any other (the quiet gap is gone too).
local function repair()
    local s = session(); local k = s.karts[1]
    wall(s, 22)
    local hurt = k.tyres.damage
    tyres.reset(k.tyres)
    local after_reset = k.tyres.damage
    s.clock.time = s.clock.time + .1
    wall(s, 22)
    print(string.format("DM DM-05 repair: damage %s -> %s after the change of set (cause %s, time %s); a wall hit 0.1 s later: %s; set number %s", f(hurt, 3), f(after_reset, 3), tostring(k.tyres.damage_cause == nil), tostring(k.tyres.damage_time == nil), f(k.tyres.damage, 3), tostring(k.tyres.set)))
    local pit = session(); local kp = pit.karts[1]
    kp.pit_halt = true
    wall(pit, 22)
    print(string.format("DM DM-05 a racer held at its bay takes no damage (pit_halt): %s; a finished racer: ", f(kp.tyres.damage, 3)) .. (function() pit.race.drivers[1].finished = true; kp.pit_halt = nil; wall(pit, 22); return f(kp.tyres.damage, 3) end)())
end

-- DM-06 the clean reference: a solo AI drives 3 laps on a dry road with nothing to hit (the lap harness parks the rest of the field): no damage event, no damage, no scrub, no overload.
local function clean_laps()
    for _, id in ipairs({"iron_chorus", "razorline_riot"}) do
        local entry = catalog.track(id)
        local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
        local events_seen, worst, scrub, overload = 0, 0, 0, 0
        local result = harness.run({world = world, track = entry.runtime, laps = 3, max_time = 600, on_tick = function(session, k)
            if not session.dm_listening then
                session.dm_listening = true
                events.on(session.bus, "tyre_damage", function() events_seen = events_seen + 1 end)
            end
            if k.tyres then worst = math.max(worst, k.tyres.damage or 0); scrub = math.max(scrub, k.tyres.scrub or 0); overload = math.max(overload, k.tyres.overload or 0) end
        end})
        print(string.format("DM DM-06 clean reference %s (solo AI, 3 laps, dry): lap times %s, tyre_damage events %d, largest damage %s, scrub %s, overload %s", id, table.concat((function() local t = {}; for i, v in ipairs(result.lap_times) do t[i] = f(v, 2) end return t end)(), "/"), events_seen, f(worst, 3), f(scrub, 3), f(overload, 3)))
    end
end

formulas()
quiet_gap()
effects()
repair()
clean_laps()
field_race()
