-- Core buttons share the same native hit/focus contract as Race Setup.
local view=require "game.ui.common.view"
local buttons=require "game.ui.common.buttons"
local core=require "game.ui.common.tokens"
local focus=require "game.ui.common.focus"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local hud=require "game.ui.title.hud"
local layout=require "game.ui.main_menu.layout"
local model=require "game.ui.main_menu.model"
local dialog=require "game.ui.common.dialog"
local banner=require "game.ui.common.banner"
local updates=require "game.core.update_check"
local M={}
-- The QUIT question replaces the list (carry.confirm == "quit"); NO is focused whatever the list had focused.
function M.dialog(self)
    local l=self.layout
    self.core_style=true
    dialog.build(self,model.QUIT_COPY,"quit_no","quit_yes",{x=l.left,w=l.dialog_w,top=l.dialog_top,bottom=l.dialog_bottom})
    self.focus=focus.resolve(view.items(self),"quit_no")
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_MAIN_DIALOG quit") end
end
function M.build(self,state)
    self.rows={};self.animated=true
    local l=self.layout
    if self.carry.confirm then return M.dialog(self) end
    -- A series that can be resumed comes first and takes the default focus: continuing it is one Confirm (UI sprint 2, A-05). One that the
    -- championship flow would refuse (changed track list, a driver gone from the roster) is not offered here; the hub explains it (package 04).
    local items=model.items(model.resume_world(state.settings,require("game.core.championship.worlds").available(),
        require("game.core.racers.definitions").available))
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local commands={};for _,item in ipairs(items) do commands[#commands+1]=item[2] end
        print("SHELL_MAIN_ACTIONS "..table.concat(commands,"|"))
    end
    for i,item in ipairs(items) do
        local g=view.group(self);self.into=g
        local row={group=g}
        row.glow=glow.node(self,"glow",640+l.panel_w/2,360,l.panel_w*1.1,80,{.36,.89,1,0},true)
        row.button=buttons.build(self,640,360,l.panel_w,item[1],item[2],
            {h=layout.PANEL_H,size=24,pad=24,primary=i==1})
        self.rows[i]=row
    end
    self.first_command=items[1][2]
    -- ALPHA-15: while the profile is protected (newer or damaged save, failed upgrade) nothing is saved: say so here, not only in Settings.
    self.protect_banner=nil
    local protection=require("game.core.progression.profile").protection()
    if protection then
        self.into=nil
        self.protect_banner=banner.build(self,l.update_left,l.protect_y,l.update_w,"warning",protection.title,protection.short)
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_PROFILE_PROTECTED "..protection.kind.." restore="..tostring(protection.can_restore)) end
    end
    -- The chosen renderer did not start and is back on AUTO (core/preferences/renderer.lua). A protected profile is the more important message.
    local reverted=require("game.core.preferences.renderer").reverted
    if reverted and not protection then
        self.into=nil
        self.protect_banner=banner.build(self,l.update_left,l.protect_y,l.update_w,"warning","RENDERER RESET",reverted.." did not start. AUTO is active.")
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_RENDERER_RESET "..reverted) end
    end
    -- The update notice (ALPHA-14): only while a newer version is known and LATER has not been clicked this session. Not modal: it adds a card and two buttons after the list.
    self.update_notice=updates.notice(updates.target());self.update_banner=nil;self.update_first=nil
    if self.update_notice then
        local title,line=model.update_copy(self.update_notice)
        self.into=nil
        self.update_banner=banner.build(self,l.update_left,l.update_y,l.update_w,"info",title,line)
        self.update_first=#self.rows+1
        for j,item in ipairs(model.update_items()) do
            local g=view.group(self);self.into=g
            local w=j==1 and l.update_visit_w or l.update_later_w
            local row={group=g,slot=j,button=buttons.build(self,640,360,w,item[1],item[2],{h=layout.PANEL_H,size=20,pad=18})}
            self.rows[#self.rows+1]=row
        end
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_UPDATE_NOTICE "..self.update_notice.new.." "..self.update_notice.current.." left="..l.update_left.." right="..l.right.." x0="..self.f.x0.." x1="..self.f.x1.." vw="..self.f.vw.." vh="..self.f.vh) end
    end
    self.into=nil
    -- First build of this visit: land on the row the player left from (state.menu_return, a command id, so a list that gained or lost
    -- CONTINUE CHAMPIONSHIP still finds it); otherwise the first row. A same-screen rebuild (controller connected, F1) keeps the carried focus.
    local c=self.carry
    if not c.entered then
        c.entered=true
        self.focus=focus.resolve(view.items(self),state.menu_return) or 1
        state.menu_return=nil
    end
    -- Back from the QUIT question: the focus returns to the row that opened it.
    if c.focus_to then self.focus=focus.resolve(view.items(self),c.focus_to) or self.focus;c.focus_to=nil end
end
function M.update(self,dt,leave)
    view.animate_buttons(self,dt,core.motion.focus)
    local l,T=self.layout,self.time
    for i,row in ipairs(self.rows) do
      if row.slot then                                  -- the update buttons: fixed under their card, fading in after the list
        local x=row.slot==1 and l.update_left or l.update_left+l.update_visit_w+10          -- buttons are placed by their left edge, like the list rows
        hud.place(row.group,x,l.update_buttons_y)                    -- a fade only: no slide, so REDUCED MOTION has nothing to turn off here
        hud.tint(row.group,{1,1,1},motion.seg(T,.5,.72,motion.outcubic)*(1-leave))
      else
        local enter=math.max(motion.seg(T,.12+(i-1)*.035,.34+(i-1)*.035,motion.outcubic),i==self.focus and .9 or 0)
        hud.place(row.group,l.left-motion.travel(12*(1-enter)+18*leave),l.first_y-(i-1)*layout.STEP)
        hud.tint(row.group,{1,1,1},enter*(1-leave))
        hud.tint(row.glow,core.action.primary,.07*row.button.k)
      end
    end
end
return M
