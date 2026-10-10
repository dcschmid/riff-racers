local data=require "game.content.foundation.difficulties"
-- The intended experience: unknown ids fall back to it and the setup screen marks it as recommended.
local M={data=data,default_id="headliner"}
-- Compatibility fields are derived here; editable counts have one authority.
for _,d in ipairs(data) do
    d.grid_size=d.racer_count
    d.solo_ai_count=d.racer_count-1
    d.coop_ai_count=d.racer_count-2
end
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
    local requested=row.racer_count
    local capacity=math.min(track.max_grid_size or #track.spawns,#track.spawns)
    assert(capacity>=2,"Track needs at least two safe starting slots")
    return math.min(requested,capacity),requested
end
-- A race owns its length. Never mutate shared catalog/generated track metadata.
function M.track(track,id)
    local view={};for k,v in pairs(track) do view[k]=v end
    view.laps=M.get(id).lap_count
    return view
end
return M
