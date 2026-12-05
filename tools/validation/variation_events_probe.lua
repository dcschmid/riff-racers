-- Sprint 5 S5-31: where do the changes in a race come from? One whole race with the REAL runtime and real AI (analytic ground of the lap harness, no engine; same stand-in as
-- tools/validation/difficulty_matrix_probe.lua). Read-only: it counts what the bus and the running order say, it changes nothing. Slot 1 takes the AI decisions (`slot_ai`),
-- so all twelve karts are driven alike.
--   python3 tools/validation/run_lua.py tools/validation/variation_events_probe.lua race <profile> <track> <race seed> <weather seed> <scenario|->
-- Output lines (stdout, start with "VE"):
--   RACE   the race and its key numbers
--   OVT    one overtake: a pair of neighbours that swapped and stayed swapped for the next two samples (1 Hz), with the first matching cause (start, pit lane, recovery, contact, hazard or
--          tyre damage, shortcut/jump route, else pace) found in the seconds before it
--   EVT    how often each bus event happened in the race (all drivers)
--   RIV    rivalry events: `rivalry_change` and `rivalry_resolved`
--   LAPPOS the rank of every driver at the end of each of its laps (the course of the race)
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local events = require "game.core.audio.events"
local args = ARGS or {}
local function out(text) print("VE " .. text); io.stdout:flush() end
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local WATCH = {"significant_collision", "recovery", "hazard_hit", "tyre_damage", "special_route_enter", "special_route_complete", "special_route_failed", "pit_stop_done", "pit_release",
    "weather_change", "rivalry_change", "rivalry_resolved", "boost_pad", "jump_landing"}
local START = 15          -- seconds after the green light (the same window as game/core/race/telemetry.lua START_WINDOW)
local WINDOW = {recovery = 8, collision = 5, hazard = 8, route = 8}          -- seconds before the confirmed overtake

