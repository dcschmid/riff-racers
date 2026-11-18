-- Race statistics panel of the RESULTS page (race time, best lap, laps), under the position. Score, difficulty and Fans are
-- on the PERFORMANCE page, so this page only shows what the finish card did not.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local M={}
function M.build(self,m)
    local S,P=L.stats,{}
    P.sg=view.group(self);self.into=P.sg
    -- The panel grows downward with its rows (a WIN MARGIN / GAP TO 1ST line is the fourth): the top edge stays where the layout puts it.
    local top=S.y+S.h/2
    local h=28+(#m.stats-1)*36+30
    widgets.panel(self,S.x,top-h/2,S.w,h)
    for i,row in ipairs(m.stats) do
        local y=top-28-(i-1)*36
        view.text(self,S.x+18,y,row[1],18,view.muted)
        L.fit(L.right(view.text(self,S.x+S.w-18,y,row[2],24,view.white)),170)
    end
    self.into=nil
    return P
end
function M.update(P,e,tl)
    local k=L.stage(e,tl.stats,motion.outcubic)
    gui.set_position(P.sg,vmath.vector3(0,motion.travel((1-k)*-14),0));gui.set_color(P.sg,vmath.vector4(1,1,1,k))
end
return M
