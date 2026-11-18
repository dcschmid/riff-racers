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
        local enter=math.max(motion.seg(T,.12+(i-1)*.035,.34+(i-1)*.035,motion.outcubic),i==self.focus and .9 or 0)
        hud.place(row.group,l.left-motion.travel(12*(1-enter)+18*leave),l.first_y-(i-1)*layout.STEP)
        hud.tint(row.group,{1,1,1},enter*(1-leave))
        hud.tint(row.glow,core.action.primary,.07*row.button.k)
    end
end
return M
