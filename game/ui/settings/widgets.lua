-- Shared Settings row: slider, selector, toggle, binding or action.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local schema=require "game.core.preferences.schema"
local model=require "game.ui.settings.model"
local state=require "game.app.state"
local T=require("game.ui.common.setup.tokens").neutral
local core=require "game.ui.common.tokens"
local M={}
function M.row(self,d,y)
 self.carry.widget_motion=self.carry.widget_motion or {}
 local cache=self.carry.widget_motion[d.id] or {};self.carry.widget_motion[d.id]=cache
 local w={definition=d,y=y,cache=cache}
 w.button=skin.button(self,296,y,532,d.label,d.id,{h=50,size=20,pad=20,dy=10,row=true,nudge=false,disabled=d.disabled})
 controls.fit(w.button.label,245)
 skin.text(self,316,y-13,d.sub,18,T.pale,247)
 if d.type=="toggle" then
  w.toggle=controls.toggle(self,776,y,76,32,schema.get(state.settings,d.id),{round=true,size=18,on_color=T.cyan,
   label_on=core.surface.base,label_off=core.text.primary,knob_on=core.surface.base})
  if cache.toggle then w.toggle.k=cache.toggle;controls.toggle_set(w.toggle,schema.get(state.settings,d.id),0) end
 else
  w.value=controls.text_right(self,805,y,model.value(state.settings,d),d.type=="slider" and 22 or 20,T.white)
  gui.set_outline(w.value,vmath.vector4(.01,.015,.04,.18));controls.fit(w.value,d.type=="slider" and 80 or 205)
  if d.type=="slider" then
   w.fill=cache.fill or (schema.get(state.settings,d.id)-d.min)/(d.max-d.min);w.bars={}
   for i=1,10 do w.bars[i]=view.box(self,594+11*(i-1),y-3,8,10+1.9*i,T.cyan) end
  end
  if d.type=="slider" or d.type=="selector" then
   w.left=skin.text(self,568,y,"<",22,T.cyan);w.right=skin.text(self,d.type=="slider" and 707 or 812,y,">",22,T.cyan)
   if d.type=="selector" then gui.set_position(w.value,vmath.vector3(795-640,y-360,0)) end
  end
 end
 return w
end
function M.update(w,dt)
 local d=w.definition
 -- REDUCED MOTION: the switch knob and the volume bars jump to their value instead of gliding.
 if w.toggle then controls.toggle_set(w.toggle,schema.get(state.settings,d.id),not motion.reduced and dt or nil);w.cache.toggle=w.toggle.k else
  gui.set_text(w.value,model.value(state.settings,d));local s=d.type=="slider" and 1 or 20/22
  gui.set_scale(w.value,vmath.vector3(s,s,1));controls.fit(w.value,d.type=="slider" and 80 or 205)
 end
 if w.bars then
  local goal=(schema.get(state.settings,d.id)-d.min)/(d.max-d.min)
  w.fill=motion.reduced and goal or motion.damp(w.fill,goal,dt,.055)
  w.cache.fill=w.fill
  for i,n in ipairs(w.bars) do local k=math.max(0,math.min(1,w.fill*10-(i-1)))
   gui.set_color(n,vmath.vector4(.1+.05*k,.2+.67*k,.32+.68*k,1))
  end
 end
end
function M.direction(w,action)
 return action and action.x and w.left and gui.pick_node(w.left,action.x,action.y) and -1 or 1
end
return M
