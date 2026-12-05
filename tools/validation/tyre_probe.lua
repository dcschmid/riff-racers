-- Sprint 5 S5-11: tyre wear and tyre types. Pure Lua, no engine, no random numbers. Not part of validate (tests/tyre_model.lua is the gate). Run:
--   python3 tools/validation/run_lua.py tools/validation/tyre_probe.lua [quick]      "quick" leaves out the 11-lap wear runs
-- Measured on the real kart controller, the real tyre module (game/core/pit/tyres.lua, data foundation/pitstop.json `tyres`) and the analytic lap harness (tests/lap_harness.lua: solo AI, the rest of the field
-- parked; wet laps with tests/weather_field.lua). The AI's stop decision is switched off for these runs (pitstop.json `pitstop.ai_strategy_enabled`), so nobody stops and the set runs down.
-- Units: s, m, m/s, degrees. Output lines start with TY (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = function(s) return s end
local QUICK = (ARGS or {})[1] == "quick"
local ONLY = (ARGS or {})[2]      -- a track id: only that track in the stint and pace runs
local tyres = require "game.core.pit.tyres"
local data = require "game.content.foundation.pitstop"
local weather = require "game.core.weather.gameplay"
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local harness = require "tests.lap_harness"
local field = require "tests.weather_field"
local T = data.tyres
local DT = 1 / 60
local DEG = 180 / math.pi
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end
local function road(spec)
    spec = spec or {}
    local w = {road_wetness = spec.wet or 0, snow_amount = spec.snow or 0, snow_packed = spec.packed or 0, rain_intensity = spec.rain or 0, snow_intensity = 0, wet_cap = 0, snow_cap = 0, cloud_amount = .8, gameplay = weather.new()}
    weather.update(w)
    return w.gameplay
end
local ROADS = {{"dry", {}}, {"wet 0.85", {wet = .85}}, {"snow 0.75", {snow = .75}}}

-- TY-01 the inventory: the compounds and what the data says about them, the loss curve, the fit, and every source of wear with its rate (condition per second and per 86 s lap) for a kart that does it.
local function inventory()
    local out = {}
    for _, c in ipairs(tyres.COMPOUNDS) do
        local ideal = T.compounds[c]
        out[#out + 1] = string.format("%s(label %s, wet_ideal %s, snow_ideal %s)", c, T.labels[c], f(ideal.wet_ideal, 2), f(ideal.snow_ideal, 2))
    end
    print("TY TY-01 compounds " .. table.concat(out, " ") .. string.format("; fit_slack %s fit_loss %s; wrong_compound_load %s", f(T.fit_slack, 2), f(T.fit_loss, 2), f(T.wrong_compound_load, 2)))
    print(string.format("TY TY-01 loss_curve condition 0.70/0.50/0.30/0.15/0.00 -> grip loss %s; pace_speed %s pace_traction %s pace_brake %s fresh_brake %s pace_loss_cap %s", table.concat((function() local t = {} for _, v in ipairs(T.grip_loss) do t[#t + 1] = f(v, 2) end return t end)(), "/"), f(T.pace_speed, 2), f(T.pace_traction, 2), f(T.pace_brake or 0, 2), f(T.fresh_brake or 0, 2), f(T.pace_loss_cap, 2)))
    print(string.format("TY TY-01 wear_data base_wear %s /s, speed_reference %s m/s, steer_load %s, drift_load %s, brake_load %s, wet_load %s, snow_load %s, damage wear_gain %s", f(T.base_wear, 4), f(T.speed_reference, 0), f(T.steer_load, 1), f(T.drift_load, 1), f(T.brake_load, 1), f(T.wet_load, 2), f(T.snow_load, 2), f(data.damage.wear_gain, 2)))
    local function rate(label, k, g, compound)
        local set = tyres.new(compound or "dry")
        for _ = 1, 600 do tyres.step(set, k, g, DT) end
        local per_s = (1 - set.condition) / 10
        print(string.format("TY TY-01 wear_source %s: %s per second = %s per 86 s lap", label, f(per_s, 5), f(per_s * 86, 4)))
    end
    local dry = road()
    rate("straight at 20 m/s", {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, dry)
    rate("straight at 25 m/s", {speed = 25, grounded = true, visual_steer = 0, drifting = false, brake = 0}, dry)
    rate("cornering at 20 m/s, stick 0.6", {speed = 20, grounded = true, visual_steer = .6, drifting = false, brake = 0}, dry)
    rate("drifting at 20 m/s, stick 0.7", {speed = 20, grounded = true, visual_steer = .7, drifting = true, brake = 0}, dry)
    rate("braking at 20 m/s", {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 1}, dry)
    rate("straight at 20 m/s on a wet road (dry set)", {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, road({wet = .85}))
    rate("straight at 20 m/s on a wet road (wet set)", {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, road({wet = .85}), "wet")
    rate("straight at 20 m/s on snow (dry set)", {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, road({snow = .75}))
    rate("straight at 20 m/s on snow (frost set)", {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, road({snow = .75}), "snow")
    rate("in the air or under 1 m/s", {speed = 20, grounded = false, visual_steer = 0, drifting = false, brake = 0}, dry)
    local set = tyres.new("dry"); set.damage = 1
    for _ = 1, 600 do tyres.step(set, {speed = 20, grounded = true, visual_steer = 0, drifting = false, brake = 0}, dry, DT) end
    print(string.format("TY TY-01 wear_source a fully damaged set at 20 m/s straight: %s per 86 s lap (x%s the clean set: wear_gain)", f((1 - set.condition) / 10 * 86, 4), f(1 + data.damage.wear_gain, 2)))
end

-- TY-02 the wear curve of a stint: the condition of the set at the end of each lap, a solo AI lap harness (dry), nobody stops. Iron Chorus and Razorline Riot.
local function stints()
    if QUICK then return end
    local P = data.pitstop
    local saved = P.ai_strategy_enabled
    P.ai_strategy_enabled = false
    for _, id in ipairs({"iron_chorus", "razorline_riot"}) do if not ONLY or ONLY == id then
        local entry = catalog.track(id)
        local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
        local conditions, laps_done = {}, 0
        local result = harness.run({world = world, track = entry.runtime, laps = 11, max_time = 1200, on_tick = function(session, k)
            local d = session.race.drivers[1]
            if d.laps ~= laps_done then laps_done = d.laps; conditions[laps_done] = k.tyres and k.tyres.condition or 1 end
        end})
        local row, laps = {}, {}
        for i = 1, #conditions do row[#row + 1] = string.format("%d:%s", i, f(conditions[i], 3)) end
        for i, t in ipairs(result.lap_times) do laps[#laps + 1] = string.format("%d:%s", i, f(t, 2)) end
        print(string.format("TY TY-02 stint dry %s solo AI, no stops: condition after each lap %s", id, table.concat(row, " ")))
        print(string.format("TY TY-02 stint dry %s lap times %s", id, table.concat(laps, " ")))
    end end
    P.ai_strategy_enabled = saved
end

-- TY-02b the wear on a wet road and on snow: the same solo stint with the compound pinned (the wear is not), five laps. machine_reign under `wet_day` (road wetness up to 1.0) and frostfire_run under `heavy_snow`.
local function weather_stints()
    if QUICK or ONLY then return end
    local P = data.pitstop
    local saved = P.ai_strategy_enabled
    P.ai_strategy_enabled = false
    for _, case in ipairs({{"machine_reign", {seed = 42, scenario = "wet_day"}, {"dry", "wet"}}, {"frostfire_run", {seed = 17, scenario = "heavy_snow"}, {"dry", "snow"}}}) do
        local entry = catalog.track(case[1])
        local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
        for _, compound in ipairs(case[3]) do
            local conditions, laps_done, parked = {}, 0, false
            local times, last = {}, 0
            local r = field.run({world = world, track = entry.runtime, difficulty = "headliner", seed = 731, laps = 5, max_seconds = 5 * 230, telemetry = false, weather = case[2], on_tick = function(session, tick)
                if tick == 1 then
                    for i = 2, #session.karts do session.race.drivers[i].finished = true; session.karts[i].x = 2000 + i * 20; session.karts[i].z = 2000 end
                end
                local k = session.karts[1]
                if k.tyres then k.tyres.compound = compound end
                local d = session.race.drivers[1]
                if d.laps ~= laps_done then laps_done = d.laps; conditions[laps_done] = k.tyres and k.tyres.condition or 1; times[laps_done] = session.race.elapsed - last; last = session.race.elapsed end
            end})
            local row, lt = {}, {}
            for i = 1, #conditions do row[#row + 1] = string.format("%d:%s", i, f(conditions[i], 3)); lt[#lt + 1] = string.format("%d:%s", i, f(times[i], 1)) end
            print(string.format("TY TY-02b stint %s %s set under %s (wetness at the end %s): condition after each lap %s; lap times %s", case[1], compound, case[2].scenario, f(r.session.weather.road_wetness or 0, 2), table.concat(row, " "), table.concat(lt, " ")))
        end
    end
    P.ai_strategy_enabled = saved
end

-- TY-03 the pace of a set: the time of a lap with the condition PINNED (the harness's solo AI, dry laps; the wear is switched off by setting the condition every tick), per set and condition, against the fresh lap.
local function pace()
    if QUICK then return end
    local P = data.pitstop
    local saved = P.ai_strategy_enabled
    P.ai_strategy_enabled = false
    for _, id in ipairs({"iron_chorus", "razorline_riot"}) do if not ONLY or ONLY == id then
        local entry = catalog.track(id)
        local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
        local function lap_time(condition, compound)
            local r = harness.run({world = world, track = entry.runtime, laps = 2, max_time = 300, on_tick = function(session, k)
                if k.tyres then k.tyres.condition = condition; k.tyres.compound = compound or "dry"; k.tyres.damage = 0 end
            end})
            return r.lap_times[2] or r.lap_times[1] or 0
        end
        local base = lap_time(1.0, "dry")
        local row = {}
        for _, c in ipairs({0.85, 0.70, 0.60, 0.50, 0.45, 0.30, 0.15, 0.0}) do row[#row + 1] = string.format("%s:%+.2f", f(c, 2), lap_time(c, "dry") - base) end
        print(string.format("TY TY-03 pace dry set on a dry road %s: fresh lap %ss, extra seconds per lap by condition %s", id, f(base, 2), table.concat(row, " ")))
        local row2 = {}
        for _, case in ipairs({{"wet set, fresh", 1, "wet"}, {"snow set, fresh", 1, "snow"}, {"wet set, 0.5", .5, "wet"}}) do row2[#row2 + 1] = string.format("%s:%+.2f", case[1], lap_time(case[2], case[3]) - base) end
        print(string.format("TY TY-03 pace wrong compound on a dry road %s: extra seconds per lap %s", id, table.concat(row2, " ")))
    end end
    P.ai_strategy_enabled = saved
end

-- TY-04 the continuity of the numbers a set gives the kart: the largest step for 0.005 of condition, per quantity, per compound and road; and the sign of every effect (a set never gives more than a fresh one).
local function continuity()
    local worst = {scale = 0, speed = 0, traction = 0, brake = 0}
    local sign_errors = 0
    for _, c in ipairs(tyres.COMPOUNDS) do
        for _, r in ipairs(ROADS) do
            local g = road(r[2])
            local fresh_s = tyres.scale(tyres.new(c), g)
            local prev
            for i = 0, 200 do
                local set = tyres.new(c); set.condition = 1 - i / 200
                local scale = tyres.scale(set, g)
                local fast, trac, brk = tyres.pace(set, g)
                if scale > fresh_s + 1e-12 or fast > 1 + 1e-12 or trac > 1 + 1e-12 then sign_errors = sign_errors + 1 end
                if prev then
                    worst.scale = math.max(worst.scale, math.abs(scale - prev[1]))
                    worst.speed = math.max(worst.speed, math.abs(fast - prev[2]))
                    worst.traction = math.max(worst.traction, math.abs(trac - prev[3]))
                    worst.brake = math.max(worst.brake, math.abs(brk - prev[4]))
                end
                prev = {scale, fast, trac, brk}
            end
        end
    end
    print(string.format("TY TY-04 continuity largest step per 0.005 of condition over 3 compounds x 3 roads: grip_scale %s pace_speed %s pace_traction %s pace_brake %s; sign errors (a worn set above a fresh one) %d", f(worst.scale, 4), f(worst.speed, 4), f(worst.traction, 4), f(worst.brake, 4), sign_errors))
    -- the slope of the grip loss at the breakpoints: the kinks (a kink is no jump, but it is where the feel changes)
    local out = {}
    for i = 1, #T.grip_loss - 1 do
        local from, to = ({0.70, 0.50, 0.30, 0.15, 0.00})[i], ({0.70, 0.50, 0.30, 0.15, 0.00})[i + 1]
        out[#out + 1] = string.format("%s->%s: %s grip per 0.1 condition", f(from, 2), f(to, 2), f((T.grip_loss[i + 1] - T.grip_loss[i]) / (from - to) * 0.1, 3))
    end
    print("TY TY-04 slope of the loss curve " .. table.concat(out, "; ") .. "; above 0.70 the loss is 0 (flat)")
end

-- TY-05 what a set does to braking, a held corner and a drift, by condition (the real controller with the tyre multipliers in the order of game/main/runtime.lua): braking distance from 25 m/s, the full-lock
-- circle at 24 m/s (radius, slip angle, speed that can be held), the peak slip angle of a 1.5 s drift at 20 m/s.
local world_cfg = catalog.world("metal").config
local profile = definitions.profile({driver = "mika_blaze", kart = "hard_rock_kart"}, tuning, world_cfg.handling)
local TT, HH = profile.tuning, profile.handling
local FLAT = {surface = function() return "road" end, ground = function() return 0, 0 end}
local function new_kart(speed) local k = controller.new({x = 0, y = .28, z = 0, yaw = 0}); k.vx, k.vz, k.speed = 0, speed, speed; return k end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end
local function with_set(k, set, g)
    k.grip_scale, k.yaw_scale, k.speed_scale, k.traction_scale, k.tyre_brake = nil, nil, nil, nil, nil
    weather.apply(k, g)
    k.grip_scale = (k.grip_scale or 1) * tyres.scale(set, g)
    local fast, traction, stopping = tyres.pace(set, g)
    if fast < 1 then k.speed_scale, k.traction_scale = (k.speed_scale or 1) * fast, (k.traction_scale or 1) * traction end
    k.tyre_brake = stopping
    local slide, steer = tyres.damage_scales(set)
    if slide < 1 then k.slide_scale, k.yaw_scale = (k.slide_scale or 1) * slide, (k.yaw_scale or 1) * steer end
end
local function handling()
    for _, r in ipairs({ROADS[1], ROADS[2]}) do
        local g = road(r[2])
        local compound = r[1] == "dry" and "dry" or "wet"
        for _, wrong in ipairs({false, true}) do
            local c = wrong and (compound == "dry" and "wet" or "dry") or compound
            local row = {}
            for _, cond in ipairs({1, .7, .5, .3, .15, 0}) do
                local set = tyres.new(c); set.condition = cond
                local k = new_kart(25)
                local x0, z0 = k.x, k.z
                for _ = 1, 600 do
                    with_set(k, set, g)
                    controller.step(k, {steer = 0, throttle = 0, brake = 1, drift = false, jump = false}, TT, HH, FLAT, DT, function() end)
                    if forward_of(k) <= .1 then break end
                end
                local brake_dist = math.sqrt((k.x - x0) ^ 2 + (k.z - z0) ^ 2)
                -- the full lock circle at 24 m/s
                local kc = new_kart(24)
                local head0, turned, n, speed = nil, 0, 0, 0
                for i = 1, 240 do
                    with_set(kc, set, g)
                    local err = 24 - forward_of(kc)
                    controller.step(kc, {steer = 1, throttle = math.max(0, math.min(1, err * .6)), brake = math.max(0, math.min(1, -err * .6)), drift = false, jump = false}, TT, HH, FLAT, DT, function() end)
                    if i > 180 then local h = math.atan2(kc.vx, kc.vz); if head0 then turned = turned + math.abs(wrap(h - head0)) end head0 = h; n = n + 1; speed = speed + kc.speed end
                end
                local rate = turned / (n * DT)
                -- a drift
                local kd = new_kart(20)
                local peak = 0
                for i = 1, 90 do
                    with_set(kd, set, g)
                    controller.step(kd, {steer = .7, throttle = 1, brake = 0, drift = true, jump = false}, TT, HH, FLAT, DT, function() end)
                    if kd.speed > 1 then peak = math.max(peak, math.abs(wrap(math.atan2(kd.vx, kd.vz) - kd.yaw)) * DEG) end
                end
                row[#row + 1] = string.format("%s:[stop %sm circle %sm @%sm/s drift %sdeg]", f(cond, 2), f(brake_dist, 1), f(speed / n / math.max(rate, 1e-6), 1), f(speed / n, 1), f(peak, 1))
            end
            print(string.format("TY TY-05 handling %s road, %s %s set by condition: %s", r[1], wrong and "the WRONG" or "the fitting", c, table.concat(row, " ")))
        end
    end
end

-- TY-06 a change of set (core/pit/tyres.lua `reset`, called by the service): condition 1, damage and its causes gone, the scrub and the overload gone, the set number up, the compound as asked.
local function reset()
    local set = tyres.new("dry")
    set.condition, set.damage, set.damage_cause, set.damage_time, set.scrub, set.overload, set.set = .2, .6, "collision", 12, .1, .2, 3
    tyres.reset(set, "wet")
    print(string.format("TY TY-06 reset from {condition .2, damage .6, scrub .1, overload .2, set 3, dry} with compound wet: condition=%s damage=%s cause=%s scrub=%s overload=%s set=%s compound=%s", f(set.condition, 2), f(set.damage, 2), tostring(set.damage_cause), tostring(set.scrub), tostring(set.overload), tostring(set.set), set.compound))
    local kept = tyres.new("snow"); kept.condition = .4; tyres.reset(kept)
    print(string.format("TY TY-06 reset without a compound keeps the compound: %s (condition %s)", kept.compound, f(kept.condition, 2)))
end

inventory()
stints()
weather_stints()
pace()
continuity()
handling()
reset()
