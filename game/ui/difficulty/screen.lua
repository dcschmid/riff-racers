-- Direct selection and launch on one screen; race rules and persistence use the existing APIs.
local view=require "game.ui.common.view"
local state=require "game.app.state"
local setup=require "game.ui.common.setup.flow"
local skin=require "game.ui.common.setup.skin"
local core=require "game.ui.common.tokens"
local model=require "game.ui.difficulty.model"
local L=require "game.ui.difficulty.layout"
local cards=require "game.ui.difficulty.cards"
local detail=require "game.ui.difficulty.detail"
local M={}
local function refresh(self)
    local row=self.m.rows[self.m.committed]
    cards.mark(self,self.m.committed);detail.show(self,self.m.committed)
    if self.context and not self.m.tour then gui.set_text(self.context[2],string.upper(self.world_name).."  -  "..row.laps.." LAPS") end
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local cards_text={}
        for i,c in ipairs(self.cards) do cards_text[i]=c.row.id..":"..c.button.text:gsub(" ","_")..":"..gui.get_text(c.caption):gsub(" ","_")..":"..(c.feel and gui.get_text(c.feel):gsub(" ","_") or "-") end
        print(string.format("SHELL_DIFFICULTY_SCREEN committed=%d id=%s laps=%d stats=%s context=%s cards=%s",self.m.committed,row.id,row.laps,gui.get_text(self.d.stats):gsub(" ","_"),
            self.context and gui.get_text(self.context[2]):gsub(" ","_") or "none",table.concat(cards_text,"|")))
    end
end
local function select(self,index)
    if index==self.m.committed then return end
    self.m.committed=index
    require("game.ui.common.feedback").mark(self,"difficulty:"..self.m.rows[index].id,"selection")
    state.settings.difficulty=self.m.rows[index].id
    view.send("save_settings",true);refresh(self)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_DIFFICULTY "..state.settings.difficulty) end
end
local function help_words(self)
    local category=self.focus<=self.m.count and "tier" or self.focus==self.m.count+1 and "start" or "action"
    if category~=self.help_category then
        self.help_category=category;self.help.mode(category=="tier" and model.TIER_HELP or category=="start" and model.START_HELP or nil)
    end
end
local function action_button(self,rect,label,command,primary)
    local a=L.actions
    local button=view.button(self,rect.x,a.y,rect.w,label,command,{h=a.h,size=24,marker=false,nudge=false,contrast_label=primary and core.surface.base,
        palette=primary and {box={core.action.primary,core.action.primary},label={core.surface.base,core.surface.base},bar=core.surface.base}
            or {box={core.surface.panel,core.surface.raised},label={core.text.secondary,core.text.primary},bar=core.action.focus}})
    if primary then gui.set_outline(button.label,vmath.vector4(0,0,0,0)) end
    return button
end
function M.enter(self)
    local world,track=require("game.app.flow").selected()
    local c=self.carry
    self.m=model.build{track=track.runtime,mode=state.mode,committed=state.settings.difficulty,tour=state.tour_pending}
    if not c.entered then self.focus=state.difficulty_focus or self.m.committed;state.difficulty_focus=nil;c.entered=true end
    setup.begin(self,{identity="difficulty",world=world,environment=track.overlay and track.overlay.environment})
    self.world_name=world.config.name
    self.context=skin.header(self,"RACE SETUP","CHOOSE YOUR SET",model.context{track_name=track.name,world_name=world.config.name,
        laps=self.m.rows[self.m.committed].laps,tour=self.m.tour})
    cards.build(self,self.m);detail.build(self,track)
    action_button(self,L.actions.start,"START RACE","launch_race",true)
    action_button(self,L.actions.assists,"DRIVING ASSISTS","assists")
    action_button(self,L.actions.back,"BACK","setup_back")
    view.text(self,L.col,164,state.error or ("ASSISTS  "..model.assists_line(state.settings.assists)),18,
        state.error and core.action.danger or core.text.secondary)
    setup.finish(self,model.TIER_HELP);refresh(self);help_words(self)
end
function M.update(self,dt)
    local command=setup.update(self,dt)
    cards.update(self)
    help_words(self)
    if command then view.send(command,true) end
end
function M.action(self,name,action)
    if setup.blocked(self) then return end
    local focus,index=model.move(self.m,self.focus,name)
    if focus then
        if index then select(self,index) end
        view.focus(self,focus);return
    end
    if name=="back" then setup.leave(self,"setup_back",true)
    elseif name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap on RACE SETUP must not start the race unseen
        local command=view.target(self,action)
        local id=command and command:match("^difficulty:(.+)")
        if id then
            if action and action.x then select(self,self.focus) else setup.leave(self,"launch_race") end
        else
            if command=="assists" then state.difficulty_focus=self.m.count+2 end
            setup.leave(self,command,command=="setup_back")
        end
    end
end
return M
