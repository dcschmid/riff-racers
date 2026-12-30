-- Measured context and application timing. Defaults and persistence remain with their existing owners.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local words=require "game.ui.credits.wrap"
local measure=require "game.ui.credits.measure"
local buttons=require "game.ui.common.buttons"
local T=require("game.ui.common.setup.tokens").neutral
local state=require "game.app.state"
local schema=require "game.core.preferences.schema"
local model=require "game.ui.settings.model"
local controller=require "game.ui.settings.controller"
local M={}
local COPY={
 audio="Adjust the five volume levels now. Choose a preset for your mix.",
 graphics="Quality adapts scene detail and 3D resolution. Menus and HUD stay sharp.",
 gameplay="Race intro, camera and driver reactions. Assists keep their own setup and race snapshot.",
 accessibility="HUD size and detail, steadier lights, calmer motion and clearer menus.",
 credits="People, tools and registered licences. Credits open outside a race.",
}
local function paragraph(self,text,x,y,width,size)
 for i,line in ipairs(words.lines(text,size,width,self.measure)) do skin.text(self,x,y-(i-1)*22,line,size,T.pale) end
end
function M.build(self)
 self.measure=measure.new()
 local category=model.categories[self.carry.category].id
 skin.panel(self,850,454,378,208)
 if category=="controls" then
  skin.text(self,870,534,"CONTROLLER TEST",18,T.cyan);controller.build(self)
 else
  skin.text(self,870,534,model.presets[category] and "AUDIO PRESET" or category=="graphics" and "GRAPHICS LEVEL" or "YOUR PREFERENCES",18,T.cyan)
  self.preset_title=skin.display(self,870,498,"",30,T.white,338)
  paragraph(self,COPY[category],870,464,338,18)
  if category=="graphics" then self.dimensions=skin.text(self,870,379,"",18,T.muted,338) end
 end
 skin.panel(self,850,212,378,272)
 skin.text(self,870,328,"DESCRIPTION",18,T.cyan)
 self.detail_title=skin.display(self,870,300,"",20,T.white,338)
 self.detail_effect=skin.text(self,870,275,"",18,T.gold,338)
 self.detail_lines={};for i=1,7 do self.detail_lines[i]=skin.text(self,870,248-(i-1)*22,"",18,T.pale) end
 self.detail_value=skin.text(self,870,94,"",18,T.cyan,338)
 for i,p in ipairs(model.presets[category] or {}) do
  local x=870+(i-1)*115
  local b=skin.button(self,x,380,108,p.label,"preset:"..i,{h=44,size=18,pad=12,row=true,nudge=false})
  b.preset_label=p.label;b.selection_mark=view.box(self,x+54,361,92,2,T.gold)
 end
end
function M.update(self)
 local category=model.categories[self.carry.category].id
 local b=self.buttons[self.focus];local d=b and b.definition
 local title=d and d.label or b and b.text or "YOUR SETTINGS"
 local text=d and d.description or b and b.command and b.command:match("^preset:") and
  "Applies the selected audio mix. Individual changes are shown as CUSTOM." or "Tab or LB / RB changes category. Up / down moves focus; left / right adjusts a value."
 local effect=d and model.effect(d,state.pause_ui,state.pause_ui and state.launch and state.launch.locked) or ""
 if category=="credits" and state.error and not require("game.core.progression.profile").pending then text=state.error end
 if self.context_text~=text then
  self.context_text=text
  local lines=words.lines(text,18,338,self.measure)
  for i,n in ipairs(self.detail_lines) do gui.set_text(n,lines[i] or "") end
  if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_SETTINGS_TEXT_LINES "..#lines) end
 end
 if self.context_title~=title then
  self.context_title=title;gui.set_text(self.detail_title,title)
  gui.set_scale(self.detail_title,vmath.vector3(20/56,20/56,1));require("game.ui.common.controls").fit(self.detail_title,338)
 end
 gui.set_text(self.detail_effect,effect)
 gui.set_text(self.detail_value,d and "Current: "..model.value(state.settings,d) or "")
 if self.preset_title then
  local label=model.presets[category] and model.preset(state.settings,category) or category=="graphics" and schema.get(state.settings,"graphics.quality") or category=="credits" and "RIFFCHARGED RACING" or "MAKE IT YOURS"
  gui.set_text(self.preset_title,label)
 end
 for _,b in ipairs(self.buttons) do if b.preset_label then
  local selected=b.preset_label==model.preset(state.settings,category)
  buttons.select(b,selected);gui.set_enabled(b.selection_mark,selected)
 end end
 if self.dimensions then
  local q=require("game.render.quality").current()
  gui.set_text(self.dimensions,string.format("3D %d%% / ACTIVE %s",math.floor(q.render_scale*100+.5),q.tier))
 end
 controller.update(self)
end
return M
