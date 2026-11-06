-- Bottom-right cluster: speed numeral (cyan while boosting), unit, accent underline and the OFF TRACK hint.
-- Local coordinates: origin at the bottom-right safe corner, y positive upward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
function M.build(scene,g)
    local w={last={}}
    w.num=ui.text(scene,g,0,50,{font="display",scale=1.0,pivot=gui.PIVOT_E,shadow=true})
    w.unit=ui.text(scene,g,0,14,{scale=18/22,pivot=gui.PIVOT_E})
    w.under=ui.box(scene,g,0,2,86,3,{pivot=gui.PIVOT_E})
    w.off=ui.text(scene,g,0,92,{scale=18/22,pivot=gui.PIVOT_E})
    ui.put(w.unit,tokens.copy.kmh);ui.tint(w.unit,tokens.muted)
    ui.put(w.off,tokens.copy.off_track);ui.tint(w.off,tokens.warn);ui.show(w.off,false)
    return w
end
function M.apply(w,v,t)
    local s,last=v.speed,w.last
    if last.kmh~=s.kmh then last.kmh=s.kmh;ui.put(w.num,tostring(s.kmh)) end
    ui.tint(w.num,s.boosted and tokens.cyan or tokens.white)
    ui.tint(w.under,v.accent)
    ui.show(w.off,s.off_track)
end
return M
