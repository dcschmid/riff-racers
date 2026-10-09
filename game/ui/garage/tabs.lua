local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local motion=require "game.ui.common.motion"
local L=require "game.ui.garage.layout"
local T=require "game.ui.common.setup.tokens"
local M={COUNT=4}
function M.build(self,m)
 self.tabs={}
 for i,t in ipairs(m.tabs) do
  local b=skin.button(self,L.tabs.x[i],L.tabs.y,L.tabs.w[i],t.label,"tab:"..t.id,{h=L.tabs.h,size=17,pad=12,nudge=false})
  b.selected=t.id==m.tab
  local mark
  if t.new>0 then mark=view.text(self,L.tabs.x[i]+L.tabs.w[i]-11,L.tabs.y+12,"!",13,T.orange) end
  self.tabs[i]={button=b,mark=mark,id=t.id}
 end
end
function M.clear_new(self,id) for _,t in ipairs(self.tabs) do if t.id==id and t.mark then gui.set_enabled(t.mark,false);t.mark=nil end end end
function M.update(self,tm) for _,t in ipairs(self.tabs) do if t.mark then gui.set_color(t.mark,L.color(T.orange,.6+.4*motion.pulse(tm,.8))) end end end
return M
