-- Sprint 5 S5-16: the service of a pit stop (start, tyre change, timer end, release) and the crew that plays it, on the REAL lanes with twelve drivers (real runtime, analytic ground of the lap harness, no engine).
-- Read-only: nothing in the game is changed. The stops are asked for the way the strategy asks (the request flag ai.pit), so the whole field reaches the lane together.
--   python3 tools/validation/run_lua.py tools/validation/pit_service_probe.lua timeline <track> <race seed>   every driver wants a stop in lap 1; every visit's service is measured tick by tick
--   python3 tools/validation/run_lua.py tools/validation/pit_service_probe.lua end <track> <race seed>        the race ends / a new session starts while a service is under way
-- Lines start with "PS". What is compared on every tick (a violation is counted and named, never repaired):
--   S1 the duration is in the data's window (2..4 s) and the set goes on at 0.74 of it (the moment service_motion.sample says the wheels sit)
--   S2 exactly one tyres_fitted per visit, the set number rises by one, condition 1, damage 0, the compound is the one the record names
--   S3 the release is not earlier than due + release_check, not later than release_hold_max after it; the state RELEASE, the event pit_release and the chief's release clip are the same tick
--   S4 the car stands at its bay for the whole service (speed, distance, progress) with the controls held, and is free from the release on
--   S5 the crew's picture (service_motion) never runs ahead of or behind the machine: the tick the wheels sit is the tick of the event
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local harness = require "tests.lap_harness"
local field = require "tests.weather_field"
local events = require "game.core.audio.events"
local manager = require "game.core.pit.manager"
local motion = require "game.core.racers.service_motion"
local runtime = require "game.main.runtime"
local data = require "game.content.foundation.pitstop"
local P = data.pitstop
local args = ARGS or {}
local TICK = 1 / 60
local function f(v, d) return string.format("%." .. (d or 2) .. "f", v) end
local function out(text) print("PS " .. text); io.stdout:flush() end
local function build(track_id)
    local entry = catalog.track(track_id)
    return entry, overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
