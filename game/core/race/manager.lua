local query = require "game.core.track.query"
local pitlane = require "game.core.track.pitlane"
local free_spot = require "game.core.race.free_spot"
local M = {}
function M.new(track, count)
    local race = {track=track, phase="ready", countdown=3, elapsed=0, paused=false,
        drivers={}, finish_order={}}
    for i=1,count do
        race.drivers[i] = {id=i, laps=0, next_gate=2, last_gate=1,
            passed=0, position=i, finished=false, finish_time=nil,lap_start=0,best_lap=nil,lap_times={},sector_times={},gate_times={[0]=0},sector_start=0}
    end
    return race
end
-- The grid can wait (UI sprint 2, package 07 follow-up): race.hold is the seconds left before the countdown starts by itself, race.hold_total the whole wait
-- (nil = no wait, the old behaviour). The shell sets it for a race in which the person at the controls has a weather call to make (pit/choice.lua hold_seconds);
-- a start key (M.release) ends the wait at once, and a paused race does not count it down. The countdown, GO and the race clock are not touched.
function M.start(race,force)
    if race.phase ~= "ready" then return false end
    if race.intro and not race.intro.finished then return false end
    if race.hold and not force then return false end
    race.hold,race.hold_total=nil,nil
    race.phase = "countdown"
    return true
end
-- Ends the wait on the grid now (a start key or a click on START RACE); false when the race is not waiting.
function M.release(race)
    if race.phase~="ready" or not race.hold then return false end
    return M.start(race,true)
end
function M.skip_intro(race)
    if race.phase~="ready" or not race.intro or race.intro.finished then return false end
    require("game.core.race.intro").finish(race.intro,true)
    M.start(race)
    return true
end
function M.step(race, dt)
    if race.paused then return end
    if race.phase=="ready" and race.intro and race.intro.active then
        if not require("game.core.race.intro").step(race.intro,dt) then return end
        if not race.hold then M.start(race);return end      -- the opening is over and nothing waits: the countdown starts, as it always did
    end
    if race.phase=="ready" and race.hold then
        race.hold = race.hold-dt
        if race.hold <= 0 then M.start(race,true) end
        return
    end
    if race.phase == "countdown" then
        race.countdown = race.countdown-dt
        if race.countdown <= 0 then race.countdown=0;race.phase = "racing";race.go_serial=1 end
    elseif race.phase == "racing" then race.step_dt=dt;race.elapsed = race.elapsed+dt end
