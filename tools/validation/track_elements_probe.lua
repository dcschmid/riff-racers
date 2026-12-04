-- Sprint 5 S5-20: the register of the shortcuts and jumps of the five demo tracks, read from the REAL tracks the runtime builds (game/worlds/metal/**/track.json through
-- catalog, overlay, runtime.new: routes.prepare, special.prepare and the ramp frames have run). Read-only; nothing is invented: a column the data does not carry prints `-`.
--   python3 tools/validation/run_lua.py tools/validation/track_elements_probe.lua register [track_id]
-- Lines start with "TE": TRACK (counts), SHORTCUT (entry/exit, lengths, design times, the AI's own numbers), RAMP (frame, size, impulse, linked landing, flight and the speed it needs),
-- LANDING, and SUMMARY. The design time of a stretch is the sum of its legs over the point `speed` the track data carries (not a lap time: the kart's real pace is measured by
-- tools/validation/cut_probe.py in the engine).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local runtime = require "game.main.runtime"
local harness = require "tests.lap_harness"
local tuning = require "game.core.kart.tuning"
local args = ARGS or {}
local function out(text) print("TE " .. text); io.stdout:flush() end
local function f(v, d) return type(v) == "number" and string.format("%." .. (d or 1) .. "f", v) or "-" end
local ORDER = {"iron_chorus", "razorline_riot", "cathedral_of_ash", "machine_reign", "frostfire_run"}

local function dist(a, b) return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) end

