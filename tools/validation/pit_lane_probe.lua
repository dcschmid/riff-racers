-- Sprint 5 S5-15: the pit lane through the machine of game/core/pit/manager.lua, on the REAL lanes of the five tracks with twelve drivers (real runtime, analytic ground of the lap harness, no engine).
-- Read-only: nothing in the game is changed; the probe only asks for stops the way the strategy does (the request flag ai.pit) and injects the faults a race can produce.
--   python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua layout
--   python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua stress <track> <race seed> [calm|N]   every driver wants a stop in the first lap (the pack reaches the lane together);
--                                                                                                              N (1..12): only the first N AI drivers in grid order ask, the rest race (P01: 1, 2, 6 and 12 stops together)
--   python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua bays <track> <race seed> [k]      P02: one AI racer drives the lane to ONE bay (k = 1..12, default all twelve one after the other): the bays
--                                                                                                              before it are held by others, so the machine must give exactly bay k; reports bay name, stop error, wall clearance
--   python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua disturb <track> <race seed>       lane lost in three states, button spam, an immediate second stop, a contact without a request
-- Lines start with "PL". The invariants watched on every tick of every kart (a violation is counted and named, never repaired):
--   V1 a visit starts with a request and the states only move forward (the lane is a ladder; leaving it is only ever "back to racing")
--   V2 a bay has one holder; busy[bay] belongs to a racer that is in the lane and names that bay; nobody holds a bay while racing
--   V3 a racer that is stopped or serviced stands at its own bay; the service is fitted once per visit (events tyres_fitted == visits that were served)
--   V4 no state lasts for ever (the longest time in each state is reported against the data's limits)
--   V5 the lane's pace is kept (speed against the lane's own cap) and a racer that races again is not left on the lane's route
--   V6 progress never runs backwards through the lane, the race still counts every lap and the finish times add up
--   python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua p07 <track> <seed> <dry|wet|dark> <together|stagger|reentry> [N] [log]   P07: twelve stops, see p07 below
--   V7 (P06) a racer in the lane is never set down: its position never steps further in one tick than its speed allows
--   python3 tools/validation/run_lua.py tools/validation/pit_lane_probe.lua merge <track> <race seed> [blind]   P06: six racers pit one after the other and, as each reaches the merge, a racing kart is put on the racing line behind the join so that it
--                                                                                                             arrives from 3 s before to 3.5 s after the merging racer ('blind' = the merge without the look at the traffic, P05's behaviour)
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local harness = require "tests.lap_harness"
local field = require "tests.weather_field"
local events = require "game.core.audio.events"
local manager = require "game.core.pit.manager"
local pitlane = require "game.core.track.pitlane"
local data = require "game.content.foundation.pitstop"
local P = data.pitstop
local args = ARGS or {}
if args[1] ~= "p07" then                                  -- (p07 uses its own 6th and 7th arguments)
    if args[6] then P.dock_look = tonumber(args[6]) end    -- experiments: dock_look / dock_gain / stop numbers without regenerating the data
    if args[7] then P.dock_gain = tonumber(args[7]) end
end
local function f(v, d) return string.format("%." .. (d or 1) .. "f", v) end
local function out(text) print("PL " .. text); io.stdout:flush() end
local RANK = {RACING = 0, PIT_REQUESTED = 1, PIT_ENTRY = 2, PIT_SPEED_LIMITED = 3, PIT_APPROACH = 4, PIT_WAITING = 4, PIT_STOPPED = 5, PIT_SERVICING = 6, PIT_RELEASE = 7, PIT_EXIT = 8, PIT_MERGE = 9}
local LIMITED = {PIT_ENTRY = true, PIT_SPEED_LIMITED = true, PIT_EXIT = true, PIT_MERGE = true}
local function build(track_id)
    local entry = catalog.track(track_id)
    return entry, overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
end

-- PL-01: the lane of every track as the machine sees it.
local function layout()
    local runtime = require "game.main.runtime"
    for _, t in ipairs(catalog.tracks) do
        local entry, world = build(t.id)
        local session = runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = "warm_up", seed = 731})
        local track = session.track
        local a = track.pitlane and manager.anchors(track)
        if not a then out(string.format("PL-01 %s: no pit lane", t.id))
        else
            local bays = {}
            for i, b in ipairs(a.bays) do bays[#bays + 1] = string.format("%d@%.0f", i, b.s) end
            local caps = {}
            for _, s in ipairs({0, a.speed_start - 1, a.speed_start + 1, (a.speed_start + a.speed_end) / 2, a.speed_end, a.merge, a.exit}) do caps[#caps + 1] = f(manager.cap(track, math.min(s, a.length)), 1) end
            out(string.format("PL-01 %s: lane %.0f m, entry %.0f, speed zone %.0f..%.0f, merge %.0f, exit %.0f; %d bays [%s]; cap m/s at entry / zone start-1 / +1 / middle / zone end / merge / exit: %s; gates the lane crosses are in the track tests",
                t.id, a.length, a.entry, a.speed_start, a.speed_end, a.merge, a.exit, #a.bays, table.concat(bays, " "), table.concat(caps, " ")))
        end
    end
end

-- The watcher: all invariants on every tick (see the header), plus the numbers the report wants.
local function watcher(s)
    local W = {viol = {}, trans = {}, maxdur = {}, visits = {}, fitted = 0, fitted_by = {}, prev = {}, enter = {}, since = {}, route_left = {}, back_at = {}, bay_dist = {}, entry_speed = {}, slow_at = {},
        ratio_max = 0, ratio_where = "", prog = {}, back = {lane = 0, lane_max = 0, after = 0, after_max = 0, racing = 0, racing_max = 0}, pos_prev = {}, pos_changes = {lane = 0, after = 0, racing = 0}, ticks = {lane = 0, after = 0, racing = 0}, profile = {}, route_gone = {}, merges = {}, done_visits = 0, start_t = {}, after = {}, overlap = 0, mind = 99, mind_where = "", rec = 0, rev = 0, longest_approach = 0, mg = {}, mg_ticks = 0}
    events.on(s.bus, "tyres_fitted", function(d) W.fitted = W.fitted + 1; W.fitted_by[d.driver_id] = (W.fitted_by[d.driver_id] or 0) + 1 end)
    function W.bad(name, detail)
        W.viol[name] = (W.viol[name] or 0) + 1
        W.first = W.first or {}
        if not W.first[name] then W.first[name] = detail end
    end
    -- (Sprint 6 P08) solid things beside the lane, from the same data the collision scene is built from: the authored boxes of landmarks (gantry pylons, nose pieces, barrier connectors) and the pit wall polylines
    -- (0.9 m thick). A racer in the lane touches one when its centre is nearer than the kart's collision radius (0.85 m) to the box edge.
    W.solids, W.solid, W.solid_min, W.solid_where, W.solid_by = nil, 0, math.huge, "", {}
    W.post, W.post_min, W.post_where = {}, math.huge, ""
    local function solid_list(track)
        local list = {}
        for _, m in ipairs(track.landmarks or {}) do
            local c, sn = math.cos(m.yaw or 0), math.sin(m.yaw or 0)
            for _, b in ipairs(m.collision_boxes or {}) do
                list[#list + 1] = {name = m.id .. "_" .. b.id, x = m.position.x + c * b.position.x + sn * b.position.z, z = m.position.z - sn * b.position.x + c * b.position.z, w = b.size[1], d = b.size[3], c = c, s = sn}
            end
        end
        for _, run in ipairs((track.pitlane or {}).walls or {}) do
            -- the collider of a wall piece is a box: `wall` thick, the polyline's length plus 0.25 m at each end (tools/asset_import/track_geometry.py pit_walls), so the end of a wall is square, not a
            -- rounded cap (P09: the capsule model of P08 over-reported the contacts at the ends of the walls)
            for n = 1, #run.points - 1 do
                local a, b = run.points[n], run.points[n + 1]
                local dx, dz = b[1] - a[1], b[2] - a[2]
                local len = math.sqrt(dx * dx + dz * dz)
                if len > 1e-6 then
                    local yaw = math.atan2(dx, dz)
                    list[#list + 1] = {name = (run.id or "pit_wall") .. "_" .. n, x = (a[1] + b[1]) / 2, z = (a[2] + b[2]) / 2, w = (track.pitlane.wall or 0.9), d = len + 0.5, c = math.cos(yaw), s = math.sin(yaw)}
                end
            end
        end
        return list
    end
    local function solid_gap(o, x, z)
        if o.a then
            local dx, dz = o.b[1] - o.a[1], o.b[2] - o.a[2]
            local u = math.max(0, math.min(1, ((x - o.a[1]) * dx + (z - o.a[2]) * dz) / math.max(dx * dx + dz * dz, 1e-9)))
            return math.sqrt((x - o.a[1] - dx * u) ^ 2 + (z - o.a[2] - dz * u) ^ 2) - o.thick / 2
        end
        local lx, lz = (x - o.x) * o.c - (z - o.z) * o.s, (x - o.x) * o.s + (z - o.z) * o.c
        return math.sqrt(math.max(math.abs(lx) - o.w / 2, 0) ^ 2 + math.max(math.abs(lz) - o.d / 2, 0) ^ 2)
    end
    function W.tick(s)
        local t, owner = s.clock.time, s.pit
        W.solids = W.solids or solid_list(s.track)
        local holder = {}
        local still = {}
        for i, k in ipairs(s.karts) do
            local p = k.pit
            local st = p and p.state or "RACING"
            local prev = W.prev[i] or "RACING"
            local d = s.race.drivers[i]
            if st ~= prev then
                local key = prev .. ">" .. st
                W.trans[key] = (W.trans[key] or 0) + 1
                local dur = t - (W.enter[i] or t)
                W.maxdur[prev] = math.max(W.maxdur[prev] or 0, dur)
                if prev == "RACING" and st ~= "PIT_REQUESTED" then W.bad("V1 visit does not start with a request", string.format("driver %d %s>%s", i, prev, st)) end
                if prev ~= "RACING" and st ~= "RACING" and RANK[st] < RANK[prev] then W.bad("V1 state went backwards", string.format("driver %d %s>%s", i, prev, st)) end
                if prev == "RACING" then W.start_t[i] = t; W.visits[i] = (W.visits[i] or 0) + 1 end
                if st == "RACING" then
                    local total = t - (W.start_t[i] or t)
                    W.maxdur.VISIT = math.max(W.maxdur.VISIT or 0, total)
                    W.done_visits = W.done_visits + 1
                    if prev == "PIT_MERGE" then W.back_at[i] = {t = t, lap = d.laps}; W.merges[i] = (W.merges[i] or 0) + 1; W.post[i] = t end
                end
                if st == "PIT_ENTRY" then W.entry_speed[i] = k.speed; W.entry_t = W.entry_t or {}; W.entry_t[i] = t end
                W.enter[i] = t
                W.prev[i] = st
            end
            if st ~= "RACING" and prev ~= "RACING" and W.xz and W.xz[i] and not (W.faulted and W.faulted[i]) then
                local step = math.sqrt((k.x - W.xz[i][1]) ^ 2 + (k.z - W.xz[i][2]) ^ 2)
                if step > 1.2 * (k.speed or 0) / 60 + 0.5 then W.bad("V7 a racer in the lane was set down", string.format("driver %d %s stepped %.2f m in one tick at %.1f m/s", i, st, step, k.speed or 0)) end
            end
            -- (P09) the closest another racer comes to a racer that has just merged, in the 6 s after it is back on the road (centre to centre)
            if W.post[i] and t - W.post[i] <= 6 then
                for j, o in ipairs(s.karts) do
                    if j ~= i and not (s.race.drivers[j] and s.race.drivers[j].finished) then
                        local dist = math.sqrt((o.x - k.x) ^ 2 + (o.z - k.z) ^ 2)
                        if dist < W.post_min then W.post_min, W.post_where = dist, string.format("driver %d and %d at t=%.1f, %.1f s after the merge", i, j, t, t - W.post[i]) end
                    end
                end
            elseif W.post[i] then W.post[i] = nil end
            W.xz = W.xz or {}
            W.xz[i] = {k.x, k.z}
            if st ~= "RACING" then
                for _, o in ipairs(W.solids) do
                    local gap = solid_gap(o, k.x, k.z)
                    if gap < W.solid_min then W.solid_min, W.solid_where = gap, string.format("%s, driver %d %s t=%.1f", o.name, i, st, t) end
                    if gap < 0.85 then
                        W.solid = W.solid + 1; W.solid_by[o.name] = (W.solid_by[o.name] or 0) + 1
                        local key = o.name .. " d" .. i
                        W.solid_detail = W.solid_detail or {}
                        local row = W.solid_detail[key]
                        if not row then
                            local bay = p and p.bay and p.bay > 0 and s.track.pitlane.bays[p.bay]
                            local along, across = 0, 0
                            if bay then
                                local yaw = bay.yaw or 0
                                along = (k.x - bay.x) * math.sin(yaw) + (k.z - bay.z) * math.cos(yaw)
                                across = (k.x - bay.x) * math.cos(yaw) - (k.z - bay.z) * math.sin(yaw)
                            end
                            row = {n = 0, first = string.format("t=%.1f %s bay %s at %.1f m/s, %.1f m before the bay point, %.1f m beside its axis", t, st, tostring(p and p.bay), k.speed or 0, -along, across), min = gap}
                            W.solid_detail[key] = row
                        end
                        row.n = row.n + 1; row.min = math.min(row.min, gap)
                    end
                end
                -- (Sprint 6 P05) bodies in the lane: two racers in the lane closer than two collider radii (1.7 m) touch; the AI's own recovery (reverse) while it is in the lane
                local ai_i = s.ai[i]
                if ai_i and ai_i.recovering then
                    W.rec = W.rec + 1
                    W.rec_by = W.rec_by or {}
                    local key = string.format("%s bay %d%s", st, p.bay or 0, (p.state == "PIT_APPROACH" or p.state == "PIT_WAITING") and "" or "")
                    W.rec_by[key] = (W.rec_by[key] or 0) + 1
                    W.rec_who = W.rec_who or {}
                    W.rec_who[i] = (W.rec_who[i] or 0) + 1
                end
                if ai_i and ai_i.reverse_until and ai_i.time < ai_i.reverse_until then W.rev = W.rev + 1 end
                for j = i + 1, #s.karts do
                    local o = s.karts[j]
                    if o.pit and o.pit.state ~= "RACING" and o.pit.state ~= "PIT_REQUESTED" and st ~= "PIT_REQUESTED" then
                        local dd = math.sqrt((k.x - o.x) ^ 2 + (k.z - o.z) ^ 2)
                        if dd < W.mind then W.mind = dd; W.mind_where = string.format("drivers %d (%s) and %d (%s) t=%.1f", i, st, j, o.pit.state, t) end
                        if dd < 1.7 then
                            W.overlap = W.overlap + 1
                            -- (P09) which pairs: first contact of each pair, with both racers' state, bay, station and speed, and the ticks it lasted
                            W.pairs = W.pairs or {}
                            local key = i .. "/" .. j
                            local row = W.pairs[key]
                            if not row then
                                row = {n = 0, min = 9, t = t, text = string.format("drivers %d (%s bay %d s=%.1f %.1f m/s) and %d (%s bay %d s=%.1f %.1f m/s)", i, st, p.bay or 0, p.s or -1, k.speed or 0, j, o.pit.state, o.pit.bay or 0, o.pit.s or -1, o.speed or 0)}
                                W.pairs[key] = row
                            end
                            row.n = row.n + 1; row.min = math.min(row.min, dd)
                        end
                    end
                end
                if p.bay > 0 and RANK[st] <= RANK.PIT_SERVICING then holder[p.bay] = holder[p.bay] or {}; table.insert(holder[p.bay], i) end
                if (st == "PIT_STOPPED" or st == "PIT_SERVICING") and p.bay > 0 and not (W.faulted and W.faulted[i]) then
                    local bay = owner.anchors.bays[p.bay]
                    local dist = math.sqrt((k.x - bay.x) ^ 2 + (k.z - bay.z) ^ 2)
                    W.bay_dist[i] = math.max(W.bay_dist[i] or 0, dist)
                    if dist > P.stop_radius + 1 then W.bad("V3 stopped away from its bay", string.format("driver %d bay %d %.1f m", i, p.bay, dist)) end
                end
                if LIMITED[st] and t - (W.enter[i] or t) > 2.5 and p.s then
                    local cap = manager.cap(s.track, p.s)
                    local ratio = k.speed / math.max(1, cap)
                    if ratio > W.ratio_max then W.ratio_max = ratio; W.ratio_where = string.format("driver %d %s s=%.0f speed %.1f cap %.1f", i, st, p.s, k.speed, cap) end
                end
                if st == "PIT_SPEED_LIMITED" and W.entry_t and W.entry_t[i] and not W.slow_at[i] then
                    local cap = manager.cap(s.track, p.s)
                    if k.speed <= cap * 1.1 then W.slow_at[i] = t - W.entry_t[i] end
                end
            end
            -- (Sprint 6 P06) the merge: from the exit of the lane to 2 s after the racer races again, the closest approach to the racing traffic (racers that are neither in the lane nor finished):
            -- time to and distance at the closest point of the two straight-line motions, the worst one within 3 s counts
            if st == "PIT_EXIT" or st == "PIT_MERGE" or (st == "RACING" and W.back_at[i] and t - W.back_at[i].t < 2 and (W.prev[i] == "RACING")) then
                local m = W.mg[i]
                if not m or m.done then m = {visit = (W.visits[i] or 0), best = 99, tstar = 0, vr = 0, vp = 0, who = 0, ticks = 0, hard = 0, lowest = 99}; W.mg[i] = m end
                m.visit = W.visits[i] or 0
                for j, o in ipairs(s.karts) do
                    local q = o.pit
                    if j ~= i and (not q or q.state == "RACING") and not s.race.drivers[j].finished then
                        local rx, rz = o.x - k.x, o.z - k.z
                        if rx * rx + rz * rz < 3600 then
                            local wx, wz = (o.vx or 0) - (k.vx or 0), (o.vz or 0) - (k.vz or 0)
                            local ww = wx * wx + wz * wz
                            local ts = ww > 1e-6 and -(rx * wx + rz * wz) / ww or 0
                            local dist_now = math.sqrt(rx * rx + rz * rz)
                            if dist_now < m.lowest then m.lowest = dist_now end
                            if dist_now < 1.7 then m.ticks = m.ticks + 1 end
                            if ts > 0 and ts < 3 then
                                local cx, cz = rx + wx * ts, rz + wz * ts
                                local dm = math.sqrt(cx * cx + cz * cz)
                                if dm < m.best then m.best, m.tstar, m.vr, m.vp, m.who = dm, ts, o.speed or 0, k.speed or 0, j end
                            end
                        end
                    end
                end
            elseif W.mg[i] and not W.mg[i].done and st == "RACING" then
                W.mg[i].done = true; W.mg_list = W.mg_list or {}; table.insert(W.mg_list, {driver = i, m = W.mg[i]})
            end
            if st == "RACING" and s.ai[i] and s.ai[i].route and s.ai[i].route.kind == "pit" and W.back_at[i] then
                W.route_left[i] = (W.route_left[i] or 0) + 1
            end
            -- progress and position through the lane: a step backwards, and a change of place, in the lane / in the 20 s after it / racing
            local b0 = W.back_at[i]
            local class = st ~= "RACING" and "lane" or (b0 and t - b0.t < 20 and "after" or "racing")
            if st == "PIT_REQUESTED" then class = "racing" end
            W.ticks[class] = W.ticks[class] + 1
            local last = W.prog[i]
            if last and d.progress then
                local step = d.progress - last
                if step < -1e-6 then
                    local c = W.back[class]; W.back[class] = c + 1
                    W.back[class .. "_max"] = math.max(W.back[class .. "_max"], -step)
                end
            end
            W.prog[i] = d.progress
            if W.pos_prev[i] and d.position ~= W.pos_prev[i] and not d.finished then W.pos_changes[class] = W.pos_changes[class] + 1 end
            W.pos_prev[i] = d.position
            -- the first seconds after the merge: speed of the racer against the racing field, and the lane's route on the AI
            if b0 and not b0.done then
                local dt_ = t - b0.t
                for _, mark in ipairs({0, 2, 4, 8, 12}) do
                    if dt_ >= mark and not b0["m" .. mark] then
                        b0["m" .. mark] = true
                        local sum, n = 0, 0
                        for j, o in ipairs(s.karts) do if j ~= i and (not o.pit or o.pit.state == "RACING") and not s.race.drivers[j].finished then sum = sum + o.speed; n = n + 1 end end
                        W.profile[mark] = W.profile[mark] or {}
                        table.insert(W.profile[mark], {ratio = n > 0 and k.speed / (sum / n) or 1, route = s.ai[i] and s.ai[i].route and s.ai[i].route.kind or "-"})
                    end
                end
                if st == "RACING" and s.ai[i] and not (s.ai[i].route and s.ai[i].route.kind == "pit") and not W.route_gone[i] then W.route_gone[i] = dt_ end
                if dt_ > 20 then b0.done = true end
            end
            -- the speed a racer has some seconds after it raced again (against the field's racing karts)
            local b = W.back_at[i]
            if b and not b.sampled and t - b.t >= 8 and st == "RACING" then
                b.sampled = true
                local sum, n = 0, 0
                for j, o in ipairs(s.karts) do if j ~= i and (not o.pit or o.pit.state == "RACING") and not s.race.drivers[j].finished then sum = sum + o.speed; n = n + 1 end end
                W.after[#W.after + 1] = {id = i, speed = k.speed, field = n > 0 and sum / n or 0, halt = k.pit_halt and true or false}
            end
        end
        for bay, ids in pairs(holder) do
            if #ids > 1 then W.bad("V2 one bay, two holders", string.format("bay %d: %s", bay, table.concat(ids, ","))) end
        end
        for bay, id in pairs(owner.busy) do
            local q = s.karts[id] and s.karts[id].pit
            if not q or q.state == "RACING" or q.bay ~= bay then W.bad("V2 bay held by a racer that is not in the lane or names another bay", string.format("bay %d holder %s state %s bay %s", bay, tostring(id), q and q.state or "?", q and tostring(q.bay) or "?")) end
        end
    end
    return W
end

local function races_summary(r, laps)
    local s = r.session
    local laps_ok, err, order_ok, prev = true, 0, true, -1
    local by = {}
    for _, d in ipairs(s.race.drivers) do
        by[d.position] = d
        local sum = 0; for _, t in ipairs(d.lap_times) do sum = sum + t end
        err = math.max(err, d.finish_time and math.abs(sum - d.finish_time) or 0)
        if d.laps ~= laps or not d.finished then laps_ok = false end
    end
    for p = 1, #s.karts do local d = by[p]; if not d or (d.finish_time or math.huge) < prev then order_ok = false end; prev = d and d.finish_time or prev end
    return laps_ok, err, order_ok
end

local function report(tag, label, r, W, laps)
    local s = r.session
    local laps_ok, err, order_ok = races_summary(r, laps)
    local served, aborted, unmerged, lost, open = 0, 0, 0, 0, 0
    for _, e in ipairs(s.pit_log) do
        if e.lane_lost_at then lost = lost + 1 end
        if e.aborted then aborted = aborted + 1 else served = served + 1; if not e.merged_at then unmerged = unmerged + 1; if not e.lane_lost_at then open = open + 1 end end end
    end
    for _, e in ipairs(s.pit_log) do
        if not e.aborted and not e.merged_at and not e.lane_lost_at then
            local k = s.karts[e.id]
            out(string.format("%s %s: record left open: driver %d, lap %d, opened at %.1f s; at the end of the run the racer is in %s, finished=%s (finish %s s), service %s", tag, label, e.id, e.lap, e.time, k.pit and k.pit.state or "RACING",
                tostring(s.race.drivers[e.id].finished), tostring(s.race.drivers[e.id].finish_time), e.compound_to and "done" or "not done"))
        end
    end
    local trans = {}
    for k, v in pairs(W.trans) do trans[#trans + 1] = k .. ":" .. v end
    table.sort(trans)
    local dur = {}
    for _, k in ipairs({"PIT_REQUESTED", "PIT_ENTRY", "PIT_SPEED_LIMITED", "PIT_APPROACH", "PIT_WAITING", "PIT_STOPPED", "PIT_SERVICING", "PIT_RELEASE", "PIT_EXIT", "PIT_MERGE", "VISIT"}) do
        if W.maxdur[k] then dur[#dur + 1] = k:gsub("PIT_", "") .. "=" .. f(W.maxdur[k]) end
    end
    local viol = {}
    for k, v in pairs(W.viol) do viol[#viol + 1] = string.format("%s x%d (%s)", k, v, W.first[k]) end
    table.sort(viol)
    local visits = 0; for _, v in pairs(W.visits) do visits = visits + v end
    local fitted_by_ok = true
    for id, n in pairs(W.fitted_by) do
        local mine = 0
        for _, e in ipairs(s.pit_log) do if e.id == id and not e.aborted and e.compound_to then mine = mine + 1 end end
        if mine ~= n then fitted_by_ok = false end
    end
    local slow = {}; for _, v in pairs(W.slow_at) do slow[#slow + 1] = v end; table.sort(slow)
    local entry_speeds = {}; for _, v in pairs(W.entry_speed) do entry_speeds[#entry_speeds + 1] = v end; table.sort(entry_speeds)
    local after_ratio, halt = {}, 0
    for _, a in ipairs(W.after) do after_ratio[#after_ratio + 1] = a.field > 0 and a.speed / a.field or 1; if a.halt then halt = halt + 1 end end
    table.sort(after_ratio)
    local left, left_max = 0, 0
    for _, v in pairs(W.route_left) do left = left + v; left_max = math.max(left_max, v) end
    local bd = 0; for _, v in pairs(W.bay_dist) do bd = math.max(bd, v) end
    out(string.format("%s %s: finished=%s phase=%s elapsed=%s; visits %d (served %d, unserved %d, served but never merged %d; closed by a lane loss %d, records left open %d); bays used by %d racers; fitted events %d, one per served visit %s; laps counted ok %s, finish times add up (max error %.6f s) %s, order follows finish time %s",
        tag, label, tostring(r.finished), s.race.phase, f(r.elapsed), visits, served, aborted, unmerged, lost, open, (function() local n = 0; for _ in pairs(W.bay_dist) do n = n + 1 end; return n end)(), W.fitted, tostring(fitted_by_ok),
        tostring(laps_ok), err, tostring(err < 1e-6), tostring(order_ok)))
    out(string.format("%s %s: transitions {%s}", tag, label, table.concat(trans, " ")))
    out(string.format("%s %s: longest time in a state (s) %s; limits in the data: hold_time %.0f, queue_wait_max %.0f, approach_timeout %.0f, release_check+release_hold_max %.1f",
        tag, label, table.concat(dur, " "), P.hold_time, P.queue_wait_max, P.approach_timeout, P.release_check + P.release_hold_max))
    do
        local list = W.mg_list or {}
        local conflict, worst, blind, hits = 0, 99, 0, 0
        local lines = {}
        for _, e in ipairs(list) do
            local m = e.m
            if m.best < 2.5 then conflict = conflict + 1 end
            if m.best < 2.5 and m.tstar < 1.5 then blind = blind + 1 end
            if m.ticks > 0 then hits = hits + 1 end
            worst = math.min(worst, m.best)
            lines[#lines + 1] = string.format("%d:%.1fm@%.1fs(racer %.0f vs %.0f m/s)%s", e.driver, m.best, m.tstar, m.vr, m.vp, m.ticks > 0 and "!" or "")
        end
        out(string.format("%s %s: merges (P06) %d: racing traffic that would meet the merging racer within 3 s closer than 2.5 m: %d, of them within 1.5 s: %d; worst closest approach %.1f m; racers within 1.7 m of a merging racer: %d merges; per merge (driver:closest approach@time, speeds) %s",
            tag, label, #list, conflict, blind, worst, hits, table.concat(lines, " ")))
    end
    out(string.format("%s %s: bodies in the lane (P05): racers closer than 1.7 m (two collider radii) %d ticks, closest centres %.2f m (%s); AI recovery ticks in the lane %d, of them reversing %d",
        tag, label, W.overlap, W.mind, W.mind_where, W.rec, W.rev))
    out(string.format("%s %s: lane pace: highest speed / cap after 2.5 s in a limited state %.2f (%s); entry speed m/s min/median/max %s/%s/%s; seconds from entry to the lane's pace (speed within 10 %% of the cap) min/median/max %s/%s/%s; farthest from its bay while stopped %.2f m",
        tag, label, W.ratio_max, W.ratio_where, #entry_speeds > 0 and f(entry_speeds[1]) or "-", #entry_speeds > 0 and f(entry_speeds[math.ceil(#entry_speeds / 2)]) or "-", #entry_speeds > 0 and f(entry_speeds[#entry_speeds]) or "-",
        #slow > 0 and f(slow[1]) or "-", #slow > 0 and f(slow[math.ceil(#slow / 2)]) or "-", #slow > 0 and f(slow[#slow]) or "-", bd))
    out(string.format("%s %s: after the merge: %d racers sampled 8 s later, speed against the racing field min/median %s/%s, controls held %d; ticks still on the lane's route after racing again: total %d, longest of one racer %d",
        tag, label, #W.after, #after_ratio > 0 and f(after_ratio[1], 2) or "-", #after_ratio > 0 and f(after_ratio[math.ceil(#after_ratio / 2)], 2) or "-", halt, left, left_max))
    local prof = {}
    for _, mark in ipairs({0, 2, 4, 8, 12}) do
        local list = W.profile[mark] or {}
        local ratios, route = {}, 0
        for _, e in ipairs(list) do ratios[#ratios + 1] = e.ratio; if e.route == "pit" then route = route + 1 end end
        table.sort(ratios)
        prof[#prof + 1] = string.format("+%ds: n=%d speed/field min %s median %s, on the lane's route %d", mark, #ratios, #ratios > 0 and f(ratios[1], 2) or "-", #ratios > 0 and f(ratios[math.ceil(#ratios / 2)], 2) or "-", route)
    end
    local gone = {}; for _, v in pairs(W.route_gone) do gone[#gone + 1] = v end; table.sort(gone)
    out(string.format("%s %s: speed of a racer after its merge against the racing field: %s; seconds until the AI no longer follows the lane's route (after the merge) min/median/max %s/%s/%s",
        tag, label, table.concat(prof, "; "), #gone > 0 and f(gone[1]) or "-", #gone > 0 and f(gone[math.ceil(#gone / 2)]) or "-", #gone > 0 and f(gone[#gone]) or "-"))
    out(string.format("%s %s: progress steps backwards (count, largest in gates) in the lane %d (%.3f), in the 20 s after the merge %d (%.3f), racing %d (%.3f); ticks in each class %d / %d / %d; changes of place per 1000 ticks: lane %.1f, after %.1f, racing %.1f",
        tag, label, W.back.lane, W.back.lane_max, W.back.after, W.back.after_max, W.back.racing, W.back.racing_max, W.ticks.lane, W.ticks.after, W.ticks.racing,
        1000 * W.pos_changes.lane / math.max(1, W.ticks.lane), 1000 * W.pos_changes.after / math.max(1, W.ticks.after), 1000 * W.pos_changes.racing / math.max(1, W.ticks.racing)))
    out(string.format("%s %s: INVARIANT VIOLATIONS: %s", tag, label, #viol == 0 and "none" or table.concat(viol, " | ")))
end

-- PL-02..05: every driver wants a stop in the first lap, so the pack reaches the lane together.
local function stress(track_id, seed, mode)
    local calm = mode == "calm"
    local askers = tonumber(mode) or 12
    local entry, world = build(track_id)
    local laps = 3
    local W
    local wants, tries, done, rank = {}, {}, {}, {}
    local t0 = os.clock()
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = laps * 300, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            if tick == 1 then
                W = watcher(s)
                local n = 0                                          -- slot 1 is the human (the machine only takes a request from an AI driver's own flag): "N asks" counts the AI drivers in grid order
                for i = 1, #s.karts do if s.ai[i] and s.participants[i].type == "ai" then n = n + 1; rank[i] = n end end
            end
            W.tick(s)
            for i, k in ipairs(s.karts) do
                local st = k.pit and k.pit.state or "RACING"
                if not done[i] and s.ai[i] then
                    if (W.merges[i] or 0) >= 1 then done[i] = true end
                    if not calm and (rank[i] or math.huge) <= askers and not done[i] and st == "RACING" and not s.race.drivers[i].finished and s.race.drivers[i].laps < 2 then s.ai[i].pit = true; s.ai[i].pit_reason = "STRESS" end
                end
            end
        end}
    report(calm and "PL-02c" or "PL-02", string.format("%s seed %d, %s (%d bays)", track_id, seed, calm and "nobody asks (reference)" or (askers == 12 and "twelve drivers all ask in lap 1" or string.format("the first %d AI drivers ask in lap 1", askers)), #manager.anchors(entry.runtime).bays), r, W, laps)
    out(string.format("PL-02 %s cpu %s s", track_id, f(os.clock() - t0, 0)))
end

-- PL-03..05: faults. Driver numbers are grid slots of the same twelve; each fault has its own driver so the watcher sees them side by side.
local function disturb(track_id, seed)
    local entry, world = build(track_id)
    local laps = 3
    local W
    local script = {loss_approach = 2, loss_service = 3, loss_exit = 4, spam = 5, again = 6, contact = 7}
    local state = {}
    local report_lines = {}
    local function say(text) report_lines[#report_lines + 1] = text end
    local track = entry.runtime
    local count = #track.points
    local far = track.points[(track.pitlane.entry_node + math.floor(count / 2) - 1) % count + 1]
    local lane_mid
    local r = field.run{world = world, track = track, difficulty = "warm_up", seed = seed, max_seconds = 420, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            if tick == 1 then W = watcher(s) end
            W.tick(s)
            local t = s.clock.time
            for _, name in ipairs({"loss_approach", "loss_service", "loss_exit"}) do
                local id = script[name]
                local k = s.karts[id]
                local st = k.pit and k.pit.state or "RACING"
                local S = state[name] or {}
                state[name] = S
                if not S.hit and not S.cut and t > 5 and s.race.drivers[id].laps < 2 and st == "RACING" and not S.asked then S.asked = true end
                if S.asked and st == "RACING" and not S.hit and not S.cut then s.ai[id].pit = true; s.ai[id].pit_reason = "FAULT" end
                local at = ({loss_approach = "PIT_APPROACH", loss_service = "PIT_SERVICING", loss_exit = "PIT_EXIT"})[name]
                if st == at and not S.hit then
                    S.hit = {t = t, bay = k.pit.bay, fitted = k.pit.fitted and true or false, log = #s.pit_log}
                    W.faulted = W.faulted or {}; W.faulted[id] = true
                    k.x, k.z, k.y = far.x, far.z, far.y or .28           -- the lane loses the racer (a recovery onto the racing line)
                    k.vx, k.vz, k.speed = 0, 0, 0
                    S.holder_before = s.pit.busy[S.hit.bay]
                end
                if S.hit and not S.back and st == "RACING" then
                    S.back = t - S.hit.t
                    local entry_log = s.pit_log[#s.pit_log]
                    for _, e in ipairs(s.pit_log) do if e.id == id then entry_log = e end end
                    S.log = entry_log
                    S.busy_after = s.pit.busy[S.hit.bay]
                    S.cut = true
                end
            end
            -- button spam far from the lane: odd and even presses
            local spam = s.karts[script.spam]
            spam.pit = spam.pit or manager.new()
            if not state.spam and t > 8 then
                state.spam = {n = 0}
                for _ = 1, 201 do manager.request(s, script.spam, spam); state.spam.n = state.spam.n + 1 end
                state.spam.after = spam.pit and spam.pit.state or "RACING"
            elseif state.spam and not state.spam.timeout and spam.pit and spam.pit.state == "PIT_REQUESTED" then
                state.spam.seen = (state.spam.seen or t)
            elseif state.spam and state.spam.seen and not state.spam.timeout and spam.pit.state == "RACING" then
                state.spam.timeout = t - state.spam.seen
            end
            -- an immediate second stop: the moment the racer races again after its first stop it asks again
            local ag = s.karts[script.again]
            ag.pit = ag.pit or manager.new()
            local merges = W.merges[script.again] or 0
            local A = state.again or {}
            state.again = A
            if ag.pit.state == "RACING" and not s.race.drivers[script.again].finished and t > 5 and s.race.drivers[script.again].laps < 3 then
                if merges == 0 and s.race.drivers[script.again].laps < 2 then s.ai[script.again].pit = true; s.ai[script.again].pit_reason = "AGAIN"
                elseif merges == 1 then A.second = A.second or t; s.ai[script.again].pit = true; s.ai[script.again].pit_reason = "AGAIN2" end
            end
            A.merges = merges
            -- a contact without a request: the racer is put on the lane's middle, driving along it at speed
            local C = state.contact or {}
            state.contact = C
            local ck = s.karts[script.contact]
            if not C.done and t > 12 and ck.grounded then
                C.done = true
                local sg = s.track.pitlane.segments[math.max(1, math.floor(#s.track.pitlane.segments / 2))]
                ck.x, ck.z = sg.x + sg.dx * sg.length * .5, sg.z + sg.dz * sg.length * .5
                ck.yaw = sg.yaw
                ck.vx, ck.vz, ck.speed = math.sin(sg.yaw) * 20, math.cos(sg.yaw) * 20, 20
                C.t = t; C.log0 = #s.pit_log
            end
            if C.done and not C.end_t and t - C.t > 25 then
                C.end_t = t
                C.state = ck.pit and ck.pit.state or "RACING"
                C.visits = (W.visits[script.contact] or 0)
                C.log1 = #s.pit_log
                C.pace = ck.pit_pace
            elseif C.done and not C.end_t then
                local stt = ck.pit and ck.pit.state or "RACING"
                if stt ~= "RACING" then C.ever = stt end
            end
        end}
    report("PL-03", string.format("%s seed %d, faults injected (3 laps, run stopped at 420 s)", track_id, seed), r, W, laps)
    for _, name in ipairs({"loss_approach", "loss_service", "loss_exit"}) do
        local S = state[name] or {}
        local e = S.log
        out(string.format("PL-04 %s: the lane loses driver %d in %s at %s s (bay %s held by %s, service already fitted %s): races again after %s s (hold_time %.0f), the bay is %s, its log entry is %s",
            track_id, script[name], ({loss_approach = "PIT_APPROACH", loss_service = "PIT_SERVICING", loss_exit = "PIT_EXIT"})[name], S.hit and f(S.hit.t) or "-", S.hit and tostring(S.hit.bay) or "-", tostring(S.holder_before), S.hit and tostring(S.hit.fitted) or "-",
            S.back and f(S.back) or "NEVER", P.hold_time, S.back and (S.busy_after == nil and "free" or "STILL HELD by " .. tostring(S.busy_after)) or "?",
            e and string.format("aborted=%s fitted=%s merged=%s lane_lost_at=%s", tostring(e.aborted), tostring(e.compound_to ~= nil), tostring(e.merged_at ~= nil), tostring(e.lane_lost_at ~= nil)) or "none"))
    end
    local sp = state.spam or {}
    out(string.format("PL-04 %s: driver %d presses the pit button %d times far from the lane: state afterwards %s; a request without the lane ends after %s s (hold_time %.0f); stops started %d",
        track_id, script.spam, sp.n or 0, tostring(sp.after), sp.timeout and f(sp.timeout) or "-", P.hold_time, W.visits[script.spam] or 0))
    local A = state.again or {}
    out(string.format("PL-04 %s: driver %d asks again the moment it races after a stop: stops finished %d, visits %d, fitted events %d, bay table empty at the end %s",
        track_id, script.again, A.merges or 0, W.visits[script.again] or 0, W.fitted_by[script.again] or 0, tostring(next(r.session.pit.busy) == nil)))
    local C = state.contact or {}
    out(string.format("PL-04 %s: driver %d put on the lane's middle at 20 m/s without a request: state after 25 s %s (ever left RACING: %s), stops started %d, lane pace written %s",
        track_id, script.contact, tostring(C.state), tostring(C.ever), C.visits or -1, tostring(C.pace)))
end

-- PL-05: a racer that reaches the lane at racing speed (a human does): put at the mouth heading along the lane at `speed`, request; the speed against the lane's own cap along the first 120 m.
local function entry_speed(track_id, seed, speed)
    local entry, world = build(track_id)
    local rows, started = {}, nil
    local marks = {0, 10, 20, 30, 37, 50, 70, 90, 120}
    local got = {}
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = 40, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            local k = s.karts[8]
            local t = s.clock.time
            if not started and t > 8 then
                started = t
                local pit = s.track.pitlane
                local sg = pit.segments[1]
                k.x, k.z, k.y = sg.x + sg.dx * 1, sg.z + sg.dz * 1, pit.points[1].y or .28
                k.yaw = sg.yaw
                k.vx, k.vz, k.speed = math.sin(sg.yaw) * speed, math.cos(sg.yaw) * speed, speed
                k.pit = k.pit or manager.new()
                manager.request(s, 8, k)
                rows.t0 = t
                return
            end
            if started and k.pit and k.pit.state ~= "RACING" and k.pit.state ~= "PIT_REQUESTED" then
                local sp = k.pit.s or 0
                for _, m in ipairs(marks) do
                    if sp >= m and not got[m] then got[m] = {speed = k.speed, cap = manager.cap(s.track, sp), t = t - started, state = k.pit.state} end
                end
            end
        end}
    local parts = {}
    for _, m in ipairs(marks) do
        local g = got[m]
        parts[#parts + 1] = g and string.format("s=%d: %.1f m/s (cap %.1f, ratio %.2f, %s s, %s)", m, g.speed, g.cap, g.speed / g.cap, f(g.t), g.state:gsub("PIT_", "")) or string.format("s=%d: -", m)
    end
    out(string.format("PL-05 %s: a racer put at the lane's mouth at %.0f m/s with a request (human-like entry): %s", track_id, speed, table.concat(parts, " | ")))
end

-- PL-06 (P02): every bay on its own. One AI racer is put on the lane's mouth at racing pace with a request; the bays before bay k are held by phantom owners, so the first free bay ahead is bay k.
-- Measured: the bay and slot id it was given, its stop (distance and heading against the pocket), the closest it came to a pit wall (kart half width 1.6 m + half the wall's thickness = contact), the
-- service (fitted once), the merge back into the race and the time. Nothing else on the lane: this is the slot's own drivability, the crowd is P05 / P07.
local function wall_distance(track, x, z)
    local best = math.huge
    for _, wall in ipairs(track.pitlane.walls or {}) do
        for i = 1, #wall.points - 1 do
            local a, b = wall.points[i], wall.points[i + 1]
            local ax, az, bx, bz = a[1] or a.x, a[2] or a.z, b[1] or b.x, b[2] or b.z
            local dx, dz = bx - ax, bz - az
            local len2 = dx * dx + dz * dz
            local u = len2 > 0 and math.max(0, math.min(1, ((x - ax) * dx + (z - az) * dz) / len2)) or 0
            best = math.min(best, math.sqrt((x - (ax + dx * u)) ^ 2 + (z - (az + dz * u)) ^ 2))
        end
    end
    return best
end
local function one_bay(track_id, seed, k)
    local entry, world = build(track_id)
    local R = {k = k, started = nil, ratio = 0}
    local names = {}
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = 150, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            local kart = s.karts[8]
            local t = s.clock.time
            if not R.started and t > 8 then
                R.started = t
                local pit = s.track.pitlane
                local sg = pit.segments[1]
                kart.x, kart.z, kart.y = sg.x + sg.dx * 1, sg.z + sg.dz * 1, pit.points[1].y or .28
                kart.yaw = sg.yaw
                kart.vx, kart.vz, kart.speed = math.sin(sg.yaw) * 22, math.cos(sg.yaw) * 22, 22
                kart.pit = kart.pit or manager.new()
                for i = 1, k - 1 do s.pit.busy[i] = "phantom" end
                R.anchors = manager.anchors(s.track)
                events.on(s.bus, "tyres_fitted", function(d) if d.driver_id == 8 then R.fitted = (R.fitted or 0) + 1 end end)
                manager.request(s, 8, kart)
                return
            end
            if not R.started then return end
            local p = kart.pit
            local st = p and p.state or "RACING"
            if args[5] == "trace" and R.visited and math.floor(t * 4) ~= R.tq then
                R.tq = math.floor(t * 4)
                local sgx = s.track.pitlane.segments[math.min(#s.track.pitlane.segments, math.max(1, (pitlane.locate(s.track, kart.x, kart.z))))]
                local ai_ = s.ai[8]
                local pz = R.anchors.bays[R.bay or k]
                out(string.format("TRACE t+%.2f %s s=%.1f v=%.1f yaw-lane=%.0f pos=(%.2f,%.2f) bay=(%.2f,%.2f) aim=(%s,%s) steer=%.2f route=%s", t - R.started, st, p.s or 0, kart.speed, math.deg((kart.yaw - sgx.yaw + math.pi) % (2 * math.pi) - math.pi),
                    kart.x, kart.z, pz.x, pz.z, ai_.target_x and f(ai_.target_x, 2) or "-", ai_.target_z and f(ai_.target_z, 2) or "-", ai_.steer or 0, ai_.route and ai_.route.kind or "-"))
            end
            if st ~= R.last then R.states = (R.states or "") .. (R.states and ">" or "") .. st:gsub("PIT_", ""); R.last = st end
            if st ~= "RACING" and st ~= "PIT_REQUESTED" then
                R.visited = true
                if p.bay > 0 then R.bay = p.bay; R.slot = manager.slot_id(s, p) end
                local gate = R.anchors.speed_start
                if (p.s or 0) >= gate then                               -- from the entry gantry on: the lane's own pace and the walls beside it
                    local w = wall_distance(s.track, kart.x, kart.z)
                    if w < (R.wall or math.huge) then R.wall = w; R.wall_at = string.format("%s s=%.0f", st:gsub("PIT_", ""), p.s or 0) end
                    local cap = manager.cap(s.track, p.s or 0)
                    if (st == "PIT_SPEED_LIMITED" or st == "PIT_EXIT" or st == "PIT_MERGE") and kart.speed / math.max(cap, 1) > R.ratio then R.ratio = kart.speed / cap end
                end
                if (st == "PIT_STOPPED" or st == "PIT_SERVICING") and not R.stop then
                    local a = R.anchors.bays[p.bay]
                    local sg = s.track.pitlane.segments[math.min(#s.track.pitlane.segments, math.max(1, (pitlane.locate(s.track, kart.x, kart.z))))]
                    local dyaw = math.abs((kart.yaw - sg.yaw + math.pi) % (2 * math.pi) - math.pi)       -- against the lane's heading there
                    local pose = manager.pose(a, kart)                                                    -- P03: the pose in the bay's own frame
                    R.stop = {along = math.sqrt((kart.x - a.x) ^ 2 + (kart.z - a.z) ^ 2), yaw = math.deg(dyaw), t = t - R.started, pa = pose.along, pc = pose.across, ph = math.deg(math.abs(pose.heading)), pv = kart.speed, state = st}
                end
                -- P03: the service starts only when the kart stands, and the kart does not move during it (nothing pushes it)
                if st == "PIT_SERVICING" then
                    if not R.serve0 then R.serve0 = {x = kart.x, z = kart.z, yaw = kart.yaw, speed = kart.speed}; R.serve_move, R.serve_turn, R.serve_speed = 0, 0, 0 end
                    R.serve_move = math.max(R.serve_move, math.sqrt((kart.x - R.serve0.x) ^ 2 + (kart.z - R.serve0.z) ^ 2))
                    R.serve_turn = math.max(R.serve_turn, math.deg(math.abs((kart.yaw - R.serve0.yaw + math.pi) % (2 * math.pi) - math.pi)))
                    R.serve_speed = math.max(R.serve_speed, kart.speed)
                end
            end
            if R.visited and st == "RACING" and not R.merged then R.merged = t - R.started; R.fitted_at_merge = R.fitted end
        end}
    local want = string.format("pit_bay_%02d", k)
    local st0 = R.stop
    -- P03: the pose the service needs (centred, parallel, still), and the service does not move the kart
    local pose_ok = st0 ~= nil and math.abs(st0.pc) <= P.stop_across and math.abs(st0.pa) <= P.stop_along and st0.ph <= P.stop_heading_deg
    local still_ok = R.serve0 ~= nil and R.serve0.speed <= P.halt_speed and R.serve_move <= 0.05 and R.serve_turn <= 1
    local ok = R.bay == k and R.slot == want and R.fitted == 1 and R.merged ~= nil and st0 ~= nil and (R.wall or 0) >= 1.30 and R.ratio <= 1.05 and pose_ok and still_ok       -- 1.30 m = the kart's wall sensor (radius 0.85 m) plus half the wall's thickness (0.45 m)
    out(string.format("PL-06 %s bay %02d: %s | given %s/%s | pose along %+.2f across %+.2f m, heading %.1f deg (limits %.2f / %.2f / %.0f) %s | service starts at %.2f m/s, moves %.3f m, turns %.2f deg %s | stop %.2f m from the bay point at t+%.1f s | closest to a pit wall %.2f m at %s (sensor contact 1.30, body contact %.2f) | speed/cap max %.2f | fitted %s | merged %s | %s",
        track_id, k, ok and "OK" or "FAIL", tostring(R.bay), tostring(R.slot), st0 and st0.pa or 0, st0 and st0.pc or 0, st0 and st0.ph or -1, P.stop_along, P.stop_across, P.stop_heading_deg, pose_ok and "in pose" or "OUT OF POSE",
        R.serve0 and R.serve0.speed or -1, R.serve_move or -1, R.serve_turn or -1, still_ok and "still" or "NOT STILL",
        st0 and st0.along or -1, st0 and st0.t or -1, R.wall or -1, R.wall_at or "-", 2.05,
        R.ratio, tostring(R.fitted), R.merged and f(R.merged) .. " s" or "never", R.states or "-"))
    return ok
end
local function bays(track_id, seed, only)
    local t0, bad = os.clock(), 0
    for k = (only or 1), (only or 12) do if not one_bay(track_id, seed, k) then bad = bad + 1 end end
    out(string.format("PL-06 %s: %s (%d of %d bays failed), cpu %s s", track_id, bad == 0 and "ALL BAYS DRIVABLE" or "FAIL", bad, only and 1 or 12, f(os.clock() - t0, 0)))
end

-- PL-07 (Sprint 6 P06): racing traffic at the merge. Six racers ask for a stop one after the other; when one has reached the stretch before the merge line, a racing kart is taken out of the field and sent along the racing line
-- at the speed racers have there (24 m/s, by its position alone: it does not look, it does not brake, it does not steer round anything: the worst a human racer can be), timed to reach the join `delta` seconds after the
-- merging racer would (by its own acceleration, without a wait). Measured per case: the real time gap at the join, how close the two come (centres, two collider radii are 1.7 m), how long the merging racer waited.
-- The racing kart is a test injection, it is never part of a race; it is handed back to its driver when the case is over.
local function merge_test(track_id, seed, blind, slow)
    if blind then P.merge_look = 0 end
    local entry, world = build(track_id)
    local track = entry.runtime
    local node = track.points[track.pitlane.exit_node]
    local deltas = {-3.0, -1.2, 0.0, 0.8, 1.6, 3.5}
    if slow then deltas = {9, 12, 16, 22, 30, 40} end      -- (P09) "slow": the racing kart is a ghost at 7 m/s that is this many metres PAST the join when the merging racer reaches it
    local W
    local px, pz = track.points[track.pitlane.exit_node % #track.points + 1], track.points[(track.pitlane.exit_node - 2) % #track.points + 1]
    local jx, jz = px.x - pz.x, px.z - pz.z
    local jl = math.sqrt(jx * jx + jz * jz)
    jx, jz = jx / jl, jz / jl
    local rank, state, used, cases = {}, {}, {}, {}
    local V0, DT = slow and 7 or 24, 1 / 60
    local function place(s, k, g)
        -- the point of the racing line at distance g, interpolated between its nodes
        local pts, L = s.track.points, s.track.length
        local lo = #pts
        for n = 1, #pts do if pts[n].distance > g then lo = n - 1; break end end
        if lo < 1 then lo = #pts end
        local a, b = pts[lo], pts[lo % #pts + 1]
        local span = (b.distance - a.distance) % L
        local u = span > 0 and ((g - a.distance) % L) / span or 0
        local yaw = math.atan2(b.x - a.x, b.z - a.z)
        k.x, k.z, k.y, k.yaw = a.x + (b.x - a.x) * u, a.z + (b.z - a.z) * u, a.y or k.y, yaw
        k.vx, k.vz, k.speed = math.sin(yaw) * V0, math.cos(yaw) * V0, V0
        k.track_distance = g
    end
    local r = field.run{world = world, track = track, difficulty = "warm_up", seed = seed, max_seconds = 420, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            if tick == 1 then
                W = watcher(s)
                local n = 0
                for i = 1, #s.karts do if s.ai[i] and s.participants[i].type == "ai" then n = n + 1; if n <= #deltas then rank[i] = n end end end
            end
            W.tick(s)
            local a = manager.anchors(s.track)
            local L = s.track.length
            for i, k in ipairs(s.karts) do
                local st = k.pit and k.pit.state or "RACING"
                if rank[i] then
                    local S = state[i] or {}; state[i] = S
                    if not S.asked and st == "RACING" and s.race.drivers[i].laps < 2 and s.clock.time > 5 + 6 * rank[i] then S.asked = true end
                    if S.asked and st == "RACING" and not S.case then s.ai[i].pit = true; s.ai[i].pit_reason = "STRESS" end
                    if not S.case and st == "PIT_EXIT" and a.merge - 3 - k.pit.s < 45 then
                        local t_pit = manager.merge_eta(k.speed, a.exit - k.pit.s, s.track, k.pit.s)
                        local hunter
                        for j, o in ipairs(s.karts) do
                            if not hunter and j ~= i and not rank[j] and s.participants[j].type == "ai" and not used[j] and (not o.pit or o.pit.state == "RACING") and not s.race.drivers[j].finished then hunter = j end
                        end
                        if hunter then
                            used[hunter] = true
                            local c = {driver = i, hunter = hunter, delta = deltas[rank[i]], t0 = s.clock.time, closest = 99, g = slow and (node.distance + deltas[rank[i]] - V0 * t_pit) % L or (node.distance - V0 * (t_pit + deltas[rank[i]])) % L}
                            S.case = c; cases[#cases + 1] = c
                        end
                    end
                    local c = S.case
                    if c and not c.done then
                        local h = s.karts[c.hunter]
                        c.g = (c.g + V0 * DT) % L
                        place(s, h, c.g)
                        local d = math.sqrt((k.x - h.x) ^ 2 + (k.z - h.z) ^ 2)
                        if d < c.closest then c.closest = d; c.closest_t = s.clock.time - c.t0 end
                        if k.pit and k.pit.merge_wait then c.waited = (c.waited or 0) + DT end
                        -- the join: the plane across the racing line at the lane's exit node. Both the ghost and the racer are timed by the sign of their position along the road there
                        -- (+ = past the plane); the racer's own time is the first change from before to past after the case began
                        local function along(o) return (o.x - node.x) * jx + (o.z - node.z) * jz end
                        local ga, ka = along(h), along(k)
                        if not c.t_ghost and c.pg and c.pg < 0 and ga >= 0 then c.t_ghost = s.clock.time end
                        if not c.t_kart and c.pk and c.pk < 0 and ka >= 0 then c.t_kart = s.clock.time end
                        c.pg, c.pk = ga, ka
                        -- the forecast against what happened: at the moment the racer is let go (merge_go) the manager's own estimate of its time to the lane end
                        if k.pit and k.pit.merge_go and not c.dec_t then c.dec_t, c.dec_pred = s.clock.time, manager.merge_eta(k.speed, a.exit - k.pit.s, s.track, k.pit.s); c.dec_v = k.speed end
                        if k.pit and k.pit.merge_wait then c.over = math.max(c.over or -99, k.pit.s - (a.merge - P.merge_line)) end
                        if c.t_kart and c.t_ghost then c.done = true end
                        if s.clock.time - c.t0 > 40 then c.done = true end
                    end
                end
            end
        end}
    local touched, waits, n = 0, 0, 0
    for _, c in ipairs(cases) do
        n = n + 1
        if c.closest < 1.7 then touched = touched + 1 end
        if (c.waited or 0) > 0 then waits = waits + 1 end
        local gap = (c.t_ghost and c.t_kart) and (c.t_ghost - c.t_kart) or nil
        local real = (c.dec_t and c.t_kart) and (c.t_kart - c.dec_t) or nil
        out(string.format("PL-07 %s %s: driver %d, racing kart %d aimed %+.1f s from the merging racer: at the lane end the racing kart is %s s behind it (- = ahead); closest %.1f m after %.1f s%s; the merging racer waited %.1f s; forecast to the lane end %s s, real %s s; overshoot of the line while waiting %s m",
            track_id, blind and "BLIND" or "LOOK", c.driver, c.hunter, c.delta, gap and string.format("%+.1f", gap) or "?", c.closest, c.closest_t or -1, c.closest < 1.7 and " CONTACT" or "", c.waited or 0,
            c.dec_pred and string.format("%.1f", c.dec_pred) or "?", real and string.format("%.1f", real) or "?", c.over and string.format("%.1f", c.over) or "-"))
    end
    local lines = {}
    for k_, v in pairs(W.viol) do lines[#lines + 1] = string.format("%s x%d (%s)", k_, v, W.first[k_]) end
    table.sort(lines)
    out(string.format("PL-07 %s %s: %d injected cases: %d contacts (closer than 1.7 m), %d merging racers waited; finished=%s; INVARIANT VIOLATIONS: %s",
        track_id, blind and "BLIND" or "LOOK", n, touched, waits, tostring(r.finished), #lines == 0 and "none" or table.concat(lines, " | ")))
end

-- PL-P07 (Sprint 6 P07): twelve stops, simultaneous and staggered, dry / wet / dark, with a second stop (re-entry). All twelve slots are AI here (the lap harness' `slot_ai`: the human slot never asks by itself),
-- so twelve racers ask. Patterns: `together` (the first N ask at once, N = 1, 2, 6, 12), `stagger` (two waves of six, one wave per lap), `reentry` (together in lap 1, and every racer asks again in its second lap: 24 stops).
-- Scenarios: `dry` = stable_clear, `wet` = rain_front (Frostfire Run: snow_front), `dark` = storm (Cathedral of Ash: wet_day, Frostfire Run: heavy_snow), the darkest weather state a track can run (darkness 0.4; the repository
-- has no night / time of day, docs/av-contract.md: this is a proxy, never a night).
-- Checks printed as one verdict line: every ask served and merged (no stop aborted, none left open), no state without an end, V1-V7, the race finishes with all laps counted, one bay per racer at a time, and the slot
-- id of a stop is the same for the same bay on every visit and the one the events carried; on `together` with 12: twelve different bays. The replay log (every state change with the kart, the bay and the slot id, and the
-- finishing order) is hashed (FNV-1a, 32 bit); two runs of the same arguments must print the same hash. `log` as 7th argument prints the whole log ("PLOG" lines).
-- which weather a track can run is its own profile (game/core/weather/profile.lua): Cathedral of Ash has no storm, Frostfire Run has no rain, so the aliases resolve per track
local SCEN = {dry = {"stable_clear"}, wet = {"rain_front", frostfire_run = "snow_front"}, dark = {"storm", cathedral_of_ash = "wet_day", frostfire_run = "heavy_snow"}}
local function scenario_of(alias, track_id)
    local e = SCEN[alias]
    return e and (e[track_id] or e[1]) or alias
end
local function p07(track_id, seed, scen, pattern, askers, show_log)
    askers = askers or 12
    local entry, world = build(track_id)
    local laps = 3
    local W
    local log, last, fitted_ev, compounds = {}, {}, {}, {}
    local t0 = os.clock()
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = laps * 300 + 120, telemetry = false, weather = {seed = 11, scenario = scenario_of(scen, track_id)}, slot_ai = true,
        on_tick = function(s, tick)
            if tick == 1 then
                W = watcher(s)
                events.on(s.bus, "tyres_fitted", function(d)
                    fitted_ev[d.driver_id] = fitted_ev[d.driver_id] or {}
                    table.insert(fitted_ev[d.driver_id], d.slot_id)
                    compounds[d.compound] = (compounds[d.compound] or 0) + 1
                end)
            end
            W.tick(s)
            for i, k in ipairs(s.karts) do
                local st = k.pit and k.pit.state or "RACING"
                local d = s.race.drivers[i]
                if st ~= (last[i] or "RACING") then
                    table.insert(log, string.format("%.2f d%02d %s>%s bay%d %s", s.clock.time, i, last[i] or "RACING", st, k.pit and k.pit.bay or 0, k.pit and manager.slot_id(s, k.pit) or "-"))
                    last[i] = st
                end
                local merges = W.merges[i] or 0
                -- together: every one of the first N asks at once (the whole pack reaches the lane within seconds); stagger: two waves of six, one wave per lap (laps 1 and 2 of the race; a stop asked in the last lap ends with the race, so there is none);
                -- reentry: together in lap 1, and the same twelve ask again in lap 2
                local wave = pattern == "stagger" and (i - 1) // 6 or 0
                local first = i <= askers and merges == 0 and d.laps == wave
                local second = pattern == "reentry" and merges == 1 and d.laps == 1
                if (first or second) and st == "RACING" and not d.finished then s.ai[i].pit = true; s.ai[i].pit_reason = "STRESS" end
            end
        end}
    local s = r.session
    local expected = askers * (pattern == "reentry" and 2 or 1)
    local served, aborted, open, merged = 0, 0, 0, 0
    local by_bay, bay_slot, slot_bay, firsts, seen, bad = {}, {}, {}, {}, {}, {}
    local per_driver = {}
    for _, e in ipairs(s.pit_log) do
        if e.aborted then aborted = aborted + 1
        else
            served = served + 1
            if e.merged_at then merged = merged + 1 else open = open + 1 end
            if e.bay then by_bay[e.bay] = (by_bay[e.bay] or 0) + 1 end
            if e.bay and e.slot_id then
                if bay_slot[e.bay] and bay_slot[e.bay] ~= e.slot_id then bad[#bad + 1] = string.format("bay %d has the slot ids %s and %s", e.bay, bay_slot[e.bay], e.slot_id) end
                if slot_bay[e.slot_id] and slot_bay[e.slot_id] ~= e.bay then bad[#bad + 1] = string.format("slot id %s names the bays %d and %d", e.slot_id, slot_bay[e.slot_id], e.bay) end
                bay_slot[e.bay], slot_bay[e.slot_id] = e.slot_id, e.bay
            end
            per_driver[e.id] = per_driver[e.id] or {}
            table.insert(per_driver[e.id], e.slot_id)
            if not seen[e.id] then seen[e.id] = true; if e.bay then firsts[e.bay] = true end end
        end
    end
    local bays_used, first_bays = 0, 0
    for _ in pairs(by_bay) do bays_used = bays_used + 1 end
    for _ in pairs(firsts) do first_bays = first_bays + 1 end
    for id, list in pairs(per_driver) do
        local ev = fitted_ev[id] or {}
        for n, slot in ipairs(list) do if ev[n] ~= slot then bad[#bad + 1] = string.format("driver %d visit %d: record slot %s, event slot %s", id, n, tostring(slot), tostring(ev[n])) end end
    end
    local laps_ok, err = races_summary(r, laps)
    local fail = {}
    if served ~= expected then fail[#fail + 1] = string.format("served %d of %d", served, expected) end
    if aborted > 0 then fail[#fail + 1] = aborted .. " aborted" end
    if open > 0 then fail[#fail + 1] = open .. " left open" end
    if not r.finished then fail[#fail + 1] = "race did not finish" end
    if not laps_ok or err > 1e-6 then fail[#fail + 1] = "laps or finish times" end
    for k_, v in pairs(W.viol) do fail[#fail + 1] = string.format("%s x%d", k_, v) end
    if pattern == "together" and first_bays ~= askers then fail[#fail + 1] = string.format("%d different bays for %d racers", first_bays, askers) end
    for _, b in ipairs(bad) do fail[#fail + 1] = b end
    for i = 1, #s.karts do table.insert(log, string.format("final d%02d position %d finish %.2f laps %d", i, s.race.drivers[i].position, s.race.drivers[i].finish_time or -1, s.race.drivers[i].laps)) end
    local h = 2166136261
    for _, line in ipairs(log) do
        for n = 1, #line do h = ((h ~ line:byte(n)) * 16777619) % 4294967296 end
        h = ((h ~ 10) * 16777619) % 4294967296
    end
    if show_log then for _, line in ipairs(log) do out("PLOG " .. line) end end
    local comp = {}
    for c, n in pairs(compounds) do comp[#comp + 1] = c .. ":" .. n end
    table.sort(comp)
    local per_bay = {}
    for b = 1, 12 do per_bay[#per_bay + 1] = string.format("%d", by_bay[b] or 0) end
    out(string.format("PL-P07 %s %s(%s) %s N=%d: %s; expected %d stops: served %d, merged %d, aborted %d, open %d; bays used %d (first stops in %d different bays), visits per bay 1..12 [%s]; compounds fitted {%s}; finished=%s elapsed=%s; "
        .. "bodies closer than 1.7 m %d ticks (closest centres %.2f m, %s), recovery ticks in the lane %d; log %d lines hash %08x; cpu %s s%s",
        track_id, scen, scenario_of(scen, track_id), pattern, askers, #fail == 0 and "PASS" or "FAIL", expected, served, merged, aborted, open, bays_used, first_bays, table.concat(per_bay, " "), table.concat(comp, " "), tostring(r.finished), f(r.elapsed),
        W.overlap, W.mind, W.mind_where, W.rec, #log, h, f(os.clock() - t0, 0), #fail == 0 and "" or ("; FAILED: " .. table.concat(fail, " | "))))
    do
        local by = {}
        for name, n in pairs(W.solid_by) do by[#by + 1] = string.format("%s:%d", name, n) end
        table.sort(by)
        out(string.format("PL-P08 %s %s %s N=%d: %d solids (pit wall pieces and prop boxes) checked every tick for every racer in the lane; ticks with a centre nearer than 0.85 m to one: %d {%s}; closest centre-to-solid gap %.2f m (%s)",
            track_id, scen, pattern, askers, #W.solids, W.solid, table.concat(by, " "), W.solid_min, W.solid_where))
        if show_log and W.pairs then
            local keys = {}
            for key in pairs(W.pairs) do keys[#keys + 1] = key end
            table.sort(keys, function(x, y) return W.pairs[x].t < W.pairs[y].t end)
            for _, key in ipairs(keys) do local r = W.pairs[key]; out(string.format("PL-P09O first at t=%.1f, %d ticks, closest %.2f m: %s", r.t, r.n, r.min, r.text)) end
        end
        out(string.format("PL-P09 %s %s %s N=%d: closest centre-to-centre distance between a racer and any other racer in the 6 s after it was back on the road: %.2f m (%s)",
            track_id, scen, pattern, askers, W.post_min, W.post_where))
        if show_log then                                  -- the 7th argument "log" also lists every (solid, racer) pair that touched, with the first contact
            local rows = {}
            for key, row in pairs(W.solid_detail or {}) do rows[#rows + 1] = string.format("PL-P08D %s: %d ticks, closest gap %.2f m; first %s", key, row.n, row.min, row.first) end
            table.sort(rows)
            for _, line in ipairs(rows) do out(line) end
        end
    end
    if W.rec_by then
        local parts = {}
        for key, n in pairs(W.rec_by) do parts[#parts + 1] = string.format("%s: %d", key, n) end
        table.sort(parts)
        local who = {}
        for i, n in pairs(W.rec_who) do who[#who + 1] = string.format("d%d:%d", i, n) end
        table.sort(who)
        out(string.format("PL-P07 %s %s %s N=%d: AI recovery ticks in the lane by state and bay {%s}; by driver {%s}", track_id, scen, pattern, askers, table.concat(parts, "; "), table.concat(who, " ")))
    end
end

if args[1] == "layout" then layout()
elseif args[1] == "p07" then p07(args[2], tonumber(args[3]) or 731, args[4] or "dry", args[5] or "together", tonumber(args[6]), args[7] == "log")
elseif args[1] == "merge" then merge_test(args[2], tonumber(args[3]) or 731, args[4] == "blind", args[4] == "slow")
elseif args[1] == "stress" then stress(args[2], tonumber(args[3]) or 731, args[4])
elseif args[1] == "entry" then entry_speed(args[2], tonumber(args[3]) or 731, tonumber(args[4]) or 33)
elseif args[1] == "bays" then bays(args[2], tonumber(args[3]) or 731, tonumber(args[4]))
elseif args[1] == "disturb" then disturb(args[2], tonumber(args[3]) or 731)
else out("usage: layout | stress <track> <seed> | disturb <track> <seed>") end
