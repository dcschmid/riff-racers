-- Where a stop would drop a racer back into the race: an ESTIMATE from the real gaps, the real lane loss and the real
-- order, never a stored number. It is used by the AI's strategy model and by the HUD's assistant, so the player and
-- the twelve drivers read the same arithmetic.
--   gap_j      seconds the racer j is ahead of the asker right now ((progress_j - progress_me) / gates per lap * lap time)
--   loss       seconds a stop costs: the measured lane loss of this race once someone has stopped, the track's authored
--              estimate (pitstop.json tactics.pit_loss) before that
--   rejoin     1 + the racers that would still be ahead once the asker has lost `loss` seconds. A racer that is in the
--              lane or has already asked is counted with the time it still has to lose
local data=require "game.content.foundation.pitstop"
local T=data.tactics
local M={}
local function median(list)
    if #list==0 then return nil end
    table.sort(list)
    return list[math.floor((#list+1)/2)]
end
-- The pace of the field in seconds per lap: the median of every driver's latest lap, the track's authored pace before a lap exists.
function M.lap_time(session)
    local laps={}
    for _,d in ipairs(session.race.drivers) do
        local n=d.lap_times and #d.lap_times or 0
        if n>0 then laps[#laps+1]=d.lap_times[n] end
    end
    local value=median(laps)
    if value and value>20 then return value end
    local weather=require "game.core.weather.manager"
    return weather.lap_seconds(session.track)
end
-- The seconds one stop costs in this race right now.
function M.loss(session)
    local stats=session.pit_stats
    if stats and stats.loss then return stats.loss end
    return T.pit_loss[session.track.id] or T.pit_loss_default
end
-- Learns the loss from a finished stop: the time on the lane minus the time the same distance takes at racing pace.
function M.learn(session,lane_seconds,lane_length)
    local stats=session.pit_stats
    if not stats then stats={};session.pit_stats=stats end
    if not session.track.length then return end
    local pace=session.track.length/M.lap_time(session)
    local measured=lane_seconds-lane_length/math.max(1,pace)
    if measured<3 or measured>90 then return end              -- a stop that was cut short or stalled says nothing about the lane
    local base=stats.loss or T.pit_loss[session.track.id] or T.pit_loss_default
    stats.loss=base+(measured-base)*T.pit_loss_learn
    stats.stops=(stats.stops or 0)+1
end
local DONE={PIT_RELEASE=.15,PIT_EXIT=.1,PIT_MERGE=0}
-- The time a racer in the lane still has to lose (1 = all of the stop, 0 = none).
local function owed(kart)
    local p=kart.pit
    if not p or p.state=="RACING" then return 0 end
    if p.state=="PIT_SERVICING" then return math.max(.15,1-(p.service or 0)*.85) end
    if DONE[p.state] then return DONE[p.state] end
    return 1
end
-- Seconds each other racer is ahead of `id` (negative: behind), by the gate-count progress of the race.
function M.gaps(session,id,out)
    out=out or {}
    local race=session.race
    local per_lap=#race.track.checkpoints
    local lap_time=M.lap_time(session)
    local me=race.drivers[id].progress or 0
    local loss=M.loss(session)
    for j,d in ipairs(race.drivers) do
        if j~=id then
            local gap=((d.progress or 0)-me)/per_lap*lap_time
            gap=gap-loss*owed(session.karts[j])
            out[j]=gap
        else out[j]=nil end
    end
    return out
end
-- The estimate: {place, lo, hi, loss, traffic} for a stop that starts now. `lo`/`hi` bracket the place with a loss that is
-- 15 % short / long (the lane is not exactly the same every time), so the HUD can show a range instead of a promise.
function M.estimate(session,id)
    local gaps=M.gaps(session,id,session.rejoin_gaps)
    session.rejoin_gaps=gaps
    local loss=M.loss(session)
    local place,lo,hi,traffic=1,1,1,0
    for j,gap in pairs(gaps) do
        local d=session.race.drivers[j]
        local ahead=gap+loss>0 or d.finished
        if ahead then place=place+1 end
        if gap+loss*.85>0 or d.finished then lo=lo+1 end
        if gap+loss*1.15>0 or d.finished then hi=hi+1 end
        if math.abs(gap+loss)<T.traffic_window then traffic=traffic+1 end
    end
    return {place=place,lo=math.min(lo,hi),hi=math.max(lo,hi),loss=loss,traffic=traffic}
end
-- The racers directly ahead and behind (seconds, by the gap table), skipping those in the lane or finished.
function M.neighbours(session,id,gaps)
    local ahead,behind
    for j,gap in pairs(gaps) do
        local d=session.race.drivers[j]
        local kart=session.karts[j]
        if not d.finished and (not kart.pit or kart.pit.state=="RACING") then
            if gap>=0 and (not ahead or gap<ahead.gap) then ahead={id=j,gap=gap} end
            if gap<0 and (not behind or gap>behind.gap) then behind={id=j,gap=-gap} end
        end
    end
    return ahead,behind
end
return M
