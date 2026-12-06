-- Sprint 5 S5-32: photo finish and result integrity in one WHOLE race with the real runtime and its real AI (the analytic ground of the lap harness, no engine, no pad).
-- Read-only: the production modules run unchanged; the only wrapper records every call of core/rewind/detect.lua emit. Output lines start with "FI".
--   python3 tools/validation/run_lua.py tools/validation/finish_integrity_probe.lua race <profile> <track> <race seed> <weather seed> <scenario|-> [slotai|-]
-- slotai: participant 1 is typed "ai" in memory (so all twelve drive alike); without it slot 1 is the human autopilot (type "human": its highlights score 20 higher).
-- RACE   run summary          FIN   every driver: place, exact finishing time, laps, status           EMIT  every emit call of the detector with the answer of the recorder
-- CLIP   every clip Riff Rewind keeps at the end (recorder.finish), with its window                                    CALL  the call of the result screen (ui/championship/close_finish.lua)
-- ROW    the result rows (core/results/standings.lua snapshot): place, status, total time          EVT   significant_collision / recovery events from 8 s before the first finish on
-- DIGEST fingerprint of the above
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local events = require "game.core.audio.events"
local detect = require "game.core.rewind.detect"
local recorder = require "game.core.rewind.recorder"
local standings = require "game.core.results.standings"
local close_finish = require "game.ui.championship.close_finish"
local args = ARGS or {}
local function out(text) print("FI " .. text); io.stdout:flush() end
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}

local function race(profile, track_id, seed, wseed, scenario, mode)
    mode = mode or "-"
    local field = require "tests.weather_field"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario and scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local tag = string.format("%s %s %d %d %s %s", profile, track_id, seed, wseed, scenario or "-", mode)
    local emitted, evt = {}, {}
    local first_finish
    local orig = detect.emit
    local session_ref
    detect.emit = function(s, kind, id, other, bonus, moment)
        local accepted = orig(s, kind, id, other, bonus, moment)
        if kind == "photo" or kind == "finish" then
            emitted[#emitted + 1] = {kind = kind, focus = id, other = other, t = s.race.elapsed, accepted = accepted and true or false, human = s.participants[id].type == "human"}
        end
        return accepted
    end
    local wired = false
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather,
        slot_ai = mode:find("slotai", 1, true) ~= nil,
        on_tick = function(s)
            session_ref = s
            if not wired then
                wired = true
                events.on(s.bus, "significant_collision", function(d) evt[#evt + 1] = {kind = "collision", id = d.driver_id, other = d.other_id, t = s.race.elapsed, v = d.impact_speed or 0} end)
                events.on(s.bus, "recovery", function(d) evt[#evt + 1] = {kind = "recovery", id = d.driver_id, other = 0, t = s.race.elapsed, v = 0} end)
            end
            if not first_finish then
                for _, d in ipairs(s.race.drivers) do if d.finished then first_finish = d.finish_time end end
            end
        end}
    detect.emit = orig
    local s = r.session
    local race = s.race
    local n = 0
    for _, d in ipairs(race.drivers) do if d.finished then n = n + 1 end end
    out(string.format("RACE %s laps=%d drivers=%d finished=%d elapsed=%.3f phase=%s slot1=%s", tag, race.track.laps, #race.drivers, n, r.elapsed, race.phase, s.participants[1].type))
    local acc = 0
    local function mix(text) for k = 1, #text do acc = (acc * 31 + text:byte(k)) % 4294967291 end end
    for i, d in ipairs(race.drivers) do
        local line = string.format("%d place=%d finish=%.9f laps=%d finished=%s order=%d", i, d.position or 0, d.finish_time or -1, d.laps or 0, tostring(d.finished),
            (function() for p, id in ipairs(race.finish_order) do if id == i then return p end end return 0 end)())
        out("FIN " .. tag .. " #" .. line); mix(line)
    end
    for _, e in ipairs(emitted) do
        out(string.format("EMIT %s kind=%s focus=%d other=%d t=%.4f accepted=%s human=%s", tag, e.kind, e.focus, e.other or 0, e.t, tostring(e.accepted), tostring(e.human)))
    end
    local rows = standings.snapshot(s, true)
    for _, row in ipairs(rows) do
        local line = string.format("%s place=%d status=%s total=%.9f", tostring(row.driver_id), row.position, row.status, row.total_time or -1)
        out("ROW " .. tag .. " " .. line); mix(line)
    end
    local call = close_finish.of({standings = rows})
    if call then
        out(string.format("CALL %s kind=%s place=%d gap=%.9f winner=%s other=%s detail=%s", tag, call.kind, call.place, call.gap, tostring(call.winner), tostring(call.other), call.detail))
        mix("call" .. call.kind .. call.place)
    else out("CALL " .. tag .. " none") end
    local clips = recorder.finish(s.rewind, s)
    for _, c in ipairs(clips) do
        out(string.format("CLIP %s kind=%s driver=%d other=%d time=%.4f score=%d start=%.4f stop=%.4f", tag, c.kind, c.driver, c.other or 0, c.time, c.score, c.start, c.stop))
        if c.kind == "photo" or c.kind == "finish" or c.kind == "winning_pass" then mix("clip" .. c.kind .. c.driver) end
    end
    out(string.format("CLIPS %s total=%d", tag, #clips))
    for _, e in ipairs(evt) do
        if first_finish and e.t >= first_finish - 8 then out(string.format("EVT %s kind=%s id=%d other=%d t=%.3f v=%.1f", tag, e.kind, e.id, e.other or 0, e.t, e.v)) end
    end
    out(string.format("DIGEST %s %08x", tag, acc))
end

if args[1] == "race" then
    race(args[2] or "warm_up", args[3] or "iron_chorus", tonumber(args[4]) or 901, tonumber(args[5]) or 11, args[6], args[7])
else
    out("usage: race <profile> <track> <race seed> <weather seed> <scenario|-> [slotai|-]")
end
