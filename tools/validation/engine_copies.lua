-- For test stubs of `go` that RECORD what they are given: the engine copies a vector or a rotation at the call, so the game may reuse one (game/core/scratch.lua). A stub that keeps the table itself would see
-- the numbers of a later call. engine_copies(go) wraps the setters: the stub gets its own copy, like the engine. Call it after the stub is complete (and again after a setter was replaced).
local function copy(v)
    if type(v)~="table" then return v end
    local out={}
    for k,x in pairs(v) do out[k]=x end
    return setmetatable(out,getmetatable(v))
end
return function(go)
    local set,position,rotation,scale=go.set,go.set_position,go.set_rotation,go.set_scale
    if set then go.set=function(url,property,v,...) return set(url,property,copy(v),...) end end
    if position then go.set_position=function(v,id) return position(copy(v),id) end end
    if rotation then go.set_rotation=function(v,id) return rotation(copy(v),id) end end
    if scale then go.set_scale=function(v,id) return scale(copy(v),id) end end
    return go
end
