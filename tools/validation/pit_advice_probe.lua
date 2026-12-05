-- Sprint 5 S5-17: the tyre choice before the race and the pit advice during it, on the REAL session of the real runtime (twelve drivers, the human entrant steered by the autoplay,
-- analytic ground of the lap harness, no engine). Read-only: nothing in the game is changed.
--   python3 tools/validation/run_lua.py tools/validation/pit_advice_probe.lua grid <track> <scenario>                      12 seeds: panel recommendation, the pick, the compound the rubber really has at GO
--   python3 tools/validation/run_lua.py tools/validation/pit_advice_probe.lua advice <track> <scenario> <seed> <rubber> [seconds]
--        one race, the human on <rubber> (dry|wet|snow) for the whole run (no stop): every second the advice, the road, the call the stop would make, and
--        PA1 seconds in which the message about the road names a compound the racer's own call (the believed weather) would not fit: the contradiction the lane used to show
--        PA2 of the road messages, how many the lane's default (manager.default_pick) does NOT name (the rule now: none)
--        PA3 how often the racer's own call flips (the believed weather moves), PA3b how often the lane's default flips (follows the message, so no more often than it)
--        PA4 how many times the message key changes
-- Lines start with "PA".
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local runtime = require "game.main.runtime"
local harness = require "tests.lap_harness"
local race_manager = require "game.core.race.manager"
local choice = require "game.core.pit.choice"
local advisor = require "game.core.pit.advisor"
local manager = require "game.core.pit.manager"
local tyres = require "game.core.pit.tyres"
local args = ARGS or {}
local TICK = 1 / 60
local function out(text) print("PA " .. text); io.stdout:flush() end
local function build(track_id)
    local entry = catalog.track(track_id)
    return entry, overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
end
local function session(entry, world, seed, scenario)
    return runtime.new(world, entry.runtime, harness.environment(entry.runtime),
        {difficulty = "headliner", seed = seed, humans = {{player_slot = 1}}, weather = {seed = seed, scenario = scenario}})
end

local function grid(track_id, scenario)
    local entry, world = build(track_id)
    local bad = 0
    for seed = 1, 12 do
        local s = session(entry, world, seed, scenario)
        local panel = s.tyre_panel and s.tyre_panel[1]
        local default = s.grid_tyres[1]
        local picks = {}
        for _, offered in ipairs(choice.options(s)) do picks[#picks + 1] = offered end
        local want = picks[#picks]
        choice.select(s, 1, want)
        race_manager.start(s.race)
        for _ = 1, 1500 do runtime.step(s, nil, TICK, true); if s.race.phase == "racing" then break end end
        runtime.step(s, nil, TICK, true)
        local applied = s.karts[1].tyres and s.karts[1].tyres.compound
        local ai_ok = true
        for i = 2, #s.karts do if (s.karts[i].tyres and s.karts[i].tyres.compound) ~= s.grid_tyres[i] then ai_ok = false end end
        local ok = applied == want and ai_ok and default == (panel and panel.pick)
        if not ok then bad = bad + 1 end
        out(string.format("GRID %s %s seed=%2d recommended=%s default=%s offered=%s picked=%s applied=%s field_ok=%s hold=%s %s", track_id, scenario, seed, tostring(panel and panel.pick),
            tostring(default), table.concat(picks, "/"), want, tostring(applied), tostring(ai_ok), tostring(choice.hold_seconds(s)), ok and "" or "VIOLATION"))
    end
    out(string.format("GRID SUMMARY %s %s violations=%d of 12", track_id, scenario, bad))
end

local function advice(track_id, scenario, seed, rubber, seconds)
    local entry, world = build(track_id)
    local s = session(entry, world, seed, scenario)
    choice.select(s, 1, rubber)
    race_manager.start(s.race)
    local n, advised, compound_msgs, old_bad, new_bad, flips, changes, dflips = 0, 0, 0, 0, 0, 0, 0, 0
    local last_call, last_key, last_default
    for _ = 1, (seconds + 30) * 60 do
        runtime.step(s, nil, TICK, true)
        if s.race.phase == "racing" and s.clock.time >= n + 1 then
            n = n + 1
            local k = s.karts[1]
            local wet, snow = tyres.road(k.road_gameplay or s.weather.gameplay)
            local call = manager.pick_compound(s, 1, k)
            local default = manager.default_pick(s, 1, k)
            local a = advisor.advise(s, 1, k)
            if a then advised = advised + 1 end
            if a and a.compound and a.reason == "road" then
                compound_msgs = compound_msgs + 1
                if a.compound ~= call then old_bad = old_bad + 1 end
                if a.compound ~= default then new_bad = new_bad + 1 end
            end
            if last_call and call ~= last_call then flips = flips + 1 end
            if last_default and default ~= last_default then dflips = dflips + 1 end
            last_call, last_default = call, default
            local key = a and a.key or "-"
            if key ~= last_key then changes = changes + 1; last_key = key end
            if n % 20 == 0 then
                out(string.format("ADV t=%5.1f road_wet=%.2f rubber=%s cond=%.2f call=%s default=%s advice=%s", s.clock.time, wet, k.tyres.compound, k.tyres.condition, call, default, key))
            end
            if n >= seconds then break end
        end
    end
    out(string.format("ADVICE SUMMARY %s %s seed=%d rubber=%s seconds=%d advised=%d PA1_message_vs_call=%d PA2_message_vs_default=%d (of %d road messages) PA3_call_flips=%d PA3b_default_flips=%d PA4_key_changes=%d",
        track_id, scenario, seed, rubber, n, advised, old_bad, new_bad, compound_msgs, flips, dflips, changes))
end

local mode = args[1]
if mode == "grid" then grid(args[2] or "iron_chorus", args[3] or "rain_front")
elseif mode == "advice" then advice(args[2] or "iron_chorus", args[3] or "storm", tonumber(args[4]) or 2, args[5] or "wet", tonumber(args[6]) or 260)
else out("usage: grid <track> <scenario> | advice <track> <scenario> <seed> <rubber> [seconds]") end
