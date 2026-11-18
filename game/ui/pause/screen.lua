-- Pause ("TAKE A BREATH"): the paused race stays visible behind a left scrim; a menu column on the left, a race-on-hold
-- card on the right. RETRY / TRACK SELECT / MAIN MENU ask first (a dialog that replaces the list inside this screen,
-- NO focused by default); only RESUME (a short fade, then the real resume) returns to the race. Controls and Settings open
-- as nested screens of the pause stack (game.app.pause_flow) and come back here. All decisions live in pause/model.lua.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local dialog=require "game.ui.common.dialog"
local audio=require "game.ui.common.audio"
local motion=require "game.ui.common.motion"
local transition=require "game.ui.common.transition"
local state=require "game.app.state"
local content=require "game.content.catalog"
local model=require "game.ui.pause.model"
local info=require "game.ui.pause.info"
local buttons=require "game.ui.common.buttons"
local focus=require "game.ui.common.focus"
local core=require "game.ui.common.tokens"
local M={}
local MENU={x=70,w=440,y=488,pitch=64}
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
local function menu(self)
    for i,item in ipairs(model.ITEMS) do
        buttons.build(self,MENU.x,MENU.y-(i-1)*MENU.pitch,MENU.w,item.label,item.command,{size=26,primary=i==1})
    end
end
function M.enter(self)
    if require("game.core.session").current and require("game.core.session").current.rewind_player then
        self.rewind_pause=true;return require("game.ui.rewind.pause").enter(self)
    end
    local c,launch=self.carry,state.launch or {}
    self.core_style=true
    local track=launch.track_id and content.track(launch.track_id)
    local world=launch.world_id and content.world(launch.world_id) or content.worlds[state.world_index]
    local accent=core.action.primary
    local theme=require("game.ui.common.theme").resolve(world,track and track.overlay and track.overlay.environment,self.theme_definitions)
    local tint=theme.background
    chrome.begin(self,{theme=theme,accent=accent,scrim={tint=tint,dim=.26,ramp=.72},kicker="TAKE A BREATH",title="PAUSED"})
    self.m=model.info(launch,track,world)
    view.context(self)
    self.body=chrome.layer(self,"body",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    self.into=self.body.node
    if c.confirm then
        local copy=model.confirm_copy(c.confirm,launch.tour)
        dialog.build(self,copy,"confirm_no","confirm_yes")
        -- A dialog always opens on its safe first button (NO), whatever the list behind it had focused.
        self.focus=focus.resolve(view.items(self),"confirm_no")
    else
        menu(self)
        -- Back from Controls / Settings: land on the row that opened them (an index, state.pause_focus). Cancelling a dialog: land on the
        -- row that opened it (its command id, remembered by the focus model); a rebuilt list that no longer offers it falls back to the first row.
        local want=state.pause_focus or c.focus_to
        if want then self.focus=focus.resolve(view.items(self),c.focus_to or want) end
        state.pause_focus,c.focus_to=nil,nil
    end
    self.into=nil
    local panel=chrome.layer(self,"panel",{delay=transition.PANEL_DELAY,dx=transition.PANEL_DX})
    self.into=panel.node;info.build(self,self.m);self.into=nil
    chrome.finish(self,c.confirm and model.DIALOG_HELP or model.HELP)
    if probe() then
        print("SHELL_CONFIRM "..(c.confirm or "none").." depth="..focus.depth(view.context(self)))
        local commands={};for _,item in ipairs(model.ITEMS) do commands[#commands+1]=item.command end
        print("SHELL_PAUSE_ACTIONS "..table.concat(commands,"|"))
    end
end
function M.update(self,dt)
    if self.rewind_pause then return require("game.ui.rewind.pause").update(self,dt) end
    local c=self.carry
    local _,leave=chrome.update(self,dt)
    if c.swap_at then
        -- The body (menu or dialog) fades and slides in when it was swapped; the entrance does not replay.
        local k=motion.seg(self.time-c.swap_at,0,transition.SWAP,motion.outcubic)
        self.body.a,self.body.x=k,motion.travel((1-k)*14)
    end
    if c.leave_at and leave>=1 and not c.sent then c.sent=true;view.send("resume",true) end
end
local function swap(self,confirm,focus_to)
    local c=self.carry
    c.confirm=confirm;c.focus_to=focus_to;c.swap_at=self.time
    state.revision=state.revision+1
end
function M.action(self,name,action)
    -- Pointer motion focuses the button under it, in the list and in the dialog (the Rewind pause has its own screen and takes no hover).
    if name=="hover" then
        if not self.rewind_pause and not self.carry.leave_at then view.hover(self,action.x,action.y) end
        return
    end
    if self.rewind_pause then return require("game.ui.rewind.pause").action(self,name,action) end
    local c=self.carry
    if c.leave_at then return end
    if c.confirm then
        if view.move_row(self,name,model.NO,model.YES) or view.move(self,name) then return end
    elseif view.move(self,name) then return end
    local command
    if name=="confirm" then command=view.target(self,action) end
    local act,arg=model.act(c,name,command)
    if act=="leave" then
        c.leave_at=self.time;audio.play("back")
    elseif act=="open" then
        focus.open(view.context(self),self.buttons[self.focus].command);audio.play("confirm");swap(self,arg,nil)
    elseif act=="cancel" then
        -- The dialog closes onto the row that opened it; without a remembered opener the command itself names the row.
        audio.play("back");swap(self,nil,focus.close(view.context(self)) or c.confirm)
    elseif act=="send" then
        if arg=="help" or arg=="pause_settings" then state.pause_focus=self.focus end
        view.send(arg)
    end
end
return M
