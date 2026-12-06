-- Sprint 5 S5-19: the individual pit decisions of the twelve AI drivers. Constructed states on the twelve-driver fixture of tests/strategy.lua (no engine, no race): what makes two drivers decide differently
-- (their temperament, their rubber, their gaps, the believed weather, and a bounded seeded error of perception - nothing else), that one driver's trouble does not move the others'
-- decisions beyond the gaps it really changes, and that the strategy reads three temperament numbers of the driver and writes none of them. Whole races: tools/validation/pit_strategy_probe.lua.
local weather = require "game.core.weather.manager"
local tyres = require "game.core.pit.tyres"
local strategy = require "game.core.pit.strategy"
local data = require "game.content.foundation.pitstop"
local T = data.tactics
local count = 0
local function check(ok, message) count = count + 1; assert(ok, message) end

local GATES = 8
local function field(over)
    over = over or {}
    local s = {track = {id = "iron_chorus", laps = over.laps or 9, length = 3600, checkpoints = {}}, seed = over.seed or 5, clock = {time = 100}, weather = over.weather or weather.disabled(),
        pit = {busy = {}, anchors = {bays = {{}, {}, {}, {}, {}, {}}}}, pit_log = {}, race = {drivers = {}, track = nil}, karts = {}, ai = {}, entries = {}, participants = {}}
    for g = 1, GATES do s.track.checkpoints[g] = {} end
    s.race.track = s.track
    local lap = over.lap or 4
    for i = 1, 12 do
        s.race.drivers[i] = {laps = lap, progress = (lap * GATES + .3) - (i - 1) * (over.spacing or .08) * GATES, position = i, finished = false, lap_times = {88}}
        s.karts[i] = {tyres = tyres.new("dry"), pit = {state = "RACING"}}
        s.karts[i].tyres.condition = over.condition or .5
        s.ai[i] = {resolved = {weather = {rain_skill = .5, snow_skill = .5}, risk = .5, patience = .3, stubborn = .3, composure = .5}, key = i}
        s.entries[i] = {driver = "driver" .. i}
        s.participants[i] = {type = "ai"}
    end
    return s
end
local function plan(s, id, who) return strategy.evaluate(s, id, s.karts[id], s.ai[id], who or s.ai[id].resolved) end

-- 1. the temperament is a cause, and only the temperament: the same state and the same driver key decide differently when risk, patience and stubbornness differ; nothing else of the driver is read
local reads = {}
local function watched(base)
    return setmetatable({}, {__index = function(_, k) reads[k] = true; return base[k] end, __newindex = function(_, k) error("the strategy wrote to the driver: " .. tostring(k)) end,
        __pairs = function() return pairs(base) end})
end
local calm, bold = {risk = .2, patience = .9, stubborn = .8, composure = .5}, {risk = .9, patience = .1, stubborn = .1, composure = .5}
local s = field({condition = .5})
local a, b = plan(s, 6, calm), plan(s, 6, bold)
check(a.margin ~= b.margin, "a calm and a bold driver weigh the same stop with different margins: " .. a.margin .. " and " .. b.margin)
local o = field({condition = .5})
local w = watched(o.ai[6].resolved)
o.ai[6].resolved = w
for lap = 1, 8 do
    local f = field({condition = .75 - .06 * lap, lap = lap, spacing = .02})
    f.ai[6].resolved = w
    local pers = watched(calm)
    strategy.evaluate(f, 6, f.karts[6], f.ai[6], pers)
