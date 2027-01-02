-- Reversible preference resets and deliberate binding swaps. Progress is never touched.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local words=require "game.ui.credits.wrap"
local copy=require "game.ui.settings.dialog_copy"
local schema=require "game.core.preferences.schema"
local bindings=require "game.core.preferences.bindings"
local state=require "game.app.state"
local T=require("game.ui.common.setup.tokens").neutral
local core=require "game.ui.common.tokens"
local M={}
local HELP={keyboard={{"ARROWS","CHOOSE"},{"ENTER","CONFIRM"},{"ESC","CANCEL"}},
 gamepad={{"D-PAD / STICK","CHOOSE"},{"A","CONFIRM"},{"B","CANCEL"}},
 both={{"ARROWS / D-PAD","CHOOSE"},{"ENTER / A","CONFIRM"},{"ESC / B","CANCEL"}}}
local CAPTURE={keyboard={{"KEY","ASSIGN INPUT"},{"ESC","CANCEL"}},
 gamepad={{"BUTTON","ASSIGN INPUT"},{"START","CANCEL"}},both={{"KEY / BUTTON","ASSIGN INPUT"},{"ESC / START","CANCEL"}}}
function M.help(self) return self.carry.dialog and (self.carry.dialog.kind=="capture" and CAPTURE or HELP) end
function M.open(self,kind,o)
 self.carry.dialog={kind=kind,options=o or {}};state.revision=state.revision+1
end
function M.close(self)
 self.carry.dialog=nil;state.settings_binding=nil;state.revision=state.revision+1
end
-- The same card as every other confirmation (common/dialog.lua): Core panel, accent edge, kicker, title, body, buttons; wider because the body wraps (package 17, C-05).
local CARD={x=300,w=680,top=500,bottom=208}
function M.build(self)
 local d=self.carry.dialog;if not d then return end
 self.into=nil;self.modal_veil=view.box(self,640,360,self.f.vw+4,self.f.vh+4,{.005,.008,.025,.85})
 local cy=(CARD.top+CARD.bottom)/2
 skin.panel(self,CARD.x,cy,CARD.w,CARD.top-CARD.bottom)
 view.box(self,CARD.x+core.line.edge/2,cy,core.line.edge,CARD.top-CARD.bottom,core.action.primary)
 local c=copy.get(d.kind,d.options,state.settings_binding)
 skin.text(self,CARD.x+24,CARD.top-28,c.kicker,18,core.action.primary)
 skin.display(self,CARD.x+24,CARD.top-75,c.title,32,T.white,CARD.w-48)
 local lines=words.lines(c.body,20,CARD.w-48,self.measure)
 for i,line in ipairs(lines) do skin.text(self,CARD.x+24,CARD.top-123-(i-1)*24,line,20,T.pale) end
 self.modal_start=#self.buttons+1
 skin.button(self,c.capture and 488 or 324,260,304,c.no,"dialog_no",{h=56,size=22,primary=true})
 if not c.capture then skin.button(self,652,260,304,c.yes,"dialog_yes",{h=56,size=22,danger=c.danger}) end
 self.focus=self.modal_start
 if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
  print("SHELL_SETTINGS_DIALOG "..d.kind.." default=dialog_no lines="..#lines)
 end
end
function M.layout(self)
 if self.modal_veil then gui.set_size(self.modal_veil,vmath.vector3(self.f.vw+4,self.f.vh+4,0)) end
end
function M.accept(self)
 local d=self.carry.dialog;local o=d.options
 if d.kind=="display" or d.kind=="renderer" then M.close(self);require("game.core.preferences.display").restart(state.settings);return end
 -- A new profile only ever replaces a protected one, and keeps the old files (profile.start_new); the new profile is written at once so it exists on disk.
 if d.kind=="new_profile" then
  local store=require "game.core.progression.profile"
  local ok=store.start_new()
  M.close(self)
  if ok then state.settings=store.current;self.carry.saved_at=self.time;view.send("save_settings",true) else require("game.ui.common.audio").play("disabled") end
  return
 end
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
