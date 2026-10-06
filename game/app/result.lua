-- Copy immutable finish values before a race collection is unloaded.
local M={}
function M.snapshot(session,launch,profile)
    if profile and session.scoring then return require("game.core.results.complete").result(session,launch,profile) end
    local driver=session.race.drivers[1]
    if not driver.finished then return nil end
    return {world_id=launch.world_id,track_id=launch.track_id,driver_id=launch.driver_id,kart_id=launch.kart_id,
        position=driver.position,total_time=driver.finish_time,best_lap=driver.best_lap}
end
return M
