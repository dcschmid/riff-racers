-- Sprint 5 S5-07: grip, tyres and surfaces of the shared kart controller. Pure Lua, no engine, no random numbers, flat ground, fixed 60 Hz step. Not part of validate
-- (tests/grip_surfaces.lua is the gate). Run (byte-identical on one build):
--   python3 tools/validation/run_lua.py tools/validation/grip_probe.lua            starter kart
-- It drives game/core/kart/controller.lua with the multipliers the way game/main/runtime.lua sets them for EVERY kart (zones, weather gameplay table, tyre set), and the road bands
-- of game/core/weather/lines.lua on the five real tracks. It says nothing about the engine, the visuals or the sound. Units: s, m, m/s, m/s^2.
-- Output lines start with GP (one scene each, key=value pairs).
math.atan2 = math.atan2 or function(y, x) return math.atan(y, x) end
hash = hash or function(v) return v end
local controller = require "game.core.kart.controller"
local tuning = require "game.core.kart.tuning"
local definitions = require "game.core.racers.definitions"
local catalog = require "game.content.catalog"
local weather = require "game.core.weather.gameplay"
local tyres = require "game.core.pit.tyres"
local lines = require "game.core.weather.lines"
local shelter = require "game.core.weather.shelter"
local DT = 1 / 60
local world = catalog.world("metal").config
local profile = definitions.profile({driver = "mika_blaze", kart = "hard_rock_kart"}, tuning, world.handling)
local T, H = profile.tuning, profile.handling
local function f(v, n) return string.format("%." .. (n or 3) .. "f", v) end
local function forward_of(k) return k.vx * math.sin(k.yaw) + k.vz * math.cos(k.yaw) end
local function lateral_of(k) return k.vx * math.cos(k.yaw) - k.vz * math.sin(k.yaw) end
local function wrap(a) while a > math.pi do a = a - 2 * math.pi end while a < -math.pi do a = a + 2 * math.pi end return a end

-- A road: the weather state numbers the gameplay table is computed from (wet, snow, packed, rain intensity).
local function road(spec)
    spec = spec or {}
    local w = {road_wetness = spec.wet or 0, snow_amount = spec.snow or 0, snow_packed = spec.packed or 0, rain_intensity = spec.rain or 0, snow_intensity = spec.snowing or 0,
        wet_cap = 0, snow_cap = 0, cloud_amount = .8, gameplay = weather.new()}
    weather.update(w)
    return w.gameplay
end
local ROADS = {
    {"dry", {}}, {"damp 0.25", {wet = .25}}, {"wet 0.50", {wet = .5}}, {"wet 0.85", {wet = .85}}, {"rain 1.0 + wet 1.0", {wet = 1, rain = 1}},
    {"loose snow 0.30", {snow = .3}}, {"loose snow 0.75", {snow = .75}}, {"packed snow 0.75", {snow = .75, packed = 1}}, {"slush 0.75/0.65", {snow = .75, wet = .65}}, {"heavy snow 1.0", {snow = 1}},
}

-- The multipliers of one kart this tick, in the order of game/main/runtime.lua: zones (here: an optional frost zone), weather table, tyre set, damage.
local function sim(spec)
    spec = spec or {}
    local s = {k = controller.new({x = 0, y = 0.28, z = 0, yaw = 0}), t = 0, g = spec.road or road(), set = nil, offroad = spec.offroad, zone = spec.zone}
    if spec.tyre then s.set = tyres.new(spec.tyre.compound or "dry"); s.set.condition = spec.tyre.condition; s.set.damage = spec.tyre.damage or 0 end
    s.env = {surface = function() return s.offroad and "offroad" or "road" end, ground = function() return 0, 0 end}
    function s.multipliers()
        local k = s.k
        k.grip_scale, k.yaw_scale, k.charge_scale = nil, nil, nil
        if s.zone then k.grip_scale, k.yaw_scale = s.zone.grip, s.zone.steer end
        weather.apply(k, s.g)
        k.tyre_brake = nil
        if s.set then
            k.grip_scale = (k.grip_scale or 1) * tyres.scale(s.set, s.g)
            local fast, traction, stopping = tyres.pace(s.set, s.g)
            if fast < 1 then k.speed_scale, k.traction_scale = (k.speed_scale or 1) * fast, (k.traction_scale or 1) * traction end
            k.tyre_brake = stopping
            local slide, steer = tyres.damage_scales(s.set)
            if slide < 1 then k.slide_scale, k.yaw_scale = (k.slide_scale or 1) * slide, (k.yaw_scale or 1) * steer end
        end
    end
    function s.step(inp)
        s.multipliers()
        local i = {steer = 0, throttle = 0, brake = 0, drift = false, jump = false}
        for key, v in pairs(inp) do i[key] = v end
        controller.step(s.k, i, T, H, s.env, DT, function() end)
        s.t = s.t + DT
    end
    function s.speed(v) s.k.vx, s.k.vz, s.k.speed = 0, v, v end
    return s
