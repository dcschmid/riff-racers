-- Sprint 5 S5-27: one whole race of the difficulty test matrix with the REAL runtime and its real AI (the analytic ground of the lap harness, no engine; the
-- same stand-in as tools/validation/track_elements_probe.lua census). Read-only: it measures, it injects nothing.
--   python3 tools/validation/run_lua.py tools/validation/difficulty_matrix_probe.lua race <profile> <track> <race seed> <weather seed> <scenario|-> [human driver id|-] [pack0|-] [slotai|-] [stoplap=<n>]
-- `pack0` is a MEASUREMENT only (O-02): the pack-pace strength `rubber_band` of the profile is set to 0 in memory for this process, so the field is the plain AI without the
-- running-order coupling of ai/pace.lua. No data file is read differently or written; without the word the race is the shipped one.
-- `slotai` is a MEASUREMENT only (O-115): slot 1 takes the AI's pit and tyre decisions (participant type "ai" in memory), because the autopilot of a human slot never requests a stop.
-- Output (stdout, lines start with "DM"): RACE (the identity of the test and the field summary), D (one line per driver: finish, laps, stops, tyre, route and ramp events,
-- walls, recoveries, mistakes), LAPS (every lap time of every driver). tools/validation/difficulty_matrix_report.py turns the raw lines into the matrix.
-- The human slot (grid slot of entry 1) is driven by the same autopilot as every other kart in this harness: a rotation of `human driver id` changes the kart and driver
-- in that slot, not the way it is driven (no human, no pad: that is NOT TESTED).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local events = require "game.core.audio.events"
local args = ARGS or {}
local function out(text) print("DM " .. text); io.stdout:flush() end
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}

