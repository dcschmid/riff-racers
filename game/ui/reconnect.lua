-- A lost input pauses the existing session. Only deliberate confirmation may abandon it.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local dialog=require "game.ui.common.dialog"
local audio=require "game.ui.common.audio"
local core=require "game.ui.common.tokens"
local devices=require "game.core.input.devices"
local state=require "game.app.state"
local pause=require "game.ui.pause.model"
local M={}
local HELP={keyboard={{"ENTER","RECONNECT / RETURN"},{"ESC","MAIN MENU"}},
 gamepad={{"A / START","RECONNECT / RETURN"},{"B","MAIN MENU"}},
 both={{"ENTER / A / START","RECONNECT / RETURN"},{"ESC / B","MAIN MENU"}}}
function M.enter(self)
 self.core_style=true
 chrome.begin(self,{accent=core.action.primary,kicker="YOUR RACE IS ON HOLD",title="RECONNECT CONTROLLER"})
 self.into=self.ui.node
 if state.reconnect_exit_confirm then
  dialog.build(self,pause.confirm_copy("main_menu",state.launch and state.launch.tour),"confirm_no","confirm_yes")
  self.focus=pause.NO
  view.text(self,650,420,"YOUR RACE STAYS PAUSED",28,core.text.primary)
  view.text(self,650,374,"KEEP RACE returns to reconnect.",22,core.text.secondary)
  view.text(self,650,338,"No progress is lost unless you leave.",22,core.text.secondary)
 else
  for i=1,2 do local slot=devices.slots[i];if slot then
   local y=449-(i-1)*100
   view.box(self,640,y,1140,80,core.surface.panel)
   view.text(self,94,y+15,"PLAYER "..i..(slot.lost and " / DISCONNECTED" or " / CONNECTED"),24,slot.lost and core.action.danger or core.action.primary)
   local n=view.text(self,94,y-18,devices.description(i),22,core.text.secondary)
   require("game.ui.common.controls").fit(n,1092)
  end end
  view.text(self,70,245,devices.missing() and "Press Confirm on an available device to reclaim the missing player." or "Controllers restored. Confirm to return.",24,core.text.primary)
  view.text(self,70,199,"Your race remains paused. Back opens the exit confirmation.",22,core.text.secondary)
 end
 self.into=nil
 chrome.finish(self,state.reconnect_exit_confirm and pause.DIALOG_HELP or HELP)
 if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_RECONNECT_DIALOG "..tostring(state.reconnect_exit_confirm==true)) end
end
function M.update(self,dt) chrome.update(self,dt) end
function M.action(self,name,action)
 if not state.reconnect_exit_confirm then return end
 if view.move_row(self,name,pause.NO,pause.YES) or view.move(self,name) then return end
 local command=name=="confirm" and view.target(self,action)
 if name=="back" or command=="confirm_no" then
  state.reconnect_exit_confirm=nil;state.revision=state.revision+1;audio.play("back")
 elseif command=="confirm_yes" then view.send("main_menu") end
end
return M
