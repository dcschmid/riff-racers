-- Clock-derived motion: rebuilding/reopening never leaves timers or animation callbacks.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local audio=require "game.ui.common.audio"
local state=require "game.app.state"
local calm=require "game.ui.common.calm"
local ambience=require "game.ui.title.ambience"
local layout=require "game.ui.title.layout"
local hud=require "game.ui.title.hud"
local M={}
local LEAVE,FALLBACK=.28,1.2
local DIM={.018,.021,.06}
function M.layout(self,f)
    self.f=f;self.layout=layout.get(f)
    local l=self.layout
    gui.set_size(self.back,vmath.vector3(f.vw+80,f.vh+80,0))
    gui.set_size(self.scrim,vmath.vector3(f.vw*.6,f.vh+80,0));hud.place(self.scrim,f.x0-8,360)
    gui.set_size(self.logo,vmath.vector3(l.width,l.logo_h,0));hud.place(self.logo,l.left+l.width/2,l.logo_y)
    hud.place(self.logo_glow,l.left+l.width*.6,l.logo_y);gui.set_size(self.logo_glow,vmath.vector3(l.width,240,0))
    hud.layout(self,l)
end
function M.enter(self)
    self.carry.keep_clock=true;glow.ensure()
    self.back=view.box(self,640,360,1,1,{DIM[1],DIM[2],DIM[3],1})
    ambience.build(self)
    self.scrim=glow.node(self,"ramp",0,360,100,100,{.012,.014,.04,.42});gui.set_pivot(self.scrim,gui.PIVOT_W)
    self.ui=view.group(self);self.into=self.ui
    self.logo_glow=glow.node(self,"glow",0,0,700,240,{.3,.1,.6,0},true)
    self.logo=view.box(self,0,0,1,1,{1,1,1,0})
    gui.set_texture(self.logo,"title_logo");gui.play_flipbook(self.logo,"riffcharged-racing-logo")
    self.into=nil;hud.build(self)
    M.layout(self,frame.get());hud.prompt(self,view.input_kind(self))
    M.update(self)
end
function M.update(self)
    local f=frame.get()
    if f.rev~=self.f.rev then M.layout(self,f) end
    local c,T,l=self.carry,self.time,self.layout
    if not c.t0 and (state.scene_ready or T>=FALLBACK) then c.t0=T end
    local e=c.t0 and T-c.t0 or 0
    local lc=c.leave_at and T-c.leave_at or nil
    local leave=lc and motion.seg(lc,0,LEAVE,motion.inquad) or 0
    local fade=1-leave
    local kind=view.input_kind(self)
    if kind~=self.kind then hud.prompt(self,kind) end
    gui.set_color(self.ui,vmath.vector4(1,1,1,fade));gui.set_position(self.ui,vmath.vector3(motion.travel(-14*leave),0,0))
    local k=motion.seg(e,.2,.7,motion.outcubic)
    hud.tint(self.logo,{1,1,1},k)
    local s=.97+.03*k;gui.set_scale(self.logo,vmath.vector3(s,s,1))
    local still=calm.flashes()      -- REDUCED STAGE FLASHES: the glow and the prompt hold one level instead of breathing
    hud.tint(self.logo_glow,hud.pink,(.045+.012*(still and .5 or motion.pulse(T,.18)))*k)
    k=motion.seg(e,.5,1,motion.outcubic)
    hud.place(self.head,l.left-motion.travel((1-k)*12),l.headline_y);hud.tint(self.head,{1,1,1},k*fade)
    for i,n in ipairs(self.head_words) do
        hud.tint(n,i==1 and hud.cyan or i==2 and hud.pale or hud.pink,motion.seg(e,.5+(i-1)*.07,.9+(i-1)*.07))
    end
    k=motion.seg(e,.8,1.3,motion.outcubic);hud.tint(self.subtitle,{1,1,1},k*fade)
    hud.place(self.subtitle,l.left-motion.travel((1-k)*8),l.subtitle_y)
    k=motion.seg(e,1.1,1.6,motion.outcubic)
    local pulse=still and .5 or motion.pulse(T,.3)
    hud.tint(self.cta,{1,1,1},k*fade)
    hud.tint(self.prompt,view.white,.86+.14*pulse)
    hud.tint(self.prompt_glow,hud.pink,.12+.06*pulse)
    k=motion.seg(e,.9,1.4);hud.tint(self.footer_group,{1,1,1},k*fade);hud.tint(self.build_label,hud.pale,k*fade*.72)
    local dim=motion.lerp(.86,.08,motion.seg(e,0,1.1,motion.outcubic))
    if lc then dim=motion.lerp(dim,.35,leave) end
    hud.tint(self.back,DIM,dim)
    ambience.update(self,T,motion.seg(e,.1,1.3)*fade)
    if lc and lc>=LEAVE and not c.sent then c.sent=true;view.send("title_done",true) end
end
-- First input starts a fast leave even before the entrance completes.
function M.action(self)
    local c=self.carry
    if c.leave_at then return end
    c.leave_at=self.time;state.title_leaving=true;audio.play("confirm")
end
return M
