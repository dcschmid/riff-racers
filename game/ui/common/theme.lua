-- Resolves decorative data only. Focus, status, typography, geometry and input always stay Core-owned.
local definitions=require "game.content.ui_themes"
local core=require "game.ui.common.tokens"
local color=require "game.ui.common.theme_color"
local feedback=require "game.ui.common.feedback"
local M={}
local ALLOWED={accent=true,secondary=true,background=true,motif=true,ambience=true,track_accents=true,ui_cues=true}
local function valid(p)
    if type(p)~="table" then return false end
    for k,v in pairs(p) do
        if not ALLOWED[k] then return false end
        if k=="accent" or k=="secondary" or k=="background" then if not color.valid(v) then return false end
        elseif k=="motif" then if v~="waveform" and v~="stage" then return false end
        elseif k=="ambience" then if not color.finite(v) or v<0 or v>1 then return false end
        elseif k=="ui_cues" then if not feedback.valid(v) then return false end
        elseif type(v)~="boolean" then return false end
    end
    return true
end
function M.validate(data,worlds)
    local errors={}
    if type(data)~="table" or type(data.themes)~="table" or type(data.worlds)~="table" then
        return false,{"themes and worlds must be tables"}
    end
    if not valid(data.themes.default) then errors[#errors+1]="valid default theme required" end
    for id,p in pairs(data.themes) do
        if type(id)~="string" or id=="" or not valid(p) then errors[#errors+1]="invalid theme: "..tostring(id) end
    end
    local known={};for _,w in ipairs(worlds or {}) do known[w.id]=true end
    for id,target in pairs(data.worlds) do
        if type(id)~="string" or (worlds and not known[id]) or type(target)~="string" or not valid(data.themes[target]) then
            errors[#errors+1]="invalid world theme mapping: "..tostring(id)
        end
    end
    return #errors==0,errors
end
function M.resolve(world,environment,data)
    data=data or definitions
    local profiles=type(data)=="table" and type(data.themes)=="table" and data.themes or {}
    local mapping=type(data)=="table" and type(data.worlds)=="table" and data.worlds or {}
    local world_id=type(world)=="table" and world.id or type(world)=="string" and world
    local id=mapping[world_id]
    if type(id)~="string" or not valid(profiles[id]) then id="default" end
    local base=valid(profiles.default) and profiles.default or {}
    local p=valid(profiles[id]) and profiles[id] or base
    local raw=p.accent or base.accent
    local track_accents=p.track_accents
    if track_accents==nil then track_accents=base.track_accents end
    if track_accents and environment and color.valid(environment.accent) then raw=environment.accent end
    local accent=color.copy(color.accent(raw))
    local secondary=color.copy(color.accent(p.secondary or base.secondary,core.brand.pink))
    local background=color.background(p.background or base.background)
    return {id=id,accent=accent,accent_text=color.text(accent,background),secondary=secondary,background=background,
        motif=p.motif or base.motif or "waveform",ambience=p.ambience or base.ambience or 1,
        colors={accent,secondary,color.copy(core.brand.cyan)},ui_cues=feedback.cues(p.ui_cues,base.ui_cues)}
end
M.accent,M.text,M.contrast=color.accent,color.text,color.contrast
return M
