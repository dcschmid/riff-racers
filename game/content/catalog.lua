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
-- Presentation lookup only: missing optional showcases fall back without changing the selected world.
function M.showcase(index)
    local function available(w)
        return w and type(w.proxy)=="string" and w.proxy~="" and type(w.showcase_camera)=="string" and w.showcase_camera~=""
    end
    local selected=M.worlds[index or 1]
    if available(selected) then return selected end
    for _,w in ipairs(M.worlds) do if available(w) then return w end end
end
return M
