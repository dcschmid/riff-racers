-- Sprint 6 P09: what the pit machine costs per tick with twelve racers in the lane (CPU time of the Lua harness, NOT the engine's frame time).
-- Read-only: the production modules run unchanged; the probe wraps `manager.step` (the one call the runtime makes per racer and tick) in os.clock and asks for stops through the
-- strategy's own flag, exactly like pit_lane_probe.lua.
--   python3 tools/validation/run_lua.py tools/validation/pit_perf_probe.lua <track> <race seed> <N>
-- 4th argument 'spikes': also print every tick whose manager.step total is over 3 ms (PP-SPIKE) with the racers' lane states.
-- N = 0: nobody asks (the lane is empty, the machine only sees RACING); N = 1, 2, 6, 12: the first N AI drivers in grid order ask in lap 1 (together).
-- One line "PP": calls and wall seconds of manager.step in the whole race, the same limited to ticks with at least one racer in the lane, the worst single tick (all racers' calls summed),
-- the whole harness tick (runtime.step plus the probe's own work) for the same two groups, and the share. os.clock is process CPU time; the numbers are a comparison between runs of one
-- host, not a frame budget (the engine runs the same Lua on a 16.6 ms tick with rendering on top).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local field = require "tests.weather_field"
local manager = require "game.core.pit.manager"
local args = ARGS or {}

local function run(track_id, seed, askers)
    local entry = catalog.track(track_id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local step_cost, calls, inside_ticks, tick_cost = 0, 0, 0, {}
    local tick_step, worst_step = 0, 0
    local orig = manager.step
    manager.step = function(...)
        local c0 = os.clock()
        local a, b, c, d = orig(...)
        local used = os.clock() - c0
        step_cost, calls, tick_step = step_cost + used, calls + 1, tick_step + used
        return a, b, c, d
    end
    local last_clock, rank, stops_asked = nil, nil, {}
    local busy_t, busy_n, busy_step, idle_t, idle_n, idle_step = 0, 0, 0, 0, 0, 0
    local lane_max = 0
    local r = field.run{world = world, track = entry.runtime, difficulty = "warm_up", seed = seed, max_seconds = 3 * 260, telemetry = false, slot_ai = true,
        on_tick = function(s, tick)
            local now = os.clock()
            local dt = last_clock and (now - last_clock) or 0
            last_clock = now
            if not rank then
                rank = {}
                for i = 1, #s.karts do rank[i] = i end
            end
            local in_lane = 0
            for i, k in ipairs(s.karts) do
                local st = k.pit and k.pit.state or "RACING"
                if st ~= "RACING" then in_lane = in_lane + 1 end
                if st ~= "RACING" then stops_asked[i] = true end     -- once the machine has the racer, never ask again (one stop each)
                if askers > 0 and i <= askers and st == "RACING" and not stops_asked[i] and not s.race.drivers[i].finished and s.race.drivers[i].laps < 1 then
                    s.ai[i].pit = true; s.ai[i].pit_reason = "STRESS"      -- asked on every tick until the machine takes it, as pit_lane_probe p07 does (the AI rewrites the flag each tick)
                end
            end
            lane_max = math.max(lane_max, in_lane)
            if tick > 1 then
                if in_lane > 0 then busy_t, busy_n, busy_step = busy_t + dt, busy_n + 1, busy_step + tick_step
                else idle_t, idle_n, idle_step = idle_t + dt, idle_n + 1, idle_step + tick_step end
                worst_step = math.max(worst_step, tick_step)
            end
            if args[4] == "spikes" and tick_step > 0.003 then
                local states = {}
                for i, k in ipairs(s.karts) do local st = k.pit and k.pit.state or "RACING"; if st ~= "RACING" then states[#states + 1] = i .. ":" .. st end end
                print(string.format("PP-SPIKE tick=%d t=%.2f step_ms=%.2f lane=[%s]", tick, s.race.elapsed, tick_step * 1000, table.concat(states, " ")))
            end
            tick_step = 0
            inside_ticks = inside_ticks + (in_lane > 0 and 1 or 0)
        end}
    manager.step = orig
    local finished = 0
    for _, d in ipairs(r.drivers) do if d.finished then finished = finished + 1 end end
    local us = function(t, n) return n > 0 and t / n * 1e6 or 0 end
    print(string.format("PP %s seed=%d askers=%d finished=%d/12 ticks=%d lane_max=%d lane_ticks=%d step_calls=%d step_total_ms=%.1f step_us_per_call=%.2f " ..
        "busy_ticks=%d busy_tick_us=%.1f busy_step_us=%.1f idle_ticks=%d idle_tick_us=%.1f idle_step_us=%.1f worst_step_us=%.1f",
        track_id, seed, askers, finished, r.ticks, lane_max, inside_ticks, calls, step_cost * 1000, us(step_cost, calls),
        busy_n, us(busy_t, busy_n), us(busy_step, busy_n), idle_n, us(idle_t, idle_n), us(idle_step, idle_n), worst_step * 1e6))
    io.stdout:flush()
end

if args[5] == "nogc" then collectgarbage("stop") end      -- diagnosis only: is the one slow tick the garbage collector?
run(args[1] or "iron_chorus", tonumber(args[2]) or 731, tonumber(args[3]) or 12)
