local config=require "game.content.foundation.results"
local tracks=require "game.content.foundation.tracks"
local M={}
function M.evaluate(result)
    local t=tracks[result.track_id] or {};local pace=0
    if result.best_lap and t.pace_target then pace=math.floor(math.max(0,math.min(1,t.pace_target/result.best_lap))*(t.pace_points or 0)) end
    local score=result.race_score+pace;local rating=config.ratings[1]
    for _,r in ipairs(config.ratings) do if score>=r.threshold then rating=r end end
    return rating.id,rating.name,score
end
return M
