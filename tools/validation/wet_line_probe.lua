-- Sprint 5 S5-13: weather change and the drying racing line. Pure Lua (no engine, no random numbers while racing: every draw was made when the timeline was generated from the seed).
--   python3 tools/validation/run_lua.py tools/validation/wet_line_probe.lua [quick]       "quick" leaves out the long seed sweeps
-- It drives the REAL weather manager (game/core/weather/manager.lua), the real local surface (weather/lines.lua: the racing line and the side of the road keep their own water) and the real gameplay
-- table (weather/gameplay.lua) of a real session (game/main/runtime.lua) at 60 Hz with a synthetic pack of 12 karts on the racing line (the traffic that dries it). Units: s, m, race fractions.
-- Output lines start with WL (one scene each).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = function(s) return s end
local QUICK = (ARGS or {})[1] == "quick"
local DETAIL = (ARGS or {})[1] == "detail"      -- detail <track> <scenario> <seed>: the events and the HUD / road mismatches of one race
local catalog = require "game.content.catalog"
local overlay = require "game.core.overlay"
local runtime = require "game.main.runtime"
local harness = require "tests.lap_harness"
local weather = require "game.core.weather.manager"
local lines = require "game.core.weather.lines"
local gameplay = require "game.core.weather.gameplay"
local profile_mod = require "game.core.weather.profile"
local timeline_mod = require "game.core.weather.timeline"
local hud_words = require "game.ui.hud.weather"
local tyres = require "game.core.pit.tyres"
local events = require "game.core.audio.events"
local data = require "game.content.foundation.weather"
local pit = require "game.content.foundation.pitstop"
local S = pit.surface
local DT = 1 / 60
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end

local function session_for(id, opts)
    local entry = catalog.track(id)
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local session = runtime.new(world, entry.runtime, harness.environment(entry.runtime), {difficulty = "headliner", seed = 731, weather = opts})
    return session, entry
end

