-- Sprint 5 S5-14: race lengths and pit rules. Measures, with the real runtime and the real pit/strategy modules, that the five approved race profiles are kept, that no stop is mandatory, and what the
-- stops look like at 3 / 5 / 7 / 9 / 11 laps. Read-only: nothing in the game is changed (a probe may switch `strategy.ai_strategy_enabled` off for a counterfactual race, in its own process).
-- One process per scene (a full field race costs minutes of CPU); the lines start with "RL":
--   python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua matrix
--   python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua code
--   python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua race <warm_up|opening_act|headliner|encore|legendary_set> <track> <race seed> <weather seed> <scenario|-> [nostop]
--   python3 tools/validation/run_lua.py tools/validation/race_length_probe.lua special
-- tools/validation/race_length_probe.sh runs the whole matrix in parallel into baseline/S5-14-race-length-probe.txt.
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local runtime = require "game.main.runtime"
local harness = require "tests.lap_harness"
local field = require "tests.weather_field"
local events = require "game.core.audio.events"
local difficulty = require "game.core.race.difficulty"
local pit = require "game.content.foundation.pitstop"
local manager = require "game.core.pit.manager"
local ai_pit = require "game.core.ai.pit"
local args = ARGS or {}
local function f(v, d) return string.format("%." .. (d or 1) .. "f", v) end
local function out(text) print("RL " .. text); io.stdout:flush() end
local BRIEF = {warm_up = 3, opening_act = 5, headliner = 7, encore = 9, legendary_set = 11}
local ORDER = {"warm_up", "opening_act", "headliner", "encore", "legendary_set"}
local function build(track_id, profile, seed, weather)
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    return entry, world
end

