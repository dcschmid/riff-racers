local ratings=require "game.content.foundation.results".ratings
local M={}
-- A stored best_rating written before the tiers were renamed (when they reused the difficulty names) keeps its order
-- through legacy_id.
local function rating_index(id)
    for i,r in ipairs(ratings) do if r.id==id or r.legacy_id==id then return i end end
    return 0
end
local function update(record,r)
    record.best_total=math.min(record.best_total or math.huge,r.total_time)
    if r.best_lap then record.best_lap=math.min(record.best_lap or math.huge,r.best_lap) end
    record.best_riff=math.max(record.best_riff or 0,r.riff_score)
    if rating_index(r.rating)>rating_index(record.best_rating) then record.best_rating=r.rating end
    -- Best finishing place at this difficulty; lets the Garage show real progress toward "win on X" rewards.
    if type(r.player_position)=="number" and r.player_position>0 then record.best_position=math.min(record.best_position or math.huge,r.player_position) end
end
function M.apply(profile,r)
    local t=profile.records[r.track_id] or {overall={},difficulties={}}
    t.overall=t.overall or {};t.difficulties=t.difficulties or {}
    t.difficulties[r.difficulty]=t.difficulties[r.difficulty] or {}
    update(t.overall,r);update(t.difficulties[r.difficulty],r);profile.records[r.track_id]=t
end
return M
