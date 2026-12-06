-- Sprint 5 S5-36: the long race (11 laps, twelve drivers, pit stops, weather) with the real runtime and the real AI, checked for the things that stop a race:
-- softlocks and stuck karts, gate order (no gate skipped, none credited twice), the clock, the pit lane (queue, release, open entries, bays), the end of the race.
-- Read-only: the production modules run unchanged; the probe only watches the session and prints lines that start with "LR".
--   python3 tools/validation/run_lua.py tools/validation/long_race_probe.lua <profile> <track> <race seed> <weather seed> <scenario|-> [slotai|damage|-]
-- profile: warm_up|opening_act|headliner|encore|legendary_set (3, 5, 7, 9, 11 laps). slotai: participant 1 takes the AI's pit and tyre decisions (like the other whole-race probes).
-- damage: ONE tyre damage injected into driver 4 in its second lap (the same fixture as tools/validation/pit_strategy_probe.lua), to make sure a stop happens in the race.
-- Lines:  LR RACE   one per race, with the verdict fields and a digest of the result       LR VIOLATION  one per broken rule (no line = the rule held)
--         LR DRIVER one per driver                                                          LR STOP       one per pit stop
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local field = require "tests.weather_field"
local args = ARGS or {}
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local STUCK_LIMIT = 20          -- seconds in one place on the road (not in the lane's service) that count as a softlock
local GATE_GAP_LIMIT = 120      -- seconds between two gate crossings of one driver (a lap of the longest track takes about 100 s; the lane's detour is inside the gap)
local function out(text) print("LR " .. text); io.stdout:flush() end

local function run(profile, track_id, seed, wseed, scenario, mode)
    mode = mode or "-"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local tag = string.format("%s %s seed=%d w=%d %s %s", profile, track_id, seed, wseed, scenario, mode)
    local violations = {}
    local function violation(what) violations[#violations + 1] = what; out("VIOLATION " .. tag .. " " .. what) end
    local n_gates
    local watch = {}                 -- per driver: still-since, last gate time, longest stuck, longest gate gap
    local lane_max, weather_keys, last_key = 0, 0, nil
    local damaged_at
    local recoveries_seen, wired = {}, false
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather,
        slot_ai = mode == "slotai" or mode == "damage",
        on_tick = function(s, tick)
            local race = s.race
            if not wired then
                wired = true
                require("game.core.audio.events").on(s.bus, "recovery", function(d)
                    local dr, k = s.race.drivers[d.driver_id], s.karts[d.driver_id]
                    recoveries_seen[#recoveries_seen + 1] = string.format("RECOVERY %s driver=%d time=%.1f lap=%d gate=%d reason=%s from x=%.1f z=%.1f speed=%.1f surface=%s ramp=%s route=%s airtime=%s ai_state=%s pit=%s", tag, d.driver_id, s.race.elapsed, dr.laps + 1, dr.next_gate, tostring(d.reason), d.x or 0, d.z or 0, d.speed or 0, tostring(d.surface), tostring(d.ramp_id), tostring(d.route_id), tostring(d.airtime), tostring(d.ai_state), tostring(k.pit and k.pit.state))
                end)
            end
            n_gates = n_gates or #race.track.checkpoints
            local t = race.elapsed
            local key = s.weather and s.weather.key or 0
            if key ~= last_key then weather_keys = weather_keys + 1; last_key = key end
            if mode == "damage" and not damaged_at and race.phase == "racing" and race.drivers[4].laps >= 1 then
                local ty = s.karts[4].tyres
                if ty then ty.damage = .8; ty.damage_cause = "PROBE"; ty.damage_events = (ty.damage_events or 0) + 1; damaged_at = t end
            end
            local in_lane = 0
            for i, d in ipairs(race.drivers) do
                local w = watch[i]
                if not w then w = {still = nil, gate_time = 0, passed = 0, stuck = 0, gap = 0, px = nil, pz = nil}; watch[i] = w end
                local k = s.karts[i]
                -- gate order: the next gate is always the one after the last gate; every crossing moves both by exactly one
                if d.next_gate ~= (d.last_gate % n_gates) + 1 and d.passed > 0 then violation(string.format("driver=%d gate order broken: last=%d next=%d t=%.1f", i, d.last_gate, d.next_gate, t)) end
                if d.passed > w.passed then
                    if d.passed ~= w.passed + 1 then violation(string.format("driver=%d passed jumped %d->%d t=%.1f", i, w.passed, d.passed, t)) end
                    w.gap = math.max(w.gap, t - w.gate_time); w.gate_time = t; w.passed = d.passed
                end
                if not d.finished and t - w.gate_time > GATE_GAP_LIMIT and not w.gap_flag then w.gap_flag = true; violation(string.format("driver=%d no gate for %.0f s (next gate %d) t=%.1f", i, t - w.gate_time, d.next_gate, t)) end
                local p = k.pit
                local serviced = p and (p.state == "PIT_STOPPED" or p.state == "PIT_SERVICING" or p.state == "PIT_WAITING")
                if p and p.state ~= "RACING" then in_lane = in_lane + 1 end
                -- softlock: the kart stays inside two metres of one spot for STUCK_LIMIT seconds while the race runs and it is not being served
                if race.phase == "racing" and not d.finished and not serviced then
                    if w.px and (k.x - w.px) ^ 2 + (k.z - w.pz) ^ 2 < 4 then
                        w.still = w.still or t
                        local held = t - w.still
                        w.stuck = math.max(w.stuck, held)
                    else
                        w.px, w.pz, w.still = k.x, k.z, nil
                    end
                else
                    w.px, w.pz, w.still = nil, nil, nil
                end
            end
            lane_max = math.max(lane_max, in_lane)
        end}
    local s, race = r.session, r.session.race
    local laps_wanted = race.track.laps
    local finished = 0
    for _, d in ipairs(r.drivers) do if d.finished then finished = finished + 1 end end
    if not r.finished then violation(string.format("race did not finish: %d of %d drivers at t=%.1f", finished, #r.drivers, r.elapsed)) end
    -- per driver
    local worst_stuck, worst_gap, resets, recoveries = 0, 0, 0, 0
    local digest = {}
    for i, d in ipairs(race.drivers) do
        local w = watch[i] or {stuck = 0, gap = 0}
        local want = laps_wanted * n_gates
        if d.finished and d.passed ~= want then violation(string.format("driver=%d passed %d gates, a race of %d laps has %d", i, d.passed, laps_wanted, want)) end
        if d.finished and #d.lap_times ~= laps_wanted then violation(string.format("driver=%d has %d lap times, wanted %d", i, #d.lap_times, laps_wanted)) end
        local prev, ordered = -1, true
        for _, gt in ipairs(d.gate_times) do if gt <= prev then ordered = false end; prev = gt end
        if not ordered then violation(string.format("driver=%d gate times are not strictly increasing", i)) end
        local sum = 0
        for _, lt in ipairs(d.lap_times) do sum = sum + lt; if lt <= 0 then violation(string.format("driver=%d lap time %.3f <= 0", i, lt)) end end
        if d.finished and math.abs(sum - d.finish_time) > 0.05 then violation(string.format("driver=%d sum of laps %.3f differs from finish %.3f", i, sum, d.finish_time)) end
        if d.finished and d.finish_time > race.elapsed + 1e-6 then violation(string.format("driver=%d finish %.3f is after the race clock %.3f", i, d.finish_time, race.elapsed)) end
        if w.stuck > STUCK_LIMIT then violation(string.format("driver=%d stuck %.1f s", i, w.stuck)) end
        local row = r.drivers[i]
        worst_stuck, worst_gap = math.max(worst_stuck, w.stuck), math.max(worst_gap, w.gap)
        resets, recoveries = resets + row.hard_resets, recoveries + row.recoveries
        digest[#digest + 1] = string.format("%d:%d:%.3f", i, d.position or 0, d.finish_time or -1)
        out(string.format("DRIVER %s driver=%d name=%s place=%s finished=%s finish=%.2f laps=%d gates=%d stuck_max=%.1f gate_gap_max=%.1f recoveries=%d hard_resets=%d time_stuck=%.1f walls=%d contacts=%d",
            tag, i, tostring(s.entries[i].driver), tostring(d.position), tostring(d.finished), d.finish_time or -1, #d.lap_times, d.passed, w.stuck, w.gap, row.recoveries, row.hard_resets, row.stuck, row.walls, row.contacts))
    end
    -- finishing order follows the finishing times, ties by driver index
    local order = {}
    for i, d in ipairs(race.drivers) do order[#order + 1] = {i = i, t = d.finish_time or math.huge, p = d.position} end
    table.sort(order, function(a, b) return a.t < b.t or a.t == b.t and a.i < b.i end)
    for place, o in ipairs(order) do if o.p ~= place and r.finished then violation(string.format("driver=%d place %s but its finishing time ranks %d", o.i, tostring(o.p), place)) end end
    -- the pit lane: every opened entry is closed, no bay is held at the end, the lane never held more than the lane can (all twelve at most)
    local stops, aborted, open, max_in, sum_in, byid = 0, 0, 0, 0, 0, {}
    for _, e in ipairs(s.pit_log or {}) do
        if e.aborted then
            aborted = aborted + 1
            out(string.format("ABORT %s driver=%d time=%.1f lap=%d reason=%s lane_lost_at=%s damage=%.2f", tag, e.id, e.time, e.lap + 1, tostring(e.reason), tostring(e.lane_lost_at), e.damage or 0))
        else
            stops = stops + 1; byid[e.id] = (byid[e.id] or 0) + 1
            if not e.merged_at then open = open + 1; violation(string.format("pit entry of driver=%d at %.1f never merged (lap %d)", e.id, e.time, e.lap + 1))
            else
                local inside = e.merged_at - e.time
                max_in = math.max(max_in, inside); sum_in = sum_in + inside
                out(string.format("STOP %s driver=%d time=%.1f lap=%d reason=%s %s->%s inside=%.1f damage=%.2f", tag, e.id, e.time, e.lap + 1, tostring(e.reason), tostring(e.compound_from), tostring(e.compound_to or "?"), inside, e.damage or 0))
            end
        end
    end
    for index, holder in pairs(s.pit and s.pit.busy or {}) do if holder then violation(string.format("bay %s still held by driver %s at the end", tostring(index), tostring(holder))) end end
    for i, k in ipairs(s.karts) do
        local p = k.pit
        if p and r.finished and not (p.state == "RACING") then
            -- a driver that crossed the line while the lane still held it is a finished driver in the lane's exit: report, it is not a softlock if the race finished
            out(string.format("NOTE %s driver=%d ended in pit state %s", tag, i, tostring(p.state)))
        end
    end
    for _, line in ipairs(recoveries_seen) do out(line) end
    out(string.format("RACE %s result=%s finished=%d/%d elapsed=%.1f ticks=%d stops=%d aborted=%d open=%d lane_max=%d lane_inside_max=%.1f stuck_max=%.1f gate_gap_max=%.1f recoveries=%d hard_resets=%d weather_keys=%d violations=%d digest=%s",
        tag, (#violations == 0 and r.finished) and "OK" or "FAIL", finished, #r.drivers, r.elapsed, r.ticks, stops, aborted, open, lane_max, max_in, worst_stuck, worst_gap, recoveries, resets, weather_keys, #violations,
        (function(str) local h = 5381; for c in str:gmatch(".") do h = (h * 33 + c:byte()) % 4294967296 end; return string.format("%08x", h) end)(table.concat(digest, ","))))
end

-- restart:<PIT_STATE>: play the same race first and ABANDON it (a restart or a leave) at the moment a kart is in that lane state, then play it again from a new session: the second race must be the same
-- race a clean start gives (the digest of the clean run, printed by a run without `restart:`), and nothing of the first one may be left in the lane (no bay held, no state). One line "RESTART" says when the first race was cut.
local function abandon(profile, track_id, seed, wseed, scenario, mode)
    local want = mode:sub(9)
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local cut
    local ok, err = pcall(field.run, {world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather, slot_ai = true,
        on_tick = function(s)
            if s.race.phase ~= "racing" then return end
            for i, k in ipairs(s.karts) do
                if k.pit and k.pit.state == want then
                    cut = string.format("driver=%d state=%s time=%.1f lap=%d bay=%s busy=%s", i, want, s.race.elapsed, s.race.drivers[i].laps + 1, tostring(k.pit.bay), (function() local n = 0; for _ in pairs(s.pit.busy) do n = n + 1 end; return n end)())
                    error("RESTART_NOW", 0)
                end
            end
        end})
    if ok then out(string.format("RESTART %s %s %s %s: the race ended before a kart reached %s", profile, track_id, seed, scenario, want)); return end
    if err ~= "RESTART_NOW" then error(err, 0) end
    out(string.format("RESTART %s %s seed=%d w=%d %s: first race abandoned at %s", profile, track_id, seed, wseed, scenario, cut))
end

local mode = args[6]
if mode and mode:sub(1, 8) == "restart:" then
    abandon(args[1] or "legendary_set", args[2] or "iron_chorus", tonumber(args[3]) or 731, tonumber(args[4]) or 11, args[5] or "-", mode)
    mode = "slotai"
end
run(args[1] or "legendary_set", args[2] or "iron_chorus", tonumber(args[3]) or 731, tonumber(args[4]) or 11, args[5] or "-", mode)
