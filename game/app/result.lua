-- Copy immutable finish values before a race collection is unloaded.
local M={}
-- The falling-out the player had with one other racer in this race, for the results screen (UI sprint 2, package 12). It is a read of the live rivalry record
-- (session.rivalry.pairs: every directed pair that ever fell out, with its peak 0..100; docs/rivalry.md) and nothing else: no rule changes, and it is shown only,
-- never saved (the committed result, the profile and the championship rows do not carry it). Only a pair that reached the "rival" level counts, in either
-- direction (the player held the grudge, or the other racer did); the strongest one wins, ties go to more incidents, then to the lower grid index.
-- Returns {driver_id,peak,incidents} or nil.
function M.rival(session,player)
    local record=session and session.rivalry
    if not record or not record.pairs then return nil end
    local floor=require("game.content.foundation.rivalry").levels[2]
    local by_other={}
    for _,pair in pairs(record.pairs) do
        local other=pair.holder==player and pair.target or pair.target==player and pair.holder
        if other and pair.peak>=floor then
            local row=by_other[other] or {index=other,peak=0,incidents=0}
            by_other[other]=row
            row.peak=math.max(row.peak,pair.peak);row.incidents=row.incidents+pair.incidents
        end
    end
    local best
    for _,row in pairs(by_other) do
        if not best or row.peak>best.peak or row.peak==best.peak and (row.incidents>best.incidents or row.incidents==best.incidents and row.index<best.index) then best=row end
    end
    local entry=best and session.entries and session.entries[best.index]
    return entry and {driver_id=entry.driver,peak=best.peak,incidents=best.incidents} or nil
end
function M.snapshot(session,launch,profile)
    if profile and session.scoring then
        local r=require("game.core.results.complete").result(session,launch,profile)
        if r and r.mode~="coop" then r.rival=M.rival(session,1) end
        return r
    end
    local driver=session.race.drivers[1]
    if not driver.finished then return nil end
    return {world_id=launch.world_id,track_id=launch.track_id,driver_id=launch.driver_id,kart_id=launch.kart_id,
        position=driver.position,total_time=driver.finish_time,best_lap=driver.best_lap}
end
return M
