-- Category rail / scrolling options / live context on the shared concert setup skin.
local view=require "game.ui.common.view"
local flow=require "game.ui.common.setup.flow"
local skin=require "game.ui.common.setup.skin"
local audio=require "game.ui.common.audio"
local motion=require "game.ui.common.motion"
local state=require "game.app.state"
local schema=require "game.core.preferences.schema"
local runtime=require "game.core.preferences.runtime"
local model=require "game.ui.settings.model"
local sections=require "game.ui.settings.sections"
local widgets=require "game.ui.settings.widgets"
local detail=require "game.ui.settings.detail"
local dialogs=require "game.ui.settings.dialogs"
local T=require("game.ui.common.setup.tokens").neutral
local status=require "game.ui.common.status"
local store=require "game.core.progression.profile"
local M={}
local HELP={keyboard={{"ARROWS","MOVE / ADJUST"},{"ENTER","SELECT"},{"ESC","BACK"},{"TAB","CATEGORY"}},
 gamepad={{"D-PAD / STICK","MOVE / ADJUST"},{"A","SELECT"},{"B","BACK"},{"LB / RB","CATEGORY"}},
 both={{"ARROWS / D-PAD","MOVE / ADJUST"},{"ENTER / A","SELECT"},{"ESC / B","BACK"},{"TAB / LB / RB","CATEGORY"}}}
