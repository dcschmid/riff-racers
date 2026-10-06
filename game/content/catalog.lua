-- Content lookup only: no screen or track-specific branches.
local data=require "game.content.registry"
local M={worlds=data.worlds,tracks=data.tracks}
function M.world(id)
    for _,w in ipairs(M.worlds) do if w.id==id then return w end end
end
function M.track(id)
    for _,t in ipairs(M.tracks) do if t.id==id then return t end end
end
function M.for_world(id)
    local tracks={}
    for _,t in ipairs(M.tracks) do if t.world_id==id then tracks[#tracks+1]=t end end
    return tracks
end
-- Ordered track ids of one world: the unlock chain of the campaign.
function M.track_ids(world_id)
    local ids={}
    for _,t in ipairs(M.for_world(world_id)) do ids[#ids+1]=t.id end
    return ids
end
return M
