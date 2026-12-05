-- Sprint 5 S5-30: fairness audit as negative tests. Nothing in the race may be rigged for or against anybody, and the code paths that would do it are named:
--   1. source scan: only the known modules write a kart's grip / speed / traction scales, only the race manager writes the race clock and a finish time, and the physics,
--      the road, the tyre set, the contact and the AI modules never ask whether a participant is a human (the documented differences are listed in docs, 05 section 13.3);
--   2. a respawn moves a kart back or not at all, never touches the gate state, the lap clock or the race clock;
--   3. the finish time is the gate crossing inside the finishing step, the order is the order of the finish times, laps add up to the finish time;
--   4. no kart moves further than it can drive (no teleport, no time skip), and none exceeds its own ceiling;
--   5. the type of a participant (human or AI) changes nothing in a race without a stop: the same race twice with slot 1 typed both ways is identical.
-- Real runtime and real AI on the analytic ground of tests/lap_harness.lua (no engine), one lap on Iron Chorus.
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local events = require "game.core.audio.events"
local pace = require "game.core.ai.pace"
local runtime = require "game.main.runtime"
local query = require "game.core.track.query"
-- where a kart is on the road itself (not the score of the running order, which counts a shortcut by its own distance table): metres along the lap
local function road_metres(track, k, hint)
    local node, along = query.nearest_local(track, k.x, k.z, k.y, hint)
    return track.points[node].distance + track.points[node].length * along
end
local function signed_lap(track, delta) return (delta + track.length / 2) % track.length - track.length / 2 end
local count = 0
local function check(ok, message) count = count + 1; assert(ok, message) end