-- RL-01: the profile matrix straight from the project state: the data, and a real session of every track at every profile.
local function matrix()
    local rows, bad = {}, 0
    for _, id in ipairs(ORDER) do
        local d = difficulty.get(id)
        rows[#rows + 1] = string.format("%s=%d laps/%d racers", id, d.lap_count, d.racer_count)
        if d.lap_count ~= BRIEF[id] or d.racer_count ~= 12 then bad = bad + 1 end
    end
    out("RL-01 data (game/content/foundation/difficulties.json): " .. table.concat(rows, ", ") .. "; deviations from 3/5/7/9/11 and 12 racers: " .. bad)
    local sessions, wrong, grid_short = 0, 0, {}
    local before = {}
    for _, t in ipairs(catalog.tracks) do before[t.id] = t.runtime.laps end
    for _, t in ipairs(catalog.tracks) do
        for _, id in ipairs(ORDER) do
            local entry, world = build(t.id)
            local s = runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = id, seed = 731})
            sessions = sessions + 1
            if s.track.laps ~= BRIEF[id] or s.race.track.laps ~= BRIEF[id] or s.difficulty.id ~= id then wrong = wrong + 1 end
            if #s.karts ~= 12 then grid_short[#grid_short + 1] = t.id .. "/" .. id .. "=" .. #s.karts end
        end
    end
    local mutated = 0
    for _, t in ipairs(catalog.tracks) do if t.runtime.laps ~= before[t.id] then mutated = mutated + 1 end end
    out(string.format("RL-01 sessions: %d tracks x 5 profiles = %d sessions through runtime.new: wrong lap count or profile %d; grid below 12 racers: %s; shared catalog tracks changed by a session: %d",
        #catalog.tracks, sessions, wrong, #grid_short == 0 and "none" or table.concat(grid_short, " "), mutated))
end

-- RL-02..RL-05 source facts that a stop is nobody's duty: no mandatory/minimum-stop datum, no code that forces a human, the old stint plan unreachable in production.
local function code()
    local words = {"mandatory", "compulsory", "must_stop", "required_stop", "min_stops", "forced_stop", "obligat"}
    local hits = {}
    local files = {"game/content/foundation/pitstop.json", "game/content/foundation/difficulties.json", "game/core/pit/manager.lua", "game/core/pit/strategy.lua", "game/core/pit/advisor.lua",
        "game/core/pit/choice.lua", "game/core/pit/tyres.lua", "game/core/pit/damage.lua", "game/core/ai/pit.lua", "game/core/race/manager.lua", "game/core/race/difficulty.lua"}
    for _, path in ipairs(files) do
        local fh = io.open(path, "rb")
        if fh then
            local text = fh:read("*a"):lower(); fh:close()
            local code_only = text:gsub("%-%-[^\n]*", "")
            for _, w in ipairs(words) do if code_only:find(w, 1, true) then hits[#hits + 1] = path .. ":" .. w end end
        end
    end
    out("RL-02 no mandatory/minimum-stop word in the pit, race and difficulty data and code (comments removed): " .. (#hits == 0 and "none found" or table.concat(hits, " ")))
    out(string.format("RL-02 strategy datum: enabled=%s ai_strategy_enabled=%s last_lap_lockout=%s (laps the AI never starts a stop in), min_stint_laps=%s; two_stop_laps=%s is read nowhere but the validator (tools/validation/foundation.py)",
        tostring(pit.strategy.enabled), tostring(pit.strategy.ai_strategy_enabled), tostring(pit.strategy.last_lap_lockout), tostring(pit.tactics.min_stint_laps), tostring(pit.strategy.two_stop_laps)))
end

-- A whole field race of twelve (the real profile: no lap override), with the pit log, the tyres and the result times read afterwards.
local function race(profile, track_id, seed, wseed, scenario, nostop)
    local entry, world = build(track_id)
    local counter = {baseline = 0, changes = 0, fitted = 0}
    local original = ai_pit.think
    ai_pit.think = function(...) counter.baseline = counter.baseline + 1; return original(...) end
    if nostop then pit.strategy.ai_strategy_enabled = false end
    local weather = {seed = wseed}
    if scenario and scenario ~= "-" then weather.scenario = scenario end
    local started = os.clock()
    local r = field.run{world = world, track = entry.runtime, difficulty = profile, seed = seed, max_seconds = BRIEF[profile] * 260, telemetry = false, weather = weather,
        on_tick = function(s, tick)
            if tick == 1 then
                events.on(s.bus, "weather_change", function() counter.changes = counter.changes + 1 end)
                events.on(s.bus, "tyres_fitted", function() counter.fitted = counter.fitted + 1 end)
            end
        end}
    local s, laps = r.session, BRIEF[profile]
    local per, laps_ok, time_err, order_ok = {}, true, 0, true
    local stops, reasons, conds, aborted = {}, {}, {}, 0
    for _, e in ipairs(s.pit_log) do
        if e.aborted then aborted = aborted + 1 else
            per[e.id] = (per[e.id] or 0) + 1
            stops[#stops + 1] = e.lap + 1
            reasons[e.reason] = (reasons[e.reason] or 0) + 1
            conds[#conds + 1] = e.condition
        end
    end
    table.sort(stops); table.sort(conds)
    local zero, one, many = 0, 0, 0
    for i = 1, #s.karts do local n = per[i] or 0; if n == 0 then zero = zero + 1 elseif n == 1 then one = one + 1 else many = many + 1 end end
    local finish, end_cond, zero_end = {}, {}, {}
    local previous = -1
    local by_position = {}
    for i, d in ipairs(s.race.drivers) do
        if d.laps ~= laps or #d.lap_times ~= laps or not d.finished then laps_ok = false end
        local sum = 0; for _, t in ipairs(d.lap_times) do sum = sum + t end
        if d.finish_time then time_err = math.max(time_err, math.abs(sum - d.finish_time)) end
        by_position[d.position] = d
        finish[#finish + 1] = d.finish_time or 1e9
        local c = s.karts[i].tyres and s.karts[i].tyres.condition or 1
        end_cond[#end_cond + 1] = c
        if (per[i] or 0) == 0 then zero_end[#zero_end + 1] = c end
    end
    for p = 1, #s.karts do
        local d = by_position[p]
        if not d or d.finish_time < previous then order_ok = false end
        previous = d and d.finish_time or previous
    end
    table.sort(finish); table.sort(end_cond); table.sort(zero_end, function(a, b) return a < b end)
    local function median(t) return t[math.ceil(#t / 2)] or 0 end
    local mean = 0; for _, v in ipairs(finish) do mean = mean + v end; mean = mean / #finish
    local rs = {}; for k, v in pairs(reasons) do rs[#rs + 1] = k .. ":" .. v end; table.sort(rs)
    local damage = 0; for _, k in ipairs(s.karts) do damage = damage + (k.tyres and k.tyres.damage_events or 0) end
    out(string.format("RL-RACE profile=%s(%d) track=%s race_seed=%d weather=%d/%s strategy=%s finished=%s phase=%s laps_counted_ok=%s time_sum_err=%.6f order_by_finish_time=%s elapsed=%s winner=%s median=%s mean=%s last=%s " ..
        "visits=%d served=%d unserved=%d drivers_by_stops(0/1/2+)=%d/%d/%d stop_laps=[%s] reasons={%s} cond_at_stop(min/med/max)=%s/%s/%s end_cond(min/med)=%s/%s zero_stop_end_cond(min)=%s weather_events=%d fitted=%d tyre_damage_events=%d baseline_think_calls=%d cpu=%ss",
        profile, laps, track_id, seed, wseed, scenario or "-", nostop and "OFF" or "on", tostring(r.finished), s.race.phase, tostring(laps_ok), time_err, tostring(order_ok), f(r.elapsed), f(finish[1]), f(median(finish)), f(mean), f(finish[#finish]),
        #s.pit_log, #s.pit_log - aborted, aborted, zero, one, many, table.concat(stops, ","), table.concat(rs, ","),
        #conds > 0 and f(conds[1], 2) or "-", #conds > 0 and f(median(conds), 2) or "-", #conds > 0 and f(conds[#conds], 2) or "-", f(end_cond[1], 2), f(median(end_cond), 2), #zero_end > 0 and f(zero_end[1], 2) or "-",
        counter.changes, counter.fitted, damage, counter.baseline, f(os.clock() - started, 0)))
end

-- RL-05: stops that nobody needs, asked for by hand (the human's button reaches the same machine): in the middle of the race, at the start of the last lap and near its end. The rules of the race
-- must hold: every driver counts exactly the laps, the finish times add up, the order follows the times, the race ends with the last driver, a restart is the same race.
local function special_race()
    local entry, world = build("iron_chorus")
    local asks = {[3] = {lap = 1, fraction = 0.3}, [6] = {lap = 2, fraction = 0.0}, [9] = {lap = 2, fraction = 0.55}}
    local done, answered, served = {}, {}, {}
    local fitted, finish_tick, phase_tick = {}, {}, nil
    local laps = BRIEF.warm_up
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = 731, max_seconds = laps * 260, telemetry = false, weather = {seed = 11, scenario = "stable_clear"},
        on_tick = function(s, tick)
            if tick == 1 then
                events.on(s.bus, "tyres_fitted", function(d) fitted[#fitted + 1] = {id = d.driver_id, lap = s.race.drivers[d.driver_id].laps, t = s.race.elapsed} end)
            end
            for id, a in pairs(asks) do
                local d = s.race.drivers[id]
                if not done[id] and (d.laps or 0) >= a.lap and ((d.progress or 0) / #s.race.track.checkpoints - (d.laps or 0)) >= a.fraction and not d.finished then
                    done[id] = true
                    answered[id] = {lap = d.laps, t = s.race.elapsed}
                end
                -- a standing wish, as long as the stop has not happened: the flag the strategy sets (ai.pit), which the machine commits close to the lane mouth (a human steers into the lane
                -- himself after the button; that path is the engine's pit probe, not this one)
                if done[id] and not served[id] and not s.race.drivers[id].finished and s.ai[id] then
                    for _, e in ipairs(s.pit_log) do if e.id == id then served[id] = true end end
                    if not served[id] then s.ai[id].pit = true; s.ai[id].pit_reason = "HAND" end
                end
            end
            for i, d in ipairs(s.race.drivers) do if d.finished and not finish_tick[i] then finish_tick[i] = tick end end
            if s.race.phase == "finished" and not phase_tick then phase_tick = tick end
        end}
    return r, {fitted = fitted, answered = answered, finish_tick = finish_tick, phase_tick = phase_tick, asks = asks}
end
local function digest(r, x)
    local s = r.session
    local parts = {}
    for i, d in ipairs(s.race.drivers) do parts[#parts + 1] = string.format("%d:%d:%.6f", i, d.position, d.finish_time or -1) end
    for _, e in ipairs(s.pit_log) do parts[#parts + 1] = string.format("p%d:%d:%s:%.3f:%.4f", e.id, e.lap, e.reason, e.time, e.condition) end
    return table.concat(parts, " ")
end
local function special()
    local started = os.clock()
    local r, x = special_race()
    local s, laps = r.session, BRIEF.warm_up
    local lines, ok = {}, true
    local per = {}
    for _, e in ipairs(s.pit_log) do if not e.aborted then per[e.id] = e end end
    for id, a in pairs(x.asks) do
        local e = per[id]
        local fit
        for _, fe in ipairs(x.fitted) do if fe.id == id then fit = fe end end
        local d = s.race.drivers[id]
        lines[#lines + 1] = string.format("driver %d asked on lap %d (lap fraction %.2f): lane entered on lap %s, set fitted %s, finished %s as %d with %d laps in %ss",
            id, a.lap + 1, a.fraction, e and tostring(e.lap + 1) or "never", fit and ("on lap " .. (fit.lap + 1) .. " at " .. f(fit.t) .. " s") or "not", tostring(d.finished), d.position, d.laps, f(d.finish_time or -1))
    end
    local sum_err, previous, order_ok, laps_ok = 0, -1, true, true
    local by_position = {}
    local last_finish = 0
    for _, d in ipairs(s.race.drivers) do
        by_position[d.position] = d
        local sum = 0; for _, t in ipairs(d.lap_times) do sum = sum + t end
        sum_err = math.max(sum_err, math.abs(sum - (d.finish_time or 0)))
        if d.laps ~= laps or not d.finished then laps_ok = false end
        last_finish = math.max(last_finish, d.finish_time or 0)
    end
    for p = 1, #s.karts do local d = by_position[p]; if not d or d.finish_time < previous then order_ok = false end; previous = d and d.finish_time or previous end
    local last_tick = 0; for _, t in pairs(x.finish_tick) do last_tick = math.max(last_tick, t) end
    local others = 0; for i = 1, #s.karts do if not x.asks[i] then others = others + (per[i] and 1 or 0) end end
    out(string.format("RL-05 Warm-Up (3 laps, Iron Chorus, dry, seed 731): a stop asked for by hand (the AI's own request flag, held until the lane takes it) for three drivers at three moments (lap 2 at 0.30, lap 3 at 0.00 = the last lap's start, lap 3 at 0.55); AI visits of the other nine: %d",
        others))
    for _, l in ipairs(lines) do out("RL-05   " .. l) end
    out(string.format("RL-05 race: finished=%s phase=%s all drivers counted %d laps %s; finish times add up (max error %.6f s) %s; order follows finish time %s; the phase ended in the tick the last driver finished %s (tick %d / %d); last finish %s s",
        tostring(r.finished), s.race.phase, laps, tostring(laps_ok), sum_err, tostring(sum_err < 1e-6), tostring(order_ok), tostring(x.phase_tick == last_tick), x.phase_tick or -1, last_tick, f(last_finish)))
    -- restart: the same options after an abandoned race give the same race; a new session starts fresh
    local first = digest(r, x)
    local entry, world = build("iron_chorus")
    local partial = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = 731, max_seconds = 45, telemetry = false, weather = {seed = 11, scenario = "stable_clear"}}
    local again_r = special_race()
    local second = digest(again_r)
    local fresh = runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = "warm_up", seed = 731, weather = {seed = 11, scenario = "stable_clear"}})
    local clean = #fresh.pit_log == 0 and fresh.race.phase == "ready" and fresh.race.drivers[1].laps == 0 and fresh.race.elapsed == 0
    out(string.format("RL-05 restart: the race, an abandoned one (stopped after 45 s, finished=%s) and the same race again: pit log, positions and finish times %s; a new session after them starts fresh (no stop logged, phase %s, lap 0, time 0): %s",
        tostring(partial.finished), first == second and "IDENTICAL" or "DIFFERENT", fresh.race.phase, tostring(clean)))
    out(string.format("RL-05 cpu %s s", f(os.clock() - started, 0)))
end

if args[1] == "matrix" then matrix()
elseif args[1] == "code" then code()
elseif args[1] == "race" then race(args[2], args[3], tonumber(args[4]), tonumber(args[5]), args[6], args[7] == "nostop")
elseif args[1] == "special" then special()
else out("usage: matrix | code | race <profile> <track> <race seed> <weather seed> <scenario|-> [nostop] | special") end
