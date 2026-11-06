-- Pure colour derivation shared by shell and HUD; no engine or gameplay dependencies.
local core=require "game.ui.common.tokens"
local M={}
function M.finite(n) return type(n)=="number" and n==n and n>-math.huge and n<math.huge end
function M.valid(c)
    if type(c)~="table" then return false end
    for i=1,3 do if not M.finite(c[i]) or c[i]<0 or c[i]>1 then return false end end
    for k in pairs(c) do if k~=1 and k~=2 and k~=3 and k~=4 then return false end end
    return c[4]==nil or c[4]==1
end
function M.copy(c) return {c[1],c[2],c[3],1} end
function M.mix(a,b,t) return {a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t,a[3]+(b[3]-a[3])*t,1} end
local function linear(v) return v<=.04045 and v/12.92 or ((v+.055)/1.055)^2.4 end
function M.luminance(c) return .2126*linear(c[1])+.7152*linear(c[2])+.0722*linear(c[3]) end
function M.contrast(a,b)
    local x,y=M.luminance(a),M.luminance(b)
    return (math.max(x,y)+.05)/(math.min(x,y)+.05)
end
-- Bound every decorative backdrop below the same luminance ceiling, independent of hue.
function M.background(raw)
    local c=M.copy(M.valid(raw) and raw or core.surface.base)
    while M.luminance(c)>.035 do c=M.mix(c,{0,0,0},.05) end
    return c
end
-- The HUD keeps its existing 80% navy scrim; test its brightest composite over pure white.
local hud_white=M.mix({1,1,1},core.surface.base,.80)
local function readable(c,ratio,background)
    local worst=math.max(.035,M.luminance(core.surface.raised),M.luminance(hud_white),M.luminance(background or core.surface.base))
    while (M.luminance(c)+.05)/(worst+.05)<ratio do c=M.mix(c,{1,1,1},.02) end
    return c
end
function M.accent(raw,fallback)
    fallback=fallback or core.action.primary
    if not M.valid(raw) then return fallback end
    local top=math.max(raw[1],raw[2],raw[3])
    if top<.001 then return fallback end
    local c={raw[1]/top,raw[2]/top,raw[3]/top,1}
    local luma=.2126*c[1]+.7152*c[2]+.0722*c[3]
    if luma<.30 then c=M.mix(c,{1,1,1},(.30-luma)/(1-luma)) end
    return readable(c,3)
end
function M.text(accent,background) return readable(M.mix(accent,{1,1,1},.35),4.5,background) end
return M
