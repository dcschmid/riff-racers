-- Sprint 5 S5-30: fairness audit of one whole race with the REAL runtime and its real AI (the analytic ground of the lap harness, no engine; the same stand-in as
-- tools/validation/difficulty_matrix_probe.lua). Read-only: it measures, it injects nothing, except the two documented measurement switches below.
--   python3 tools/validation/run_lua.py tools/validation/fairness_probe.lua race <profile> <track> <race seed> <weather seed> <scenario|-> [mode|-]
-- mode `pack0`   : the pack-pace strength `rubber_band` of the profile is 0 in memory for this process (as in the difficulty matrix probe).
-- mode `slotai`  : participant 1 is typed "ai" in memory (the autopilot of a human slot never asks for a stop; everything else the participant type decides is read here).
-- modes can be joined with "+" (`pack0+fast1=1.08`).
-- mode `slow1=f` / `fast1=f` : the top speed of slot 1 (tuning.maximum_speed and maximum_boost_speed) is scaled by f in memory after the first step. It stands in for a
--                  player far behind / far ahead of the field (there is no human and no pad in this harness: NOT TESTED). Nothing in a data file changes.
-- Output (stdout, lines start with "FA"): RACE, TIME (finish time against the gate clock), JUMP (a kart that moved more than it could drive), RECOVERY (every respawn: where it
-- put the kart, what it did to the gate state and the clock), SPEED (peak speed against the kart's own ceiling), PACE (chase and lift per lap), LAP (every lap time),
-- SWAP (a change at the head of the race: where on the lap and how far apart the two karts were), ORDER (leader at the start of the last lap against the winner), DIGEST.
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local events = require "game.core.audio.events"
local pace = require "game.core.ai.pace"
local args = ARGS or {}
local function out(text) print("FA " .. text); io.stdout:flush() end
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local DT = 1 / 60

local function race(profile, track_id, seed, wseed, scenario, mode)
    mode = mode or "-"
    local slow = tonumber(mode:match("slow1=([%d%.]+)"))
    local fast = tonumber(mode:match("fast1=([%d%.]+)"))
    local scale = slow or fast
    if mode:find("pack0", 1, true) then require("game.core.race.difficulty").get(profile).rubber_band = 0 end
    local field = require "tests.weather_field"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario and scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local tag = string.format("%s %s %d %d %s %s", profile, track_id, seed, wseed, scenario or "-", mode)
    local wired, tick, prev = false, 0, {}
    local pending, recovered = {}, {}          -- respawns waiting for the end of their step; the tick a kart was respawned in
    local jumps, jump_max, jump_n = 0, 0, 0
    local elapsed_prev, elapsed_bad = nil, 0
    local ratio_max, over = {}, {}
    local lapsum = {}                          -- lapsum[i][lap] = {chase, lift, n}
    local fin_tick = {}
    local last_order, swaps = nil, {}
    local lead_at_last = nil
    local ptype = {}
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather,
        slot_ai = mode:find("slotai", 1, true) ~= nil,
        on_tick = function(s)
            tick = tick + 1
            local race = s.race
            local track = s.track
            if not wired then
                wired = true
                for i, p in ipairs(s.participants) do ptype[i] = p.type end
                if scale then
                    local t = {}
                    for k, v in pairs(s.profiles[1].tuning) do t[k] = v end
                    t.maximum_speed = t.maximum_speed * scale
                    t.maximum_boost_speed = t.maximum_boost_speed * scale
                    s.profiles[1].tuning = t
                end
                events.on(s.bus, "recovery", function(d)
                    local dr = race.drivers[d.driver_id]
                    pending[#pending + 1] = {id = d.driver_id, reason = d.reason, t = race.elapsed, before = pace.metres(track, dr.progress or dr.passed),
                        passed = dr.passed, laps = dr.laps, lap_start = dr.lap_start, gates = #dr.gate_times, finished = dr.finished}
                    recovered[d.driver_id] = tick + 1          -- the event comes inside the step, the check that sees the move is the next on_tick
                end)
            end
            if race.phase == "racing" then
                if elapsed_prev and math.abs(race.elapsed - elapsed_prev - DT) > 1e-9 then elapsed_bad = elapsed_bad + 1 end
                elapsed_prev = race.elapsed
            end
            -- respawns of this step: what they did to the gate state, the clock and the distance
            for _, p in ipairs(pending) do
                local dr = race.drivers[p.id]
                local after = pace.metres(track, dr.progress or dr.passed)
                out(string.format("RECOVERY %s #%d reason=%s type=%s t=%.2f gain_m=%.2f dpassed=%d dlaps=%d dlapstart=%.6f dgates=%d finished=%s", tag, p.id, tostring(p.reason),
                    tostring(ptype[p.id]), p.t, after - p.before, dr.passed - p.passed, dr.laps - p.laps, dr.lap_start - p.lap_start, #dr.gate_times - p.gates, tostring(p.finished)))
            end
            pending = {}
            for i, k in ipairs(s.karts) do
                local d = race.drivers[i]
                local pv = prev[i]
                if pv and race.phase == "racing" and not d.finished and recovered[i] ~= tick then
                    local moved = math.sqrt((k.x - pv.x) ^ 2 + (k.z - pv.z) ^ 2)
                    local allowed = math.max(k.speed or 0, pv.speed) * DT * 1.05 + 1.6          -- a contact push moves a kart up to PUSH_LIMIT (1.5 m) between two steps
                    if moved > allowed then jumps = jumps + 1; jump_max = math.max(jump_max, moved - allowed); jump_n = jump_n + 1
                        out(string.format("JUMP %s #%d t=%.2f moved=%.2f allowed=%.2f", tag, i, race.elapsed, moved, allowed))
                    end
                end
                prev[i] = {x = k.x, z = k.z, speed = k.speed or 0}
                local ceiling = s.profiles[i].tuning.maximum_boost_speed
                local ratio = (k.speed or 0) / ceiling
                if ratio > (ratio_max[i] or 0) then ratio_max[i] = ratio end
                if ratio > 1.0 then over[i] = (over[i] or 0) + 1 end
                local ai = s.ai[i]
                if race.phase == "racing" and not d.finished and ai then
                    local lap = d.laps + 1
                    lapsum[i] = lapsum[i] or {}
                    local x = lapsum[i][lap] or {0, 0, 0}
                    x[1], x[2], x[3] = x[1] + (ai.pace_chase or 0), x[2] + (ai.pace_lift or 0), x[3] + 1
                    lapsum[i][lap] = x
                end
                if d.finished and not fin_tick[i] then fin_tick[i] = race.elapsed end
            end
            -- the head of the race
            if race.phase == "racing" then
                local o1, o2 = race.order[1], race.order[2]
                if last_order and (o1 ~= last_order[1] or o2 ~= last_order[2]) and not race.drivers[o1].finished and not race.drivers[o2].finished then
                    local m1, m2 = pace.metres(track, race.drivers[o1].progress), pace.metres(track, race.drivers[o2].progress)
                    local a, b = s.karts[o1], s.karts[o2]
                    out(string.format("SWAP %s lap=%d frac=%.3f head=%d->%d second=%d->%d gap_m=%.1f dist_m=%.1f", tag, math.floor(m1 / track.length) + 1, (m1 % track.length) / track.length,
                        last_order[1], o1, last_order[2], o2, math.abs(m1 - m2), math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2)))
                end
                last_order = {o1, o2}
                if not lead_at_last and race.drivers[o1].laps >= race.track.laps - 1 then
                    lead_at_last = {order = {race.order[1], race.order[2], race.order[3]}, t = race.elapsed}
                    local second = race.drivers[race.order[2]]
                    lead_at_last.gap_m = pace.metres(track, race.drivers[o1].progress) - pace.metres(track, second.progress)
                end
            end
        end}
    local s = r.session
    local race = s.race
    out(string.format("RACE %s laps=%d drivers=%d finished=%d elapsed=%.3f ticks=%d phase=%s slot1=%s", tag, race.track.laps, #r.drivers, (function() local n = 0; for _, d in ipairs(r.drivers) do if d.finished then n = n + 1 end end; return n end)(),
        r.elapsed, r.ticks, race.phase, tostring(ptype[1])))
    -- finish time against the gate clock
    local acc = 0
    local expected = {}
    for i, d in ipairs(race.drivers) do expected[#expected + 1] = i end
    table.sort(expected, function(a, b)
        local ta, tb = race.drivers[a].finish_time or math.huge, race.drivers[b].finish_time or math.huge
        return ta < tb or ta == tb and a < b
    end)
    for i, d in ipairs(race.drivers) do
        local sum = 0
        for _, t in ipairs(d.lap_times) do sum = sum + t end
        local last_gate = d.gate_times[#d.gate_times]
        local fin = d.finish_time
        out(string.format("TIME %s #%d finished=%s finish=%.6f lapsum=%.6f lastgate=%.6f tick_minus_finish=%.5f order_place=%d expected_place=%d position=%d", tag, i, tostring(d.finished), fin or -1, sum,
            last_gate or -1, fin and fin_tick[i] and fin_tick[i] - fin or -1, (function() for p, id in ipairs(race.finish_order) do if id == i then return p end end return 0 end)(),
            (function() for p, id in ipairs(expected) do if id == i then return p end end return 0 end)(), d.position or 0))
        local times = {}
        for _, t in ipairs(d.lap_times) do times[#times + 1] = string.format("%.3f", t) end
        out(string.format("LAP %s #%d %s", tag, i, table.concat(times, ",")))
        local pl = {}
        for lap = 1, #d.lap_times do
            local x = lapsum[i] and lapsum[i][lap]
            pl[#pl + 1] = x and string.format("%.3f/%.3f", x[1] / x[3], x[2] / x[3]) or "-"
        end
        out(string.format("PACE %s #%d chased=%.1f lifted=%.1f laps=%s", tag, i, s.ai[i].stats and s.ai[i].stats.chased or 0, s.ai[i].stats and s.ai[i].stats.lifted or 0, table.concat(pl, ",")))
        out(string.format("SPEED %s #%d peak_ratio=%.4f ticks_over_ceiling=%d peak=%.2f ceiling=%.2f", tag, i, ratio_max[i] or 0, over[i] or 0, (ratio_max[i] or 0) * s.profiles[i].tuning.maximum_boost_speed,
            s.profiles[i].tuning.maximum_boost_speed))
        local piece = string.format("%d:%d:%.17g:%d:%d", i, d.position or 0, d.finish_time or 0, d.laps or 0, 0)
        for k = 1, #piece do acc = (acc * 31 + piece:byte(k)) % 4294967291 end
    end
    out(string.format("ORDER %s lead_at_last_lap=%s gap_m=%s winner=%d elapsed_bad=%d jumps=%d jump_max=%.2f", tag, lead_at_last and table.concat(lead_at_last.order, ",") or "-",
        lead_at_last and string.format("%.1f", lead_at_last.gap_m) or "-", race.finish_order[1] or 0, elapsed_bad, jump_n, jump_max))
    out(string.format("DIGEST %s %08x", tag, acc))
end

if args[1] == "race" then
    race(args[2] or "headliner", args[3] or "iron_chorus", tonumber(args[4]) or 731, tonumber(args[5]) or 11, args[6], args[7])
else
    out("usage: race <profile> <track> <race seed> <weather seed> <scenario|-> [pack0|slotai|slow1=<f>|fast1=<f>|-]")
end
