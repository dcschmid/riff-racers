-- Static circuit models are split into frustum-culled chunks (track.chunks). Fog and concert
-- constants must reach every chunk and every part that is a model of its own (track.shared_parts); worlds without chunks keep the single scene_model_url.
local M={}
local cached,cached_world,cached_track,cached_count         -- the list of the last call: it is asked for every frame. Callers only read it.
function M.urls(world,track)
    local chunks=track and track.chunks
    if not chunks or #chunks==0 then return {world.environment.scene_model_url} end
    if cached and cached_world==world and cached_track==track and cached_count==#chunks then return cached end
    local urls={}
    for _,chunk in ipairs(chunks) do urls[#urls+1]="/circuit/visual_"..chunk.id.."#model" end
    for _,id in ipairs(track.shared_parts or {}) do urls[#urls+1]="/circuit/visual_"..id.."#model" end
    cached,cached_world,cached_track,cached_count=urls,world,track,#chunks
    return urls
end
return M