end

-- GP-01 the grip table of every road state (the numbers the kart gets) and what a set does on it.
local function table_of_roads()
    for _, r in ipairs(ROADS) do
        local g = road(r[2])
        print(string.format("GP GP-01 road=%q grip=%s slide=%s exit=%s brake=%s traction=%s steer=%s speed=%s lat_limit=%s snow_share=%s", r[1], f(g.grip), f(g.slide), f(g.exit), f(g.brake), f(g.traction), f(g.steer), f(g.speed), g.lat_limit and f(g.lat_limit, 2) or "none", f(g.snow_share or 0, 2)))
    end
    print(string.format("GP GP-01 offroad top_speed_factor=%s (controller: maximum_speed x off_road_multiplier; the grip is not changed, only the cap)", f(T.off_road_multiplier, 2)))
    for _, id in ipairs(catalog.track_ids and {} or {}) do end
    for _, item in ipairs(catalog.tracks) do
        local ok, track = pcall(require, item.runtime_module)
        local zones = ok and track.grip_zones or nil
        local text = {}
        for _, z in ipairs(zones or {}) do text[#text + 1] = string.format("%s(grip=%s,steer=%s,charge=%s,nodes=%s..%s)", tostring(z.id), f(z.grip or 1, 2), f(z.steer or 1, 2), f(z.charge or 1, 2), tostring(z.from), tostring(z.to)) end
        print(string.format("GP GP-01 track=%s grip_zones=%s", item.id, #text > 0 and table.concat(text, " ") or "none"))
    end
    for _, c in ipairs({"dry", "wet", "snow"}) do
        for _, r in ipairs({{"dry", {}}, {"wet 0.85", {wet = .85}}, {"snow 0.75", {snow = .75}}}) do
            local g = road(r[2])
            local out = {}
            for _, cond in ipairs({1, .7, .5, .3, 0}) do
                local set = tyres.new(c); set.condition = cond
                out[#out + 1] = f(cond, 1) .. ":" .. f(tyres.scale(set, g), 3)
            end
            print(string.format("GP GP-01 tyre compound=%s road=%q grip_scale by condition %s", c, r[1], table.concat(out, " ")))
        end
    end
end

-- GP-02 a held corner (cruise control at 18 m/s with steer 0.6, and at 24 m/s with full lock, 4 s): path radius, lateral acceleration, speed and slip, per road and tyre set. Steady state over the last second.
local function corner(spec, steer, cruise)
    steer, cruise = steer or .6, cruise or 18
    local s = sim(spec); s.speed(cruise)
    local head0, t0
    local turned, speed_sum, n, slip_max = 0, 0, 0, 0
    for i = 1, 240 do
        local err = cruise - forward_of(s.k)
        s.step({steer = steer, throttle = math.max(0, math.min(1, err * .6)), brake = math.max(0, math.min(1, -err * .6))})
        if i > 180 then
            local h = math.atan2(s.k.vx, s.k.vz)
            if head0 then turned = turned + math.abs(wrap(h - head0)) end
            head0 = h
            speed_sum = speed_sum + s.k.speed; n = n + 1
            slip_max = math.max(slip_max, math.abs(wrap(math.atan2(s.k.vx, s.k.vz) - s.k.yaw)))
        end
    end
    local rate = turned / (n * DT)
    local v = speed_sum / n
    return v / math.max(rate, 1e-6), v * rate, v, slip_max * 180 / math.pi
end
local function corners()
    local sets = {{"none", nil}, {"fresh dry", {compound = "dry", condition = 1}}, {"half dry", {compound = "dry", condition = .5}}, {"spent dry", {compound = "dry", condition = 0}},
        {"fresh wet", {compound = "wet", condition = 1}}, {"fresh snow", {compound = "snow", condition = 1}}}
    for _, demand in ipairs({{"mid", .6, 18}, {"full", 1.0, 24}}) do
        for _, r in ipairs(ROADS) do
            for _, ty in ipairs(sets) do
                local radius, lat, v, slip = corner({road = road(r[2]), tyre = ty[2]}, demand[2], demand[3])
                print(string.format("GP GP-02 corner=%s(steer %.1f at %d m/s) road=%q tyre=%q radius=%s lat_accel=%s speed=%s slip_deg=%s", demand[1], demand[2], demand[3], r[1], ty[1], f(radius, 2), f(lat, 2), f(v, 2), f(slip, 2)))
            end
        end
        local radius, lat, v, slip = corner({zone = {grip = .6, steer = .9}}, demand[2], demand[3])
        print(string.format("GP GP-02 corner=%s(steer %.1f at %d m/s) road=\"dry + zone(grip .6, steer .9)\" tyre=\"none\" radius=%s lat_accel=%s speed=%s slip_deg=%s", demand[1], demand[2], demand[3], f(radius, 2), f(lat, 2), f(v, 2), f(slip, 2)))
    end
end

-- GP-03 continuity: the largest change of a multiplier for one small step of its input (0.005), over the whole range. A step in the numbers is a jump in the feel.
local function sweeps()
    local fields = {"grip", "slide", "exit", "brake", "traction", "steer", "speed", "lat_limit"}
    local function sweep(name, make)
        local worst, at = {}, {}
        local prev
        for i = 0, 200 do
            local g = make(i / 200)
            if prev then
                for _, key in ipairs(fields) do
                    local a, b = prev[key], g[key]
                    if a and b then local d = math.abs(b - a); if d > (worst[key] or 0) then worst[key], at[key] = d, i / 200 end end
                end
            end
            prev = {}
            for _, key in ipairs(fields) do prev[key] = g[key] end
        end
        local out = {}
        for _, key in ipairs(fields) do out[#out + 1] = string.format("%s=%s@%s", key, f(worst[key] or 0, 4), f(at[key] or 0, 3)) end
        print(string.format("GP GP-03 sweep=%s max_step_per_0.005 %s", name, table.concat(out, " ")))
    end
    sweep("wet 0..1", function(x) return road({wet = x}) end)
    sweep("wet 0..1 + rain 1", function(x) return road({wet = x, rain = 1}) end)
    sweep("rain intensity 0..1 on dry", function(x) return road({rain = x}) end)
    sweep("snow 0..1", function(x) return road({snow = x}) end)
    sweep("snow .75 packed 0..1", function(x) return road({snow = .75, packed = x}) end)
    sweep("snow .75 wet 0..1 (slush)", function(x) return road({snow = .75, wet = x}) end)
    sweep("snowing 0..1 on dry", function(x) return road({snowing = x}) end)
    local worst_scale, worst_pace_s, worst_pace_t, worst_pace_b, prev = 0, 0, 0, 0, nil
    for _, c in ipairs({"dry", "wet", "snow"}) do
        for _, r in ipairs({{}, {wet = .85}, {snow = .75}}) do
            local g = road(r)
            prev = nil
            for i = 0, 200 do
                local set = tyres.new(c); set.condition = 1 - i / 200
                local sc = tyres.scale(set, g)
                local fast, trac, brk = tyres.pace(set, g)
                if prev then
                    worst_scale = math.max(worst_scale, math.abs(sc - prev[1]))
                    worst_pace_s = math.max(worst_pace_s, math.abs(fast - prev[2]))
                    worst_pace_t = math.max(worst_pace_t, math.abs(trac - prev[3]))
                    worst_pace_b = math.max(worst_pace_b, math.abs(brk - prev[4]))
                end
                prev = {sc, fast, trac, brk}
            end
        end
    end
    print(string.format("GP GP-03 sweep=tyre condition 1..0 (3 compounds x 3 roads) max_step_per_0.005 grip_scale=%s pace_speed=%s pace_traction=%s pace_brake=%s", f(worst_scale, 4), f(worst_pace_s, 4), f(worst_pace_t, 4), f(worst_pace_b, 4)))
    local worst_fit, at_w, at_s = 0
    for _, c in ipairs({"dry", "wet", "snow"}) do
        for iw = 0, 100 do for is = 0, 100 do
            if iw < 100 then local d = math.abs(tyres.fit(c, (iw + 1) / 100, is / 100) - tyres.fit(c, iw / 100, is / 100)); if d > worst_fit then worst_fit, at_w, at_s = d, iw / 100, is / 100 end end
            if is < 100 then local d = math.abs(tyres.fit(c, iw / 100, (is + 1) / 100) - tyres.fit(c, iw / 100, is / 100)); if d > worst_fit then worst_fit, at_w, at_s = d, iw / 100, is / 100 end end
        end end
    end
    print(string.format("GP GP-03 sweep=compound fit over wet x snow (0.01 grid) max_step=%s at wet=%s snow=%s", f(worst_fit, 4), f(at_w, 2), f(at_s, 2)))
end

-- GP-04 instant switches of the road under a cruising, cornering kart (the worst case of a change of state: the real ones are gradual): per-tick change of the speed,
-- the yaw rate and the lateral velocity, the largest move of the position against speed x dt (a teleport would show), and the time the lateral velocity needs to settle.
local function switches()
    local function scene(label, from, to, tyre)
        local s = sim({road = from, tyre = tyre}); s.speed(20)
        local prev_speed, prev_rate, prev_lat
        local worst = {speed = 0, rate = 0, lat = 0, move = 0}
        local settle
        local px, pz
        for i = 1, 60 * 5 do
            if i == 90 then s.g = to end
            local yaw0 = s.k.yaw
            local err = 20 - forward_of(s.k)
            s.step({steer = .5, throttle = math.max(0, math.min(1, err * .6)), brake = math.max(0, math.min(1, -err * .6))})
            local rate = wrap(s.k.yaw - yaw0) / DT
            local lat = lateral_of(s.k)
            if px then worst.move = math.max(worst.move, math.abs(math.sqrt((s.k.x - px) ^ 2 + (s.k.z - pz) ^ 2) - s.k.speed * DT)) end
            px, pz = s.k.x, s.k.z
            if i > 90 then
                worst.speed = math.max(worst.speed, math.abs(s.k.speed - prev_speed) / DT)
                worst.rate = math.max(worst.rate, math.abs(rate - prev_rate) / DT)
                worst.lat = math.max(worst.lat, math.abs(lat - prev_lat) / DT)
            end
            prev_speed, prev_rate, prev_lat = s.k.speed, rate, lat
        end
        print(string.format("GP GP-04 switch %s at_90_ticks max_accel=%s m/s^2 max_yaw_rate_change=%s rad/s^2 max_lateral_accel=%s m/s^2 position_error_vs_speed_dt=%s m", label, f(worst.speed, 2), f(worst.rate, 2), f(worst.lat, 2), f(worst.move, 6)))
    end
    scene("dry->wet 0.85", road(), road({wet = .85}))
    scene("wet 0.85->dry", road({wet = .85}), road())
    scene("dry->heavy rain", road(), road({wet = 1, rain = 1}))
    scene("dry->packed snow", road(), road({snow = .75, packed = 1}))
    scene("loose snow->slush", road({snow = .75}), road({snow = .75, wet = .65}))
    scene("dry->wet, fresh dry set", road(), road({wet = .85}), {compound = "dry", condition = 1})
    scene("dry->wet, spent dry set", road(), road({wet = .85}), {compound = "dry", condition = 0})
    -- the switch to the grass: the cap falls to the off-road multiplier and the kart eases down to it
    local s = sim(); s.speed(24)
    local trace = {}
    for i = 1, 60 do
        if i == 10 then s.offroad = true end
        s.step({throttle = 1})
        if i >= 9 and i <= 40 and i % 5 == 0 then trace[#trace + 1] = f(forward_of(s.k), 2) end
    end
    print(string.format("GP GP-04 road->offroad at 24 m/s with full throttle: speed every 5 ticks from tick 10: %s (cap %s m/s; the ease-down is the braking force, %s m/s^2)", table.concat(trace, " "), f(T.maximum_speed * T.off_road_multiplier, 2), f(T.braking_force, 1)))
    s = sim(); s.speed(24); s.offroad = true
    for _ = 1, 30 do s.step({throttle = 1, steer = 1}) end
    local o = sim(); o.speed(24)
    for _ = 1, 30 do o.step({throttle = 1, steer = 1}) end
    print(string.format("GP GP-04 offroad cornering: yaw after 0.5 s at steer 1: road %s deg, off road %s deg (the grip and the steering are the road's; off the road the drift is not available)", f(o.k.yaw * 180 / math.pi, 2), f(s.k.yaw * 180 / math.pi, 2)))
end

-- GP-05 the road bands on the five real tracks: rain for 60 s, then dry, evolved by lines.lua exactly as in a race (the shelter boxes of the world data), the grip a kart would get along the
-- racing line every 0.5 m. The largest change of the grip between two neighbouring positions, where it is, and what it would mean per tick at 25 m/s.
local function bands()
    for _, item in ipairs(catalog.tracks) do
        local ok, track = pcall(require, item.runtime_module)
        if ok then
            require("game.core.track.query").prepare(track)
            local roofs = shelter.build(item.id)
            local cold = item.id == "frostfire_run"
            for _, phase in ipairs({{"rain", cold and "snow" or "rain"}, {"drying", "dry"}}) do
                local w = {enabled = true, profile = {ladder = cold and "snow" or "rain"}, road_wetness = 0, snow_amount = 0, snow_packed = 0, rain_intensity = 0, snow_intensity = 0, wet_cap = 0, snow_cap = 0,
                    cloud_amount = .3, warm = 0, gameplay = weather.new()}
                local z = lines.build(track, w, roofs)
                -- 3 minutes of steady precipitation, then the sky clears and the road dries for 3 minutes
                local function run(seconds, rain, snow)
                    w.rain_intensity, w.snow_intensity = rain, snow
                    w.wet_cap, w.snow_cap = rain > 0 and .85 or 0, snow > 0 and .8 or 0
                    for _ = 1, seconds * 60 do lines.step(z, w, DT) end
                end
                if cold then run(180, 0, 1) else run(180, 1, 0) end
                if phase[1] == "drying" then
                    run(180, 0, 0)
                end
                local scratch = lines.scratch()
                local worst, at = 0, 0
                local grips = {}
                local length = track.length
                for d = 0, length - 0.5, 0.5 do
                    local node = lines.node_at(track, d)
                    local kart = {track_node = node, track_distance = d, track_lateral = 0, grounded = true, speed = 25}
                    local g = lines.gameplay(z, w, track, kart, scratch).grip
                    grips[#grips + 1] = g
                end
                local lo, hi = 1, 0
                for i = 2, #grips do
                    local d = math.abs(grips[i] - grips[i - 1])
                    if d > worst then worst, at = d, (i - 1) * .5 end
                    lo, hi = math.min(lo, grips[i]), math.max(hi, grips[i])
                end
                -- the lateral step across the edge of the line at a fixed place
                local node = lines.node_at(track, 100)
                local lat_worst, prev = 0, nil
                for l = -6, 6, .05 do
                    local g = lines.gameplay(z, w, track, {track_node = node, track_distance = 100, track_lateral = l, grounded = true, speed = 25}, lines.scratch()).grip
                    if prev then lat_worst = math.max(lat_worst, math.abs(g - prev)) end
                    prev = g
                end
                print(string.format("GP GP-05 track=%s phase=%s sections=%d section_length=%s grip_range=%s..%s max_step_along_line_per_0.5m=%s at_distance=%s (per tick at 25 m/s, 0.42 m: same step) max_step_across_per_0.05m=%s",
                    item.id, phase[1], z.count, f(length / z.count, 1), f(lo, 3), f(hi, 3), f(worst, 4), f(at, 1), f(lat_worst, 4)))
            end
        end
    end
end

-- GP-06 missing data: the controller and the weather and tyre helpers with no table, no tyre set, an unknown compound.
local function defaults()
    local s = sim(); s.g = weather.new(); s.speed(20)
    local rate
    for _ = 1, 30 do s.step({steer = .5, throttle = 1}) end
    local d = sim({road = road()}); d.speed(20)
    for _ = 1, 30 do d.step({steer = .5, throttle = 1}) end
    print(string.format("GP GP-06 default table (weather.new) equals the dry road: yaw %s vs %s", f(s.k.yaw, 9), f(d.k.yaw, 9)))
    print(string.format("GP GP-06 tyres.scale(set, nil)=%s tyres.fit(unknown compound, 0, 0)=%s tyres.road(nil)=%s,%s", f(tyres.scale(tyres.new("dry"), nil), 3), f(tyres.fit("nonsense", 0, 0), 3), tostring(select(1, tyres.road(nil))), tostring(select(2, tyres.road(nil)))))
    local k = controller.new({x = 0, z = 0, yaw = 0}); k.vz, k.speed = 20, 20
    k.grip_scale, k.yaw_scale, k.slide_scale, k.brake_scale = nil, nil, nil, nil
    controller.step(k, {steer = .5, throttle = 1, brake = 0, drift = false, jump = false}, T, H, {surface = function() return "road" end, ground = function() return 0, 0 end}, DT, function() end)
    print(string.format("GP GP-06 a kart with no multiplier slot set: speed %s (the controller reads an absent slot as 1)", f(k.speed, 3)))
end

table_of_roads()
corners()
sweeps()
switches()
bands()
defaults()