local function race(profile, track_id, seed, wseed, scenario, human, pack0, slotai, force)
    local stoplap = force and tonumber(tostring(force):match("^stoplap=(%d+)$")) or nil      -- S5-29 (measurement only): slot 1 requests one stop at the start of this lap
    local forced_done = false
    if stoplap then          -- slot 1 is an AI-type racer (the lane machine hands it the lane's line) whose own pit strategy is switched off in this process: its only stop is the asked one
        local ai_pit = require "game.core.ai.pit"
        local decide = ai_pit.decide
        ai_pit.decide = function(session, id, kart, ai, p)
            if id ~= 1 then return decide(session, id, kart, ai, p) end
            local lane = kart.pit and kart.pit.state
            if (lane and lane ~= "RACING") or (ai.pit_done or 0) > 0 then forced_done = true end
            if not forced_done and (session.race.drivers[1].laps or 0) + 1 >= stoplap then ai.pit, ai.pit_reason, ai.pit_compound = true, "FORCED", "dry" end      -- the manager asks for the lane within its request distance, as for every AI stop
        end
    end
    if pack0 == "pack0" then require("game.core.race.difficulty").get(profile).rubber_band = 0 end
    local field = require "tests.weather_field"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario and scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local humans = human and human ~= "-" and {{driver_id = human}} or nil
    local E, wired, tyre, vmax, cond = {}, false, {}, {}, {}
    local lapcond, lastlap, ticks, last_clock = {}, {}, {}, os.clock()       -- S5-29 (measurement only): condition at the end of each lap, and the wall time of every harness step
    local function row(id) E[id] = E[id] or {enter = 0, done = 0, failed = 0, takeoff = 0, landing = 0, perfect = 0}; return E[id] end
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather, humans = humans, slot_ai = slotai == "slotai" or stoplap ~= nil,
        on_tick = function(s)
            for i, k in ipairs(s.karts) do
                if not tyre[i] and k.tyres then tyre[i] = k.tyres.compound end      -- the set the driver started on (first tick the kart has one)
                -- S5-28 (measurement only): the set's condition up to the flag (not the coast after it) and the peak speed of the kart over the race
                if k.tyres and not k.race_finished then cond[i] = k.tyres.condition end
                if (k.speed or 0) > (vmax[i] or 0) then vmax[i] = k.speed end
                local laps = s.race.drivers[i] and s.race.drivers[i].laps or 0
                if k.tyres and laps > (lastlap[i] or 0) then lastlap[i] = laps; lapcond[i] = lapcond[i] or {}; lapcond[i][laps] = k.tyres.condition end
            end
            local now = os.clock(); ticks[#ticks + 1] = now - last_clock; last_clock = now
            if not wired then
                wired = true
                events.on(s.bus, "special_route_enter", function(d)
                    row(d.driver_id).enter = row(d.driver_id).enter + 1
                    -- S5-28 (measurement only): in which lap of the race each entry happens (lap = laps completed + 1)
                    out(string.format("ROUTE %s %s %d %d %s driver=%d route=%s lap=%d t=%.1f", profile, track_id, seed, wseed, scenario or "-", d.driver_id, d.route_id, s.race.drivers[d.driver_id].laps + 1, s.race.elapsed))
                end)
                events.on(s.bus, "special_route_complete", function(d) row(d.driver_id).done = row(d.driver_id).done + 1 end)
                events.on(s.bus, "special_route_failed", function(d) row(d.driver_id).failed = row(d.driver_id).failed + 1 end)
                events.on(s.bus, "jump", function(d) row(d.driver_id).takeoff = row(d.driver_id).takeoff + 1 end)
                events.on(s.bus, "jump_landing", function(d) local x = row(d.driver_id); x.landing = x.landing + 1; if d.quality == "perfect" then x.perfect = x.perfect + 1 end end)
            end
        end}
    local s = r.session
    local laps = s.track.laps
    local finished = 0
    for _, d in ipairs(r.drivers) do if d.finished then finished = finished + 1 end end
    local tag = string.format("%s %s %d %d %s", profile, track_id, seed, wseed, scenario or "-")
    out(string.format("RACE %s pack=%s slot=%s human=%s laps=%d drivers=%d finished=%d elapsed=%.3f ticks=%d phase=%s", tag, pack0 == "pack0" and "0" or "shipped", stoplap and ("stop" .. stoplap) or slotai == "slotai" and "ai" or "autopilot", human or "-", laps, #r.drivers, finished, r.elapsed or 0, r.ticks or 0, s.race.phase))
    local stops, parts, acc = {}, {}, 0
    for _, e in ipairs(s.pit_log or {}) do
        if not e.aborted then stops[e.id] = stops[e.id] or {}; stops[e.id][#stops[e.id] + 1] = e.lap + 1 end
    end
    for _, e in ipairs(s.pit_log or {}) do          -- S5-29 (measurement only): every scalar field of the stop record, the reason and the plan numbers included
        local keys = {}
        for k, v in pairs(e) do if type(v) == "number" or type(v) == "string" or type(v) == "boolean" then keys[#keys + 1] = k end end
        table.sort(keys)
        local parts = {}
        for _, k in ipairs(keys) do
            local v = e[k]
            parts[#parts + 1] = k .. "=" .. (type(v) == "number" and string.format("%.4g", v) or tostring(v):gsub("%s", "_"))
        end
        out(string.format("STOP %s %s", tag, table.concat(parts, " ")))
    end
    for _, d in ipairs(r.drivers) do
        local x = row(d.id)
        local st = stops[d.id] or {}
        local entrydata = s.entries[d.id]
        out(string.format("D %s #%d driver=%s kart=%s grid=%s pos=%d finish=%.3f best=%.3f laps=%d tyre=%s stops=%d stop_laps=%s walls=%d spins=%d recoveries=%d mistakes=%d severe=%d contacts=%d enter=%d done=%d failed=%d takeoffs=%d landings=%d perfect=%d tyre_end=%.3f set_end=%d vmax=%.2f dmg=%d",
            tag, d.id, tostring(d.driver), tostring(entrydata and entrydata.kart_id or entrydata and entrydata.kart or "-"), tostring(entrydata and entrydata.grid_slot or "-"), d.position or 0, d.finish_time or 0, d.best_lap or 0,
            d.laps or 0, tyre[d.id] or "-", #st, #st > 0 and table.concat(st, ",") or "-", d.walls or 0, d.spins or 0, d.recoveries or 0, d.mistakes or 0, d.severe or 0, d.contacts or 0,
            x.enter, x.done, x.failed, x.takeoff, x.landing, x.perfect,
            cond[d.id] or -1, s.karts[d.id] and s.karts[d.id].tyres and s.karts[d.id].tyres.set or 0, vmax[d.id] or 0, s.karts[d.id] and s.karts[d.id].tyres and s.karts[d.id].tyres.damage_events or 0))
        local times = {}
        for _, t in ipairs(s.race.drivers[d.id].lap_times) do times[#times + 1] = string.format("%.3f", t) end
        out(string.format("LAPS %s #%d %s", tag, d.id, table.concat(times, ",")))
        local cs = {}
        for lap = 1, (d.laps or 0) - 1 do cs[#cs + 1] = string.format("%.3f", lapcond[d.id] and lapcond[d.id][lap] or -1) end
        out(string.format("COND %s #%d %s", tag, d.id, #cs > 0 and table.concat(cs, ",") or "-"))
        local piece = string.format("%d:%d:%.17g:%d:%d:%d:%.17g", d.id, d.position or 0, d.finish_time or 0, d.walls or 0, d.recoveries or 0, d.laps or 0, d.best_lap or 0)
        parts[#parts + 1] = piece
        for k = 1, #piece do acc = (acc * 31 + piece:byte(k)) % 4294967291 end
    end
    table.sort(ticks)
    local function pct(q) return ticks[math.max(1, math.floor(#ticks * q))] or 0 end
    out(string.format("TICK %s n=%d p50_ms=%.3f p99_ms=%.3f p999_ms=%.3f max_ms=%.3f", tag, #ticks, pct(.5) * 1000, pct(.99) * 1000, pct(.999) * 1000, (ticks[#ticks] or 0) * 1000))
    out(string.format("DIGEST %s %08x", tag, acc))
end

if args[1] == "race" then
    race(args[2] or "headliner", args[3] or "iron_chorus", tonumber(args[4]) or 731, tonumber(args[5]) or 11, args[6], args[7], args[8], args[9], args[10])
else
    out("usage: race <profile> <track> <race seed> <weather seed> <scenario|-> [human driver id|-] [pack0|-] [slotai|-] [stoplap=<n>]")
end
