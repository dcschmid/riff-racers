-- Race statistics panel of the RESULTS page (race time, best lap, laps), under the position. Score, difficulty and Fans are
-- on the PERFORMANCE & REWARDS page, so this page only shows what the finish card did not.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local M={}
function M.build(self,m)
    local S,P=L.stats,{}
    P.sg=view.group(self);self.into=P.sg
    widgets.panel(self,S.x,S.y,S.w,S.h)
    for i,row in ipairs(m.stats) do
        local y=S.y+S.h/2-28-(i-1)*36
        view.text(self,S.x+18,y,row[1],17,view.muted)
        L.fit(L.right(view.text(self,S.x+S.w-18,y,row[2],24,view.white)),170)
    end
    self.into=nil
    return P
end
function M.update(P,e,tl)
    local k=L.stage(e,tl.stats,motion.outcubic)
    gui.set_position(P.sg,vmath.vector3(0,(1-k)*-14,0));gui.set_color(P.sg,vmath.vector4(1,1,1,k))
end
return M