local function race(profile, track_id, seed, wseed, scenario)
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local weather = scenario and scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local tag = string.format("%s %s %d %d %s", profile, track_id, seed, wseed, scenario or "-")
    local wired, tick = false, 0
    local last = {}                  -- last[kind][driver] = race time of the last such event
    local count, riv = {}, {change = 0, resolved = 0, up = 0, down = 0, pairs = {}}
    local hist = {}                  -- the last three rank maps (1 Hz) and the pit flags
    local lap_seen, lappos = {}, {}
    local overtakes, causes = 0, {}
    local function mark(kind, driver, time)
        last[kind] = last[kind] or {}
        if driver then last[kind][driver] = time end
    end
    local function recent(kind, window, a, b, now)
        local t = last[kind]
        if not t then return false end
        for _, id in ipairs({a, b}) do if t[id] and now - t[id] <= window then return true end end
        return false
    end
    local r = require("tests.weather_field").run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = true, weather = weather,
        slot_ai = true,
        on_tick = function(s)
            tick = tick + 1
            local race = s.race
            if not wired then
                wired = true
                for _, name in ipairs(WATCH) do
                    events.on(s.bus, name, function(d)
                        count[name] = (count[name] or 0) + 1
                        local now = s.race.elapsed
                        local id = d.driver_id or d.holder
                        if name == "recovery" then mark("recovery", id, now)
                        elseif name == "significant_collision" then mark("collision", id, now); mark("collision", d.other_id, now)
                        elseif name == "hazard_hit" or name == "tyre_damage" then mark("hazard", id, now)
                        elseif name:find("^special_route") then mark("route", id, now)
                        elseif name == "rivalry_change" then
                            riv.change = riv.change + 1
                            if (d.to or 0) > (d.from or 0) then riv.up = riv.up + 1 else riv.down = riv.down + 1 end
                            riv.pairs[tostring(d.holder) .. ">" .. tostring(d.target)] = true
                        elseif name == "rivalry_resolved" then riv.resolved = riv.resolved + 1 end
                    end)
                end
            end
            -- the course of the race: the rank of a driver when it completes a lap
            for i, d in ipairs(race.drivers) do
                if race.phase == "racing" and d.laps ~= (lap_seen[i] or 0) then
                    lap_seen[i] = d.laps
                    local rank = 0
                    for p, id in ipairs(race.order) do if id == i then rank = p end end
                    lappos[i] = lappos[i] or {}
                    lappos[i][#lappos[i] + 1] = rank
                end
            end
            if race.phase == "racing" and tick % 60 == 0 then
                local rank, pit = {}, {}
                for p, id in ipairs(race.order) do
                    if not race.drivers[id].finished then rank[id] = p end
                    local k = s.karts[id]
                    pit[id] = (k.pit and k.pit.state or "RACING") ~= "RACING"
                end
                hist[#hist + 1] = {rank = rank, pit = pit, t = race.elapsed}
                -- an overtake is confirmed with the two samples after it: sample n-2 is "before", n-1 and n are "after"
                local n = #hist
                if n >= 3 then
                    local before, a1, a2 = hist[n - 2], hist[n - 1], hist[n]
                    for id, rb in pairs(before.rank) do
                        local other
                        for id2, rb2 in pairs(before.rank) do if rb2 == rb - 1 then other = id2 end end        -- the kart directly ahead of `id` before
                        if other and a1.rank[id] and a1.rank[other] and a2.rank[id] and a2.rank[other]
                            and a1.rank[id] < a1.rank[other] and a2.rank[id] < a2.rank[other] then
                            -- id passed other (and stayed ahead)
                            local now = a1.t
                            local cause = "pace"
                            if now <= START then cause = "start"          -- the grid dissolves: the first seconds after the green light are the start, not the race
                            elseif before.pit[id] or before.pit[other] or a1.pit[id] or a1.pit[other] then cause = "pit"
                            elseif recent("recovery", WINDOW.recovery, id, other, now) then cause = "recovery"
                            elseif recent("collision", WINDOW.collision, id, other, now) then cause = "contact"
                            elseif recent("hazard", WINDOW.hazard, id, other, now) then cause = "hazard_or_damage"
                            elseif recent("route", WINDOW.route, id, other, now) then cause = "route" end
                            -- every kind of event that is near, not only the first: the report compares each against the chance of finding one in the window at all
                            local near = {}
                            if before.pit[id] or before.pit[other] or a1.pit[id] or a1.pit[other] then near[#near + 1] = "pit" end
                            if recent("recovery", WINDOW.recovery, id, other, now) then near[#near + 1] = "recovery" end
                            if recent("collision", WINDOW.collision, id, other, now) then near[#near + 1] = "contact" end
                            if recent("hazard", WINDOW.hazard, id, other, now) then near[#near + 1] = "hazard" end
                            if recent("route", WINDOW.route, id, other, now) then near[#near + 1] = "route" end
                            overtakes = overtakes + 1
                            causes[cause] = (causes[cause] or 0) + 1
                            out(string.format("OVT %s t=%.0f passer=%d passed=%d rank=%d cause=%s near=%s", tag, now, id, other, a1.rank[id], cause, #near > 0 and table.concat(near, "+") or "-"))
                        end
                    end
                end
            end
        end}
    local s = r.session
    local fin = 0
    for _, d in ipairs(s.race.drivers) do if d.finished then fin = fin + 1 end end
    out(string.format("RACE %s laps=%d drivers=%d finished=%d elapsed=%.3f overtakes=%d", tag, s.race.track.laps, #s.race.drivers, fin, r.elapsed, overtakes))
    local parts = {}
    for _, name in ipairs(WATCH) do parts[#parts + 1] = string.format("%s=%d", name, count[name] or 0) end
    out(string.format("EVT %s %s", tag, table.concat(parts, " ")))
    local npairs = 0
    for _ in pairs(riv.pairs) do npairs = npairs + 1 end
    out(string.format("RIV %s change=%d up=%d down=%d resolved=%d pairs=%d", tag, riv.change, riv.up, riv.down, riv.resolved, npairs))
    for i = 1, #s.race.drivers do
        out(string.format("LAPPOS %s #%d finish_pos=%d %s", tag, i, s.race.drivers[i].position or 0, table.concat(lappos[i] or {}, ",")))
    end
end

if args[1] == "race" then
    race(args[2] or "headliner", args[3] or "iron_chorus", tonumber(args[4]) or 731, tonumber(args[5]) or 11, args[6])
else
    out("usage: race <profile> <track> <race seed> <weather seed> <scenario|->")
end
