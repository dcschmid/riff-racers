-- Difficulty retains its existing preview/commit rules and linear keyboard/controller order.
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local state=require "game.app.state"
local difficulty=require "game.core.race.difficulty"
local setup=require "game.ui.common.setup.flow"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local model=require "game.ui.difficulty.model"
local L=require "game.ui.difficulty.layout"
local cards=require "game.ui.difficulty.cards"
local detail=require "game.ui.difficulty.detail"
local M={}
local function build_summary(self)
    self.sum={kicker=skin.display(self,L.col,177,"SELECTED",15,T.orange),name=skin.display(self,L.col,148,"",31),
        stats=skin.text(self,L.col,121,"",17,T.pale),assists=skin.text(self,L.col,96,"",16,T.muted)}
end
local function refresh(self)
    local row,s=self.m.rows[self.m.committed],self.sum
    gui.set_text(s.name,row.name)
    local c=(L.TONES[row.tone] or L.TONES.standard).label[2]
    gui.set_color(s.name,vmath.vector4(c[1],c[2],c[3],1))
    gui.set_text(s.stats,row.racers.." RACERS / "..row.laps.." LAPS / FANS "..row.fans)
    gui.set_text(s.assists,"ASSISTS  "..model.assists_line(state.settings.assists))
    cards.mark(self,self.m.committed);detail.label(self)
end
local function commit(self,id)
    state.settings.difficulty=id
    view.send("save_settings");view.focus(self,difficulty.index(id))
    self.m.committed=difficulty.index(id);self.commit_at=self.time
    refresh(self)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_DIFFICULTY "..id) end
end
local function help_words(self)
    local category=self.focus<=self.m.count and "tier" or "action"
    if category~=self.category then self.category=category;self.help.mode(category=="tier" and model.TIER_HELP or nil) end
end
function M.enter(self)
    local world,track=require("game.app.flow").selected()
    local c=self.carry
    self.m=model.build{track=track.runtime,mode=state.mode,committed=state.settings.difficulty,tour=state.tour_pending}
    if not c.entered then self.focus=self.m.committed;c.entered=true end
    self.changed=-10
    setup.begin(self,{identity="difficulty"})
    self.world_name=world.config.name
    self.context=skin.header(self,"03 / SET YOUR STAGE","RACE DIFFICULTY",model.context{track_name=track.name,world_name=world.config.name,laps=self.m.rows[model.preview(self.m,self.focus)].laps,tour=self.m.tour})
    skin.text(self,L.col+14,L.pill.y,"Opponent strength and rewards. Driving Assists are independent.",18,T.pale)
    view.box(self,L.col+2,L.pill.y,3,L.pill.h,T.magenta)
    cards.build(self,self.m);build_summary(self)
    local B=L.buttons
    skin.button(self,B.start.x,L.bar_y,B.start.w,"START RACE","launch_race",{size=25,primary=true,nudge=false})
    skin.button(self,B.assists.x,L.bar_y,B.assists.w,"DRIVING ASSISTS","assists",{size=23,nudge=false,pad=28})
    skin.button(self,B.back.x,L.bar_y,B.back.w,"BACK","setup_back",{size=24,nudge=false,pad=30})
    if state.error then skin.text(self,L.panel.x,151,state.error,15,T.orange,L.panel.w) end
    self.panelg=setup.layer(self,T.motion.stagger);self.detailg=setup.layer(self,T.motion.stagger)
    detail.build(self,track)
    self.shown=model.preview(self.m,self.focus);detail.show(self,self.shown)
    setup.finish(self,nil,detail.label);refresh(self);help_words(self)
end
function M.update(self,dt)
    local command=setup.update(self,dt)
    local preview=model.preview(self.m,self.focus)
    if preview~=self.shown then self.shown=preview;detail.show(self,preview);self.changed=self.time end
    if self.context and not self.m.tour then
        gui.set_text(self.context[2],string.upper(self.world_name).."  -  "..self.m.rows[preview].laps.." LAPS")
    end
    local kp=motion.seg(self.time-self.changed,0,T.motion.swap,motion.outcubic)
    local pos=gui.get_position(self.detailg);pos.x=pos.x+(1-kp)*12;gui.set_position(self.detailg,pos)
    local col=gui.get_color(self.detailg);col.w=col.w*kp;gui.set_color(self.detailg,col)
    detail.bars(self,motion.seg(self.time-self.changed,0,T.motion.stats,motion.outcubic))
    cards.update(self,self.time);help_words(self)
    if command then view.send(command,true) end
end
function M.action(self,name,action)
    if setup.blocked(self) then return end
    if view.move(self,name) or view.move_row(self,name,self.m.count+1,#self.buttons) then return end
    if name=="back" then setup.leave(self,"setup_back",true)
    elseif name=="confirm" then
        local command=view.target(self,action)
        local id=command and command:match("^difficulty:(.+)")
        if id then commit(self,id) else setup.leave(self,command,command=="setup_back") end
    end
end
return M
