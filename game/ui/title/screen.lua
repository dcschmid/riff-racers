-- Title: left-aligned logo column over a large, offset 3D stage (camera pose in showcase/pose.lua),
-- ambient motion (title/ambience.lua), a pulsing prompt and a ~0.4 s leave into the main menu.
-- All motion is derived from view.time; carry keeps the entrance/leave state across rebuilds.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local audio=require "game.ui.common.audio"
local state=require "game.app.state"
local ambience=require "game.ui.title.ambience"
local M={}
local LEAVE,FALLBACK=.42,1.2
local Y={eyebrow=486,logo=424,rule=362,sub=326,prompt=176}
local DIM={.024,.032,.07}
local PROMPTS={keyboard="PRESS ANY KEY",gamepad="PRESS ANY BUTTON",both="PRESS ANY KEY OR BUTTON"}
local function place(node,x,y) gui.set_position(node,vmath.vector3(x-640,y-360,0)) end
local function tint(node,c,a) gui.set_color(node,vmath.vector4(c[1],c[2],c[3],a)) end
local function set_prompt(self,kind)
    self.kind=kind
    gui.set_text(self.prompt,PROMPTS[kind])
    self.prompt_w=view.text_width(self.prompt,self.prompt_scale)
    gui.set_size(self.prompt_glow,vmath.vector3(self.prompt_w+160,96,0))
end
function M.layout(self,f)
    self.f=f
    local L=frame.safe(f).left
    self.left,self.bottom=L,frame.safe(f).bottom
    self.right=frame.safe(f).right
    gui.set_size(self.back,vmath.vector3(f.vw+80,f.vh+80,0));place(self.back,640,360)
    gui.set_size(self.scrim,vmath.vector3(f.vw*.62+40,f.vh+80,0));place(self.scrim,f.x0-40,360)
end
function M.enter(self)
    self.carry.keep_clock=true
    glow.ensure()
    self.f=frame.get()
    self.back=view.box(self,640,360,1,1,{DIM[1],DIM[2],DIM[3],.9})
    self.scrim=glow.node(self,"ramp",0,360,100,100,{0,0,0,.74});gui.set_pivot(self.scrim,gui.PIVOT_W)
    ambience.build(self)
    self.ui=view.group(self);self.into=self.ui
    self.eyebrow=view.text(self,0,Y.eyebrow,"MUSIC IS YOUR MOMENTUM",22,view.accent)
    self.logo_glow=glow.node(self,"glow",0,Y.logo,820,300,{.49,.85,1,0},true)
    self.logo=view.text(self,0,Y.logo,sys.get_config_string("project.title",""),100)
    self.logo_scale0=gui.get_scale(self.logo).x
    self.rule=view.box(self,0,Y.rule,250,5,view.accent);gui.set_pivot(self.rule,gui.PIVOT_W)
    self.sub=view.text(self,0,Y.sub,"DRIFT INTO A NEW WORLD",24,view.muted)
    self.prompt_glow=glow.node(self,"glow",0,Y.prompt,400,96,{.49,.85,1,0},true)
    self.prompt=view.text(self,0,Y.prompt,"",26,view.white);self.prompt_scale=gui.get_scale(self.prompt).x
    self.prompt_line=view.box(self,0,Y.prompt-24,100,3,view.accent);gui.set_pivot(self.prompt_line,gui.PIVOT_W)
    -- Not named `footer`: view.device() rewrites view.footer with the control prompt.
    self.credit=view.text(self,0,0,"AN ARCADE RACING MIX",18,view.muted)
    self.build_label=view.text(self,0,0,require("game.core.build_info").label(),16,view.muted)
    gui.set_pivot(self.build_label,gui.PIVOT_E)
    self.into=nil
    M.layout(self,self.f)
    set_prompt(self,view.input_kind(self))
end
function M.update(self)
    local f=frame.get()
    if f.rev~=self.f.rev then M.layout(self,f) end
    local c,T,L=self.carry,self.time,self.left
    -- Entrance starts when the 3D scene is up (or after a short fallback) so a load hitch can't eat it.
    if not c.t0 and (state.scene_ready or T>=FALLBACK) then c.t0=T end
    local e=c.t0 and T-c.t0 or 0
    local lc=c.leave_at and T-c.leave_at or nil
    local leave=lc and motion.seg(lc,.05,LEAVE,motion.inquad) or 0
    local fade=1-leave
    local kind=view.input_kind(self)
    if kind~=self.kind then set_prompt(self,kind) end
    local function enter(t0,t1,dx) local k=motion.seg(e,t0,t1,motion.outcubic);return k,L-(1-k)*dx end
    gui.set_position(self.ui,vmath.vector3(-40*leave,0,0));gui.set_color(self.ui,vmath.vector4(1,1,1,fade))
    local k,x=enter(0,.5,30);place(self.eyebrow,x,Y.eyebrow);tint(self.eyebrow,view.accent,k)
    k,x=enter(.12,.8,60);place(self.logo,x-4,Y.logo);tint(self.logo,view.white,k)
    local s=self.logo_scale0*(1.05-.05*k);gui.set_scale(self.logo,vmath.vector3(s,s,1))
    place(self.logo_glow,x+250,Y.logo);tint(self.logo_glow,view.accent,.1*k)
    k=motion.seg(e,.55,1.05,motion.outcubic);place(self.rule,L,Y.rule);gui.set_size(self.rule,vmath.vector3(250*k,5,0))
    k,x=enter(.8,1.3,20);place(self.sub,x,Y.sub);tint(self.sub,view.muted,k)
    -- Prompt: gentle opacity pulse, breathing underline and glow; punches up when input arrives.
    k=motion.seg(e,1.1,1.6,motion.outcubic)
    local pulse=motion.pulse(T,.8)
    local punch=lc and motion.seg(lc,0,.12,motion.outback) or 0
    local alpha=k*(lc and 1 or .72+.28*pulse)
    local ps=self.prompt_scale*(1+.16*punch)
    place(self.prompt,L,Y.prompt);gui.set_scale(self.prompt,vmath.vector3(ps,ps,1));tint(self.prompt,view.white,alpha)
    place(self.prompt_line,L,Y.prompt-24)
    gui.set_size(self.prompt_line,vmath.vector3(self.prompt_w*(.9+.1*pulse+.5*punch),3,0));tint(self.prompt_line,view.accent,k*(.6+.4*pulse+punch))
    place(self.prompt_glow,L+self.prompt_w/2,Y.prompt-6);tint(self.prompt_glow,view.accent,k*(.14+.1*pulse+.25*punch))
      k=motion.seg(e,1.2,1.7);place(self.credit,L,self.bottom);tint(self.credit,view.muted,k)
      place(self.build_label,self.right,self.bottom);tint(self.build_label,view.muted,k)
    local dim=motion.lerp(.92,.24,motion.seg(e,0,1.2,motion.outcubic))
    if lc then dim=motion.lerp(dim,.55,motion.seg(lc,0,LEAVE)) end
    tint(self.back,DIM,dim);tint(self.scrim,{0,0,0},.74*(c.t0 and 1 or 0)*motion.seg(e,0,.8))
    ambience.update(self,T,motion.seg(e,.2,1.4)*fade)
    if lc and lc>=LEAVE and not c.sent then c.sent=true;view.send("title_done",true) end
end
-- First press of any kind (confirm, back, direction, click) starts the leave; later ones are ignored.
function M.action(self)
    local c=self.carry
    if c.leave_at then return end
    c.leave_at=self.time
    state.title_leaving=true
    audio.play("confirm")
end
return M
