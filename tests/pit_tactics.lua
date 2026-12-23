-- Sprint 5 S5-18: undercut, overcut and the traffic after the pit exit. Constructed starting situations on the twelve-driver fixture of tests/strategy.lua (no engine, no
-- race): the decisions of game/core/pit/strategy.lua are compared with the arithmetic they must follow, and the lane loss the strategy believes is held against the loss
-- the lane really costs (tools/validation/pit_tactics_probe.lua `loss`: 12.8 to 16.0 s on the five tracks, mean 14.3 s). Nothing here writes to a kart or tunes the AI.
local weather = require "game.core.weather.manager"
local tyres = require "game.core.pit.tyres"
local strategy = require "game.core.pit.strategy"
local rejoin = require "game.core.pit.rejoin"
local manager = require "game.core.pit.manager"
local data = require "game.content.foundation.pitstop"
local T = data.tactics
local count = 0
local function check(ok, message) count = count + 1; assert(ok, message) end

local GATES = 8
local function field(over)
    over = over or {}
    local laps = over.laps or 9
    local s = {track = {id = over.track or "iron_chorus", laps = laps, length = 3600, checkpoints = {}}, seed = over.seed or 5, clock = {time = 100}, weather = over.weather or weather.disabled(),
        pit = {busy = {}, anchors = {bays = {{}, {}, {}, {}, {}, {}}}}, pit_log = {}, race = {drivers = {}, track = nil}, karts = {}, ai = {}, entries = {}, participants = {}}
    for g = 1, GATES do s.track.checkpoints[g] = {} end
    s.race.track = s.track
    local lap = over.lap or 3
    for i = 1, 12 do
        local progress = (lap * GATES + (over.fraction or .3)) - (i - 1) * (over.spacing or .08) * GATES
        s.race.drivers[i] = {laps = lap, progress = progress, position = i, finished = false, lap_times = {88}}
        s.karts[i] = {tyres = tyres.new("dry"), pit = {state = "RACING"}}
        s.karts[i].tyres.condition = over.condition or .8
        s.ai[i] = {resolved = {weather = {rain_skill = .5, snow_skill = .5}}, key = i}
        s.entries[i] = {driver = "driver" .. i}
        s.participants[i] = {type = "ai"}
    end
    return s
end
local pers = {risk = .5, patience = .3, stubborn = .3, composure = .5}
local function decide(s, id, who) return strategy.evaluate(s, id or 6, s.karts[id or 6], s.ai[id or 6], who or pers) end

-- 1. the lane loss the strategy believes is the loss the lane costs (visit time minus the same distance at racing pace). Measured again on 2026-12-23 with the pit lanes of that day
--    (`pit_tactics_probe.lua loss`, three stops each at race seeds 731 and 735): Iron 16.4 to 17.5 s, Razorline 20.8 to 22.8, Cathedral 21.4 to 22.5, Machine Reign 17.4 to 18.6,
--    Frostfire 17.6 to 18.5. The values of Sprint 5 S5-18 (14 to 15 s) were 3 to 7 s too low by then; the estimates before that (24 to 30 s) were too high.
for track, measured in pairs({iron_chorus = 17.0, razorline_riot = 21.4, cathedral_of_ash = 22.0, machine_reign = 18.0, frostfire_run = 18.2}) do
    check(T.pit_loss[track] and math.abs(T.pit_loss[track] - measured) <= 1, track .. ": the authored loss is within 1 s of the measured one: " .. tostring(T.pit_loss[track]))
    check(T.pit_loss[track] >= 16 and T.pit_loss[track] <= 23, track .. ": inside the band the five lanes measured")
end
check(T.pit_loss_default >= 16 and T.pit_loss_default <= 23, "a track without an authored value starts inside the measured band")
local s = field()
local believed = rejoin.loss(s)
for _ = 1, 3 do rejoin.learn(s, 14.1 + 208 / (3600 / 88), 208) end         -- three real stops: lane seconds of a 208 m lane at the pace of an 88 s lap
check(math.abs(rejoin.loss(s) - 14.1) < math.abs(believed - 14.1) + 1e-9 and math.abs(rejoin.loss(s) - 14.1) < 1, "three measured stops pull the belief onto the lane")

