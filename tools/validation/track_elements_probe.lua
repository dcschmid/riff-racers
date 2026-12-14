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
-- S5-26 additions (observation only, nothing is injected into the race unless `wear` is given):
--   ORDER line: the integrity of the twelve-driver race: gate crossings strictly one by one in the track's gate order, the race's places a permutation 1..12 at every 0.5 s sample and consistent
--   with progress, finishers in finish-time order, route events paired (enter -> complete|failed of the same route, at most one route per driver at a time), race gates crossed on a route,
--   and a per-tick check of the progress score (a position can only jump if the score jumps).
--   wear (optional, a tyre condition 0..1): a TEST PRECONDITION, not a game change: while a kart is within 150 m before the mouth and 60 m behind the exit of a route (or of a ramp site) its tyre
--   condition is held at min(real, wear) and the real value is put back when it leaves: the risk points are driven on a worn set, the rest of the race keeps its own wear and pit logic.
local function census(profile, track_id, seed, wseed, scenario, wear)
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
    local now_tick = 0
    local EC, ECS = {}, {}      -- entry state per driver (tyre condition, speed) and its aggregate by route and result
    local ORD = {gate = 0, gate_skip = 0, pos = 0, order = 0, finish = 0, event = 0, route_gate = 0, back = 0, fwd = 0, max_fwd = 0, max_back = 0, samples = 0, crossings = 0, notes = {}, route_gate_ok = 0, enter_gate_off = 0, enters = 0}
    local ord_passed, ord_last, ord_progress, active, active_gates = {}, {}, {}, {}, {}
    local ord_position, was_active, ord_prev_passed, JUMP, trans = {}, {}, {}, {}, {}
    local FL = {prev = {}, ticks = 0, max = 0, bad = 0, notes = {}, by = {}, ramp = {}, jumps = 0, landed = 0, recov = {}, cause = {kart_contact = 0, wall = 0, route_wall = 0, other = 0}, wall_tick = {}}
    local GAP = {}                                     -- Sprint 6 I01-T07: pit falls per deck gap
    local PL = {}                                           -- place changes of a driver per route state: [route or 'road'] = {seconds, gain, loss}
    local function note(text) if #ORD.notes < 8 then ORD.notes[#ORD.notes + 1] = text end end
    local held, saved = {}, {}                              -- wear fixture: held[i] = true while the kart is in a risk window, saved[i] = its real condition
    local windows
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = false, weather = weather,
        on_tick = function(s, tick)
            now_tick = tick
            if not wired then
                wired = true
                for _, name in ipairs({"special_route_enter", "special_route_complete", "special_route_failed"}) do
                    events.on(s.bus, name, function(d)
                        local kind = name:match("special_route_(%w+)")
                        bump("route", d.route_id, kind == "failed" and ("failed:" .. tostring(d.reason)) or kind, d.driver_id)
                        events_in[#events_in + 1] = {t = s.clock.time, driver = d.driver_id, route = d.route_id, kind = kind, reason = d.reason}
                        do
                            local kk = s.karts[d.driver_id]
                            if kind == "enter" then EC[d.driver_id] = {route = d.route_id, cond = kk.tyres and kk.tyres.condition, speed = kk.speed}
                            elseif EC[d.driver_id] and EC[d.driver_id].route == d.route_id then
                                local key = d.route_id .. " " .. (kind == "failed" and ("failed:" .. tostring(d.reason)) or kind)
                                local a = ECS[key] or {n = 0, c = 0, cmin = math.huge, v = 0, vmin = math.huge}
                                ECS[key] = a
                                local e = EC[d.driver_id]
                                a.n = a.n + 1; a.c = a.c + (e.cond or 1); a.cmin = math.min(a.cmin, e.cond or 1); a.v = a.v + (e.speed or 0); a.vmin = math.min(a.vmin, e.speed or 0)
                                EC[d.driver_id] = nil
                            end
                        end
                        if kind == "enter" then
                            ORD.enters = ORD.enters + 1
                            if active[d.driver_id] then ORD.event = ORD.event + 1; note(string.format("t=%.1f driver %s entered %s while on %s", s.clock.time, tostring(d.driver_id), tostring(d.route_id), tostring(active[d.driver_id]))) end
                            active[d.driver_id], active_gates[d.driver_id] = d.route_id, 0
                            for _, x in ipairs(s.track.shortcuts or {}) do
                                if x.id == d.route_id and s.race.drivers[d.driver_id].next_gate ~= x.entry_gate then ORD.enter_gate_off = ORD.enter_gate_off + 1 end
                            end
                        else
                            if active[d.driver_id] ~= d.route_id then ORD.event = ORD.event + 1; note(string.format("t=%.1f driver %s %s %s without matching enter (active %s)", s.clock.time, tostring(d.driver_id), kind, tostring(d.route_id), tostring(active[d.driver_id]))) end
                            active[d.driver_id] = nil
                        end
                    end)
                end
                events.on(s.bus, "jump", function(d) bump("ramp", tostring(d.ramp_id or "none"), "takeoff", d.driver_id); FL.ramp[d.driver_id] = tostring(d.ramp_id or "none"); FL.jumps = FL.jumps + 1 end)
                events.on(s.bus, "wall_contact", function(d) FL.wall_tick[d.driver_id] = now_tick end)
                events.on(s.bus, "recovery", function(d) s.recoveries_seen = s.recoveries_seen or {}; s.recoveries_seen[d.driver_id] = (s.recoveries_seen[d.driver_id] or 0) + 1
                    -- Sprint 6 I01-T15: where and why, so a recovery in a census race can be found again (observation only)
                    out(string.format("CENSUS RECOVERY %s %s seed=%d driver=%d t=%.1f reason=%s x=%.1f z=%.1f speed=%.1f surface=%s route=%s ramp=%s ai_state=%s", profile, track_id, seed, d.driver_id, s.clock.time,
                        tostring(d.reason), d.x or 0, d.z or 0, d.speed or 0, tostring(d.surface), tostring(d.route_id), tostring(d.ramp_id), tostring(d.ai_state))) end)
                events.on(s.bus, "jump_landing", function(d) bump("ramp", tostring(d.ramp_id or "none"), "landing:" .. tostring(d.quality), d.driver_id) end)
                events.on(s.bus, "land", function(d) end)
                events.on(s.bus, "hazard_hit", function(d) bump("hazard", tostring(d.hazard_id), "hit", d.driver_id) end)   -- S5-23 O-93: which drivers a timed hazard really touches
                -- Sprint 6 I01-T10: a hot grate is a surface, not a hit: count who drives onto a live one, and who touches a wall within 2 s of it (the slide went too far)
                local grate_at = {}
                events.on(s.bus, "grate_enter", function(d) bump("hazard", tostring(d.hazard_id), "grate", d.driver_id); grate_at[d.driver_id] = {s.clock.time, tostring(d.hazard_id)} end)
                events.on(s.bus, "wall_contact", function(d) local g = grate_at[d.driver_id]; if g and s.clock.time - g[1] <= 2 then bump("hazard", g[2], "wall_after", d.driver_id); grate_at[d.driver_id] = nil end end)
            end
            for i, d in ipairs(s.race.drivers) do
                if d.passed ~= last_passed[i] then
                    last_passed[i] = d.passed
                    cross[i] = cross[i] or {}
                    cross[i][#cross[i] + 1] = {gate = d.last_gate, t = s.clock.time, lap = d.laps}
                end
            end
            -- ---- S5-26: integrity of the race (observation) ----
            local race, n_gates = s.race, #s.track.checkpoints
            for i, d in ipairs(race.drivers) do
                local prev_passed, prev_last = ord_passed[i] or 0, ord_last[i] or 1
                if d.passed ~= prev_passed then
                    ORD.crossings = ORD.crossings + (d.passed - prev_passed)
                    if d.passed - prev_passed ~= 1 then ORD.gate_skip = ORD.gate_skip + 1; note(string.format("tick %d driver %d passed %d -> %d in one tick", tick, i, prev_passed, d.passed)) end
                    if d.last_gate ~= prev_last % n_gates + 1 then ORD.gate = ORD.gate + 1; note(string.format("tick %d driver %d gate %d after %d (of %d)", tick, i, d.last_gate, prev_last, n_gates)) end
                    if active[i] then
                        active_gates[i] = (active_gates[i] or 0) + 1
                        ORD.route_gate = ORD.route_gate + 1
                        for _, x in ipairs(s.track.shortcuts or {}) do if x.id == active[i] and x.entry_gate == d.last_gate then ORD.route_gate_ok = ORD.route_gate_ok + 1 end end
                    end
                    ord_passed[i], ord_last[i] = d.passed, d.last_gate
                end
                -- the progress score is what the places are made of (race/manager.lua rank): a step in it changes a place without anybody overtaking. Ticks in which the driver crossed a gate are skipped (the
                -- score restarts there with the next gate's span); every other step is measured in metres and classified by the route state: onto a route (enter), off it (exit) or inside / outside one.
                local pr = d.progress
                local kind = (active[i] and not was_active[i]) and "enter" or ((not active[i] and was_active[i]) and "exit" or (active[i] and "on" or "road"))
                if kind == "enter" or kind == "exit" then trans[i] = {kind = kind, tick = tick, route = active[i] or was_active[i]} end
                local window = trans[i] and tick - trans[i].tick <= 1 and trans[i]    -- the score is ranked inside the step, the route events may come a tick later: the step belongs to the transition
                local crossed = (d.passed ~= (ord_prev_passed[i] or d.passed))
                if pr and ord_progress[i] and not d.finished and not crossed then
                    local a, b = s.track.points[s.track.checkpoints[d.last_gate].node], s.track.points[s.track.checkpoints[d.next_gate].node]
                    local span = (b.distance - a.distance) % s.track.length
                    local meters = (pr - ord_progress[i]) * span
                    if meters > ORD.max_fwd then ORD.max_fwd = meters end
                    if meters < ORD.max_back then ORD.max_back = meters end
                    local rid = active[i] or was_active[i]
                    if window and math.abs(meters) > 1.0 or math.abs(meters) > 4 then
                        local key = (window and (tostring(window.route) .. " " .. window.kind)) or (tostring(rid) .. " " .. kind)
                        local j = JUMP[key] or {n = 0, sum = 0, max = -math.huge, min = math.huge, place_gain = 0, place_loss = 0}
                        JUMP[key] = j
                        j.n, j.sum, j.max, j.min = j.n + 1, j.sum + meters, math.max(j.max, meters), math.min(j.min, meters)
                        if (ord_position[i] or d.position) > d.position then j.place_gain = j.place_gain + 1 elseif (ord_position[i] or d.position) < d.position then j.place_loss = j.place_loss + 1 end
                    end
                    if not window then
                        if meters > 4 then ORD.fwd = ORD.fwd + 1; note(string.format("tick %d driver %d progress +%.1f m in one tick (%s)", tick, i, meters, kind)) end
                        if meters < -4 then ORD.back = ORD.back + 1; note(string.format("tick %d driver %d progress %.1f m in one tick (%s)", tick, i, meters, kind)) end
                    end
                end
                do   -- place changes while on a route against the same driver off one (a place can change by an overtake or by the score's own step)
                    local key = active[i] or "road"
                    local row = PL[key] or {ticks = 0, gain = 0, loss = 0}
                    PL[key] = row
                    row.ticks = row.ticks + 1
                    if ord_position[i] and not d.finished then
                        if d.position < ord_position[i] then row.gain = row.gain + 1 elseif d.position > ord_position[i] then row.loss = row.loss + 1 end
                    end
                end
                ord_progress[i], ord_position[i], was_active[i], ord_prev_passed[i] = pr, d.position, active[i], d.passed
            end
            if tick % 30 == 0 then                               -- every 0.5 s: the places
                ORD.samples = ORD.samples + 1
                local seen, count = {}, 0
                for _, d in ipairs(race.drivers) do
                    count = count + 1
                    if seen[d.position] or d.position < 1 or d.position > #race.drivers then ORD.pos = ORD.pos + 1; note(string.format("tick %d position %s twice/out of range", tick, tostring(d.position))) end
                    seen[d.position] = true
                end
                for a = 1, #race.drivers do
                    for b = 1, #race.drivers do
                        local da, db = race.drivers[a], race.drivers[b]
                        if da.position < db.position then
                            if db.finished and not da.finished then ORD.order = ORD.order + 1; note(string.format("tick %d driver %d (unfinished) ahead of finished %d", tick, a, b))
                            elseif not da.finished and not db.finished and (da.progress or 0) < (db.progress or 0) - 1e-9 then ORD.order = ORD.order + 1; note(string.format("tick %d driver %d ahead of %d with less progress", tick, a, b)) end
                        end
                    end
                end
            end
            -- ---- S5-26: flight continuity (is a jump corrected invisibly?) ----
            -- An airborne kart is a ballistic body (kart/controller.lua: gravity only, ground snap only on touch-down): from one airborne tick to the next its position must move by exactly
            -- velocity x dt (the controller advances x/z with the new velocity and y with the new vertical speed). Anything else in the air is a correction nobody sees: a teleport, a snap, a clamp.
            for i, k in ipairs(s.karts) do
                local pf = FL.prev[i]
                if pf and not k.grounded and not pf.grounded and not s.race.drivers[i].finished and (pf.recov == (s.recoveries_seen and s.recoveries_seen[i] or 0)) then
                    local dx, dz, dy = k.x - pf.x - k.vx / 60, k.z - pf.z - k.vz / 60, k.y - pf.y - k.vy / 60
                    local dev = math.max(math.abs(dx), math.abs(dz), math.abs(dy))
                    FL.ticks = FL.ticks + 1
                    if dev > FL.max then FL.max = dev end
                    if dev > 0.02 then
                        -- attribute: another kart within two kart radii (race/contact.lua pushes both apart, airborne or not), a barrier / corridor-wall hit of this driver in this tick or the one before, or nothing known
                        local cause = "other"
                        for j, o in ipairs(s.karts) do
                            if j ~= i and math.abs(o.y - k.y) < 1.2 and math.sqrt((o.x - k.x) ^ 2 + (o.z - k.z) ^ 2) < 2 * tuning.radius + 0.05 + dev then cause = "kart_contact"; break end
                        end
                        if cause == "other" and FL.wall_tick[i] and tick - FL.wall_tick[i] <= 1 then cause = "wall" end
                        FL.cause[cause] = FL.cause[cause] + 1
                    end
                    if dev > 0.02 then FL.bad = FL.bad + 1; if #FL.notes < 6 then FL.notes[#FL.notes + 1] = string.format("tick %d driver %d ramp %s dev %.3f m (dx %.3f dz %.3f dy %.3f) at (%.1f,%.1f,%.1f) air %.2f s", tick, i, tostring(FL.ramp[i]), dev, dx, dz, dy, k.x, k.y, k.z, k.airtime or 0) end end
                    local r = FL.by[FL.ramp[i] or "none"] or {ticks = 0, max = 0, bad = 0}
                    FL.by[FL.ramp[i] or "none"] = r
                    r.ticks, r.max = r.ticks + 1, math.max(r.max, dev)
                    if dev > 0.02 then r.bad = r.bad + 1 end
                end
                FL.prev[i] = {x = k.x, y = k.y, z = k.z, grounded = k.grounded, recov = (s.recoveries_seen and s.recoveries_seen[i] or 0)}
                -- Sprint 6 I01-T07: a kart that ends up in the pit of a deck gap (track_geometry.deck_gap: in the band beyond `inner`, a metre below the deck), once per driver and lap
                for _, g in ipairs(s.track.deck_gaps or {}) do
                    local a = s.track.points[g.from_node]
                    local lat = g.side * ((k.x - a.x) * math.cos(a.yaw) - (k.z - a.z) * math.sin(a.yaw))
                    local along = (k.x - a.x) * math.sin(a.yaw) + (k.z - a.z) * math.cos(a.yaw)
                    local length = s.track.points[g.to_node].distance - a.distance
                    local e = s.track.points[g.to_node]
                    local outer = (e.width or s.track.width) / 2 + (e.shoulder or s.track.shoulder) + 1
                    if along > 0 and along < length and lat > g.inner and lat < outer and k.y < (a.y or 0) - 1 and k.grounded then
                        GAP[g.id] = GAP[g.id] or {falls = 0, seen = {}}
                        local key = i .. ":" .. s.race.drivers[i].laps
                        if not GAP[g.id].seen[key] then GAP[g.id].seen[key] = true; GAP[g.id].falls = GAP[g.id].falls + 1 end
                    end
                end
            end
            -- ---- S5-26: worn tyres at the risk points (test precondition, restored when the kart leaves the window) ----
            if wear then
                if not windows then
                    windows = {}
                    local L = s.track.length
                    for _, route in ipairs(s.track.shortcuts or {}) do
                        windows[#windows + 1] = {from = (s.track.points[route.node].distance - 150) % L, len = ((s.track.points[route.exit_node].distance - s.track.points[route.node].distance) % L) + 210}
                    end
                    local site = {}
                    for _, ramp in ipairs(s.track.ramps or {}) do
                        if ramp.node and not ramp.route and not site[ramp.node] then
                            site[ramp.node] = true
                            windows[#windows + 1] = {from = (s.track.points[ramp.node].distance - 150) % L, len = 150 + 120}
                        end
                    end
                end
                for i, ai in ipairs(s.ai) do
                    local kart = s.karts[i]
                    if kart.tyres and ai.node then
                        local dist, inside = s.track.points[ai.node].distance, false
                        for _, w in ipairs(windows) do if (dist - w.from) % s.track.length <= w.len then inside = true; break end end
                        if inside then
                            if not held[i] then held[i] = true; saved[i] = kart.tyres.condition end
                            kart.tyres.condition = math.min(saved[i], wear)
                        elseif held[i] then
                            held[i] = false; kart.tyres.condition = saved[i]
                        end
                    end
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
    if wear then tag = tag .. string.format(" wear=%.2f", wear) end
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
    do   -- finishers: in finish-time order, places 1..n, every driver on the full lap count
        local by_place = {}
        for _, d in ipairs(s.race.drivers) do by_place[d.position] = d end
        local last_time, finished = -1, 0
        for place = 1, #s.race.drivers do
            local d = by_place[place]
            if d and d.finished then
                finished = finished + 1
                if d.finish_time < last_time then ORD.finish = ORD.finish + 1; note(string.format("place %d finished before place %d", place, place - 1)) end
                last_time = d.finish_time
                if d.laps ~= t.laps then ORD.finish = ORD.finish + 1; note(string.format("driver %d finished with %d laps of %d", d.id, d.laps, t.laps)) end
                if d.passed ~= t.laps * #t.checkpoints then ORD.finish = ORD.finish + 1; note(string.format("driver %d passed %d gates, expected %d", d.id, d.passed, t.laps * #t.checkpoints)) end
            end
        end
        local open = 0
        for _ in pairs(active) do open = open + 1 end
        out(string.format("CENSUS %s ORDER finished=%d crossings=%d gate_order_viol=%d gate_multi_viol=%d place_viol=%d rank_viol=%d finish_viol=%d route_event_viol=%d routes_open_at_end=%d enters=%d enter_with_other_next_gate=%d gates_on_route=%d(of_which_entry_gate=%d) progress_fwd_over_4m=%d progress_back_over_4m=%d max_step_fwd_m=%.2f max_step_back_m=%.2f samples=%d",
            tag, finished, ORD.crossings, ORD.gate, ORD.gate_skip, ORD.pos, ORD.order, ORD.finish, ORD.event, open, ORD.enters, ORD.enter_gate_off, ORD.route_gate, ORD.route_gate_ok, ORD.fwd, ORD.back, ORD.max_fwd, ORD.max_back, ORD.samples))
        out(string.format("CENSUS %s FLIGHT jumps=%d airborne_tick_pairs=%d max_deviation_m=%.4f over_2cm=%d cause_kart_contact=%d cause_wall=%d cause_other=%d", tag, FL.jumps, FL.ticks, FL.max, FL.bad, FL.cause.kart_contact, FL.cause.wall, FL.cause.other))
        local ekeys = {}
        for key in pairs(ECS) do ekeys[#ekeys + 1] = key end
        table.sort(ekeys)
        for _, key in ipairs(ekeys) do
            local a = ECS[key]
            out(string.format("CENSUS %s ENTRY %s n=%d tyre_condition_mean=%.3f tyre_condition_min=%.3f speed_mean=%.2f speed_min=%.2f", tag, key, a.n, a.c / a.n, a.cmin, a.v / a.n, a.vmin))
        end
        local fkeys = {}
        for key in pairs(FL.by) do fkeys[#fkeys + 1] = key end
        table.sort(fkeys)
        for _, key in ipairs(fkeys) do out(string.format("CENSUS %s FLIGHT_RAMP %s airborne_tick_pairs=%d max_deviation_m=%.4f over_2cm=%d", tag, key, FL.by[key].ticks, FL.by[key].max, FL.by[key].bad)) end
        for _, g in ipairs(s.track.deck_gaps or {}) do out(string.format("CENSUS %s GAP %s falls=%d", tag, g.id, GAP[g.id] and GAP[g.id].falls or 0)) end
        for _, text in ipairs(FL.notes) do out(string.format("CENSUS %s FLIGHT_NOTE %s", tag, text)) end
        local keys = {}
        for key in pairs(JUMP) do keys[#keys + 1] = key end
        table.sort(keys)
        for _, key in ipairs(keys) do
            local j = JUMP[key]
            out(string.format("CENSUS %s ORDER_STEP %s n=%d mean_m=%.2f min_m=%.2f max_m=%.2f place_gain=%d place_loss=%d", tag, key, j.n, j.sum / j.n, j.min, j.max, j.place_gain, j.place_loss))
        end
        local pkeys = {}
        for key in pairs(PL) do pkeys[#pkeys + 1] = key end
        table.sort(pkeys)
        for _, key in ipairs(pkeys) do
            local row = PL[key]
            out(string.format("CENSUS %s ORDER_PLACES %s seconds=%.1f gain=%d loss=%d", tag, key, row.ticks / 60, row.gain, row.loss))
        end
        for _, text in ipairs(ORD.notes) do out(string.format("CENSUS %s ORDER_NOTE %s", tag, text)) end
    end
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
    census(args[2] or "headliner", args[3] or "iron_chorus", tonumber(args[4]) or 731, tonumber(args[5]) or 11, args[6], tonumber(args[7]))
elseif mode == "register" then
    if args[2] then register(args[2]) else for _, id in ipairs(ORDER) do register(id) end end
else
    out("usage: register [track_id]")
end