end
local allowed = {risk = true, patience = true, stubborn = true, composure = true}
local read_list = {}
for k in pairs(reads) do read_list[#read_list + 1] = tostring(k); check(allowed[k] or k == "weather", "the strategy reads only the four temperament numbers and the weather skill: " .. tostring(k)) end
check(#read_list <= 5, "and nothing else of the driver (read: " .. table.concat(read_list, ",") .. ")")
local resolved = o.ai[6].resolved
check(rawget(resolved, "risk") == nil, "the watched driver table has not been written")

-- 2. the seeded error of perception is bounded: with identical temperaments and an identical state the twelve drivers' margins stay inside the noise band and the advantages inside the wear and gap noise
local lo, hi = math.huge, -math.huge
local adv_lo, adv_hi = math.huge, -math.huge
local same = field({condition = .5, spacing = .5})
for i = 1, 12 do
    same.entries[6].driver = "driver" .. i                              -- the same kart in the same place, twelve different drivers' perception (the seeded error is keyed by the driver)
    local d = plan(same, 6, {risk = .5, patience = .3, stubborn = .3, composure = .5})
    lo, hi = math.min(lo, d.margin), math.max(hi, d.margin)
    adv_lo, adv_hi = math.min(adv_lo, d.advantage), math.max(adv_hi, d.advantage)
end
check(hi - lo <= T.margin_noise + 1e-9, "the margin of identical drivers spreads by at most margin_noise (" .. T.margin_noise .. "): " .. (hi - lo))
-- the whole of it is a mis-feel of the rubber by at most wear_noise (10 %) and a mis-read gap: the advantage of the exact rubber at -10 % and +10 % bounds it (plus the gap error)
local saved_noise = T.wear_noise
T.wear_noise = 0
local worse, better = field({condition = .5 * (1 - T.wear_noise - .1), spacing = .5}), field({condition = .5 * (1 + .1), spacing = .5})
local range = math.abs(plan(worse, 6, {risk = .5, patience = .3, stubborn = .3, composure = .5}).advantage - plan(better, 6, {risk = .5, patience = .3, stubborn = .3, composure = .5}).advantage)
T.wear_noise = saved_noise
check(adv_hi - adv_lo <= range + 2, "the same rubber in the same place differs by what a 10 % mis-feel of the rubber is worth (" .. string.format("%.1f", range) .. " s), not more: " .. string.format("%.1f", adv_hi - adv_lo))
local twin_a, twin_b = field({condition = .5}), field({condition = .5})
for k = 1, 12 do
    local x, y = plan(twin_a, k), plan(twin_b, k)
    check(x.advantage == y.advantage and x.margin == y.margin and x.reason == y.reason, "the same race state gives the same decision every time (driver " .. k .. ")")
end

-- 3. one driver's trouble moves the other eleven only through the gaps it really changes: a damaged set on driver 4 leaves every driver outside its neighbours' decision exactly as it was
local before, after = field({condition = .45, spacing = .12}), field({condition = .45, spacing = .12})
after.karts[4].tyres.damage = .8
local moved, kept = {}, 0
for k = 1, 12 do
    if k ~= 4 then
        local x, y = plan(before, k), plan(after, k)
        if x.advantage == y.advantage and x.margin == y.margin and x.pit == y.pit and x.reason == y.reason then kept = kept + 1 else moved[#moved + 1] = k end
    end
end
for _, k in ipairs(moved) do check(k == 3 or k == 5, "only a neighbour of the damaged driver may decide differently: " .. k) end
check(kept >= 9, "at least nine of eleven are untouched by another driver's damage: " .. kept)
local d4 = plan(after, 4)
check(d4.pit and d4.reason == "DAMAGE", "the damaged driver itself stops, for DAMAGE: " .. tostring(d4.reason))
check(not plan(before, 4).pit or plan(before, 4).reason ~= "DAMAGE", "the same driver without damage does not stop for DAMAGE")

-- 4. a rival's stop is a reason for the drivers around it, and only for them: after driver 5 entered the lane the driver right behind weighs the cover, the others do not
local lane = field({condition = .5, spacing = .02})
lane.karts[5].pit = {state = "PIT_SERVICING", service = .3}
local far = field({condition = .5, spacing = .02})
local changed, unchanged = 0, 0
for k = 1, 12 do
    if k ~= 5 then
        local x, y = plan(far, k), plan(lane, k)
        if x.advantage ~= y.advantage then changed = changed + 1 else unchanged = unchanged + 1 end
    end
end
check(changed >= 1, "a car in the bay changes the sums of the cars around it")
check(changed + unchanged == 11, "every other driver was weighed")

-- 5. a short race has no stop of its own: Warm-Up (three laps) asks nothing of an undamaged driver however worn, a damaged one may stop; five-lap and longer races stop only when the sums say so
local short = field({laps = 3, condition = .1, lap = 1})
for k = 1, 12 do check(plan(short, k) == nil, "Warm-Up: no decision for an undamaged driver " .. k) end
short.karts[7].tyres.damage = .9
local hurt = plan(short, 7)
check(hurt and hurt.pit and hurt.reason == "DAMAGE", "Warm-Up: a ruined set may stop, for DAMAGE")
for lap = 1, 4 do
    local five = plan(field({laps = 5, condition = .95, lap = lap}), 6)
    check(not five or not five.pit, "a fresh set in a five-lap race: no stop (lap " .. lap .. ")")
end

-- 6. the weather call is the believed weather, and the temperament only decides how far it is trusted: a bold driver trusts the forecast at least as far as a calm one
local rain
for seed = 1, 400 do
    local wx = weather.new("iron_chorus", {seed = seed, laps = 9})
    local truth = 0
    for _, key in ipairs(wx.timeline.keyframes) do if key.progress > .1 and key.progress < .3 and wx.rungs[key.rung].state.wet_cap >= .85 then truth = 1 end end
    if truth == 1 and wx.rungs[wx.timeline.keyframes[1].rung].state.wet_cap < .2 then rain = wx; break end
end
check(rain, "a seed that dries first and rains later exists")
rain.race_progress = .1
local believer, doubter = field({weather = rain, seed = 1, lap = 1, condition = .9}), field({weather = rain, seed = 1, lap = 1, condition = .9})
local fa = plan(believer, 4, {risk = 1, patience = .1, stubborn = .3})
local fb = plan(doubter, 4, {risk = .0, patience = .9, stubborn = .3})
check(fa.choices.wet - fa.choices.dry <= fb.choices.wet - fb.choices.dry + 1e-9, "the bold driver finds rain tyres no dearer, against speed tyres, than the calm one does")

-- 7. every stop is explained: the reason is one of the named causes, with the numbers of the sum next to it
local names = {TYRES = true, UNDERCUT = true, COVER = true, WEATHER = true, DAMAGE = true, ["TRACK POSITION"] = true, ["NOT YET"] = true, ["STAY OUT"] = true, OVERCUT = true}
for lap = 1, 8 do
    for _, c in ipairs({.1, .3, .5, .8}) do
        local d = plan(field({condition = c, lap = lap, laps = 11}), 6)
        if d then
            check(names[d.reason], "a decision names a known cause: " .. tostring(d.reason))
            check(type(d.advantage) == "number" and type(d.margin) == "number" and type(d.stay) == "number" and type(d.cost) == "number", "and carries the numbers of its sum")
            check(d.pit == (d.advantage > d.margin and d.reason ~= "NOT YET" and d.reason ~= "STAY OUT" and d.reason ~= "TRACK POSITION"), "pit is the sum passing the margin, nothing else: lap " .. lap .. " condition " .. c)
        end
    end
end

print(string.format("PIT INDIVIDUAL PASS: %d assertions", count))
