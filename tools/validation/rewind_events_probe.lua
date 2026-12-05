-- Sprint 5 S5-33: every Riff Rewind highlight event of one WHOLE race with the real runtime and its real AI (the analytic ground of the lap harness, no engine, no pad), against the
-- bus events and the state that should have caused it. Read-only: the production modules run unchanged; the only wrapper records every call of core/rewind/detect.lua emit.
--   python3 tools/validation/run_lua.py tools/validation/rewind_events_probe.lua race <profile> <track> <race seed> <weather seed> <scenario|-> [slotai|-]
-- Output lines start with "RW":
-- RACE   run summary                                          EMIT  every emit call: kind, focus, other, time, the clip moment, the answer of the recorder, the state of both karts
-- BUS    the bus events that can cause a highlight, with time and driver                           CLIP  every clip Riff Rewind keeps at the end, with its window, its frames and the focus kart
--                                                                                                    position in the frame nearest to the clip time against the kart position at the emit
-- POOL   limits of the final list (count, seconds, bytes, kinds)     END  the recorder after the finish: closed, ring empty, a later emit refused     DIGEST fingerprint
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local events = require "game.core.audio.events"
local detect = require "game.core.rewind.detect"
local recorder = require "game.core.rewind.recorder"
local args = ARGS or {}
local function out(text) print("RW " .. text); io.stdout:flush() end
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local WATCH = {"significant_collision", "land", "jump_landing", "special_route_complete", "special_route_failed", "pit_release", "pit_stop_done", "tyre_damage", "rivalry_resolved", "recovery"}

local function race(profile, track_id, seed, wseed, scenario, mode)
    mode = mode or "-"
    local field = require "tests.weather_field"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario and scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local tag = string.format("%s %s %d %d %s %s", profile, track_id, seed, wseed, scenario or "-", mode)
    local calls, bus = {}, {}
    local orig = detect.emit
    local wired = false
    detect.emit = function(s, kind, id, other, bonus, moment)
        local before = #(s.rewind.clips or {})
        local accepted = orig(s, kind, id, other, bonus, moment)
        local k, o = s.karts[id], other and s.karts[other] or nil
        local d, od = s.race.drivers[id], other and s.race.drivers[other] or nil
        calls[#calls + 1] = {kind = kind, focus = id, other = other or 0, t = s.race.elapsed, moment = moment or s.race.elapsed, accepted = accepted and true or false,
            human = s.participants[id].type == "human", other_human = other and s.participants[other].type == "human" or false, closed = s.rewind.closed and true or false,
            x = k.x, z = k.z, speed = k.speed or 0, grounded = k.grounded and true or false, drifting = k.drifting and true or false,
            progress = d.progress or 0, position = d.position, laps = d.laps, finished = d.finished and true or false,
            ox = o and o.x or 0, oz = o and o.z or 0, oprogress = od and od.progress or 0, oposition = od and od.position or 0,
            dist = o and math.sqrt((k.x - o.x) ^ 2 + (k.z - o.z) ^ 2) or -1, nclips = #(s.rewind.clips or {}), phase = s.race.phase}
        return accepted
    end
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather,
        slot_ai = mode:find("slotai", 1, true) ~= nil,
        on_tick = function(s)
            if wired then return end
            wired = true
            for _, name in ipairs(WATCH) do
                events.on(s.bus, name, function(d)
                    bus[#bus + 1] = {kind = name, t = s.race.elapsed, driver = d.driver_id or d.holder or 0, other = d.other_id or d.target or 0, v = d.impact_speed or 0, a = d.airtime or 0,
                        info = tostring(d.quality or d.reason or d.serious or d.ramp_id or "-"), ramp = tostring(d.ramp_id or "-"), phase = s.race.phase}
                end)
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
    for _, c in ipairs(calls) do
        local line = string.format("kind=%s focus=%d other=%d t=%.4f moment=%.4f accepted=%s human=%s other_human=%s closed=%s x=%.2f z=%.2f speed=%.2f grounded=%s drifting=%s progress=%.4f position=%d laps=%d finished=%s " ..
            "ox=%.2f oz=%.2f oprogress=%.4f oposition=%d dist=%.2f nclips=%d phase=%s", c.kind, c.focus, c.other, c.t, c.moment, tostring(c.accepted), tostring(c.human), tostring(c.other_human), tostring(c.closed),
            c.x, c.z, c.speed, tostring(c.grounded), tostring(c.drifting), c.progress, c.position or 0, c.laps, tostring(c.finished), c.ox, c.oz, c.oprogress, c.oposition, c.dist, c.nclips, c.phase)
        out("EMIT " .. tag .. " " .. line); mix(line)
    end
    for _, b in ipairs(bus) do out(string.format("BUS %s kind=%s t=%.4f driver=%d other=%d v=%.3f a=%.3f ramp=%s info=%s phase=%s", tag, b.kind, b.t, b.driver, b.other, b.v, b.a, b.ramp, b.info, b.phase)) end
    local clips = recorder.finish(s.rewind, s)
    local config = require "game.core.rewind.config"
    local seconds, bytes = 0, s.rewind.bytes or 0
    local kinds = {}
    for i, c in ipairs(clips) do
        local f = c.frames
        local nearest, best = nil, 9e9
        for _, fr in ipairs(f) do local e = math.abs(fr.t - c.time); if e < best then best, nearest = e, fr end end
        local fx, fz = 0, 0
        if nearest then local a = nearest.k[c.driver]; fx, fz = a and a[1] or 0, a and a[3] or 0 end
        local sorted = true
        for j = 2, #f do if f[j].t < f[j - 1].t then sorted = false end end
        seconds = seconds + (#f > 1 and f[#f].t - f[1].t or 0)
        kinds[c.kind] = (kinds[c.kind] or 0) + 1
        local line = string.format("kind=%s driver=%d other=%d time=%.4f lap=%d score=%d start=%.4f stop=%.4f frames=%d tfirst=%.4f tlast=%.4f nearest_dt=%.4f fx=%.2f fz=%.2f sorted=%s provisional=%s",
            c.kind, c.driver, c.other or 0, c.time, c.lap or 0, c.score, c.start, c.stop, #f, f[1] and f[1].t or -1, f[#f] and f[#f].t or -1, best, fx, fz, tostring(sorted), tostring(c.provisional or false))
        out("CLIP " .. tag .. " " .. line); mix(line)
    end
    local maxkind = 0
    for _, v in pairs(kinds) do maxkind = math.max(maxkind, v) end
    out(string.format("POOL %s clips=%d seconds=%.2f bytes=%d max_per_kind=%d limit_clips=%d limit_seconds=%d limit_budget=%d limit_per_kind=%d", tag, #clips, seconds, bytes, maxkind,
        config.max_clips, config.max_seconds, config.budget, config.max_per_kind))
    local late = detect.emit(s, "collision", 1, 2)
    out(string.format("END %s closed=%s ring=%d count=%d late_emit_accepted=%s clips_after=%d", tag, tostring(s.rewind.closed), #(s.rewind.ring or {}), s.rewind.count or 0, tostring(late and true or false), #s.rewind.clips))
    out(string.format("DIGEST %s %08x", tag, acc))
end

if args[1] == "race" then
    race(args[2] or "warm_up", args[3] or "iron_chorus", tonumber(args[4]) or 951, tonumber(args[5]) or 11, args[6], args[7])
else
    out("usage: race <profile> <track> <race seed> <weather seed> <scenario|-> [slotai|-]")
end
