local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local audio=require "game.ui.common.audio"
local layout=require "game.ui.main_menu.layout"
local panels=require "game.ui.main_menu.panels"
local hud=require "game.ui.main_menu.hud"
local ambience=require "game.ui.main_menu.ambience"
local title_hud=require "game.ui.title.hud"
local M={}
local LEAVE=.23
function M.layout(self,f)
    self.f=f;self.layout=layout.get(f)
    gui.set_size(self.back,vmath.vector3(f.vw+80,f.vh+80,0))
    gui.set_size(self.scrim,vmath.vector3(640, f.vh+80,0));title_hud.place(self.scrim,f.x0,360)
    gui.set_size(self.floor,vmath.vector3(f.vw+80,68,0));title_hud.place(self.floor,640,f.y0+20)
    hud.layout(self)
end
function M.enter(self,state)
    self.carry.keep_clock=true;self.custom_footer=true;self.no_pop=true;glow.ensure()
    self.ui_theme=require("game.ui.common.theme").resolve(nil,nil,self.theme_definitions)
    self.f=frame.get();self.layout=layout.get(self.f)
    self.back=view.box(self,640,360,1,1,{.012,.017,.05,.16})
    ambience.build(self)
    self.scrim=glow.node(self,"ramp",0,360,640,720,{.012,.018,.048,.7})
    gui.set_pivot(self.scrim,gui.PIVOT_W)
    self.floor=view.box(self,640,20,1,68,{.008,.014,.04,.73})
    panels.build(self,state);hud.build(self,state)
    M.layout(self,self.f);view.finish(self,self.device);M.update(self,0)
end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then M.layout(self,f) end
    local c=self.carry
    local leave=c.leave_at and motion.seg(self.time-c.leave_at,0,LEAVE,motion.inquad) or 0
    panels.update(self,dt,leave);hud.update(self,leave)
    ambience.update(self,self.time,1-.45*leave)
    if c.leave_at and self.time-c.leave_at>=LEAVE and not c.sent then
        c.sent=true;view.send(c.command,true)
    end
end
function M.action(self,name,action)
    local c=self.carry
    if c.leave_at then return end
    if view.move(self,name) then return end
    local command=name=="back" and "title" or name=="confirm" and view.target(self,action)
    if command then
        c.command=command;c.leave_at=self.time
        audio.play(require("game.ui.common.commands").sound(command))
    end
end
return M
