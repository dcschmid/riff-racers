-- Stable navigation rail and reusable option list on the shared setup skin.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local icons=require "game.ui.common.icons"
local T=require "game.ui.common.setup.tokens"
local model=require "game.ui.settings.model"
local widgets=require "game.ui.settings.widgets"
local state=require "game.app.state"
local M={}
function M.rail(self)
 self.categories={}
 for i,c in ipairs(model.categories) do
  local y=515-(i-1)*70
  local b=skin.button(self,52,y,224,c.label,"category:"..i,{h=62,size=19,pad=62,dy=8,row=true,nudge=false})
  skin.text(self,114,y-15,c.sub,14,T.pale,155)
  local icon=icons[c.icon](self,83,y,28,i==self.carry.category and T.cyan or T.pale)
  self.categories[i]={button=b,icon=icon}
  if i==self.carry.category then
   view.box(self,55,y,4,62,T.cyan);skin.text(self,263,y,">",18,T.cyan)
   b.category_selected=true
  end
 end
end
function M.options(self)
 self.panel=view.group(self);gui.set_parent(self.panel,self.ui,false);self.into=self.panel
 skin.panel(self,296,318,532,480)
 local category=model.categories[self.carry.category]
 skin.display(self,316,534,category.label,25,T.white)
 if category.id=="controls" then
  self.tabs={}
  for i,label in ipairs(model.tabs) do
   local b=skin.button(self,316+(i-1)*165,502,158,label,"tab:"..i,{h=27,size=14,pad=14,row=true,nudge=false})
   b.category_selected=i==self.carry.tab;self.tabs[i]=#self.buttons
  end
 else skin.text(self,316,507,category.sub,16,T.pale) end
 self.row_start=#self.buttons+1;self.rows={}
 for index=self.carry.first,math.min(#self.definitions,self.carry.first+model.VISIBLE-1) do
  local w=widgets.row(self,self.definitions[index],464-(index-self.carry.first)*52)
  w.index=index;self.rows[#self.rows+1]=w
 end
 self.row_end=#self.buttons
 if #self.definitions>model.VISIBLE then
  local n=#self.definitions;local track=312;local h=track*model.VISIBLE/n
  view.box(self,824,308,2,track,{.2,.3,.43,.7})
  view.box(self,824,464-h/2-(self.carry.first-1)*track/n,3,h,T.cyan)
  skin.text(self,316,124,string.format("%d–%d / %d",self.carry.first,math.min(n,self.carry.first+model.VISIBLE-1),n),13,T.muted)
 end
 if category.id~="credits" then
  skin.button(self,316,99,492,"RESET THIS CATEGORY","reset_category",{h=30,size=15,pad=20,row=true,nudge=false})
 end
 self.into=self.ui
end
return M