local function category(self) return model.categories[self.carry.category].id end
local function rebuild(self) state.revision=state.revision+1 end
function M.enter(self)
 local old=state.settings_ui
 if old and self.carry~=old then self.carry={category=old.category,tab=old.tab,row=old.row,first=old.first} end
 local c=self.carry;c.category=c.category or 1;c.tab=c.tab or 1;c.first=c.first or 1;c.row=c.row or 1
 state.settings_ui=c
 flow.begin(self,{identity="settings",paused=state.pause_ui,core=true})
 self.settings_skin=true
 gui.set_color(self.atmosphere.base,vmath.vector4(.012,.017,.045,state.pause_ui and .84 or .62))
 -- The save status is drawn where the scene's decorative level bars are: hide them here so no text sits over moving bars (UI sprint 2, A-07).
 for _,node in ipairs(self.atmosphere.eq) do gui.set_enabled(node,false) end
 skin.header(self,"YOUR MIX  /  "..require("game.core.build_info").label():upper(),"SETTINGS")
 self.status=skin.text(self,850,671,"",18,T.cyan,378)
 self.status_detail=skin.text(self,850,648,"",18,T.pale,378)
 sections.rail(self)
 self.definitions=model.rows(category(self),c.tab,runtime.available,state.pause_ui,state.pause_ui and state.launch and state.launch.locked)
 c.row=math.min(c.row,#self.definitions);c.first=model.window(c.first,c.row,#self.definitions)
 sections.options(self)
 for _,w in ipairs(self.rows) do w.button.definition=w.definition end
 self.into=self.ui;detail.build(self)
 if store.pending and not store.read_only then skin.button(self,650,650,180,"RETRY SAVE","retry_save",{h=40,size=18,pad=16}) end
 -- ALPHA-15: a damaged save with a readable recovery copy can be restored on purpose (the damaged file is kept beside it, profile.restore_backup).
 local protection=store.protection and store.protection()
 if protection and protection.can_restore then skin.button(self,650,650,192,"RESTORE BACKUP","restore_backup",{h=40,size=18,pad=10}) end
 -- ALPHA-15: the deliberate way out of any protected profile: NEW PROFILE asks first and keeps every old file (profile.start_new); it takes the slot below RESTORE BACKUP when that is offered.
 if protection then skin.button(self,650,protection.can_restore and 604 or 650,192,"NEW PROFILE","new_profile",{h=40,size=18,pad=10}) end
 skin.button(self,1043,607,185,"RESET ALL","reset_all",{h=44,size=18,pad=16,row=true,nudge=false})
 skin.button(self,52,99,224,"BACK","settings_exit",{h=56,size=24,pad=24,nudge=false})
 self.focus=c.zone=="categories" and c.category or c.zone=="tabs" and self.tabs[c.tab] or self.row_start+c.row-c.first
 if c.zone=="command" then for i,b in ipairs(self.buttons) do if b.command==c.command_focus then self.focus=i end end end
 dialogs.build(self)
 flow.finish(self,dialogs.help(self) or HELP,nil,4);detail.update(self)
 if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_SETTINGS "..category(self).." tab="..c.tab.." rows="..#self.definitions) end
end
function M.update(self,dt)
 local rev=self.f.rev
 local command=flow.update(self,dt);if command then view.send(command,true) end
 if rev~=self.f.rev then dialogs.layout(self) end
 for _,w in ipairs(self.rows) do widgets.update(w,dt) end
 detail.update(self)
 local pending=self.carry.switch
 if pending and self.time-pending.at>=.08 then
  self.carry.category=pending.to;self.carry.tab=1;self.carry.row=1;self.carry.first=1;self.carry.zone=pending.zone
  self.carry.switch=nil;self.carry.panel_at=self.time;rebuild(self)
 end
 local k=pending and math.max(0,1-(self.time-pending.at)/.08) or math.min(1,(self.time-(self.carry.panel_at or self.enter_at))/.12)
 gui.set_color(self.panel,vmath.vector4(1,1,1,k));-- The 12 unit slide of a category change is the "slides" that REDUCED MOTION removes (it stays a fade); this screen holds the switch itself.
 gui.set_position(self.panel,vmath.vector3(motion.travel((1-k)*12),0,0))
 local saved=self.carry.saved_at and self.time-self.carry.saved_at<1
 local title,body,tone=status.save(store,saved)
 gui.set_text(self.status,title);gui.set_text(self.status_detail,body)
 local c=tone=="warning" and require("game.ui.common.tokens").action.danger or T.cyan
 gui.set_color(self.status,vmath.vector4(c[1],c[2],c[3],1))
 if self.status_id~=title then
  self.status_id=title
  if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_SETTINGS_SAVE_STATE "..title:gsub(" ","_")) end
 end
end
local function switch(self,to,zone)
  if to==self.carry.category then self.carry.zone=zone or "options";self.carry.row=self.carry.first;view.focus(self,self.row_start);return end
 self.carry.switch={to=(to-1)%#model.categories+1,at=self.time,zone=zone or "options"};audio.cue()
end
local function remember(self)
 local c=self.carry
 if self.focus<=6 then c.zone="categories"
 elseif self.tabs and self.focus<self.row_start then c.zone="tabs"
 elseif self.focus<=self.row_end then c.zone="options";c.row=self.rows[self.focus-self.row_start+1].index
 else c.zone="command";c.command_focus=self.buttons[self.focus].command end
end
local function move(self,dir)
 local c=self.carry
 if self.focus>=self.row_start and self.focus<=self.row_end then
  local index=self.rows[self.focus-self.row_start+1].index;local to=index+dir
  if to>=1 and to<=#self.definitions then
   c.row=to;c.zone="options";local first=model.window(c.first,to,#self.definitions)
   if first~=c.first then c.first=first;rebuild(self) else view.focus(self,self.focus+dir) end
   return
  elseif to<1 then view.focus(self,self.tabs and self.tabs[c.tab] or c.category);remember(self);return end
 elseif self.focus<=6 then
  local to=self.focus+dir
  if to>=1 and to<=6 then view.focus(self,to);c.zone="categories";return end
  view.focus(self,dir>0 and #self.buttons or self.row_start);remember(self);return
 end
 view.focus(self,self.focus+dir);remember(self)
end
local function change(self,d,dir)
 if d.disabled then audio.play("disabled");return end
 if d.type=="button" then
  local kind=d.id:match("^reset_bindings:(.+)")
  if kind then dialogs.open(self,"bindings",{kind=kind}) else flow.leave(self,d.id,false) end
 elseif d.type=="binding" then
  state.settings_binding={kind=d.kind,action=d.action};dialogs.open(self,"capture")
 else
  local old=schema.get(state.settings,d.id);local value=model.adjust(d,old,dir)
  if value==old then audio.play("disabled");return end
  schema.set(state.settings,d.id,value);self.carry.saved_at=self.time
  state.settings_controls_changed=d.category=="controls";view.send("save_settings",true)
  -- The window mode needs one engine restart (see core/preferences/display.lua); a paused race keeps running and applies it next launch.
  if d.id=="graphics.display_mode" and not state.pause_ui and require("game.core.preferences.display").mismatch(state.settings) then
   dialogs.open(self,"display",{mode=value});return
  end
  if d.renderer and not state.pause_ui and require("game.core.preferences.renderer").mismatch(state.settings) then
   dialogs.open(self,"renderer",{value=value});return
  end
  -- FULLSCREEN <-> BORDERLESS needs no restart: the window manager's fullscreen state is switched at once (Linux/X11).
  if d.id=="graphics.display_mode" then require("game.core.preferences.display").start_wm(state.settings) end
  if d.category=="audio" and d.type=="slider" then
   view.send("audio_preview:"..d.key..":"..(dir>0 and "up" or "down"),true)
   if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print(string.format("SHELL_VOLUME %s %.2f",d.key,value)) end
  else audio.cue() end
 end
end
function M.action(self,name,action)
 if flow.blocked(self) or self.carry.switch then return end
 if name:match("^binding:") then dialogs.capture(self,name:sub(9));return end
 if self.carry.dialog then
  if name=="back" then dialogs.close(self)
  elseif name=="up" or name=="down" or name=="left" or name=="right" then
   local count=#self.buttons-self.modal_start+1;view.focus(self,self.modal_start+(self.focus-self.modal_start+1)%count)
  elseif name=="confirm" then local cmd=dialogs.target(self,action);if cmd=="dialog_yes" then dialogs.accept(self) elseif cmd=="dialog_no" then dialogs.close(self) end end
  return
 end
 if name=="page_next" or name=="page_prev" then switch(self,self.carry.category+(name=="page_next" and 1 or -1));return end
 if name=="wheel_up" or name=="wheel_down" then
  if action and action.x and not gui.pick_node(self.options_box,action.x,action.y) then return end
  local target=self.carry.row+(name=="wheel_up" and -1 or 1)
  if target<1 or target>#self.definitions then return end
  if self.focus<self.row_start or self.focus>self.row_end then view.focus(self,self.row_start+self.carry.row-self.carry.first) end
  move(self,name=="wheel_up" and -1 or 1);return
 end
 if name=="up" or name=="down" then move(self,name=="up" and -1 or 1);return end
 if name=="back" then flow.leave(self,state.settings_return=="PAUSE" and "settings_back" or "main_menu",true);return end
 local command,why
 if name=="confirm" then
  if view.carried(action) then return end      -- the second half of a double tap that opened Settings (no effect measured, kept uniform with the other screens)
  command,why=view.target(self,action);remember(self)
 elseif name=="left" or name=="right" then command=view.command(self) else return end
 if why=="disabled" then audio.play("disabled");return end
 local cat=command and command:match("^category:(%d+)")
 if cat then if name=="confirm" or name=="right" then switch(self,tonumber(cat)) end;return end
 local tab=command and command:match("^tab:(%d+)")
 if tab then
  self.carry.tab=name=="confirm" and tonumber(tab) or (tonumber(tab)-1+(name=="left" and -1 or 1))%3+1
  self.carry.zone=name=="confirm" and "options" or "tabs";self.carry.row=1;self.carry.first=1;rebuild(self);return
 end
 local b=self.buttons[self.focus];local d=b and b.definition
 if d then change(self,d,name=="left" and -1 or widgets.direction(self.rows[self.focus-self.row_start+1],action));return end
 if name=="left" then view.focus(self,self.carry.category);self.carry.zone="categories";return end
 if name~="confirm" then return end
 if command=="settings_exit" then M.action(self,"back",{})
 elseif command=="retry_save" then self.carry.saved_at=self.time;view.send("save_settings",true)
 elseif command=="new_profile" then dialogs.open(self,"new_profile")
 elseif command=="restore_backup" then
  local ok=store.restore_backup()
  if ok then state.settings=store.current;self.carry.saved_at=self.time;audio.cue() else audio.play("disabled") end
  rebuild(self)
 elseif command=="reset_category" then dialogs.open(self,"category",{category=category(self)})
 elseif command=="reset_all" then dialogs.open(self,"all")
 elseif command and command:match("^preset:") then model.apply_preset(state.settings,category(self),tonumber(command:sub(8)));self.carry.saved_at=self.time;view.send("save_settings",true);audio.cue() end
end
return M
