-- Static circuit models are split into frustum-culled chunks (track.chunks). Fog and concert
-- constants must reach every chunk; worlds without chunks keep the single scene_model_url.
local M={}
function M.urls(world,track)
    local chunks=track and track.chunks
    if not chunks or #chunks==0 then return {world.environment.scene_model_url} end
    local urls={}
    for _,chunk in ipairs(chunks) do urls[#urls+1]="/circuit/visual_"..chunk.id.."#model" end
    return urls
end
return M
