-- Selectable swatch rows share setup skin and the shell focus/hit-test contract.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local controls=require "game.ui.common.controls"
local icons=require "game.ui.common.icons"
local L=require "game.ui.garage.layout"
local T=require "game.ui.common.setup.tokens"
local M={}
local function swatch(self,b,row,x,y)
 local g=view.group(self);gui.set_parent(g,self.into,false);local old=self.into;self.into=g
 view.box(self,x,y,82,35,{.16,.21,.33,1})
 view.box(self,x,y,78,31,{.015,.021,.045,1})
 local c=row.color or (row.kind=="kart_color" and {.94,.1,.15,1} or T.cyan)
 if row.kind=="kart_color" then
  for i=1,4 do local color=row.default and (i==2 and T.pale or i==4 and T.ink or c) or {c[1]*(.55+i*.1),c[2]*(.55+i*.1),c[3]*(.55+i*.1),1}
    local n=view.box(self,x-29+i*12,y,9,28,color);gui.set_rotation(n,vmath.vector3(0,0,-32)) end
 elseif row.kind=="kart" then icons.kart(self,x,y,60,c)
 elseif row.kind=="driver" then icons.players(self,x,y,27,c)
 elseif row.kind=="title" or row.kind=="badge" then icons.badge(self,x,y,26,c)
 elseif row.kind=="wheel_style" then
  icons.wheel(self,x,y,29,c)
 else
  for i=1,3 do local n=view.box(self,x-19+i*10,y,5,22-i*3,c);gui.set_rotation(n,vmath.vector3(0,0,-30)) end
 end
 self.into=old;view.extra(b,g,640,360)
end
function M.build(self,m,offset)
 self.cards={};local R=L.rows
 for i=1,math.min(R.count,#m.rows-offset) do
  local row=m.rows[offset+i];local y=L.row_y(i)
  local b=skin.button(self,R.x,y,R.w,row.name,"item:"..(offset+i),{h=R.h,size=19,pad=104,dy=8,row=true,nudge=false})
  gui.set_font(b.label,"label");gui.set_scale(b.label,vmath.vector3(19/22,19/22,1));b.skin.label_font=true
  controls.fit(b.label,R.w-104-52)
  swatch(self,b,row,R.x+54,y)
  local caption=row.default and "DEFAULT STYLE" or row.rarity.." / "..row.kind_label
  view.extra(b,skin.text(self,R.x+104,y-12,caption,12,T.muted,R.w-160),R.x+104,y-12)
  local g=view.group(self);gui.set_parent(g,self.into,false);local old=self.into;self.into=g
  if row.equipped then icons.check(self,R.x+R.w-22,y+6,19,T.cyan)
  elseif row.state=="locked" then icons.lock(self,R.x+R.w-22,y+6,17,T.pale)
  else icons.diamond(self,R.x+R.w-22,y+6,15,T.pale) end
  self.into=old;view.extra(b,g,640,360)
  local word=row.new and "NEW" or row.equipped and "EQUIPPED" or row.state=="locked" and "LOCKED" or "UNLOCKED"
  local label=view.extra(b,controls.text_right(self,R.x+R.w-12,y-13,word,10,row.new and T.orange or row.equipped and T.cyan or T.pale),R.x+R.w-12,y-13)
  self.cards[i]={row=row,index=offset+i,button=b,chip_text=label}
 end
 self.range=controls.text_right(self,R.x+R.w,190,string.format("%d-%d / %d",offset+1,offset+#self.cards,#m.rows),12,T.muted)
end
function M.clear_new(self,index)
 for _,c in ipairs(self.cards) do if c.index==index then
  gui.set_text(c.chip_text,c.row.equipped and "EQUIPPED" or "UNLOCKED");gui.set_color(c.chip_text,L.color(c.row.equipped and T.cyan or T.pale))
 end end
end
function M.update(self)
 for _,c in ipairs(self.cards) do
  gui.set_font(c.button.label,"label");gui.set_scale(c.button.label,vmath.vector3(19/22,19/22,1))
 end
end
return M