end
function M.progress(race, id, ax, az, bx, bz, y)
    local d = race.drivers[id]
    if race.phase ~= "racing" or d.finished then return end
    local gates = race.track.checkpoints
    local gate = gates[d.next_gate]
    local crossed,fraction=query.crossed(gate,ax,az,bx,bz,y)
    if not crossed then return end
    local crossing_time=race.elapsed-(race.step_dt or 0)*(1-fraction)
    d.last_gate, d.passed = d.next_gate, d.passed+1
    d.gate_times[d.passed]=crossing_time
    d.sector_times[d.passed]=crossing_time-d.sector_start;d.sector_start=crossing_time
    if d.next_gate == 1 then
        local lap_time=crossing_time-d.lap_start
        d.best_lap=math.min(d.best_lap or math.huge,lap_time)
        d.lap_times[#d.lap_times+1]=lap_time
        d.lap_start=crossing_time
        d.laps = d.laps+1
        if d.laps >= race.track.laps then
            d.finished, d.finish_time = true, crossing_time
            race.finish_order[#race.finish_order+1] = id
            -- Several karts can cross in one fixed tick; compare the actual segment
            -- fractions before publishing results at the end of that tick.
            table.sort(race.finish_order,function(a,b)
                local ta,tb=race.drivers[a].finish_time,race.drivers[b].finish_time
                return ta<tb or ta==tb and a<b
            end)
            for place,entrant in ipairs(race.finish_order) do race.drivers[entrant].position=place end
        end
    end
    d.next_gate = d.next_gate % #gates+1
    local all_finished = true
    for _, driver in ipairs(race.drivers) do if not driver.finished then all_finished = false end end
    if all_finished then race.phase = "finished" end
end
function M.rank(race, karts,route_states)
    local order, scores = race.order or {}, race.scores or {}
    race.order,race.scores=order,scores
    for i,d in ipairs(race.drivers) do
        order[i] = i
        local last = race.track.points[race.track.checkpoints[d.last_gate].node]
        local nextp = race.track.points[race.track.checkpoints[d.next_gate].node]
        local kart=karts[i]
        local node, along = query.nearest_local(race.track,kart.x,kart.z,kart.y,kart.track_node)
        d.node = node
        local distance = race.track.points[node].distance+race.track.points[node].length*along
        distance=require("game.core.track.routes").distance(race.track,karts[i],route_states and route_states[i]) or distance
        local point=race.track.points[node]
        kart.track_node,kart.track_distance,kart.track_yaw=node,distance,point.yaw
        kart.track_lateral=(kart.x-point.x-point.dx*along)*math.cos(point.yaw)-(kart.z-point.z-point.dz*along)*math.sin(point.yaw)
        local span = (nextp.distance-last.distance) % race.track.length
        local traveled = (distance-last.distance) % race.track.length
        -- Only interpolate inside the validated interval; shortcuts cannot add gates.
        d.valid_progress=span>0 and traveled<=span
        scores[i] = d.passed + (d.valid_progress and traveled/span or 0)
        d.progress=scores[i]
    end
    table.sort(order,function(a,b)
        local da, db = race.drivers[a],race.drivers[b]
        if da.finished ~= db.finished then return da.finished end
        if da.finished then return da.position < db.position end
        if scores[a] == scores[b] then
            if da.passed==0 and db.passed==0 then return (da.grid_slot or a)<(db.grid_slot or b) end
            return da.position < db.position
        end
        return scores[a] > scores[b]
    end)
    for place,id in ipairs(order) do race.drivers[id].position=place end
end
-- Recovery picks the latest authored respawn point at or behind the kart inside the
-- validated gate interval, so long laps never send a driver far backwards. Gate state is
-- untouched: recovery never grants checkpoint credit. With `karts` (the field) a taken spot is left for a free one beside it (race/free_spot.lua).
-- `route_distance` (a kart on an active shortcut: the road distance its running-order score counts, track/routes.lua distance) caps the point at
-- that distance when it lies inside the interval, so a respawn off a shortcut never moves it further along than its score (Sprint 6 I01-T05).
local ROAD_LANES, PIT_LANES = {0,-2.1,2.1,-4.5,4.5}, {0,-2.1,2.1}      -- metres right of the middle; the pit lane is narrower
local function node_at(track, distance)
    local found = 1
    for i, point in ipairs(track.points) do if point.distance <= distance then found = i else break end end
    return found
end
function M.recovery_spawn(race, id, kart, karts, route_distance)
    local d = race.drivers[id]
    local track = race.track
    -- A racer in the pit lane returns to a pit respawn of its gate interval, never to the racing line. Where the lane shares its footprint with the
    -- racing road (the mouth and the merge) a racer on the racing asphalt is still a racing-line racer.
    if kart and track.pitlane then
        local node, _, distance = query.nearest(track, kart.x, kart.z, kart.y)
        if distance > (track.points[node].width or track.width) / 2 then
            local usual = math.max(-2.4,math.min(2.4,(id-3)*0.6))
            if pitlane.recovery(track, d, kart, usual) then
                return free_spot.pick(race,karts,id,function(lane) return pitlane.recovery(track,d,kart,lane) end,usual,PIT_LANES)
            end
        end
    end
    local count = #track.points
    local gate_node = track.checkpoints[d.last_gate].node
    local node = gate_node
    if kart and track.respawns then
        local limit = track.checkpoints[d.next_gate].node
        local function offset(n) return (n-gate_node) % count end
        local span = offset(limit)
        local here = offset((query.nearest(track,kart.x,kart.z,kart.y)))
        if route_distance then
            local counted = offset(node_at(track, route_distance % track.length))
            if counted < span and counted < here then here = counted end        -- only ever further back, and only a score inside the interval
        end
        if here > span then
            -- Outside the interval: behind the last gate resets to it, ahead snaps to the last point.
            here = (count-here) < (here-span) and 0 or span-1
        end
        local best = -1
        for _, point in ipairs(track.respawns) do
            local o = offset(point.node)
            if o <= here and o < span and o > best then best, node = o, point.node end
        end
    end
    return free_spot.pick(race,karts,id,function(lane) return query.spawn(track,node,lane) end,math.max(-2.4,math.min(2.4,(id-3)*0.6)),ROAD_LANES)
end
return M
