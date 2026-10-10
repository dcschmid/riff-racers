-- Focus context and meaningful presets, never a second source of defaults.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local controls=require "game.ui.common.controls"
local words=require "game.ui.common.widgets"
local T=require "game.ui.common.setup.tokens"
local state=require "game.app.state"
local schema=require "game.core.preferences.schema"
local model=require "game.ui.settings.model"
local controller=require "game.ui.settings.controller"
local M={}
function M.build(self)
 local category=model.categories[self.carry.category].id
 skin.panel(self,850,454,378,208)
 if category=="controls" then
  skin.text(self,870,533,"CONTROLLER TEST",16,T.cyan);controller.build(self)
 else
  skin.text(self,870,529,(model.presets[category] and "CURRENT PRESET") or (category=="graphics" and "GRAPHICS LEVEL") or "YOUR PREFERENCES",16,T.cyan)
  self.preset_title=skin.display(self,870,489,"",32,T.white,333)
  local text=category=="graphics" and "AUTO keeps about 60 FPS by adapting the 3D resolution and distant effects. Menus and HUD always stay sharp." or category=="audio" and "Your mix applies immediately. Presets change the five volume levels." or category=="gameplay" and "Race assists keep their own screen. Camera comfort applies immediately." or category=="accessibility" and "Clear feedback, steadier lights and comfortable race information." or "People, tools and registered licences."
  for i,line in ipairs(words.wrap(text,39)) do skin.text(self,870,445-(i-1)*21,line,16,T.pale,338) end
  if category=="graphics" then self.dimensions=skin.text(self,870,367,"",13,T.muted,338) end
 end
 skin.panel(self,850,252,378,184)
 skin.text(self,870,326,"DESCRIPTION",16,T.cyan)
 self.detail_title=skin.display(self,870,297,"",19,T.white,338)
 self.detail_lines={};for i=1,5 do self.detail_lines[i]=skin.text(self,870,269-(i-1)*20,"",16,T.pale,338) end
 self.detail_value=skin.text(self,870,173,"",14,T.cyan,338)
 local presets=model.presets[category]
 if presets then
  skin.panel(self,850,112,378,72);skin.text(self,870,137,"QUICK PRESETS",14,T.cyan)
  for i,p in ipairs(presets) do
   local b=skin.button(self,870+(i-1)*115,102,108,p.label,"preset:"..i,{h=34,size=15,pad=16,row=true,nudge=false})
   b.preset_label=p.label
  end
 else
  skin.text(self,870,126,"SAVED AUTOMATICALLY",14,T.cyan)
  skin.text(self,870,103,"Preferences only. Progress stays yours.",14,T.pale,338)
 end
end
function M.update(self)
 local c=self.carry;local category=model.categories[c.category].id
 local b=self.buttons[self.focus];local d=b and b.definition
 if d then
  gui.set_text(self.detail_title,d.label)
  local lines=words.wrap(d.description,47)
  for i,n in ipairs(self.detail_lines) do gui.set_text(n,lines[i] or "");controls.fit(n,338) end
  gui.set_text(self.detail_value,"Current: "..model.value(state.settings,d))
 else
  gui.set_text(self.detail_title,b and b.text or "YOUR SETTINGS")
  local text=b and b.command and b.command:match("^preset:") and "Applies these real quality or volume values. Individual changes are detected as CUSTOM." or "Use Tab or LB / RB to switch categories. Up / down moves focus; left / right adjusts a value."
  local lines=words.wrap(text,40);for i,n in ipairs(self.detail_lines) do gui.set_text(n,lines[i] or "") end
  gui.set_text(self.detail_value,"")
 end
 if self.preset_title then
  local label=model.presets[category] and model.preset(state.settings,category) or category=="graphics" and schema.get(state.settings,"graphics.quality") or category=="credits" and "RIFF RACERS" or "MAKE IT YOURS"
  gui.set_text(self.preset_title,label)
 end
 for _,button in ipairs(self.buttons) do if button.preset_label then button.selected=button.preset_label==model.preset(state.settings,category) end end
 if self.dimensions then
  local w,h=window.get_size();local q=require("game.render.quality").current()
  gui.set_text(self.dimensions,string.format("Window %d × %d · 3D %d%% · level %s",w,h,math.floor(q.render_scale*100+.5),q.tier))
 end
 controller.update(self)
end
return M
