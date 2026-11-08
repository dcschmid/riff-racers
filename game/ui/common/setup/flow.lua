-- Shared setup scaffold and guarded departure. Clock-derived motion leaves no timers on rebuild.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local motion=require "game.ui.common.motion"
local widgets=require "game.ui.common.widgets"
local glow=require "game.ui.common.glow"
local skin=require "game.ui.common.setup.skin"
local surface=require "game.ui.common.setup.surface"
local scene=require "game.ui.common.setup.scene"
local T=require "game.ui.common.setup.tokens"
local audio=require "game.ui.common.audio"
local M={direction=1}
function M.begin(self,o)
    o=o or {};local c=self.carry
    c.keep_clock=true;self.f=frame.get();self.core_style=o.core
    self.ui_theme=require("game.ui.common.theme").resolve(o.world,o.environment,self.theme_definitions)
    self.accent=o.core and T.neutral.cyan or T.orange
    self.custom_footer,self.animated,self.no_pop=true,true,true
    self.layers={};glow.ensure();surface.ensure();scene.build(self,o.paused)
    local now=socket.gettime()-self.started;self.time=now
    if c.identity~=o.identity or c.swap_at then
        c.identity=o.identity;c.enter_at=c.swap_at or now;c.swap_at=nil
    end
    self.enter_at=c.enter_at or now;self.direction=c.dir or M.direction
    M.direction=1
    self.ui=M.layer(self,0,-22);self.into=self.ui
end
function M.layer(self,delay,dx)
    local node=view.group(self)
    self.layers[#self.layers+1]={node=node,delay=delay or 0,dx=dx or 26}
    return node
end
function M.finish(self,words,hook,count)
    self.into=nil
    self.help=widgets.help(self,T.safe,self.f.y0+T.footer,count)
    self.help.mode(words);self.help.set(view.input_kind(self))
    for _,cell in ipairs(self.help.cells) do
        if self.core_style then
            local c=T.neutral.navy;gui.set_color(cell.cap,vmath.vector4(c[1],c[2],c[3],1))
        else surface.apply(cell.cap,"button");gui.set_color(cell.cap,vmath.vector4(1,1,1,1)) end
    end
    self.on_device=function(v) v.help.set(view.input_kind(v));if hook then hook(v) end end
    view.finish(self,self.device);skin.update(self,0)
end
function M.leave(self,command,back)
    local c=self.carry
    if c.leave_at or not command then return end
    c.command=command;c.leave_at=self.time;c.back=back and true or false;c.sent=false
    audio.play(back and "back" or require("game.ui.common.commands").sound(command))
end
function M.blocked(self) return self.carry.leave_at~=nil end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then self.f=f;scene.layout(self,f);self.help.move(f.y0+T.footer) end
    local c,tm=self.carry,self.time
    local e=tm-self.enter_at
    local leave=c.leave_at and motion.seg(tm-c.leave_at,0,T.motion.leave,motion.inquad) or 0
    for _,l in ipairs(self.layers) do
        local k=motion.seg(e,l.delay,l.delay+T.motion.enter,motion.outcubic)
        gui.set_position(l.node,vmath.vector3(motion.travel((1-k)*l.dx*self.direction+(c.back and 1 or -1)*leave*28),0,0))
        gui.set_color(l.node,vmath.vector4(1,1,1,k*(1-leave)))
    end
    skin.update(self,dt);scene.update(self,tm)
    if c.leave_at and tm-c.leave_at>=T.motion.leave and not c.sent then
        c.sent=true;M.direction=c.back and -1 or 1
        return c.command
    end
end
-- Same-screen changes need a fresh entrance but must discard their completed leave guard.
function M.swap(self,dir)
    local c=self.carry
    c.leave_at,c.command,c.sent=nil,nil,nil;c.swap_at=self.time;c.dir=dir
end
return M
