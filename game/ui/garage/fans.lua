-- Fans: the compact header summary (FANS, REWARDS owned / total) and the Fans card that says why Fans matter: they are
-- progression, never spent, earned by racing, and unlock the next Fan reward. Static for a visit (the model rebuilds with the
-- profile), so there is no per-frame state beyond the bar easing in.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local copy=require "game.ui.garage.copy"
local model=require "game.ui.garage.model"
local L=require "game.ui.garage.layout"
local M={}
-- Header pill, top right: a dark plate so the numbers stay legible over the bright stage.
function M.pill(self,m)
    local p=L.pill
    local head=model.header(m)
    view.box(self,p.x+p.w/2,p.y,p.w,p.h,{.05,.065,.11,.9})
    view.box(self,p.x+2,p.y,4,p.h,self.accent)
    -- Two labelled values side by side: "1,503 FANS" and "3 / 5 REWARDS" (label over value).
    view.text(self,p.x+20,p.y+17,"FANS",13,view.muted)
    view.text(self,p.x+20,p.y-8,head.fans,30,view.white)
    controls.text_right(self,p.x+p.w-20,p.y+17,"REWARDS",13,view.muted)
    controls.text_right(self,p.x+p.w-20,p.y-8,head.rewards,30,m.owned==m.total and self.accent or view.white)
end
function M.build(self,m)
    local F=L.fans
    local x0,top=F.x+16,F.y+F.h/2
    view.box(self,F.x+F.w/2,F.y,F.w,F.h,{.05,.065,.11,.92})
    view.box(self,F.x+2,F.y,4,F.h,self.accent)
    local ms=m.milestone
    view.text(self,x0,top-16,ms and "NEXT FAN REWARD" or "FAN REWARDS",13,self.accent)
    local name=view.text(self,x0,top-38,ms and (ms.name.."  -  "..ms.kind_label) or copy.ALL_MILESTONES,19,view.white)
    controls.fit(name,ms and 230 or F.w-32)
    if ms then controls.text_right(self,F.x+F.w-16,top-38,ms.current.." / "..ms.target,18,self.accent) end
    self.fans_bar=widgets.bar(self,x0,top-56,F.w-32,8,{.2,.32,.5,1},self.accent)
    self.fans_fraction=ms and ms.fraction or 1
    local hint=view.text(self,x0,top-70,copy.FANS_INFO,14,view.muted)
    gui.set_pivot(hint,gui.PIVOT_NW);gui.set_line_break(hint,true);gui.set_size(hint,vmath.vector3((F.w-32)/(14/22),60,0))
end
function M.update(self,T)
    widgets.bar_set(self.fans_bar,self.fans_fraction,self.fans_fraction,motion.seg(T,.15,.7,motion.outcubic))
end
return M
