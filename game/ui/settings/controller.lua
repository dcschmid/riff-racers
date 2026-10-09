-- Live mapped device values, read without consuming gameplay edge events.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local ui=require "game.ui.common.widgets"
local input=require "game.core.kart.input"
local devices=require "game.core.input.devices"
local T=require "game.ui.common.setup.tokens"
local M={}
function M.build(self)
 local c={}
 c.name=skin.text(self,870,493,"NO CONTROLLER",17,T.white,338)
 c.status=skin.text(self,870,468,"Connect a controller to test input",14,T.pale,338)
 view.box(self,909,413,68,68,{.06,.1,.18,1})
 view.box(self,909,413,1,64,{.3,.45,.6,.6});view.box(self,909,413,64,1,{.3,.45,.6,.6})
 c.dot=view.box(self,909,413,7,7,T.cyan)
 skin.text(self,870,367,"STICK",13,T.muted)
 c.throttle=ui.bar(self,980,433,217,8,{.1,.2,.3,1},T.cyan)
 c.brake=ui.bar(self,980,397,217,8,{.1,.2,.3,1},T.orange)
 skin.text(self,980,448,"THROTTLE",13,T.pale);skin.text(self,980,412,"BRAKE",13,T.pale)
 c.buttons=skin.text(self,980,370,"No buttons pressed",13,T.pale,230)
 self.controller_test=c
end
function M.update(self)
 local c=self.controller_test;if not c then return end
 local pad
 for _,p in pairs(devices.pads) do if p.connected and (not pad or p.index<pad.index) then pad=p end end
 gui.set_text(c.name,pad and (pad.name or pad.label) or "NO CONTROLLER")
 gui.set_scale(c.name,vmath.vector3(17/22,17/22,1));require("game.ui.common.controls").fit(c.name,338)
 gui.set_text(c.status,pad and (pad.unknown and "Mapping unavailable" or "CONNECTED · live input") or "Connect a controller to test input")
 local s=pad and not pad.unknown and pad.input
 local x=s and ((s[hash("pad_left")] or 0)-(s[hash("pad_right")] or 0)) or 0
 local y=s and ((s[hash("pad_up")] or 0)-(s[hash("pad_down")] or 0)) or 0
 gui.set_position(c.dot,vmath.vector3(909-x*29-640,413+y*29-360,0))
 local out=s and input.read(s,false) or {throttle=0,brake=0}
 ui.bar_set(c.throttle,0,out.throttle);ui.bar_set(c.brake,0,out.brake)
 local pressed={};if s then for key,label in pairs(require("game.core.preferences.bindings").buttons) do if (s.physical[key] or 0)>.5 then pressed[#pressed+1]=label end end end
 table.sort(pressed);gui.set_text(c.buttons,#pressed>0 and table.concat(pressed," + ") or "No buttons pressed")
 require("game.ui.common.controls").fit(c.buttons,230)
end
return M
