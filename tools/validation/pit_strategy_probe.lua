-- Sprint 5 S5-19: the individual pit decisions of the twelve AI drivers in whole races, with the real runtime and the real strategy (analytic ground of the lap harness, no engine).
-- Read-only: nothing in the game is changed. A probe may inject ONE thing, named in its line: a damaged set (`damage`), or switch off the strategy's seeded perception noise
-- (`nonoise`, in its own process) to see how much of the spread of the stops it makes.
--   python3 tools/validation/run_lua.py tools/validation/pit_strategy_probe.lua fleet <warm_up|opening_act|headliner|encore|legendary_set> <track> <race seed> <weather seed> <scenario|-> [damage|nonoise|nostop]
-- One line per stop (PS STOP: driver, time, lap, place, reason, compound from/to, rubber, damage, wet, weather key and the seconds since it last changed, the plan's numbers, the driver's
-- temperament), one per driver (PS DRIVER), one per race (PS RACE: stops per lap, the largest bunch of stops within 10 s and what the bunch has in common). Lines start with "PS".
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local field = require "tests.weather_field"
local data = require "game.content.foundation.pitstop"
local tyres = require "game.core.pit.tyres"
local args = ARGS or {}
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local function out(text) print("PS " .. text); io.stdout:flush() end
local function f(v, d) return v and string.format("%." .. (d or 2) .. "f", v) or "-" end

