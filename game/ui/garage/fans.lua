local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local format=require "game.ui.common.format"
local icons=require "game.ui.common.icons"
local model=require "game.ui.garage.model"
local L=require "game.ui.garage.layout"
local T=require "game.ui.common.setup.tokens"
local M={}
function M.pill(self,m)
    local p,h=L.pill,model.header(m)
    skin.panel(self,p.x,p.y,p.w,p.h)
    icons.badge(self,p.x+25,p.y,25,T.magenta)
    skin.text(self,p.x+46,p.y+15,"FANS",12,T.pale)
    skin.text(self,p.x+46,p.y-9,h.fans,26,T.white)
    icons.trophy(self,p.x+p.w-106,p.y,27,"gold")
    controls.text_right(self,p.x+p.w-16,p.y+15,"COLLECTED",12,T.pale)
    controls.text_right(self,p.x+p.w-16,p.y-9,h.rewards,23,T.white)
end
function M.build(self,m)
    local F=L.fans;local x,top=F.x+14,F.y+F.h/2
    skin.panel(self,F.x,F.y,F.w,F.h)
    local ms=m.milestone
    skin.text(self,x,top-16,ms and "NEXT FAN REWARD" or "FAN TRACK COMPLETE",12,T.cyan)
    skin.text(self,x,top-37,ms and ms.name or "All milestones earned",19,T.white,F.w-28)
    self.fans_bar=widgets.bar(self,x,top-56,F.w-28,6,{.18,.23,.4,1},T.cyan)
    self.fans_fraction=ms and ms.fraction or 1
    skin.text(self,x,top-73,ms and (format.thousands(ms.current).." / "..format.thousands(ms.target).." FANS") or format.thousands(m.fans).." FANS",13,T.pale)
    skin.text(self,x,top-96,"Race, earn, collect. Fans are never spent.",11,T.muted,F.w-28)
end
function M.update(self,Tm)
    widgets.bar_set(self.fans_bar,self.fans_fraction,self.fans_fraction,motion.seg(Tm,.15,.7,motion.outcubic))
end
return M
