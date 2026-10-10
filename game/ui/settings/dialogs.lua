-- Reversible preference resets and deliberate binding swaps. Progress is never touched.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local words=require "game.ui.common.widgets"
local schema=require "game.core.preferences.schema"
local bindings=require "game.core.preferences.bindings"
local state=require "game.app.state"
local T=require "game.ui.common.setup.tokens"
local M={}
function M.open(self,kind,o)
 self.carry.dialog={kind=kind,options=o or {}};state.revision=state.revision+1
end
function M.close(self)
 self.carry.dialog=nil;state.settings_binding=nil;state.revision=state.revision+1
end
function M.build(self)
 local d=self.carry.dialog;if not d then return end
 self.into=nil;view.box(self,640,360,self.f.vw+4,self.f.vh+4,{.005,.008,.025,.85})
 skin.panel(self,340,361,600,242)
 local capture=d.kind=="capture"
 local display=d.kind=="display"
 local title=capture and "CHOOSE A NEW INPUT" or d.kind=="swap" and "SWAP THESE BINDINGS?" or display and "RESTART TO SWITCH?" or "RESTORE DEFAULTS?"
 skin.display(self,370,435,title,27,T.white,540)
 local text=capture and "Press a key or controller button. Escape or controller Start cancels. Menu, pause and restart inputs stay reserved." or d.kind=="swap" and (d.options.label.." is already assigned to "..bindings.labels[d.options.conflict]..". Swap it with the previous binding?") or display and ("Riff Racers restarts once to switch to "..d.options.mode..". Your settings and progress are saved. Choose LATER to keep playing; the choice applies on the next launch.") or "Only these preferences will be reset. Fans, records, unlocks, cosmetics and race progress stay unchanged."
 for i,line in ipairs(words.wrap(text,63)) do skin.text(self,370,393-(i-1)*23,line,18,T.pale,540) end
 self.modal_start=#self.buttons+1
 if not capture then skin.button(self,370,279,260,display and "RESTART NOW" or "RESTORE / CONFIRM","dialog_yes",{h=42,size=19,row=true,nudge=false}) end
 skin.button(self,capture and 510 or 650,279,260,capture and "CANCEL" or display and "LATER" or "KEEP MY SETTINGS","dialog_no",{h=42,size=19,row=true,nudge=false})
 self.focus=#self.buttons
end
function M.accept(self)
 local d=self.carry.dialog;local o=d.options
 if d.kind=="display" then M.close(self);require("game.core.preferences.display").restart(state.settings);return end
 if d.kind=="swap" then bindings.assign(state.settings.preferences.controls.bindings,o.kind,o.action,o.source,true)
 elseif d.kind=="all" then schema.reset(state.settings)
 elseif d.kind=="category" then schema.reset(state.settings,o.category)
 elseif d.kind=="bindings" then state.settings.preferences.controls.bindings[o.kind]=bindings.sanitize()[o.kind]
 else return end
 state.settings_controls_changed=true
 M.close(self);self.carry.saved_at=self.time;view.send("save_settings",true)
end
function M.target(self,action)
 if action and action.x then
  for i=self.modal_start,#self.buttons do local b=self.buttons[i]
   if gui.pick_node(b.box,action.x,action.y) then view.focus(self,i);return b.command end
  end
 else return self.buttons[self.focus].command end
end
function M.capture(self,source)
 local target=state.settings_binding;if not target then return end
 local ok,reason=bindings.assign(state.settings.preferences.controls.bindings,target.kind,target.action,source)
 if ok then
  state.settings_controls_changed=true;M.close(self);self.carry.saved_at=self.time;view.send("save_settings",true)
 elseif reason=="unchanged" then M.close(self)
 elseif reason~="unsupported" then
  state.settings_binding=nil
  M.open(self,"swap",{kind=target.kind,action=target.action,source=source,conflict=reason,label=(bindings.keys[source] or bindings.buttons[source])})
 end
end
return M
