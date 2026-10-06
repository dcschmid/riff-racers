-- Per-track overrides over the shared world config. A track registry entry may name an overlay module
-- (tracks.json "overlay"); `apply(world, overlay)` returns a NEW table, never mutating the shared world.
-- Maps merge key by key, arrays and `replace{...}` tables replace the world's value wholesale, so an
-- overlay can swap `environment.life`, `music.sections` or the whole `audio` profile without leftovers.
local M={}
local MARK="__replace"
function M.replace(value)
    value[MARK]=true
    return value
end
local function is_array(t) return type(t)=="table" and #t>0 end
local function copy(value)
    if type(value)~="table" then return value end
    local out={}
    for k,v in pairs(value) do if k~=MARK then out[k]=copy(v) end end
    return out
end
local function merge(base,over)
    if type(base)~="table" or type(over)~="table" or over[MARK] or is_array(over) or is_array(base) then
        return copy(over)
    end
    local out=copy(base)
    for k,v in pairs(over) do
        if k~=MARK then out[k]=merge(base[k],v) end
    end
    return out
end
function M.apply(world,overlay)
    if not overlay then return world end
    -- Functions and userdata (none expected) are shared by reference; config tables are copied.
    local out={}
    for k,v in pairs(world) do out[k]=v end
    for k,v in pairs(overlay) do
        if k~=MARK then out[k]=merge(world[k],v) end
    end
    return out
end
return M