-- WL-01 the inventory: the states, the ladders, the scenarios, what each track may show.
local function inventory()
    local names, rain, snow, dry = {}, 0, 0, 0
    for _, id in ipairs({"clear", "clear_cold", "partly_cloudy", "cloudy", "drizzle", "light_rain", "rain", "heavy_rain", "flurries", "light_snow", "snow", "heavy_snow"}) do
        local st = data.states[id]
        names[#names + 1] = string.format("%s(%s precip %s wet %s snow %s)", id, st.kind, f(st.precip, 2), f(st.wet_cap, 2), f(st.snow_cap, 2))
        if st.kind == "rain" then rain = rain + 1 elseif st.kind == "snow" then snow = snow + 1 else dry = dry + 1 end
    end
    print("WL WL-01 states " .. #names .. " (" .. dry .. " dry, " .. rain .. " rain, " .. snow .. " snow): " .. table.concat(names, " "))
    local sc = {}
    for id, def in pairs(data.scenarios) do sc[#sc + 1] = string.format("%s[%s/%s/%s]", id, def.family, def.group, def.pattern) end
    table.sort(sc)
    print("WL WL-01 scenarios " .. #sc .. ": " .. table.concat(sc, " "))
    for _, id in ipairs({"iron_chorus", "razorline_riot", "cathedral_of_ash", "machine_reign", "frostfire_run"}) do
        local profile = profile_mod.for_track(id)
        local rungs, weights = {}, {}
        for i, r in ipairs(profile.rungs) do rungs[i] = r.id end
        for sid, w in pairs(profile.weights) do weights[#weights + 1] = string.format("%s %s", sid, f(w, 2)) end
        table.sort(weights)
        print(string.format("WL WL-01 track %s ladder %s rungs [%s] scenarios {%s}", id, profile.ladder, table.concat(rungs, ">"), table.concat(weights, ", ")))
    end
    print(string.format("WL WL-01 timing: level speed %s rungs/s (smoothing %s), min step %s s, end margin %s, surface step %s s, section %s m, line band %s, line gain %s / side %s, line dry x%s (+%s x traffic) / side x%s",
        f(data.timing.level_speed, 3), f(data.timing.level_smoothing, 2), f(data.timing.min_step_seconds, 0), f(data.timing.end_margin, 3), f(S.step, 2), f(S.section_length, 0), f(S.band, 2),
        f(S.line_gain, 2), f(S.off_gain, 2), f(S.line_dry, 2), f(S.traffic_dry, 2), f(S.off_dry, 2)))
end

-- One race of weather, stepped analytically at 60 Hz: the manager and the local surface with a pack of 12 karts on the racing line. Returns the series the scenes judge.
local PACK, GAP = 12, 1.5
local DRY_SET, WET_SET = tyres.new("dry"), tyres.new("wet")
local function run(id, opts, tail)
    local session, entry = session_for(id, opts)
    local w, z, track = session.weather, session.surface, session.track
    local lap_seconds = weather.lap_seconds(track)
    local race_seconds = lap_seconds * (opts.laps or track.laps)
    local total = race_seconds + (tail or 0)
    local changes = {}
    events.on(session.bus, "weather_change", function(d) changes[#changes + 1] = {t = session.t or 0, from = d.from, to = d.to, progress = w.race_progress} end)
    -- a section with no roof and no ice spot: what the probe kart drives on (the roofed and iced ones are a different scene)
    local pick
    for i, sec in ipairs(z.sec) do if sec.roof == 0 and not sec.spot and i > z.count * .3 then pick = i; break end end
    local distance = ((pick - .5) / z.count) * z.length
    local node = lines.node_at(track, distance)
    local lane = track.ai_path and track.ai_path[node] and track.ai_path[node].lane or 0
    local p = track.points[node]
    local half = math.max(.8, S.band * (p.width or track.width) * .5)
    local on_kart = {track_node = node, track_distance = distance, track_lateral = lane, grounded = true, speed = 25}
    local side_kart = {track_node = node, track_distance = distance, track_lateral = lane + 2.3 * half, grounded = true, speed = 25}
    local scratch_on, scratch_side = lines.scratch(), lines.scratch()
    local pack = {}
    for i = 1, PACK do pack[i] = {grounded = true, speed = 25, track_lateral = 0} end
    local out = {changes = changes, section = pick, race_seconds = race_seconds, lap_seconds = lap_seconds, total = total, w = w, z = z, track = track, series = {}}
    local last_on, last_side, last_wet, last_state
    local jump_on, jump_side, jump_wet, jump_on_1s, jump_side_1s = 0, 0, 0, 0, 0
    local ring_on, ring_side = {}, {}
    local ticks = math.floor(total * 60)
    local speed = z.length / lap_seconds
    local mismatch_wet, mismatch_dry, hud_samples = 0, 0, 0
    local max_wet, max_rain = 0, 0
    local up_while_dry = 0
    local prev_line_wet
    local first_rain, rain_end, peak_t
    local reach, next_key = {}, 2
    for tick = 1, ticks do
        local t = tick * DT
        session.t = t
        local progress = math.min(1, t / race_seconds)
        weather.step(w, DT, progress)
        for i = 1, PACK do
            local d = (t * speed - (i - 1) * GAP * speed) % z.length
            local n = lines.node_at(track, d)
            local k = pack[i]
            k.track_node, k.track_distance, k.track_lateral = n, d, track.ai_path and track.ai_path[n] and track.ai_path[n].lane or 0
            lines.touch(z, track, k, DT)
        end
        lines.step(z, w, DT)
        local g_on = lines.gameplay(z, w, track, on_kart, scratch_on).grip
        local g_side = lines.gameplay(z, w, track, side_kart, scratch_side).grip
        local wet_global = w.road_wetness
        local sec = z.sec[pick]
        if last_on then
            jump_on = math.max(jump_on, math.abs(g_on - last_on))
            jump_side = math.max(jump_side, math.abs(g_side - last_side))
            jump_wet = math.max(jump_wet, math.abs(wet_global - last_wet))
        end
        last_on, last_side, last_wet = g_on, g_side, wet_global
        ring_on[tick % 61], ring_side[tick % 61] = g_on, g_side
        if tick > 61 then
            jump_on_1s = math.max(jump_on_1s, math.abs(g_on - ring_on[(tick + 1) % 61]))
            jump_side_1s = math.max(jump_side_1s, math.abs(g_side - ring_side[(tick + 1) % 61]))
        end
        -- when each keyframe's state is first the current state after the keyframe's time (a keyframe that never shows is overtaken by the next one)
        while w.timeline.keyframes[next_key] do
            local key = w.timeline.keyframes[next_key]
            local kt = key.progress * race_seconds
            local following = w.timeline.keyframes[next_key + 1]
            if w.current_state == key.state and t >= kt then reach[#reach + 1] = {state = key.state, kt = kt, lag = t - kt}; next_key = next_key + 1
            elseif following and t >= following.progress * race_seconds then reach[#reach + 1] = {state = key.state, kt = kt, lag = nil}; next_key = next_key + 1
            else break end
        end
        if w.rain_intensity > .02 and not first_rain then first_rain = t end
        if w.rain_intensity > max_rain then max_rain = w.rain_intensity; peak_t = t end
        if peak_t and w.rain_intensity < .02 and not rain_end and t > peak_t then rain_end = t end
        max_wet = math.max(max_wet, wet_global)
        -- drying is monotone: a band does not get wetter while it does not rain on it (rain intensity 0 and the cap below the band)
        if prev_line_wet and w.rain_intensity < .001 and sec.wet[1] > prev_line_wet + 1e-9 then up_while_dry = up_while_dry + 1 end
        prev_line_wet = sec.wet[1]
        -- the HUD's words (game/ui/hud/present.lua weather(): the sky's road note, overridden by the local words when line and side differ) against the local numbers the grip comes from
        if tick % 60 == 0 then
            local row = hud_words.describe({}, w)
            local line_word, side_word = lines.words(z, distance)
            local road = row.road
            if line_word ~= side_word then road = "LINE " .. (line_word == "PACKED" and "PACK" or line_word) .. "/SIDE " .. (side_word == "PACKED" and "PACK" or side_word)
            elseif line_word == "ICE" then road = "ICE" end
            hud_samples = hud_samples + 1
            if road ~= "" and line_word == "DRY" and side_word == "DRY" then mismatch_wet = mismatch_wet + 1 end              -- the HUD names a wet road, the road under the kart is dry
            if road == "" and (line_word ~= "DRY" or side_word ~= "DRY") then mismatch_dry = mismatch_dry + 1 end            -- the HUD says nothing, the road under the kart is damp or wet
            out.series[#out.series + 1] = {t = t, wet = wet_global, line = sec.wet[1], side = sec.wet[2], g_on = g_on, g_side = g_side, rain = w.rain_intensity, road = road, lw = line_word, sw = side_word,
                dry_on = tyres.scale(DRY_SET, scratch_on.gameplay), wet_on = tyres.scale(WET_SET, scratch_on.gameplay), dry_side = tyres.scale(DRY_SET, scratch_side.gameplay), wet_side = tyres.scale(WET_SET, scratch_side.gameplay)}
        end
    end
    out.jump = {on = jump_on, side = jump_side, wet = jump_wet, on_1s = jump_on_1s, side_1s = jump_side_1s}
    out.mismatch = {wet = mismatch_wet, dry = mismatch_dry, samples = hud_samples}
    out.first_rain, out.rain_end, out.max_rain, out.max_wet = first_rain, rain_end, max_rain, max_wet
    out.up_while_dry = up_while_dry
    out.keys = w.timeline.keyframes
    out.reach = reach
    out.scenario = w.timeline.scenario
    return out
end

-- seconds after `from` until `pick(row)` first holds (nil when never inside the series)
local function until_time(series, from, pick)
    for _, row in ipairs(series) do if row.t >= from and pick(row) then return row.t - from end end
end
local function describe_keys(keys) local o = {} for _, k in ipairs(keys) do o[#o + 1] = string.format("%.2f %s", k.progress, k.state) end return table.concat(o, " > ") end

-- WL-02 rain starts and dries: per track, scenario and seed: the events, the wetness of the sky's road and of the two bands, the grip on and beside the line, and the time to dry.
local function rain_and_dry()
    local cases = {{"machine_reign", "rain_front"}, {"machine_reign", "clearing_rain"}, {"iron_chorus", "light_shower"}, {"razorline_riot", "storm"}}
    if QUICK then cases = {{"machine_reign", "clearing_rain"}} end
    for _, c in ipairs(cases) do
        for _, seed in ipairs(QUICK and {5} or {5, 11}) do
            local r = run(c[1], {seed = seed, scenario = c[2], laps = 5}, 900)
            local ev = {}
            for _, e in ipairs(r.changes) do ev[#ev + 1] = string.format("%.0fs %s>%s", e.t, e.from, e.to) end
            local dry_line = r.rain_end and until_time(r.series, r.rain_end, function(row) return row.line < .12 end)
            local dry_side = r.rain_end and until_time(r.series, r.rain_end, function(row) return row.side < .12 end)
            local damp_line = r.rain_end and until_time(r.series, r.rain_end, function(row) return row.line < .25 end)
            local damp_side = r.rain_end and until_time(r.series, r.rain_end, function(row) return row.side < .25 end)
            local sky_dry = r.rain_end and until_time(r.series, r.rain_end, function(row) return row.wet < .12 end)
            print(string.format("WL WL-02 %s %s seed %d laps 5 (race %.0f s, lap %.1f s): keyframes [%s]; weather_change events %d {%s}; rain %s .. %s s (peak %s), sky wet peak %s",
                c[1], c[2], seed, r.race_seconds, r.lap_seconds, describe_keys(r.keys), #r.changes, table.concat(ev, ", "), r.first_rain and f(r.first_rain, 0) or "-", r.rain_end and f(r.rain_end, 0) or "-", f(r.max_rain, 2), f(r.max_wet, 2)))
            print(string.format("WL WL-02 %s %s seed %d drying after the rain ends: line damp<0.25 after %s s, side %s s; line <0.12 after %s s, side %s s; the sky's road (the HUD note) <0.12 after %s s (the race ends %s s after rain end)",
                c[1], c[2], seed, damp_line and f(damp_line, 0) or "not within 900 s tail", damp_side and f(damp_side, 0) or "not", dry_line and f(dry_line, 0) or "not", dry_side and f(dry_side, 0) or "not", sky_dry and f(sky_dry, 0) or "not",
                r.rain_end and f(r.race_seconds - r.rain_end, 0) or "-"))
            print(string.format("WL WL-02 %s %s seed %d continuity: largest grip step per tick on the line %s, beside %s; per second on the line %s, beside %s; largest sky wetness step per tick %s; band gets wetter while dry: %d ticks",
                c[1], c[2], seed, f(r.jump.on, 5), f(r.jump.side, 5), f(r.jump.on_1s, 4), f(r.jump.side_1s, 4), f(r.jump.wet, 5), r.up_while_dry))
            print(string.format("WL WL-02 %s %s seed %d display: %d one-second samples, the HUD names a wet road over a dry one %d times, says nothing over a damp or wet one %d times", c[1], c[2], seed, r.mismatch.samples, r.mismatch.wet, r.mismatch.dry))
        end
    end
end

-- WL-03 the sweep: every rain scenario of every rain track over several weather seeds, the whole race (no tail). The worst case of each measure, with where it is.
local function sweep()
    if QUICK then return end
    local rows = {}
    local worst = {events = {0}, min_gap = {1e9}, flips = {0}, short = {0}, step_on = {0}, step_side = {0}, sec_on = {0}, sec_side = {0}, wet_step = {0}, dry_up = {0}, mis_wet = {0}, mis_dry = {0}, late = {0}}
    local runs, total_events, overtaken = 0, 0, 0
    local function note(key, value, label, smaller)
        local cur = worst[key]
        if (smaller and value < cur[1]) or (not smaller and value > cur[1]) then worst[key] = {value, label} end
    end
    for _, id in ipairs({"iron_chorus", "razorline_riot", "cathedral_of_ash", "machine_reign"}) do
        local profile = profile_mod.for_track(id)
        for _, sc in ipairs({"light_shower", "unstable", "rain_front", "clearing_rain", "wet_day", "storm"}) do
            if profile_mod.can_run(profile, sc) then
                for _, seed in ipairs({1, 2, 3, 4, 5, 6}) do
                    local r = run(id, {seed = seed, scenario = sc, laps = 5}, 0)
                    local label = string.format("%s/%s/seed %d", id, sc, seed)
                    runs = runs + 1
                    total_events = total_events + #r.changes
                    note("events", #r.changes, label)
                    local gap = 1e9
                    for i, e in ipairs(r.changes) do if i > 1 then gap = math.min(gap, e.t - r.changes[i - 1].t) end end
                    if #r.changes > 1 then note("min_gap", gap, label, true) end
                    -- every keyframe moves the ladder one rung, so a race has exactly (keyframes - 1) events: more is a double event, fewer a keyframe overtaken before it showed
                    local excess = #r.changes - (#r.keys - 1)
                    note("flips", excess, label);note("short", excess, label, true)
                    note("step_on", r.jump.on, label);note("step_side", r.jump.side, label);note("sec_on", r.jump.on_1s, label);note("sec_side", r.jump.side_1s, label);note("wet_step", r.jump.wet, label)
                    note("dry_up", r.up_while_dry, label);note("mis_wet", r.mismatch.wet, label);note("mis_dry", r.mismatch.dry, label)
                    -- late: the longest time between a keyframe and the moment its state shows; overtaken: a keyframe whose state never showed because the next keyframe came first
                    for _, rr in ipairs(r.reach) do
                        if rr.lag then note("late", rr.lag, label .. " " .. rr.state) else overtaken = overtaken + 1 end
                    end
                end
            end
        end
    end
    local function line(key, unit, digits) local v = worst[key]; return string.format("%s %s %s", f(v[1], digits or 0), unit, v[2] or "-") end
    print(string.format("WL WL-03 sweep %d races (4 rain tracks x their rain scenarios x 6 weather seeds, 5 laps, headliner, race seed 731), %d weather_change events in all", runs, total_events))
    print(string.format("WL WL-03 events per race (most): %s; shortest gap between two events: %s; events beyond the keyframes (double events, most): %s; events short of the keyframes (fewest, negative = overtaken): %s", line("events", "events"), line("min_gap", "s"), line("flips", ""), line("short", "")))
    print(string.format("WL WL-03 largest grip step per tick: line %s, beside %s; per second: line %s, beside %s; sky wetness per tick %s", line("step_on", "", 5), line("step_side", "", 5), line("sec_on", "", 4), line("sec_side", "", 4), line("wet_step", "", 5)))
    print(string.format("WL WL-03 band wetter while it does not rain (ticks, most): %s; HUD names a wet road over a dry one (samples, most): %s; HUD silent over a damp or wet road (most): %s; state shows after its keyframe (longest): %s; keyframes overtaken by the next one before their state showed: %d",
        line("dry_up", ""), line("mis_wet", ""), line("mis_dry", ""), line("late", "s"), overtaken))
end

-- WL-04 the same kart on and beside the line, and the tyre set that fits: at fixed times after the rain ends. The strategy variable: which compound grips better where, and when each flips.
local function line_and_tyres()
    local cases = {{"machine_reign", "clearing_rain", 5}, {"iron_chorus", "light_shower", 5}}
    if QUICK then cases = {cases[1]} end
    for _, c in ipairs(cases) do
        local r = run(c[1], {seed = c[3], scenario = c[2], laps = 5}, 900)
        if r.rain_end then
            local row = {}
            for _, dt in ipairs({0, 30, 60, 120, 240, 480}) do
                local sample
                for _, x in ipairs(r.series) do if x.t >= r.rain_end + dt then sample = x; break end end
                if sample then
                    row[#row + 1] = string.format("+%ds: sky road %s, wet line %s side %s | grip line %s side %s | dry set line %s side %s, rain set line %s side %s", dt, f(sample.wet, 2), f(sample.line, 2), f(sample.side, 2), f(sample.g_on, 3), f(sample.g_side, 3),
                        f(sample.dry_on, 3), f(sample.dry_side, 3), f(sample.wet_on, 3), f(sample.wet_side, 3))
                end
            end
            print(string.format("WL WL-04 %s %s seed %d after the rain ends (t = %s s), same kart: %s", c[1], c[2], c[3], f(r.rain_end, 0), table.concat(row, " || ")))
            local flip_line = until_time(r.series, r.rain_end, function(x) return x.dry_on >= x.wet_on end)
            local flip_side = until_time(r.series, r.rain_end, function(x) return x.dry_side >= x.wet_side end)
            print(string.format("WL WL-04 %s %s seed %d the dry set grips as well as the rain set again: on the line after %s s, beside it after %s s (the sky's road note after the rain ends: %s)", c[1], c[2], c[3],
                flip_line and f(flip_line, 0) or "never within the tail", flip_side and f(flip_side, 0) or "never within the tail", (function() local x = until_time(r.series, r.rain_end, function(y) return y.road == "" end); return x and (f(x, 0) .. " s until it says nothing") or "still wet" end)()))
        end
    end
    -- the two sets over the wetness of the road (the table is the gameplay table of the weather module at that wetness, no rain falling)
    local row, cross = {}, nil
    for i = 0, 10 do
        local x = i / 10
        local w = {road_wetness = x, snow_amount = 0, snow_packed = 0, rain_intensity = 0, snow_intensity = 0, gameplay = gameplay.new()}
        gameplay.update(w)
        local d, wt, sn = tyres.scale(tyres.new("dry"), w.gameplay), tyres.scale(tyres.new("wet"), w.gameplay), tyres.scale(tyres.new("snow"), w.gameplay)
        if not cross and wt > d then cross = x end
        row[#row + 1] = string.format("%.1f: road %s dry %s rain %s frost %s", x, f(w.gameplay.grip, 3), f(d, 3), f(wt, 3), f(sn, 3))
    end
    print("WL WL-04 compound grip over road wetness (new sets, no rain falling): " .. table.concat(row, " | ") .. string.format("; the rain set first beats the dry set at wetness %s", cross and f(cross, 1) or "never"))
end

-- WL-05 restart and pit stop: the same race options give the same weather (a restart builds the same timeline and the same start road), and a stop does not touch it.
local function restart_and_stop()
    local a = run("machine_reign", {seed = 5, scenario = "rain_front", laps = 3}, 0)
    local b = run("machine_reign", {seed = 5, scenario = "rain_front", laps = 3}, 0)
    local same, diff = true, 0
    for i, x in ipairs(a.series) do
        local y = b.series[i]
        if not y or x.wet ~= y.wet or x.line ~= y.line or x.side ~= y.side or x.g_on ~= y.g_on then same = false; diff = diff + 1 end
    end
    print(string.format("WL WL-05 restart: the same options twice (machine_reign rain_front seed 5, 3 laps): %d one-second samples, %d differ; keyframes equal %s; start road %s / %s", #a.series, diff,
        tostring(describe_keys(a.keys) == describe_keys(b.keys)), f(a.series[1].wet, 3), f(b.series[1].wet, 3)))
    local c = run("machine_reign", {seed = 6, scenario = "rain_front", laps = 3}, 0)
    print(string.format("WL WL-05 restart: another weather seed gives another weather: keyframes [%s] against [%s]", describe_keys(c.keys), describe_keys(a.keys)))
    local source = {}
    for _, name in ipairs({"manager", "service", "advisor", "damage", "tyres"}) do
        local path = "game/core/pit/" .. name .. ".lua"
        local fh = io.open(path, "rb")
        if fh then local text = fh:read("*a"); fh:close(); source[#source + 1] = string.format("%s:%s", name, tostring(text:find("session.weather%s*=") ~= nil or text:find("weather.step", 1, true) ~= nil)) end
    end
    print("WL WL-05 pit modules that assign session.weather or step it (must all be false): " .. table.concat(source, " "))
    if QUICK then return end
    -- a whole field race in rain with the AI's own strategy: the stops, the weather events and the weather table around them
    local field = require "tests.weather_field"
    local entry = catalog.track("razorline_riot")
    local world = overlay.apply(catalog.world(entry.world_id).config, entry.overlay)
    local fitted, changes, same_table, monotone, last_progress, types_before, types_after, surface_same = {}, {}, true, true, 0, nil, nil, true
    local first_w, first_z
    local result = field.run({world = world, track = entry.runtime, difficulty = "legendary_set", seed = 731, laps = 11, max_seconds = 11 * 220, telemetry = false, weather = {seed = 99, scenario = "rain_front"}, on_tick = function(session, tick)
        if tick == 1 then
            first_w, first_z = session.weather, session.surface
            types_before = {}
            for i, p in ipairs(session.participants or {}) do types_before[i] = p.type end
            events.on(session.bus, "tyres_fitted", function(d) fitted[#fitted + 1] = string.format("%.0fs #%s %s (sky %s, road %.2f)", session.race.elapsed, tostring(d.driver_id), tostring(d.compound), session.weather.current_state, session.weather.road_wetness) end)
            events.on(session.bus, "weather_change", function(d) changes[#changes + 1] = string.format("%.0fs %s>%s", session.race.elapsed, d.from, d.to) end)
        end
        if session.weather ~= first_w or session.surface ~= first_z then same_table = false end
        if session.weather.race_progress < last_progress then monotone = false end
        last_progress = session.weather.race_progress
        types_after = {}
        for i, p in ipairs(session.participants or {}) do types_after[i] = p.type end
    end})
    print(string.format("WL WL-05 field race razorline_riot rain_front (weather seed 99, 12 AI, legendary_set, 11 laps, race seed 731, finished %s): weather_change events %d {%s}; tyre services %d {%s}; weather and surface tables the same objects throughout %s; race progress never backwards %s; participant kinds unchanged %s",
        tostring(result.finished), #changes, table.concat(changes, ", "), #fitted, table.concat(fitted, ", "), tostring(same_table), tostring(monotone), tostring(table.concat(types_before, ",") == table.concat(types_after, ","))))
end

-- WL-06 the weather does not touch the input: no weather module reads or assigns a device, a controller, a participant or a player slot; the one listener on the bus is the banner.
local function input_isolation()
    local names = {"atmosphere", "debug", "gameplay", "ladder", "lines", "manager", "profile", "puddles", "response", "rng", "scenario", "shelter", "surface", "timeline"}
    local hits = {}
    for _, name in ipairs(names) do
        local fh = assert(io.open("game/core/weather/" .. name .. ".lua", "rb"))
        local text = fh:read("*a"); fh:close()
        text = text:gsub("%-%-[^\n]*", "")                                           -- comments are not code
        for _, token in ipairs({"input", "device", "gamepad", "keyboard", "participant", "player_slot", "controller"}) do
            if text:find(token, 1, true) then hits[#hits + 1] = name .. ":" .. token end
        end
    end
    print("WL WL-06 weather modules that mention input, device, gamepad, keyboard, participant, player_slot or controller: " .. (#hits == 0 and "none" or table.concat(hits, " ")))
    local session = session_for("machine_reign", {seed = 5, scenario = "rain_front", laps = 3})
    local before = {}
    for i, p in ipairs(session.participants or {}) do before[i] = p.type .. ":" .. tostring(p.player_slot) end
    local w = session.weather
    for tick = 1, 60 * 400 do weather.step(w, DT, math.min(1, tick / (400 * 60))) end
    local after = {}
    for i, p in ipairs(session.participants or {}) do after[i] = p.type .. ":" .. tostring(p.player_slot) end
    print(string.format("WL WL-06 400 s of weather with %d state changes: participants %d, input kinds before %s, after %s: %s", #w.timeline.keyframes - 1, #before, table.concat(before, ","), table.concat(after, ","), tostring(table.concat(before, ",") == table.concat(after, ","))))
end

local function detail()
    local r = run(ARGS[2], {seed = tonumber(ARGS[4]), scenario = ARGS[3], laps = 5}, 0)
    print("WL DETAIL keyframes " .. describe_keys(r.keys))
    for _, e in ipairs(r.changes) do print(string.format("WL DETAIL event %.1f s progress %.3f %s > %s", e.t, e.progress, e.from, e.to)) end
    for _, rr in ipairs(r.reach) do print(string.format("WL DETAIL keyframe %s at %.0f s shows after %s", rr.state, rr.kt, rr.lag and (f(rr.lag, 0) .. " s") or "never (overtaken)")) end
    for _, x in ipairs(r.series) do
        if x.road ~= "" and x.lw == "DRY" and x.sw == "DRY" then print(string.format("WL DETAIL mismatch t %.0f sky wet %.3f line %.3f side %.3f HUD '%s' words %s/%s", x.t, x.wet, x.line, x.side, x.road, x.lw, x.sw)) end
    end
end
if DETAIL then detail() return end

inventory()
rain_and_dry()
sweep()
line_and_tyres()
restart_and_stop()
input_isolation()
