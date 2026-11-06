-- Live device display; selecting a diagnostic device never changes player assignments or consumes input edges.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local ui=require "game.ui.common.widgets"
local input=require "game.core.kart.input"
local devices=require "game.core.input.devices"
local model=require "game.ui.settings.model"
local wrap=require "game.ui.credits.wrap"
local T=require("game.ui.common.setup.tokens").neutral
local M={}
function M.build(self)
 local c={}
 c.name=skin.text(self,870,505,"",18,T.white)
 c.name_more=skin.text(self,870,484,"",18,T.white)
 c.status=skin.text(self,870,461,"",18,T.pale,338)
 view.box(self,900,408,56,56,{.06,.1,.18,1})
 view.box(self,900,408,1,52,{.3,.45,.6,.6});view.box(self,900,408,52,1,{.3,.45,.6,.6})
 c.dot=view.box(self,900,408,7,7,T.cyan)
 skin.text(self,870,365,"STEERING",16,T.muted)
 c.throttle=ui.bar(self,976,418,221,8,{.1,.2,.3,1},T.cyan)
 c.brake=ui.bar(self,976,385,221,8,{.1,.2,.3,1},T.orange)
 skin.text(self,976,437,"THROTTLE",16,T.pale);skin.text(self,976,404,"BRAKE",16,T.pale)
 c.buttons=skin.text(self,976,365,"No buttons pressed",16,T.pale,230)
 self.controller_test=c
end
function M.update(self)
 local c=self.controller_test;if not c then return end
 local pad,unmapped=model.controller(devices.pads)
 local key=(pad and tostring(pad.index)..":"..tostring(not pad.unknown) or "none")..":"..unmapped
 if c.reported~=key then
  c.reported=key
  if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_SETTINGS_CONTROLLER "..key) end
 end
 local name=pad and (pad.name or pad.label) or "NO CONTROLLER"
 if c.last_name~=name then
  c.last_name=name
  local lines=wrap.lines(name,18,338,self.measure)
  local more=lines[2] or ""
  if #lines>2 then more=(wrap.lines(more,18,338-self.measure("...",18),self.measure)[1] or "").."..." end
  gui.set_text(c.name,lines[1] or "");gui.set_text(c.name_more,more)
 end
 local status=pad and (pad.unknown and "NO CONTROLLER MAPPING" or unmapped>0 and ("CONNECTED / "..unmapped.." UNMAPPED INPUT") or "CONNECTED / LIVE INPUT") or "Connect a controller to test input"
 if c.last_status~=status then
  c.last_status=status;gui.set_text(c.status,status);gui.set_scale(c.status,vmath.vector3(18/22,18/22,1))
  require("game.ui.common.controls").fit(c.status,338)
 end
 local s=pad and not pad.unknown and pad.input
 local x=s and ((s[hash("pad_left")] or 0)-(s[hash("pad_right")] or 0)) or 0
 local y=s and ((s[hash("pad_up")] or 0)-(s[hash("pad_down")] or 0)) or 0
 gui.set_position(c.dot,vmath.vector3(900-x*23-640,408+y*23-360,0))
 local out=s and input.read(s,false) or {throttle=0,brake=0}
 ui.bar_set(c.throttle,0,out.throttle);ui.bar_set(c.brake,0,out.brake)
 local pressed={};if s then for key,label in pairs(require("game.core.preferences.bindings").buttons) do if (s.physical[key] or 0)>.5 then pressed[#pressed+1]=label end end end
 table.sort(pressed);gui.set_text(c.buttons,#pressed>0 and table.concat(pressed," + ") or "No buttons pressed")
 gui.set_scale(c.buttons,vmath.vector3(16/22,16/22,1));require("game.ui.common.controls").fit(c.buttons,230)
end
return M