local function fleet(profile, track_id, seed, wseed, scenario, mode)
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local T, S = data.tactics, data.strategy
    local saved = {wear = T.wear_noise, gap = T.gap_noise, margin = T.margin_noise, enabled = S.ai_strategy_enabled}
    if mode == "nonoise" then T.wear_noise, T.gap_noise, T.margin_noise = 0, 0, 0 end
    if mode == "nostop" then S.ai_strategy_enabled = false end
    local weather = scenario ~= "-" and {seed = wseed, scenario = scenario} or nil
    local DAMAGED, hit_at = 4, nil
    local key_changed, last_key = {}, nil
    local plans, asked, ask_of = {}, {}, {}
    local road = {}                                         -- the race's road every 2 s: time, wet, snow
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = false, weather = weather,
        on_tick = function(s, tick)
            local key = s.weather and s.weather.key or 0
            if tick % 120 == 0 and s.weather then local w, sn = tyres.road(s.weather.gameplay); road[#road + 1] = {t = s.clock.time, wet = w, snow = sn} end
            if key ~= last_key then key_changed[#key_changed + 1] = {time = s.clock.time, key = key}; last_key = key end
            if mode == "damage" and not hit_at and s.race.phase == "racing" and s.race.drivers[DAMAGED].laps >= 2 then
                local t = s.karts[DAMAGED].tyres
                t.damage = .8; t.damage_cause = "PROBE"; t.damage_events = (t.damage_events or 0) + 1
                hit_at = s.clock.time
            end
            for i, k in ipairs(s.karts) do
                local p = k.pit
                if s.ai[i] and s.ai[i].pit and not asked[i] then asked[i] = s.clock.time end        -- the moment the strategy's request was first held
                if p and p.log and not ask_of[p.log] then ask_of[p.log] = asked[i]; asked[i] = nil end   -- taken by the lane: the request belongs to this stop
                if p and p.log and not plans[p.log] then
                    local ai = s.ai[i]
                    plans[p.log] = {risk = ai.resolved and ai.resolved.risk, patience = ai.resolved and ai.resolved.patience, stubborn = ai.resolved and ai.resolved.stubborn}
                end
            end
        end}
    T.wear_noise, T.gap_noise, T.margin_noise, S.ai_strategy_enabled = saved.wear, saved.gap, saved.margin, saved.enabled
    local s = r.session
    local per, stops, laps_hist = {}, {}, {}
    for _, e in ipairs(s.pit_log) do
        if not e.aborted then
            stops[#stops + 1] = e
            per[e.id] = (per[e.id] or 0) + 1
            laps_hist[e.lap + 1] = (laps_hist[e.lap + 1] or 0) + 1
        end
    end
    table.sort(stops, function(a, b) return a.time < b.time end)
    local function since_change(t)
        local last
        for _, c in ipairs(key_changed) do if c.time <= t and c.time > 0 then last = c.time end end
        return last and t - last or nil
    end
    -- how well did the compound fit the road the rubber actually met? mean fit over the 130 s after the merge: the compound fitted, the one the road asked for AT the stop, the best in hindsight
    local function window(t0)
        local rows = {}
        for _, c in ipairs(road) do if c.t >= t0 and c.t <= t0 + 130 then rows[#rows + 1] = c end end
        return rows
    end
    local function mean_fit(compound, rows)
        if #rows == 0 then return nil end
        local sum = 0
        for _, c in ipairs(rows) do sum = sum + tyres.fit(compound, c.wet, c.snow) end
        return sum / #rows
    end
    local function now_pick(t)
        local last
        for _, c in ipairs(road) do if c.t <= t then last = c end end
        if not last then return "dry" end
        local best, bf = "dry", -1
        for _, c in ipairs(tyres.COMPOUNDS) do local v = tyres.fit(c, last.wet, last.snow); if v > bf + 1e-9 then best, bf = c, v end end
        return best
    end
    local function regret(e)
        local rows = e.merged_at and window(e.merged_at) or {}
        local mine = mean_fit(e.compound_to or e.compound_from, rows)
        if not mine then return nil, nil end
        local best = -1
        for _, c in ipairs(tyres.COMPOUNDS) do best = math.max(best, mean_fit(c, rows)) end
        return best - mine, best - mean_fit(now_pick(e.time), rows)
    end
    local tag = string.format("%s %s seed=%d w=%d %s%s", profile, track_id, seed, wseed, scenario, mode and (" " .. mode) or "")
    for _, e in ipairs(stops) do
        local pr = plans[e] or {}
        local rg, rn = regret(e)
        out(string.format("STOP %s driver=%d time=%.1f lap=%d place=%s reason=%s %s->%s cond=%.2f dmg=%.2f cause=%s wet=%.2f asked_before_entry=%s visit=%s wkey=%s since_wkey=%s regret=%s regret_road_now=%s adv=%s margin=%s stay=%s cost=%s loss=%s risk=%s patience=%s stubborn=%s",
            tag, e.id, e.time, e.lap + 1, tostring(e.place), tostring(e.reason), tostring(e.compound_from), tostring(e.compound_to or "?"), e.condition or 0, e.damage or 0, tostring(e.damage_cause),
            e.wet or 0, f(ask_of[e] and e.time - ask_of[e] or nil, 1), f(e.merged_at and e.merged_at - e.time or nil, 1), tostring(e.weather_key), f(since_change(e.time), 0), f(rg, 3), f(rn, 3), f(e.plan_advantage, 1), f(e.plan_margin, 1), f(e.plan_stay, 1), f(e.plan_cost, 1), f(e.plan_loss, 1),
            f(pr.risk, 2), f(pr.patience, 2), f(pr.stubborn, 2)))
    end
    for i = 1, #s.karts do
        local mine = {}
        for _, e in ipairs(stops) do if e.id == i then mine[#mine + 1] = (e.lap + 1) .. ":" .. e.reason end end
        out(string.format("DRIVER %s driver=%d name=%s stops=%d [%s] finished=%s", tag, i, tostring(s.entries[i].driver), per[i] or 0, table.concat(mine, " "), tostring(r.drivers[i].finished)))
    end
    -- the largest bunch of stops within 10 s: who, what they share
    local best, best_i = 0, 1
    for i = 1, #stops do
        local n = 0
        for j = i, #stops do if stops[j].time - stops[i].time <= 10 then n = n + 1 else break end end
        if n > best then best, best_i = n, i end
    end
    local bunch = {}
    for j = best_i, best_i + best - 1 do bunch[#bunch + 1] = stops[j] end
    local shared, reasons, conds, drivers = 0, {}, {}, {}
    for _, e in ipairs(bunch) do
        reasons[#reasons + 1] = e.reason
        conds[#conds + 1] = string.format("%.2f", e.condition or 0)
        drivers[#drivers + 1] = e.id
        local sc = since_change(e.time)
        if e.reason == "WEATHER" or e.reason == "DAMAGE" or (sc and sc < 120) then shared = shared + 1 end
    end
    local lapcells = {}
    for l = 1, BRIEF[profile] do lapcells[#lapcells + 1] = tostring(laps_hist[l] or 0) end
    out(string.format("RACE %s stops=%d drivers_stopping=%d per_lap=[%s] finished=%s elapsed=%.1f weather_changes=%d | bunch10s=%d at=%.1f drivers=[%s] reasons=[%s] cond=[%s] with_a_shared_event=%d",
        tag, #stops, (function() local n = 0; for _ in pairs(per) do n = n + 1 end; return n end)(), table.concat(lapcells, ","), tostring(r.finished), r.elapsed or 0, math.max(0, #key_changed - 1),
        best, bunch[1] and bunch[1].time or 0, table.concat(drivers, ","), table.concat(reasons, ","), table.concat(conds, ","), shared))
end

if args[1] == "fleet" then
    fleet(args[2] or "encore", args[3] or "iron_chorus", tonumber(args[4]) or 731, tonumber(args[5]) or 11, args[6] or "stable_clear", args[7])
else
    out("usage: fleet <profile> <track> <race seed> <weather seed> <scenario|-> [damage|nonoise|nostop]")
end
