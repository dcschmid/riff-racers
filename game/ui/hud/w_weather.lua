-- Weather indicator, top right under the lap times: a small flat icon (sun, partly cloudy, cloud, rain, snow) and the state in plain words, with a
-- second, fainter line for the road ("WET ROAD", "SNOW ON ROAD", "PACKED SNOW", "SLUSH") once it matters. It never takes the place of the weather itself: the world already shows it.
-- When the state changes the line brightens for a moment and settles again. Hidden in a race without the weather system. Local coordinates as w_times.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local geometry=require("game.ui.hud.layout").weather
local X,Y=geometry.x,geometry.y
M.TEXT_SCALE=geometry.text_size/22
local COLORS={sun={1,.80,.32,1},cloud={.78,.85,.96,1},drop={.45,.72,1,1},flake={.95,.98,1,1}}
-- icon pieces: kind -> list of {x, y, w, h, colour key, rotation}; a piece is a box centred on (x, y) relative to the icon.
local PIECES={
    clear={{0,0,9,9,"sun"},{0,0,9,9,"sun",45},{-9,0,4,2,"sun"},{9,0,4,2,"sun"},{0,9,2,4,"sun"},{0,-9,2,4,"sun"}},
    partly={{-5,4,7,7,"sun"},{-5,4,7,7,"sun",45},{3,-2,15,6,"cloud"},{1,2,9,7,"cloud"},{7,1,7,6,"cloud"}},
    cloud={{0,-3,17,7,"cloud"},{-3,2,9,8,"cloud"},{4,1,8,7,"cloud"}},
    rain={{0,3,17,6,"cloud"},{-3,7,8,7,"cloud"},{4,6,8,6,"cloud"},{-6,-5,2,6,"drop",-18},{0,-6,2,6,"drop",-18},{6,-5,2,6,"drop",-18}},
    snow={{0,3,17,6,"cloud"},{-3,7,8,7,"cloud"},{4,6,8,6,"cloud"},{-6,-5,3,3,"flake",45},{0,-6,3,3,"flake",45},{6,-5,3,3,"flake",45}},
}
function M.build(scene,g)
    local w={icons={},last={},color={0,0,0,1}}
    for kind,pieces in pairs(PIECES) do
        local list={}
        for _,p in ipairs(pieces) do
            local box=ui.box(scene,g,X+p[1],Y+p[2],p[3],p[4],{pivot=gui.PIVOT_CENTER,color=COLORS[p[5]]})
            if p[6] then ui.rotate(box,p[6]) end
            list[#list+1]=box
        end
        w.icons[kind]=list
        for _,box in ipairs(list) do ui.show(box,false) end
    end
    w.label=ui.text(scene,g,X+geometry.text_dx,Y+1,{scale=M.TEXT_SCALE,maxw=geometry.text_w})
    w.road=ui.text(scene,g,X+geometry.text_dx,Y+geometry.road_dy,{scale=M.TEXT_SCALE,maxw=geometry.text_w})
    ui.show(w.label,false);ui.show(w.road,false)
    return w
end
function M.apply(w,v)
    local wx=v.weather
    local show=wx.show and true or false
    if w.last.show~=show or w.last.kind~=wx.kind then
        for kind,list in pairs(w.icons) do for _,box in ipairs(list) do ui.show(box,show and kind==wx.kind) end end
        w.last.show,w.last.kind=show,wx.kind
    end
    ui.show(w.label,show);ui.show(w.road,show and wx.road~="")
    if not show then return end
    if w.last.label~=wx.label then w.last.label=wx.label;ui.put(w.label,wx.label) end
    if w.last.road~=wx.road then w.last.road=wx.road;ui.put(w.road,wx.road) end
    local k=wx.pulse or 0
    ui.tint(w.label,ui.mix(w.color,tokens.white,tokens.cyan,k))
    ui.tint(w.road,tokens.muted)
end
return M