-- 2. two ways can make sense: an early stop on a worn set with many laps left, a long stint on usable rubber with few laps left. The worn-out condition below which a stop pays
--    is higher early (a fresh set has the whole race to earn the stop) than late (the old set carries to the flag).
local function threshold(lap, laps)
    for c = 100, 5, -1 do                                         -- the first (highest) condition at which a stop pays
        local f = field({lap = lap, laps = laps, condition = c / 100})
        local d = decide(f)
        if d and d.pit then return c / 100 end
    end
end
local early, late = threshold(2, 11), threshold(8, 11)
check(early and early > 0, "with nine laps to go a worn set stops")
check(late == nil or late < early, "with three laps to go the same set stays out longer: pays below " .. tostring(late) .. " against " .. tostring(early))
local usable = decide(field({lap = 7, laps = 9, condition = .45}))
check(usable and not usable.pit, "a usable old set two laps from the flag stays out (long stint)")
local worn = decide(field({lap = 3, laps = 9, condition = .2}))
check(worn and worn.pit and worn.reason == "TYRES", "a worn set with five laps to go stops early: " .. tostring(worn and worn.reason))
check(worn.advantage > worn.margin and usable.advantage < usable.margin, "the advantage is the decision: it passes the margin early, not late")

-- 3. the exit is a factor of its own: the same stop costs the seconds of every car it rejoins among. Same tyres, same lap; only the field around the rejoin point differs.
local occupied, free = field({lap = 4, condition = .5, spacing = .02}), field({lap = 4, condition = .5, spacing = .25})
-- the leader's stop rejoins 14 s back: among the pack of a close field, alone behind a stretched one
local dense, open = decide(occupied, 1), decide(free, 1)
local ed, eo = rejoin.estimate(occupied, 1), rejoin.estimate(free, 1)
check(ed.traffic > eo.traffic, "a close pack puts cars around the rejoin point: " .. ed.traffic .. " against " .. eo.traffic)
check(math.abs((dense.cost - open.cost) - (ed.traffic - eo.traffic) * T.traffic_cost) < 1e-6, "the whole difference of the two stops is the traffic: " .. (dense.cost - open.cost))
check(dense.advantage < open.advantage, "an occupied exit makes the stop worth less than a free one")
check(math.abs(dense.stay - open.stay) < 1e-9, "staying out is the same in both: the traffic is counted once, on the stop")