local n_points
local function register(track_id)
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local s = runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = "headliner", seed = 731})
    local t = s.track
    local n = #t.points
    n_points = n
    local gravity = 9.81 * tuning.gravity_multiplier
    local routes, ramps = t.shortcuts or {}, t.ramps or {}
    local jump_routes = 0
    for _, r in ipairs(routes) do for _, p in ipairs(r.points) do if p.air then jump_routes = jump_routes + 1; break end end end
    local sites, site_count, kickers = {}, 0, 0
    for _, r in ipairs(ramps) do
        if r.route then kickers = kickers + 1 elseif not sites[r.node] then sites[r.node] = true; site_count = site_count + 1 end
    end
    out(string.format("TRACK %s name=%s length=%.0f m laps_data=%d points=%d checkpoints=%d shortcuts=%d of_which_jump_routes=%d ramps=%d jump_sites=%d route_kickers=%d landing_zones=%d respawns=%d timed_hazards=%d boost_pads=%d",
        track_id, entry.name, t.length, t.laps or 0, n, #t.checkpoints, #routes, jump_routes, #ramps, site_count, kickers, #(t.landing_zones or {}), #(t.respawns or {}), #(t.timed_hazards or {}), #(t.boost_pads or {})))

    for index, r in ipairs(routes) do
        local length, time_route, air = 0, 0, 0
        for i = 1, #r.points - 1 do
            local a, b = r.points[i], r.points[i + 1]
            local leg = dist(a, b)
            length = length + leg
            time_route = time_route + leg / math.max(1, a.speed or 20)
            if a.air then air = air + 1 end
        end
        local d0, d1 = t.points[r.node].distance, t.points[r.exit_node].distance
        local main = (d1 - d0) % t.length
        local time_main = 0
        local i = r.node
        while i ~= r.exit_node do
            local j = i % n + 1
            local a, b = t.points[i], t.points[j]
            time_main = time_main + dist(a, b) / math.max(1, a.speed or 20)
            i = j
        end
        local first, last = r.points[1], r.points[#r.points]
        local recoveries = 0
        for _, rp in ipairs(t.respawns or {}) do
            local inside = ((rp.node - r.node) % n) <= ((r.exit_node - r.node) % n)
            if inside then recoveries = recoveries + 1 end
        end
        local ai = r.ai_info or {}
        local function span(list, key)
            local n, ids = 0, {}
            for _, h in ipairs(list or {}) do
                local node = h[key or "node"]
                if node and ((node - r.node) % n_points) <= ((r.exit_node - r.node) % n_points) then n = n + 1; ids[#ids + 1] = tostring(h.id or h.kind or "?") end
            end
            return n, table.concat(ids, ",")
        end
        local hz_n, hz_ids = span(t.timed_hazards)
        local bp_n, bp_ids = span(t.boost_pads)
        -- the gate the race expects next while a kart is still 3 nodes before the mouth: the AI only plans a route while `driver.next_gate == entry_gate` (ai/special.lua think)
        local approach
        for g, c in ipairs(t.checkpoints) do
            local node = c.node or 0
            if node >= r.node - 3 then approach = g; break end
        end
        approach = approach or 1
        local gate_at_mouth = {}
        for g, c in ipairs(t.checkpoints) do if math.abs((c.node or -99) - r.node) <= 1 then gate_at_mouth[#gate_at_mouth + 1] = g end end
        local ramp_ids = {}
        for _, ramp in ipairs(ramps) do
            if ramp.route == r.id then ramp_ids[#ramp_ids + 1] = ramp.id
            elseif ramp.frame then
                for k = 1, #r.points do
                    if dist(ramp.frame, r.points[k]) < (ramp.length + r.width) and r.points[k].air then ramp_ids[#ramp_ids + 1] = ramp.id; break end
                end
            end
        end
        out(string.format("SHORTCUT %s #%d id=%s name=%q kind=%s reward=%s entry_node=%d exit_node=%d entry_gate=%s entry=(%.0f,%.0f,%.1f) exit=(%.0f,%.0f,%.1f) route_m=%.0f main_m=%.0f saved_m=%.0f route_s=%.1f main_s=%.1f design_gain_s=%.1f width=%.1f entry_width=%s legs=%d air_legs=%d ramps=[%s] respawns_between=%d gate_next_3_before=%d equals_entry_gate=%s gates_at_mouth=[%s] hazards_on_stretch=%d[%s] boost_pads_on_stretch=%d[%s] timeout=%s ai_gain=%s ai_risk=%s ai_min_speed=%s ai_jump_speed=%s ai_skill_req=%s ai_trait=%s",
            track_id, index, r.id, r.name or r.label or r.id, tostring(r.kind), tostring(r.reward), r.node, r.exit_node, tostring(r.entry_gate), first.x, first.z, first.y or 0, last.x, last.z, last.y or 0,
            length, main, main - length, time_route, time_main, time_main - time_route, r.width, tostring(r.entry_width), #r.points - 1, air, table.concat(ramp_ids, ","), recoveries, approach, tostring(approach == r.entry_gate), table.concat(gate_at_mouth, ","), hz_n, hz_ids, bp_n, bp_ids, tostring(r.timeout),
            f(ai.gain, 2), f(ai.risk, 2), f(ai.min_speed, 1), f(ai.jump_speed, 1), f(ai.skill, 2), tostring(r.ai_trait)))
    end

    for index, ramp in ipairs(ramps) do
        local fr = ramp.frame or {}
        local zone
        for _, z in ipairs(t.landing_zones or {}) do if z.ramp == ramp.id then zone = z; break end end
        local land_text, flight_s, need_lo, need_hi = "none", nil, nil, nil
        if zone then
            local p = t.points[zone.node]
            local launch_x = fr.x + math.sin(fr.yaw) * ramp.length / 2 + math.cos(fr.yaw) * (ramp.offset or 0)
            local launch_z = fr.z + math.cos(fr.yaw) * ramp.length / 2 - math.sin(fr.yaw) * (ramp.offset or 0)
            local disc = ramp.impulse ^ 2 + 2 * gravity * ((fr.y or 0) + (ramp.height or 0) - (p.y or 0))
            flight_s = disc >= 0 and (ramp.impulse + math.sqrt(disc)) / gravity or nil
            local function reach(forward)
                local lx = p.x + math.sin(p.yaw) * forward + math.cos(p.yaw) * zone.offset
                local lz = p.z + math.cos(p.yaw) * forward - math.sin(p.yaw) * zone.offset
                return flight_s and flight_s > 0 and math.sqrt((lx - launch_x) ^ 2 + (lz - launch_z) ^ 2) / flight_s or nil
            end
            need_lo, need_hi = reach(zone.start), reach(zone.finish)
            land_text = string.format("%s(node %d, %.0f..%.0f m, offset %.1f, width %.1f, quality %s)", zone.id, zone.node, zone.start, zone.finish, zone.offset, zone.width, tostring(zone.quality))
        end
        out(string.format("RAMP %s #%d id=%s variant=%s site=%s offset=%.1f length=%.1f width=%.1f height=%.1f impulse=%.1f frame=(%.0f,%.0f,%.1f yaw %.2f) landing=%s flight_s=%s speed_window=%s..%s m/s (kart maximum %.0f)",
            track_id, index, ramp.id, tostring(ramp.variant), ramp.route and ("route " .. ramp.route .. " point " .. tostring(ramp.point)) or ("node " .. tostring(ramp.node)),
            ramp.offset or 0, ramp.length, ramp.width, ramp.height or 0, ramp.impulse, fr.x or 0, fr.z or 0, fr.y or 0, fr.yaw or 0, land_text, f(flight_s, 2), f(need_lo, 1), f(need_hi, 1), tuning.maximum_speed))
    end
end

-- census: one whole race with the real runtime and its real AI (analytic ground of the lap harness, no engine). Counts what the twelve drivers really do on each element:
-- route entered / completed / failed (by reason), ramp takeoffs and landings (by quality), the AI's own plan per route and lap, and the gate-to-gate split that contains
-- the route (the entry gate is the next gate while the kart is on the route, so the split between the gate before it and the entry gate is the sector the route replaces),
-- split by what the driver did in it: took the route and completed it, failed it, or stayed on the road. Nothing is injected.
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local function mean(list) local n, sum = #list, 0 for _, v in ipairs(list) do sum = sum + v end return n > 0 and sum / n or nil end
local function census(profile, track_id, seed, wseed, scenario)
    local field = require "tests.weather_field"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local events = require "game.core.audio.events"
    local weather = scenario and scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local E = {}                                            -- per route id and per ramp id counters
    local function cell(kind, id) local key = kind .. ":" .. id; E[key] = E[key] or {n = 0, by = {}, drivers = {}}; return E[key] end
    local function bump(kind, id, sub, driver) local c = cell(kind, id); c.n = c.n + 1; c.by[sub] = (c.by[sub] or 0) + 1; if driver then c.drivers[driver] = true end end
    local last_passed, cross, events_in = {}, {}, {}
    local wired
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = false, weather = weather,
        on_tick = function(s, tick)
            if not wired then
                wired = true
                for _, name in ipairs({"special_route_enter", "special_route_complete", "special_route_failed"}) do
                    events.on(s.bus, name, function(d)
                        local kind = name:match("special_route_(%w+)")
                        bump("route", d.route_id, kind == "failed" and ("failed:" .. tostring(d.reason)) or kind, d.driver_id)
                        events_in[#events_in + 1] = {t = s.clock.time, driver = d.driver_id, route = d.route_id, kind = kind, reason = d.reason}
                    end)
                end
                events.on(s.bus, "jump", function(d) bump("ramp", tostring(d.ramp_id or "none"), "takeoff", d.driver_id) end)
                events.on(s.bus, "jump_landing", function(d) bump("ramp", tostring(d.ramp_id or "none"), "landing:" .. tostring(d.quality), d.driver_id) end)
                events.on(s.bus, "land", function(d) end)
                events.on(s.bus, "hazard_hit", function(d) bump("hazard", tostring(d.hazard_id), "hit", d.driver_id) end)   -- S5-23 O-93: which drivers a timed hazard really touches
            end
            for i, d in ipairs(s.race.drivers) do
                if d.passed ~= last_passed[i] then
                    last_passed[i] = d.passed
                    cross[i] = cross[i] or {}
                    cross[i][#cross[i] + 1] = {gate = d.last_gate, t = s.clock.time, lap = d.laps}
                end
            end
        end}
    local s = r.session
    local t = s.track
    local sectors = {}
    for _, route in ipairs(t.shortcuts or {}) do
        local before = route.entry_gate - 1
        local rows = {road = {}, complete = {}, failed = {}}
        for i = 1, #s.karts do
            local list = cross[i] or {}
            for k = 2, #list do
                if list[k].gate == route.entry_gate and list[k - 1].gate == before then
                    local a, b = list[k - 1].t, list[k].t
                    local kind = "road"
                    for _, e in ipairs(events_in) do
                        if e.driver == i and e.route == route.id and e.t >= a and e.t <= b then
                            if e.kind == "complete" then kind = "complete" elseif e.kind == "failed" and kind ~= "complete" then kind = "failed" end
                        end
                    end
                    rows[kind][#rows[kind] + 1] = b - a
                end
            end
        end
        sectors[route.id] = rows
    end
    local tag = string.format("%s %s seed=%d w=%d %s", profile, track_id, seed, wseed, scenario or "-")
    local faults = 0
    for _, ai in ipairs(s.ai) do faults = faults + ((ai.stats and ai.stats.launch_faults) or 0) end
    for _, route in ipairs(t.shortcuts or {}) do
        local c = cell("route", route.id)
        local rows = sectors[route.id]
        local function sub(name) return c.by[name] or 0 end
        local fail_text = {}
        for name, n in pairs(c.by) do if name:find("^failed") then fail_text[#fail_text + 1] = name .. "=" .. n end end
        table.sort(fail_text)
        local drivers = 0
        for _ in pairs(c.drivers) do drivers = drivers + 1 end
        out(string.format("CENSUS %s ROUTE %s enter=%d complete=%d failed=%d [%s] drivers=%d passages=%d take_rate=%s split_road=%s (n=%d) split_complete=%s (n=%d) split_failed=%s (n=%d) route_gain_s=%s",
            tag, route.id, sub("enter"), sub("complete"), (function() local n = 0 for name, v in pairs(c.by) do if name:find("^failed") then n = n + v end end return n end)(), table.concat(fail_text, " "),
            drivers, #rows.road + #rows.complete + #rows.failed, f(100 * (#rows.complete + #rows.failed) / math.max(1, #rows.road + #rows.complete + #rows.failed), 0) .. "%", f(mean(rows.road), 2), #rows.road, f(mean(rows.complete), 2), #rows.complete, f(mean(rows.failed), 2), #rows.failed,
            (mean(rows.road) and mean(rows.complete)) and f(mean(rows.road) - mean(rows.complete), 2) or "-"))
    end
    local ids = {}
    for key in pairs(E) do if key:find("^ramp:") or key:find("^hazard:") then ids[#ids + 1] = key end end
    table.sort(ids)
    for _, key in ipairs(ids) do
        local c = E[key]
        local parts = {}
        for name, n in pairs(c.by) do parts[#parts + 1] = name .. "=" .. n end
        table.sort(parts)
        local drivers = 0
        for _ in pairs(c.drivers) do drivers = drivers + 1 end
        out(string.format("CENSUS %s %s %s drivers=%d", tag, key:upper(), table.concat(parts, " "), drivers))
    end
    local walls, recov = 0, 0
    for _, d in ipairs(r.drivers) do walls = walls + d.walls; recov = recov + d.recoveries end
    out(string.format("CENSUS %s RACE drivers=%d finished=%s elapsed=%.1f laps=%d walls=%d recoveries=%d launch_faults=%d", tag, #s.karts, tostring(r.finished), r.elapsed or 0, t.laps, walls, recov, faults))
    -- S5-24: a full-precision fingerprint of the race (every driver's place, finish time, walls, recoveries, plus the tick count): two runs of the same seed are equal to the last bit or they are not.
    -- It is the proof that a change in one place leaves every other race unchanged (O-78: the four other tracks must stay bit for bit the same).
    local acc, parts = 0, {}
    for _, d in ipairs(r.drivers) do
        local piece = string.format("%d:%d:%.17g:%d:%d:%d:%.17g", d.id, d.position or 0, d.finish_time or 0, d.walls or 0, d.recoveries or 0, d.laps or 0, d.best_lap or 0)
        parts[#parts + 1] = piece
        for k = 1, #piece do acc = (acc * 31 + piece:byte(k)) % 4294967291 end
    end
    out(string.format("CENSUS %s DIGEST %08x ticks=%s elapsed=%.17g order=%s", tag, acc, tostring(r.ticks), r.elapsed or 0, table.concat(parts, ",")))
end

-- approach: why does the AI not take a route? Per driver and lap, the moment the kart is 40 m (route_plan_distance) before the route's entry node: what it plans (`ai.plan`), which gate the race
-- expects next and which gate the route waits for (`driver.next_gate == route.entry_gate`, ai/special.lua), and whether it ends up on the route. Whole race, nothing injected.
local function approach(profile, track_id, route_id, seed, laps)
    local field = require "tests.weather_field"
    local C = require "game.content.foundation.ai"
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local seen, rows, entered = {}, {}, {}
    local route
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, laps = laps, max_seconds = laps * 160, telemetry = false,
        on_tick = function(s)
            if not route then for _, x in ipairs(s.track.shortcuts) do if x.id == route_id then route = x end end end
            for i, ai in ipairs(s.ai) do
                local d = s.race.drivers[i]
                local key = i .. ":" .. d.laps
                local dist = (s.track.points[route.node].distance - s.track.points[ai.node or 1].distance) % s.track.length
                if ai.route and ai.route.id == route_id then entered[key] = true end
                if dist < C.route_plan_distance and dist > 0 then
                    if not seen[key] then
                        seen[key] = {key = key}
                        rows[#rows + 1] = seen[key]
                    end
                    local row = seen[key]
                    if ai.plan[route_id .. ":" .. d.laps] == true then row.plan = true end
                    if d.next_gate == route.entry_gate then row.gate_dist = math.max(row.gate_dist or 0, dist) end      -- the longest distance before the mouth at which the route's gate is the race's next gate
                end
            end
        end}
    local n, plan_true, committed, sum, lo, hi = 0, 0, 0, 0, math.huge, 0
    for _, row in ipairs(rows) do
        n = n + 1
        if row.plan == true then plan_true = plan_true + 1 end
        if entered[row.key] then committed = committed + 1 end
        local g = row.gate_dist or 0
        sum, lo, hi = sum + g, math.min(lo, g), math.max(hi, g)
    end
    out(string.format("APPROACH %s %s route=%s seed=%d laps=%d entry_gate=%d windows=%d plan_true=%d on_route=%d gate_window_m(mean/min/max)=%.0f/%.0f/%.0f  (route_plan_distance %.0f m; gate_window_m = how far before the mouth the entry gate is already the race's next gate, within that distance)",
        profile, track_id, route_id, seed, laps, route.entry_gate, n, plan_true, committed, n > 0 and sum / n or 0, lo == math.huge and 0 or lo, hi, C.route_plan_distance))
end

local mode = args[1]
if mode == "approach" then
    approach(args[2] or "legendary_set", args[3], args[4], tonumber(args[5]) or 731, tonumber(args[6]) or 4)
elseif mode == "census" then
    census(args[2] or "headliner", args[3] or "iron_chorus", tonumber(args[4]) or 731, tonumber(args[5]) or 11, args[6])
elseif mode == "register" then
    if args[2] then register(args[2]) else for _, id in ipairs(ORDER) do register(id) end end
else
    out("usage: register [track_id]")
end