-- 1. source scan ------------------------------------------------------------------------------------------------------------------------------------------------
local function files(dir)
    local list = {}
    local p = assert(io.popen("find " .. dir .. " -name '*.lua' | sort"))
    for line in p:lines() do list[#list + 1] = line end
    p:close()
    return list
end
local function code_lines(path)
    local lines, n = {}, 0
    for line in io.lines(path) do
        n = n + 1
        local code = line:gsub("%-%-.*$", "")          -- comments are no code (a `--` inside a string does not occur in these modules)
        if code:match("%S") then lines[#lines + 1] = {n = n, text = code} end
    end
    return lines
end
local function scan(paths, patterns, allowed)
    local hits = {}
    for _, path in ipairs(paths) do
        if not (allowed and allowed[path]) then
            for _, l in ipairs(code_lines(path)) do
                for _, pattern in ipairs(patterns) do
                    if l.text:find(pattern) then hits[#hits + 1] = string.format("%s:%d: %s", path, l.n, l.text:gsub("^%s+", "")) end
                end
            end
        end
    end
    return hits
end
local game = files("game")
-- the writers of what a kart's pace and grip are made of: the road (weather, line, puddles, zones), the tyre set and the pit lane, all through runtime.step for every kart alike
local scales = scan(game, {"grip_scale%s*=[^=]", "speed_scale%s*=[^=]", "traction_scale%s*=[^=]", "slide_scale%s*=[^=]", "yaw_scale%s*=[^=]", "brake_scale%s*=[^=]", "tyre_brake%s*=[^=]"}, {
    ["game/core/track/zones.lua"] = true, ["game/core/weather/puddles.lua"] = true, ["game/core/weather/gameplay.lua"] = true, ["game/main/runtime.lua"] = true,
    ["game/core/weather/response.lua"] = true,         -- `wx.speed_scale` is the AI's perception of the road (a field of its own table), not a kart field
    ["game/main/automation_inspect.lua"] = true})      -- reads grip_scale into a report
check(#scales == 0, "a new writer of a kart scale: " .. (scales[1] or ""))
-- the clock, the lap clock, the gate times and the finish time (the simulation: game/core and the runtime; the app probes only build fixtures)
local sim = {"game/main/runtime.lua"}
for _, p in ipairs(game) do if p:find("^game/core/") and not p:find("^game/core/rewind/") then sim[#sim + 1] = p end end      -- rewind/ interpolates a COPY of a finished race for the replay picture
local clocks = scan(sim, {"race%.elapsed%s*=[^=]", "%.finish_time%s*=[^=]", "%.lap_start%s*=[^=]", "gate_times%[[^%]]*%]%s*=[^=]", "%.lap_times%[[^%]]*%]%s*=[^=]"}, {
    ["game/core/race/manager.lua"] = true, ["game/core/coop/results.lua"] = true})      -- coop/results builds the result record of a finished race from the manager's values
check(#clocks == 0, "a new writer of the race clock, the lap clock or a finish time: " .. (clocks[1] or ""))
-- `ai.plan` is the table of the route decisions ("<route>:<lap>"); nothing replaces it as a whole (the pit strategy kept its own plan there until S5-30, O-125, and lost the decisions with every re-evaluation)
local replaced = scan(sim, {"ai%.plan%s*=[^=]", "ai%.plan%s*,"})
check(#replaced == 0, "a module replaces the route decision table ai.plan: " .. (replaced[1] or ""))
-- S5-31: the variation of a race comes from the seeded streams (core/ai/random.lua, core/weather/rng.lua: the race seed and the driver's identity), never from the global dice or the wall clock;
-- the same seed is the same race. No module of the race, the AI, the karts, the pit, the track or the weather draws from math.random or reads the time of day.
local dice_paths = {"game/main/runtime.lua"}
for _, dir in ipairs({"game/core/race", "game/core/ai", "game/core/kart", "game/core/pit", "game/core/track", "game/core/weather"}) do for _, p in ipairs(files(dir)) do dice_paths[#dice_paths + 1] = p end end
local dice = scan(dice_paths, {"math%.random", "os%.time", "os%.clock", "os%.date"})
check(#dice == 0, "a race module draws from the global dice or the wall clock (the same seed must be the same race): " .. (dice[1] or ""))
-- code that decides a kart's pace, grip, contact or recovery position never asks who is human
local blind = {}
for _, dir in ipairs({"game/core/kart", "game/core/ai"}) do for _, p in ipairs(files(dir)) do blind[#blind + 1] = p end end
for _, p in ipairs({"game/core/weather/gameplay.lua", "game/core/weather/puddles.lua", "game/core/weather/lines.lua", "game/core/pit/tyres.lua", "game/core/pit/damage.lua",
    "game/core/track/zones.lua", "game/core/track/gimmicks.lua", "game/core/track/routes.lua", "game/core/race/manager.lua", "game/core/race/contact.lua"}) do blind[#blind + 1] = p end
local asks = scan(blind, {"participants", "%.type%s*[=~]=%s*\"", "\"human\"", "is_human", "player_slot"})
check(#asks == 0, "a physics/AI module asks who is human: " .. (asks[1] or ""))

-- a one lap race on Iron Chorus (the same stand-in as the difficulty matrix probe)
local DT = 1 / 60
local function race(o)
    local entry = catalog.track("iron_chorus")
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    return require("tests.weather_field").run{world = world, track = entry.runtime, difficulty = "warm_up", seed = 731, laps = 1, max_seconds = o.seconds or 400,
        telemetry = true, slot_ai = o.slot_ai, on_tick = o.on_tick}
end
-- one observed race. `respawns`: every kart from tick 900 on, one respawn every 90 ticks (the check of what each one did follows in the next step)
local function observe(o)
    local st = {ticks = 0, prev = {}, recovered = {}, pending = {}, probes = {}, jumps = 0, over = 0, elapsed_bad = 0, fin_at = {}}
    local wired, last_elapsed = false, nil
    st.result = race{slot_ai = o.slot_ai, seconds = o.seconds, on_tick = function(s)
        st.ticks = st.ticks + 1
        local rc = s.race
        if not wired then
            wired = true
            events.on(s.bus, "recovery", function(d) st.recovered[d.driver_id] = st.ticks + 1 end)          -- raised inside the step; the check that sees the move is the next on_tick
        end
        if rc.phase == "racing" and last_elapsed and math.abs(rc.elapsed - last_elapsed - DT) > 1e-9 then st.elapsed_bad = st.elapsed_bad + 1 end
        if rc.phase == "racing" then last_elapsed = rc.elapsed end
        for _, p in ipairs(st.pending) do
            if st.ticks == p.check then
                local d = rc.drivers[p.id]
                local after = pace.metres(s.track, d.progress or d.passed)
                st.probes[#st.probes + 1] = {id = p.id, dpassed = d.passed - p.passed, dlaps = d.laps - p.laps, dlap_start = d.lap_start - p.lap_start, dgates = #d.gate_times - p.gates,
                    delapsed = rc.elapsed - p.elapsed, gain = after - p.before,
                    road_gain = signed_lap(s.track, road_metres(s.track, s.karts[p.id], d.node) - p.road_before),
                    reset_until = s.ai[p.id].reset_until, time = s.clock.time, type = s.participants[p.id].type}
            end
        end
        for i, k in ipairs(s.karts) do
            local d = rc.drivers[i]
            local pv = st.prev[i]
            if pv and rc.phase == "racing" and not d.finished and st.recovered[i] ~= st.ticks then
                local moved = math.sqrt((k.x - pv.x) ^ 2 + (k.z - pv.z) ^ 2)
                if moved > math.max(k.speed or 0, pv.speed) * DT * 1.05 + 1.6 then st.jumps = st.jumps + 1 end
            end
            st.prev[i] = {x = k.x, z = k.z, speed = k.speed or 0}
            if (k.speed or 0) > s.profiles[i].tuning.maximum_boost_speed then st.over = st.over + 1 end
            if d.finished and not st.fin_at[i] then st.fin_at[i] = rc.elapsed end
        end
        local at = st.ticks - 900
        if o.respawns and at >= 0 and at % 90 == 0 and at / 90 < #s.karts then
            local id = at / 90 + 1
            local d = rc.drivers[id]
            if not d.finished then
                st.pending[#st.pending + 1] = {id = id, check = st.ticks + 1, passed = d.passed, laps = d.laps, lap_start = d.lap_start, gates = #d.gate_times, elapsed = rc.elapsed,
                    before = pace.metres(s.track, d.progress or d.passed), road_before = road_metres(s.track, s.karts[id], d.node)}
                runtime.respawn(s, id, "fairness audit")
                st.recovered[id] = st.ticks + 1          -- the move is seen by the next step's check: it is the respawn, not a jump
            end
        end
        if o.snapshot and st.ticks == o.snapshot then
            st.state = {}
            for i, k in ipairs(s.karts) do st.state[i] = {k.x, k.z, k.speed, k.yaw, rc.drivers[i].passed} end
        end
    end}
    return st
end

-- 2. respawns (the first 40 s of the race are enough: twelve respawns, one every 1.5 s from 15 s)
local rs = observe{respawns = true, seconds = 40}
check(#rs.probes >= 10, "respawn probes ran: " .. #rs.probes)
local idle_ai, idle_human = 0, 0
for _, p in ipairs(rs.probes) do
    check(p.dpassed == 0 and p.dlaps == 0 and p.dgates == 0, "a respawn never changes the gate state (kart " .. p.id .. ")")
    check(p.dlap_start == 0, "a respawn never moves the lap clock (kart " .. p.id .. ")")
    check(math.abs(p.delapsed - DT) < 1e-9, "a respawn never skips the race clock: one step is one step (kart " .. p.id .. ")")
    check(p.road_gain <= 0.5, string.format("a respawn never puts a kart further along the road (kart %d gains %.2f m)", p.id, p.road_gain))
    -- the running order counts a shortcut by its own distance table: a respawn off a shortcut may gain a few metres of SCORE (never time, never a gate)
    check(p.gain <= 10, string.format("a respawn gains no more than the shortcut bookkeeping of the running order (kart %d, %.2f m)", p.id, p.gain))
    -- the one documented difference of the respawn: an AI racer waits one second before it drives again (quality.parameters.recover_reset_penalty); a human does not wait
    if p.type == "ai" then idle_ai = idle_ai + 1; check(p.reset_until and p.reset_until > p.time, "an AI racer waits after a respawn") end
    if p.type == "human" then idle_human = idle_human + 1; check(not p.reset_until or p.reset_until <= p.time, "a human racer never waits after a respawn") end
end
check(idle_human >= 1, "the human slot was respawned too")
check(rs.jumps == 0, "no kart moves further than it can drive between two steps (respawns excepted): " .. rs.jumps)

-- 3. and 4. the whole race, nobody respawned
local run = observe{snapshot = 2400}
local result = run.result
check(result.finished, "the one lap race ends with the flag")
check(run.jumps == 0, "no kart moves further than it can drive between two steps: " .. run.jumps)
check(run.over == 0, "no kart exceeds its own ceiling: " .. run.over)
check(run.elapsed_bad == 0, "the race clock advances exactly one step per step: " .. run.elapsed_bad)
local race_state = result.session.race
local order = {}
for i, d in ipairs(race_state.drivers) do
    check(d.finished and d.finish_time, "every driver finishes (" .. i .. ")")
    local sum = 0
    for _, t in ipairs(d.lap_times) do sum = sum + t end
    check(math.abs(sum - d.finish_time) < 1e-6, "the laps add up to the finish time")
    check(math.abs(d.gate_times[#d.gate_times] - d.finish_time) < 1e-9, "the finish time is the last gate crossing")
    check(run.fin_at[i] and run.fin_at[i] - d.finish_time >= -1e-9 and run.fin_at[i] - d.finish_time <= DT + 1e-9, "the finish time lies inside the step the kart finished in")
    order[#order + 1] = i
end
table.sort(order, function(a, b) local ta, tb = race_state.drivers[a].finish_time, race_state.drivers[b].finish_time; return ta < tb or ta == tb and a < b end)
for place, id in ipairs(order) do
    check(race_state.finish_order[place] == id and race_state.drivers[id].position == place, "the order of the flag is the order of the finish times")
end

-- 5. the type of the participant changes nothing without a respawn or a stop: the first 40 s with slot 1 typed "ai" leave every kart exactly where it was
local typed = observe{slot_ai = true, seconds = 41, snapshot = 2400}
check(run.state and typed.state, "state taken at 40 s in both runs")
for i = 1, #run.state do
    for j = 1, 5 do
        check(run.state[i][j] == typed.state[i][j], string.format("slot 1 typed human or ai: identical kart %d at 40 s (field %d: %.9f against %.9f)", i, j, run.state[i][j], typed.state[i][j]))
    end
end
print(string.format("FAIRNESS AUDIT PASS: %d assertions (source scan, %d respawn probes, finish integrity, type independence)", count, #rs.probes))
