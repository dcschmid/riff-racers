-- Real visual tiers; simulation and gameplay cues stay unchanged. Legacy set/get API is retained.
local M={LOW="LOW",MEDIUM="MEDIUM",HIGH="HIGH"}
M.presets={
    {label=M.LOW,values={render_scale=67,surface_detail=false,color_grade=true,bloom=false,particles="LOW"}},
    {label=M.MEDIUM,values={render_scale=80,surface_detail=true,color_grade=true,bloom=false,particles="MEDIUM"}},
    {label=M.HIGH,values={render_scale=100,surface_detail=true,color_grade=true,bloom=false,particles="HIGH"}}}
local current="HIGH"
function M.set(value)
    value=type(value)=="string" and value:upper() or "HIGH"
    current=(value==M.LOW or value==M.MEDIUM or value==M.HIGH) and value or M.HIGH
    return current
end
function M.preset(profile)
    local schema=require "game.core.preferences.schema"
    for _,p in ipairs(M.presets) do
        local match=true
        for key,value in pairs(p.values) do if schema.get(profile,"graphics."..key)~=value then match=false end end
        if match then return p.label end
    end
    return "CUSTOM"
end
function M.get()
    local profile=require("game.core.preferences.runtime").profile
    return profile and M.preset(profile) or current
end
return M
