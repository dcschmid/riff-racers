local data=require "game.content.foundation.difficulties"
-- The intended experience: unknown ids fall back to it and the setup screen marks it as recommended.
local M={data=data,default_id="headliner"}
function M.get(id)
    for _,d in ipairs(data) do if d.id==id then return d end end
    return M.get(M.default_id)
end
function M.index(id)
    for i,d in ipairs(data) do if d.id==id then return i end end
    return 0
end
function M.grid(track,id,mode)
    local row=M.get(id)
    local requested=mode=="coop" and 2+row.coop_ai_count or row.grid_size
    local capacity=math.min(track.max_grid_size or #track.spawns,#track.spawns)
    assert(capacity>=2,"Track needs at least two safe starting slots")
    return math.min(requested,capacity),requested
end
return M