end
local function stats(list)
    table.sort(list)
    if #list == 0 then return "-/-/-" end
    return string.format("%s/%s/%s", f(list[1], 3), f(list[math.ceil(#list / 2)], 3), f(list[#list], 3))
end

local function timeline(track_id, seed)
    local entry, world = build(track_id)
    local laps = 3
    local V, rows, viol, first = {}, {}, {}, {}
    local fitted_events, release_events = {}, {}
    local pending = {}
    local function bad(name, detail) viol[name] = (viol[name] or 0) + 1; first[name] = first[name] or detail end
    local prev, done = {}, {}
    local bus_hooked = false
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = laps * 300, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            local t = s.clock.time
            if not bus_hooked then
                bus_hooked = true
                events.on(s.bus, "tyres_fitted", function(d) fitted_events[d.driver_id] = fitted_events[d.driver_id] or {}; table.insert(fitted_events[d.driver_id], {t = s.clock.time, compound = d.compound, from = d.from, damage = d.damage}) end)
                events.on(s.bus, "pit_release", function(d) release_events[d.driver_id] = release_events[d.driver_id] or {}; table.insert(release_events[d.driver_id], s.clock.time) end)
            end
            for i, k in ipairs(s.karts) do
                local p = k.pit
                local st = p and p.state or "RACING"
                local d = s.race.drivers[i]
                if s.ai[i] and not done[i] and st == "RACING" and not d.finished and d.laps < 2 then s.ai[i].pit = true; s.ai[i].pit_reason = "STRESS" end
                local was = prev[i] or "RACING"
                if st ~= was then
                    if st == "PIT_SERVICING" then
                        V[i] = {driver = i, bay = p.bay, t_serv = t, dur = p.duration, before = {condition = k.tyres.condition, damage = k.tyres.damage or 0, compound = k.tyres.compound, set = k.tyres.set or 1},
                            prog0 = d.progress, x0 = k.x, z0 = k.z, maxspeed = 0, maxdist = 0, halt_ticks = 0, serv_ticks = 0, nfit_before = #(fitted_events[i] or {}), nrel_before = #(release_events[i] or {}), held = 0, lap = d.laps}
                    elseif st == "PIT_RELEASE" and V[i] and not V[i].t_state_rel then
                        local v = V[i]
                        v.t_state_rel = t
                        v.after = {condition = k.tyres.condition, damage = k.tyres.damage or 0, compound = k.tyres.compound, set = k.tyres.set or 1}
                        v.prog1 = d.progress
                        v.chief = motion.chief_clip("PIT_RELEASE", p.service or 1, p.held)
                        v.release_events = #(release_events[i] or {}) - v.nrel_before
                        v.fit_events = #(fitted_events[i] or {}) - v.nfit_before
                        v.t_fit = fitted_events[i] and fitted_events[i][#fitted_events[i]] and fitted_events[i][#fitted_events[i]].t
                        v.t_release_event = release_events[i] and release_events[i][#release_events[i]]
                        v.entry = s.pit_log[#s.pit_log]
                        for j = #s.pit_log, 1, -1 do if s.pit_log[j].id == i then v.entry = s.pit_log[j]; break end end
                        v.free = false
                        rows[#rows + 1] = v
                    elseif st == "PIT_EXIT" and V[i] and V[i].t_state_rel and not V[i].t_exit then
                        V[i].t_exit = t
                    end
                    if st == "RACING" and was == "PIT_MERGE" then done[i] = true end
                    prev[i] = st
                end
                local v = V[i]
                if st == "PIT_SERVICING" and v and not v.t_state_rel then
                    v.serv_ticks = v.serv_ticks + 1
                    if k.pit_halt then v.halt_ticks = v.halt_ticks + 1 end
                    v.maxspeed = math.max(v.maxspeed, k.speed or 0)
                    v.maxdist = math.max(v.maxdist, math.sqrt((k.x - v.x0) ^ 2 + (k.z - v.z0) ^ 2))
                    if p.held then v.held = v.held + 1 end
                    if not v.t_motion_fit and motion.sample(p.service or 0).fitted then v.t_motion_fit = t end
                    if p.fitted and not v.seen_fit then v.seen_fit = t; v.service_at_fit = p.service end
                elseif v and v.t_state_rel and not v.free and (st == "PIT_RELEASE" or st == "PIT_EXIT") then
                    if st == "PIT_RELEASE" then
                        v.release_halt = v.release_halt or k.pit_halt and true or false
                        v.release_speed_max = math.max(v.release_speed_max or 0, k.speed or 0)
                    end
                    if st == "PIT_EXIT" and (k.speed or 0) > 5 and not v.t_moving then v.t_moving = t end
                end
            end
        end}
    -- evaluate the visits
    local early, late, fit_err, motion_err, rel_lag, chief_ok, one_fit, one_rel, halted, still = {}, {}, {}, {}, {}, 0, 0, 0, 0, 0
    local dur_list, drive_off = {}, {}
    local holds, fit_total = 0, 0
    for _, v in ipairs(rows) do
        local tag = string.format("%s driver %d bay %d lap %d", track_id, v.driver, v.bay, v.lap)
        dur_list[#dur_list + 1] = v.dur
        if v.dur < P.service_time_min - 1e-9 or v.dur > P.service_time_max + 1e-9 then bad("S1 duration outside the window", tag .. " " .. f(v.dur)) end
        local fit_at = (v.t_fit or math.huge) - v.t_serv
        local want = .74 * v.dur
        fit_err[#fit_err + 1] = math.abs(fit_at - want)
        if math.abs(fit_at - want) > 2 * TICK then bad("S1 the set goes on away from 0.74 of the service", string.format("%s at %.3f want %.3f", tag, fit_at, want)) end
        if v.fit_events ~= 1 then bad("S2 not exactly one tyres_fitted per visit", tag .. " " .. tostring(v.fit_events)) else one_fit = one_fit + 1 end
        if v.after.set ~= v.before.set + 1 or v.after.condition ~= 1 or v.after.damage ~= 0 then bad("S2 set/condition/damage after the service", string.format("%s set %s->%s cond %s dmg %s", tag, v.before.set, v.after.set, v.after.condition, v.after.damage)) end
        if v.entry and v.entry.compound_to ~= v.after.compound then bad("S2 compound differs from the record", tag) end
        fit_total = fit_total + 1
        local due = v.t_serv + v.dur
        local rel_at = v.t_state_rel
        rel_lag[#rel_lag + 1] = rel_at - due
        if rel_at - due < P.release_check - 2 * TICK then bad("S3 released before due + release_check", string.format("%s lag %.3f", tag, rel_at - due)) end
        if rel_at - due > P.release_check + P.release_hold_max + 2 * TICK then bad("S3 released after release_hold_max", string.format("%s lag %.3f", tag, rel_at - due)) end
        if v.release_events ~= 1 or math.abs((v.t_release_event or math.huge) - rel_at) > 1e-6 then bad("S3 the release event is not the tick of the state RELEASE", tag) else one_rel = one_rel + 1 end
        if v.chief == "chief_release" then chief_ok = chief_ok + 1 else bad("S3 the chief does not play the release clip", tag .. " " .. tostring(v.chief)) end
        if v.halt_ticks ~= v.serv_ticks then bad("S4 controls not held on every tick of the service", string.format("%s %d of %d", tag, v.halt_ticks, v.serv_ticks)) else halted = halted + 1 end
        still = still + (v.maxspeed < 1.0 and v.maxdist < 0.6 and 1 or 0)
        if v.maxspeed >= 1.0 or v.maxdist >= 0.6 then bad("S4 the car moves during the service", string.format("%s speed %.2f dist %.2f", tag, v.maxspeed, v.maxdist)) end
        if math.abs((v.prog1 or 0) - (v.prog0 or 0)) > 0.02 then bad("S4 progress moves during the service", string.format("%s %.4f gates", tag, (v.prog1 or 0) - (v.prog0 or 0))) end
        if v.release_halt then bad("S4 controls still held in the release", tag) end
        if v.t_motion_fit then
            motion_err[#motion_err + 1] = math.abs(v.t_motion_fit - (v.t_fit or math.huge))
            if math.abs(v.t_motion_fit - (v.t_fit or math.huge)) > TICK + 1e-6 then bad("S5 the picture's fitted flag and the event are not the same tick", string.format("%s %.4f vs %.4f", tag, v.t_motion_fit, v.t_fit or -1)) end
        else bad("S5 the picture never shows the wheels seated", tag) end
        if v.held > 0 then holds = holds + 1 end
        if v.t_moving then drive_off[#drive_off + 1] = v.t_moving - rel_at end
    end
    local s = r.session
    local laps_ok, err = true, 0
    for _, d in ipairs(s.race.drivers) do
        local sum = 0; for _, lt in ipairs(d.lap_times) do sum = sum + lt end
        if d.laps ~= laps or not d.finished then laps_ok = false end
        err = math.max(err, d.finish_time and math.abs(sum - d.finish_time) or 0)
    end
    local viols = {}
    for k_, v_ in pairs(viol) do viols[#viols + 1] = string.format("%s x%d (%s)", k_, v_, first[k_]) end
    table.sort(viols)
    out(string.format("PS-01 %s seed %d: finished=%s visits served %d of %d records; duration min/median/max %s s; set on at 0.74 of the duration: error min/median/max %s s; release after due: lag min/median/max %s s (release_check %.1f, hold max %.1f), %d visits held by a busy lane",
        track_id, seed, tostring(r.finished), #rows, #s.pit_log, stats(dur_list), stats(fit_err), stats(rel_lag), P.release_check, P.release_hold_max, holds))
    out(string.format("PS-02 %s seed %d: one tyres_fitted per visit %d/%d; one pit_release per visit %d/%d; chief release clip %d/%d; controls held on every tick of the service %d/%d; car still (speed < 1 m/s, within 0.6 m of where the service began) %d/%d; wheels-seated flag = event tick: error min/median/max %s s",
        track_id, seed, one_fit, #rows, one_rel, #rows, chief_ok, #rows, halted, #rows, still, #rows, stats(motion_err)))
    out(string.format("PS-03 %s seed %d: seconds from the state RELEASE to 5 m/s (exit): min/median/max %s; laps counted ok %s; finish times = sum of lap times (max error %.6f s)",
        track_id, seed, stats(drive_off), tostring(laps_ok), err))
    out(string.format("PS-04 %s seed %d: INVARIANT VIOLATIONS: %s", track_id, seed, #viols == 0 and "none" or table.concat(viols, " | ")))
end

-- PS-05: the race ends / a new session starts while a service is under way.
local function finish(track_id, seed)
    local entry, world = build(track_id)
    local result = {}
    local armed
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = 200, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            local k = s.karts[2]
            if not armed and s.race.drivers[2].laps < 2 and (k.pit and k.pit.state or "RACING") == "RACING" then s.ai[2].pit = true; s.ai[2].pit_reason = "END" end
            if not armed and k.pit and k.pit.state == "PIT_SERVICING" and k.pit.service > .3 and k.pit.service < .6 then
                armed = {t = s.clock.time, service = k.pit.service, cond = k.tyres.condition, set = k.tyres.set or 1, log = #s.pit_log, fitted = k.pit.fitted and true or false}
                result.session = s
                s.race.phase = "finished"               -- the end of the race, from the outside (every driver done, or the host leaving)
            end
        end}
    local s = result.session
    if not armed then out("PS-05 " .. track_id .. ": no service reached 0.3..0.6 in time (NOT TESTED)") return end
    -- the same step the host calls: while the race is not racing the runtime returns before the pit machine
    local fits, rels = 0, 0
    events.on(s.bus, "tyres_fitted", function() fits = fits + 1 end)
    events.on(s.bus, "pit_release", function() rels = rels + 1 end)
    local k = s.karts[2]
    local before = {state = k.pit.state, service = k.pit.service, cond = k.tyres.condition, set = k.tyres.set or 1, fitted = k.pit.fitted}
    for _ = 1, 600 do runtime.step(s, nil, TICK, true) end
    out(string.format("PS-05 %s: the race ends (phase finished) at service %.2f of driver 2 (set %d, condition %.2f, fitted %s); after 10 s of host steps: state %s, service %.2f, set %d, condition %.2f, fitted %s, tyres_fitted events %d, pit_release events %d, records %d (was %d)",
        track_id, armed.service, armed.set, armed.cond, tostring(armed.fitted), k.pit.state, k.pit.service or -1, k.tyres.set or 1, k.tyres.condition, tostring(k.pit.fitted), fits, rels, #s.pit_log, armed.log))
    -- a restart: a new session of the same race; nothing of the old service may be in it
    local fresh = runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = "warm_up", seed = seed, weather = {seed = 11, scenario = "stable_clear"}})
    local dirty = {}
    for i, kk in ipairs(fresh.karts) do
        if kk.pit and kk.pit.state ~= "RACING" then dirty[#dirty + 1] = "kart " .. i .. " " .. kk.pit.state end
        if kk.tyres and (kk.tyres.condition ~= 1 or (kk.tyres.set or 1) ~= 1 or (kk.tyres.damage or 0) ~= 0) then dirty[#dirty + 1] = "kart " .. i .. " tyres" end
        if kk.pit_halt then dirty[#dirty + 1] = "kart " .. i .. " halt" end
    end
    if next(fresh.pit.busy) then dirty[#dirty + 1] = "busy table" end
    if #fresh.pit_log ~= 0 then dirty[#dirty + 1] = "pit_log" end
    out(string.format("PS-06 %s: a new session of the same race after the old one was left mid-service: %s; old session's bay table still shows %s (it is the old session's own, never shared)",
        track_id, #dirty == 0 and "clean (every kart RACING with a fresh set 1, no bay held, empty record)" or "NOT CLEAN: " .. table.concat(dirty, ", "), tostring(next(s.pit.busy) ~= nil)))
end

if args[1] == "timeline" then timeline(args[2], tonumber(args[3]) or 731)
elseif args[1] == "end" then finish(args[2], tonumber(args[3]) or 731)
else out("usage: timeline <track> <seed> | end <track> <seed>") end
