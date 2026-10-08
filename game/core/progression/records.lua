local ratings=require "game.content.foundation.results".ratings
local tracks=require "game.content.foundation.tracks"
local M={}
-- A stored best_rating written before the tiers were renamed (when they reused the difficulty names) keeps its order
-- through legacy_id.
local function rating_index(id)
    for i,r in ipairs(ratings) do if r.id==id or r.legacy_id==id then return i end end
    return 0
end
-- Lap and race times belong to the lap they were driven on. A track that was rebuilt declares its layout revision
-- (`record_layout` in foundation/tracks.json); a record carries the revision its times were set on, and times from another
-- revision are not comparable (a 40 s lap on the old, shorter circuit can never be beaten on the new one). Everything else
-- (rating, Riff Score, finishing place) stays valid. Tracks without a declared revision are never touched.
function M.layout(track_id) return (tracks[track_id] or {}).record_layout end
local function current(record,layout) return layout==nil or record.layout==layout end
-- The personal-best times that still count on this track: best_total, best_lap.
function M.times(record,track_id)
    record=record or {}
    if not current(record,M.layout(track_id)) then return nil,nil end
    return record.best_total,record.best_lap
end
-- Stale times are parked in `legacy_times` (one slot, newest revision wins) instead of being deleted.
local function retire(record,layout)
    if current(record,layout) then return end
    if record.best_total or record.best_lap then
        record.legacy_times={best_total=record.best_total,best_lap=record.best_lap,layout=record.layout or 0}
    end
    record.best_total,record.best_lap=nil,nil
end
local function update(record,r,layout)
    retire(record,layout);record.layout=layout or record.layout
    record.best_total=math.min(record.best_total or math.huge,r.total_time)
    if r.best_lap then record.best_lap=math.min(record.best_lap or math.huge,r.best_lap) end
    record.best_riff=math.max(record.best_riff or 0,r.riff_score)
    if rating_index(r.rating)>rating_index(record.best_rating) then record.best_rating=r.rating end
    -- Best finishing place at this difficulty; lets the Garage show real progress toward "win on X" rewards.
    if type(r.player_position)=="number" and r.player_position>0 then record.best_position=math.min(record.best_position or math.huge,r.player_position) end
end
function M.apply(profile,r)
    local t=profile.records[r.track_id] or {overall={},difficulties={}}
    local layout=M.layout(r.track_id)
    t.overall=t.overall or {};t.difficulties=t.difficulties or {}
    t.difficulties[r.difficulty]=t.difficulties[r.difficulty] or {}
    update(t.overall,r,layout);update(t.difficulties[r.difficulty],r,layout);profile.records[r.track_id]=t
end
return M