-- 4. overcut and undercut. A rival ahead that is already in the lane has paid its stop: the driver behind keeps track position by staying out (the racer's own advantage falls),
--    a worn rival ahead on the road makes the undercut worth more. The explicit overcut branch of strategy.evaluate never fires (see 11-open-issues O-72): the neighbour finder
--    hands it only racers on the road; the effect that exists is the rival's owed time inside rejoin.gaps.
local road_rival = field({lap = 4, condition = .45, spacing = .02})
local lane_rival = field({lap = 4, condition = .45, spacing = .02})
lane_rival.karts[5].pit = {state = "PIT_SERVICING", service = .3}
local a, b = decide(road_rival), decide(lane_rival)
check(b.advantage < a.advantage, "a rival ahead in the bay makes the stop worth less: " .. b.advantage .. " against " .. a.advantage)
local ahead = rejoin.neighbours(lane_rival, 6, rejoin.gaps(lane_rival, 6))
check(ahead and ahead.id ~= 5, "the racer in the lane is not a neighbour on the road (it is inside the gap table instead)")
local old_rival = field({lap = 4, condition = .6, spacing = .01})
old_rival.karts[5].tyres.condition = .15
local new_rival = field({lap = 4, condition = .6, spacing = .01})
new_rival.karts[5].tyres.condition = .6
check(decide(old_rival).advantage > decide(new_rival).advantage, "a worn rival just ahead makes the undercut pay")
check(decide(old_rival).reason == "UNDERCUT" or decide(old_rival).pit == false, "the reason names the undercut when it decides")
-- the gap the undercut needs: a rival far ahead cannot be undercut
local far_old, far_new = field({lap = 4, condition = .6, spacing = .5}), field({lap = 4, condition = .6, spacing = .5})
far_old.karts[5].tyres.condition = .15
check(math.abs(decide(far_old).advantage - decide(far_new).advantage) < 1e-9, "a worn rival too far ahead (over " .. T.undercut_gap .. " s) changes nothing: the undercut needs the gap")

-- 5. a weather jump during a stint: the road under a dry set turns wet. The stop for rain gets cheaper by the believed rubber on the road, the stay out dearer; the choice is the
--    believed weather (a driver that sees full rain and trusts it picks wet when the believed rest of the race is wet).
local rain
for seed = 1, 400 do
    local w = weather.new("iron_chorus", {seed = seed, laps = 9})
    local truth = 0
    for _, key in ipairs(w.timeline.keyframes) do if key.progress > .1 and key.progress < .3 and w.rungs[key.rung].state.wet_cap >= .85 then truth = 1 end end
    if truth == 1 and w.rungs[w.timeline.keyframes[1].rung].state.wet_cap < .2 then rain = w; break end
end
check(rain, "a seed that dries first and rains later exists")
local jump = field({weather = rain, seed = 1, lap = 1, condition = .9})
rain.race_progress = .1
local before = decide(jump, 4, {risk = 1, patience = .1, stubborn = .3})
jump.karts[4].road_gameplay = {dry = false, term = 1}                    -- the road under the dry set is wet now
local after = decide(jump, 4, {risk = 1, patience = .1, stubborn = .3})
check(after.stay > before.stay, "a wet road makes the dry set dearer to keep: " .. before.stay .. " to " .. after.stay)
check(after.advantage > before.advantage, "and the stop worth more: " .. before.advantage .. " to " .. after.advantage)

-- 6. no time is made by switching state: the share of the stop a racer in the lane still owes only falls, from the whole stop in the queue to nothing at the merge
local owed_order = {"PIT_APPROACH", "PIT_WAITING", "PIT_SERVICING", "PIT_RELEASE", "PIT_EXIT", "PIT_MERGE", "RACING"}
local last = math.huge
for _, state in ipairs(owed_order) do
    local f = field({lap = 4, spacing = .1})
    f.karts[5].pit = {state = state, service = state == "PIT_SERVICING" and .5 or nil}
    local g = rejoin.gaps(f, 6)[5]
    local base = ((f.race.drivers[5].progress - f.race.drivers[6].progress) / GATES) * rejoin.lap_time(f)
    local owes = (base - g) / rejoin.loss(f)
    check(owes >= -1e-9 and owes <= 1 + 1e-9, state .. ": a racer owes between none and all of the stop: " .. owes)
    check(owes <= last + 1e-9, state .. ": the debt only falls along the lane: " .. owes .. " after " .. last)
    last = owes
end
check(last == 0 or math.abs(last) < 1e-9, "back on the road nothing is owed")
check(rejoin.loss(field()) > 0, "a stop always costs time")

-- 7. the decision is explainable: the stop's record carries the numbers of the plan that asked for it, for the AI only
local logged = field({lap = 3, condition = .2})
local ai = logged.ai[6]
ai.pit = true; ai.pit_reason = "TYRES"
ai.pit_plan = {pit = true, reason = "TYRES", advantage = 7.5, margin = 2, stay = 20, cost = 12.5, loss = 14}
logged.participants[6] = {type = "ai"}
logged.pit_log = {}
logged.pit.anchors = logged.pit.anchors
local p = {}
manager.open_log(logged, 6, logged.karts[6], p)
local e = logged.pit_log[1]
check(e.reason == "TYRES" and e.plan_advantage == 7.5 and e.plan_margin == 2 and e.plan_stay == 20 and e.plan_cost == 12.5 and e.plan_loss == 14, "the record names the cause and the numbers of the decision")
check(e.plan_stay - e.plan_cost == e.plan_advantage + 0 or math.abs((e.plan_stay - e.plan_cost) - e.plan_advantage) < 1e-9, "advantage = what staying out costs minus what the stop costs")
logged.participants[6] = {type = "human"}
logged.pit_log = {}
manager.open_log(logged, 6, logged.karts[6], {})
check(logged.pit_log[1].plan_advantage == nil and logged.pit_log[1].reason == "PLAYER", "a human's stop carries no AI plan")

print(string.format("PIT TACTICS PASS: %d assertions", count))
