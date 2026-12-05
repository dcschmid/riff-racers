-- Sprint 5 S5-18: what a stop really costs, and what the strategy believed it would cost, on the REAL session of the real runtime (twelve drivers, analytic ground of the lap
-- harness, no engine). Read-only: nothing in the game is changed (the stops are asked for through the existing request flag ai.pit, as in S5-15/S5-16).
--   python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua loss <track> <race seed> [laps]
--        three staggered single stops (drivers 3, 7, 11 in laps 2, 3, 4), the AI strategy of everybody else off; per stop: the lane loss the strategy used (authored estimate / learned),
--        the loss the lane measured (visit time minus the same distance at racing pace), the seconds of that visit spent waiting for a bay and being held by the crew,
--        and the loss observed in the lap times (pit lap and the lap after, against the field median and against the driver's own lap before the stop)
--   python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua race <track> <race seed> <laps> <scenario> [authored loss]
--        a whole race with the strategy ON: per stop the reason, the lap, the numbers of the decision (plan) and the place the strategy expected against the place the driver held 20 s after the merge
--   python3 tools/validation/run_lua.py tools/validation/pit_tactics_probe.lua road <track> <race seed> <laps> <scenario>
--        how often the compound the strategy picks depends on which road it reads (the race's or the kart's own band)
-- Lines start with "PT".
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local field = require "tests.weather_field"
local rejoin = require "game.core.pit.rejoin"
local data = require "game.content.foundation.pitstop"
local T = data.tactics
local args = ARGS or {}
local function out(text) print("PT " .. text); io.stdout:flush() end
local function build(track_id)
    local entry = catalog.track(track_id)
    return entry, overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
end
local function median(list)
    if #list == 0 then return nil end
    table.sort(list)
    return list[math.floor((#list + 1) / 2)]
end
local function f(v, d) return v and string.format("%." .. (d or 2) .. "f", v) or "-" end

local STOPPERS = {{id = 3, lap = 2}, {id = 7, lap = 3}, {id = 11, lap = 4}}

local function loss(track_id, seed, laps)
    local entry, world = build(track_id)
    local saved = data.strategy.ai_strategy_enabled
    data.strategy.ai_strategy_enabled = false
    local waiting, held, belief, state_prev = {}, {}, {}, {}
    local asked = {}
    local session
    local r = field.run{world = world, track = entry.runtime, difficulty = "headliner", seed = seed, laps = laps, max_seconds = laps * 300, telemetry = false,
        weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            session = s
            for _, st in ipairs(STOPPERS) do
                local d, k = s.race.drivers[st.id], s.karts[st.id]
                local p = k.pit
                if not asked[st.id] and d.laps >= st.lap - 1 and p and p.state == "RACING" and not d.finished then
                    asked[st.id] = "asked"
                end
                if asked[st.id] == "asked" and p and p.state == "RACING" and not d.finished and (d.laps >= st.lap - 1) then
                    -- ask once the lane is near; the flag is held until the lane takes the racer (as the strategy's own request does)
                    s.ai[st.id].pit = true; s.ai[st.id].pit_reason = "PROBE"
                end
                if p and p.state ~= "RACING" then
                    if asked[st.id] == "asked" then asked[st.id] = "in"; belief[st.id] = rejoin.loss(s) end
                    if p.state == "PIT_WAITING" then waiting[st.id] = (waiting[st.id] or 0) + 1 / 60 end
                    if p.state == "PIT_SERVICING" and p.held then held[st.id] = (held[st.id] or 0) + 1 / 60 end
                elseif asked[st.id] == "in" and p and p.state == "RACING" then asked[st.id] = "done" end
            end
        end}
    data.strategy.ai_strategy_enabled = saved
    local drivers = session.race.drivers
    local never = {}
    local isstopper = {}
    for _, st in ipairs(STOPPERS) do isstopper[st.id] = true end
    for i = 1, #drivers do if not isstopper[i] then never[#never + 1] = i end end
    local function med(l)
        local v = {}
        for _, i in ipairs(never) do local lt = drivers[i].lap_times and drivers[i].lap_times[l]; if lt then v[#v + 1] = lt end end
        return median(v)
    end
    local anchors = session.pit.anchors
    local lane_length = anchors.merge - anchors.entry
    local pace = session.track.length / rejoin.lap_time(session)
    for _, e in ipairs(session.pit_log) do
        local d = drivers[e.id]
        local L = e.lap + 1
        local lt = d.lap_times or {}
        local base = (lt[L - 1] and med(L - 1)) and (lt[L - 1] - med(L - 1)) or 0
        local l1 = (lt[L] and med(L)) and (lt[L] - med(L) - base) or nil
        local l2 = (l1 and lt[L + 1] and med(L + 1)) and (l1 + lt[L + 1] - med(L + 1) - base) or nil
        local visit = e.merged_at and (e.merged_at - e.time)
        out(string.format("LOSS %s seed=%d driver=%d lap=%d place_in=%d believed_loss=%s authored=%s | lane: visit=%ss lane_length=%sm measured_loss=%ss waiting=%ss held=%ss | observed: pit lap %ss, with the lap after %ss | fitted=%s",
            track_id, seed, e.id, e.lap, e.place or 0, f(belief[e.id], 1), f(T.pit_loss[track_id] or T.pit_loss_default, 1), f(visit, 1), f(lane_length, 0), f(visit and (visit - lane_length / pace), 1),
            f(waiting[e.id] or 0, 1), f(held[e.id] or 0, 1), f(l1, 1), f(l2, 1), tostring(e.compound_to ~= nil)))
    end
    out(string.format("LOSS SUMMARY %s seed=%d stops=%d learned_at_end=%s authored=%s", track_id, seed, #session.pit_log, f(rejoin.loss(session), 1), f(T.pit_loss[track_id] or T.pit_loss_default, 1)))
end

local function race(track_id, seed, laps, scenario, authored)
    local entry, world = build(track_id)
    local saved = T.pit_loss[track_id]
    if authored then T.pit_loss[track_id] = authored end              -- A/B of the authored estimate only (the data file is not touched)
    local waited, held, plan_of = {}, {}, {}
    local r = field.run{world = world, track = entry.runtime, difficulty = "headliner", seed = seed, laps = laps, max_seconds = laps * 300, telemetry = false,
        weather = {seed = seed, scenario = scenario},
        on_tick = function(s, tick)
            for i, k in ipairs(s.karts) do
                local p = k.pit
                if p and p.log then
                    if p.state == "PIT_WAITING" then waited[p.log] = (waited[p.log] or 0) + 1 / 60 end
                    if p.state == "PIT_SERVICING" and p.held then held[p.log] = (held[p.log] or 0) + 1 / 60 end
                    if not plan_of[p.log] then
                        local plan = s.ai[i] and s.ai[i].plan
                        plan_of[p.log] = plan and {adv = plan.advantage, margin = plan.margin, stay = plan.stay, cost = plan.cost, loss = plan.loss} or false
                    end
                end
            end
            for _, e in ipairs(s.pit_log or {}) do
                if e.merged_at and not e.after_place and s.clock.time >= e.merged_at + 20 then e.after_place = s.race.drivers[e.id].position end
            end
        end}
    T.pit_loss[track_id] = saved
    local session = r.session or r
    local log = (r.session and r.session.pit_log) or (r.pit_log) or {}
    return r, log, waited, held, plan_of
end

local function race_report(track_id, seed, laps, scenario, authored)
    local r, log, waited, held, plan_of = race(track_id, seed, laps, scenario, authored)
    local served, err_sum, err_n, bad = 0, 0, 0, 0
    for _, e in ipairs(log) do
        if e.merged_at and not e.aborted then
            served = served + 1
            local plan = plan_of[e] or {}
            local lost = e.after_place and (e.after_place - (e.place or e.after_place)) or nil
            if lost and e.expected_loss then err_sum = err_sum + (e.expected_loss - lost); err_n = err_n + 1; if math.abs(e.expected_loss - lost) >= 3 then bad = bad + 1 end end
            out(string.format("STOP %s %s seed=%d laps=%d authored=%s driver=%d lap=%d reason=%s place_in=%s expected_places_lost=%s observed_places_lost=%s visit=%ss waiting=%ss held=%ss adv=%s margin=%s stay=%s cost=%s loss_used=%s %s->%s",
                track_id, scenario, seed, laps, authored and f(authored, 1) or "data", e.id, e.lap, tostring(e.reason), tostring(e.place), tostring(e.expected_loss), tostring(lost),
                f(e.merged_at - e.time, 1), f(waited[e] or 0, 1), f(held[e] or 0, 1), f(plan.adv, 1), f(plan.margin, 1), f(plan.stay, 1), f(plan.cost, 1), f(plan.loss, 1),
                tostring(e.compound_from), tostring(e.compound_to)))
        end
    end
    local fin = {}
    for _, row in ipairs(r.drivers or {}) do if row.finish_time then fin[#fin + 1] = row.finish_time end end
    out(string.format("RACE SUMMARY %s %s seed=%d laps=%d authored=%s stops=%d place_error_mean=%s (expected minus observed places lost, %d stops) bad_by_3_or_more=%d field_median_finish=%ss",
        track_id, scenario, seed, laps, authored and f(authored, 1) or "data", served, err_n > 0 and f(err_sum / err_n, 2) or "-", err_n, bad, f(median(fin), 1)))
end


-- Which road does the strategy's compound choice read? strategy.compound reads the race's road (session.weather.gameplay), the stay/stop costs read the kart's own band
-- (kart.road_gameplay). Every 2 s each AI's choice is computed on both and compared (nothing is written: the road is swapped for the call and restored).
local strategy = require "game.core.pit.strategy"
local tyres = require "game.core.pit.tyres"
local function road(track_id, seed, laps, scenario)
    local entry, world = build(track_id)
    local n, differ, wet_gap, worst, rows = 0, 0, 0, 0, 0
    local flips = {}
    field.run{world = world, track = entry.runtime, difficulty = "headliner", seed = seed, laps = laps, max_seconds = laps * 300, telemetry = false,
        weather = {seed = seed, scenario = scenario},
        on_tick = function(s, tick)
            if tick % 120 ~= 0 or s.race.phase ~= "racing" then return end
            local global = s.weather.gameplay
            for i, k in ipairs(s.karts) do
                if s.participants[i].type ~= "human" and k.tyres and s.ai[i] and not s.race.drivers[i].finished then
                    local pers = {risk = .5, patience = .3, stubborn = .3}
                    local a = strategy.compound(s, i, s.ai[i], pers, k.tyres)
                    local local_road = k.road_gameplay
                    local b = a
                    if local_road and local_road ~= global then
                        s.weather.gameplay = local_road
                        b = strategy.compound(s, i, s.ai[i], pers, k.tyres)
                        s.weather.gameplay = global
                    end
                    n = n + 1
                    local gw = tyres.road(global)
                    local lw = tyres.road(local_road or global)
                    wet_gap = math.max(wet_gap, math.abs(gw - lw))
                    if a ~= b then differ = differ + 1 end
                end
            end
        end}
    out(string.format("ROAD %s %s seed=%d laps=%d samples=%d choice_differs=%d (%.1f%%) max_wet_difference_global_vs_local=%.2f", track_id, scenario, seed, laps, n, differ, 100 * differ / math.max(1, n), wet_gap))
end

local mode = args[1]
if mode == "loss" then loss(args[2] or "iron_chorus", tonumber(args[3]) or 731, tonumber(args[4]) or 7)
elseif mode == "race" then race_report(args[2] or "iron_chorus", tonumber(args[3]) or 731, tonumber(args[4]) or 9, args[5] or "stable_clear", tonumber(args[6]))
elseif mode == "road" then road(args[2] or "iron_chorus", tonumber(args[3]) or 731, tonumber(args[4]) or 7, args[5] or "rain_front")
else out("usage: loss <track> <seed> [laps] | race <track> <seed> <laps> <scenario>") end
