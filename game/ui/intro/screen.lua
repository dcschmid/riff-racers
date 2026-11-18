-- Intro: opening pulse, four genre hits, waveform collapse into the RIFF RACERS logo reveal.
-- Everything is a pure function of view.time (see timeline.lua); skipping or rebuilding the view
-- therefore leaves no timers or tweens behind. Layout follows the real window via common/frame.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local timeline=require "game.ui.intro.timeline"
local genres=require "game.ui.intro.genres"
local M={}
local N,BAR_W,H_MAX=40,5,150
local CY,LABEL_Y,UNDERLINE_Y,TAG_Y=372,520,300,262
local BG={.012,.016,.035,1}
local LOGO_SIZE=92
local PROBE
local function probe() if PROBE==nil then PROBE=require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end return PROBE end     -- development only: SHELL_INTRO_LIGHT
local function place(node,x,y) gui.set_position(node,vmath.vector3(x-640,y-360,0)) end
local function tint(node,c,a) gui.set_color(node,vmath.vector4(c[1],c[2],c[3],a)) end
local function hint_text(kind) return kind=="gamepad" and "B" or (kind=="both" and "ESC / B" or "ESC") end
local function finish(self,natural)
    if self.carry.done then return end
    self.carry.done=true
    view.send("intro_done",natural)
end
function M.layout(self,f)
    self.f=f
    local bigw,bigh=f.vw+80,f.vh+80
    gui.set_size(self.back,vmath.vector3(bigw,bigh,0));gui.set_size(self.flash,vmath.vector3(f.vw*1.5,f.vh*1.7,0))
    gui.set_size(self.fade,vmath.vector3(bigw,bigh,0))
    self.wave_half=motion.clamp(f.vw/2-110,300,560)
    place(self.back,640,360);place(self.flash,640,CY);place(self.fade,640,360)
    -- Skip hint: key cap + SKIP, right-aligned to the safe area.
    local safe=frame.safe(f)
    gui.set_text(self.cap_text,hint_text(view.input_kind(self)))
    local cap_w=view.text_width(self.cap_text,self.cap_scale)+20
    local skip_w=view.text_width(self.skip_text,self.skip_scale)
    local cap_x=safe.right-skip_w-12-cap_w/2
    place(self.skip_text,safe.right,safe.bottom);place(self.cap,cap_x,safe.bottom);place(self.cap_edge,cap_x,safe.bottom)
    place(self.cap_text,cap_x,safe.bottom)
    gui.set_size(self.cap,vmath.vector3(cap_w,26,0));gui.set_size(self.cap_edge,vmath.vector3(cap_w+2,28,0))
end
function M.enter(self)
    self.carry.keep_clock=true
    glow.ensure()
    self.back=view.box(self,640,360,1,1,BG)
    self.lines={}
    for i=1,6 do
        local line=view.box(self,1000,390,2,850,{.22,.32,.5,.1});gui.set_rotation(line,vmath.vector3(0,0,-23))
        self.lines[i]=line
    end
    self.center_glow=glow.node(self,"glow",640,CY,1000,430,{.49,.85,1,0},true)
    self.halos,self.bars={},{}
    for i=1,N do self.halos[i]=glow.node(self,"glow",640,CY,BAR_W*5,40,{1,1,1,0},true) end
    for i=1,N do self.bars[i]=view.box(self,640,CY,BAR_W,3,view.accent) end
    self.sweep=glow.node(self,"glow",640,CY,140,1300,{1,1,1,0},true);gui.set_rotation(self.sweep,vmath.vector3(0,0,-20))
    self.label=view.text(self,640,LABEL_Y,"",56,nil,true)
    self.label_line=view.box(self,640,LABEL_Y-38,120,3,view.accent)
    self.logo=view.text(self,640,CY,sys.get_config_string("project.title",""),LOGO_SIZE,nil,true)
    self.logo_scale0=gui.get_scale(self.logo).x
    self.logo_w=view.text_width(self.logo,self.logo_scale0)
    self.underline=view.box(self,640-self.logo_w/2,UNDERLINE_Y,0,4,view.accent);gui.set_pivot(self.underline,gui.PIVOT_W)
    self.tag=view.text(self,640,TAG_Y,"FIND YOUR LINE. FEEL THE GROOVE.",24,view.muted,true)
    -- Hint group fades in after about a second; unobtrusive, label font.
    self.hint=view.group(self);self.into=self.hint
    self.cap_edge=view.box(self,0,0,40,28,view.accent);gui.set_color(self.cap_edge,vmath.vector4(.49,.85,1,.45))
    self.cap=view.box(self,0,0,38,26,{.05,.065,.12,1})
    self.cap_text=view.text(self,0,0,"ESC",18,view.white,true);self.cap_scale=gui.get_scale(self.cap_text).x
    self.skip_text=view.text(self,0,0,"SKIP",18,view.muted);gui.set_pivot(self.skip_text,gui.PIVOT_E)
    self.skip_scale=gui.get_scale(self.skip_text).x
    self.into=nil
    -- The flash is a soft radial burst around the logo, not a flat full-screen veil.
    self.flash=glow.node(self,"glow",640,CY,1,1,{1,1,1,0},true)
    self.fade=view.box(self,640,360,1,1,{BG[1],BG[2],BG[3],0})
    M.layout(self,frame.get())
    gui.set_color(self.hint,vmath.vector4(1,1,1,0))
end
local function wave(self,s)
    local T=s.t
    local def=s.genre and genres.list[s.genre]
    local shape=def and def.bar or genres.idle
    local shake=def and def.shake(T,s.hit) or 0
    local half=motion.lerp(self.wave_half,self.logo_w*.72,s.logo_mix)
    local c=s.color
    for i=1,N do
        local p=(i-1)/(N-1)*2-1
        local show=motion.clamp((s.reveal-math.abs(p))/.04)
        local v,dy=shape(p,i,T)
        local h=math.max(3,v*genres.envelope(p)*s.amp*H_MAX)
        local x,y,a=640+shake+p*half*s.span,CY+dy*h,s.alpha*show
        place(self.bars[i],x,y);gui.set_size(self.bars[i],vmath.vector3(BAR_W,h,0));tint(self.bars[i],c,a)
        place(self.halos[i],x,y);gui.set_size(self.halos[i],vmath.vector3(BAR_W*5,h*1.25+24,0));tint(self.halos[i],c,a*.5)
    end
end
function M.update(self)
    local f=frame.get()
    if f.rev~=self.f.rev then M.layout(self,f) end
    local calm=require("game.ui.common.calm").flashes()
    local s=timeline.sample(self.time,calm)
    local c=s.color
    wave(self,s)
    tint(self.center_glow,c,s.glow*.8*(calm and .92 or .85+.15*math.sin(self.time*5)))
    local def=s.genre and genres.list[s.genre]
    if def then
        if self.genre~=s.genre then self.genre=s.genre;gui.set_text(self.label,def.name);tint(self.label_line,def.color,1) end
        local dx,dy,scale,alpha=genres.label(def,s.lt)
        place(self.label,640+dx,LABEL_Y+dy);gui.set_scale(self.label,vmath.vector3(scale,scale,1));tint(self.label,view.white,alpha)
        place(self.label_line,640+dx,LABEL_Y+dy-38);gui.set_size(self.label_line,vmath.vector3(60+70*(s.hit or 0),3,0))
        tint(self.label_line,def.color,alpha*.9)
    else tint(self.label,view.white,0);tint(self.label_line,c,0) end
    if s.sweep then
        place(self.sweep,motion.lerp(self.f.x0-200,self.f.x1+200,s.sweep),CY);tint(self.sweep,{.8,.95,1},.32*math.sin(math.pi*s.sweep))
    else tint(self.sweep,c,0) end
    place(self.logo,640,CY+s.logo_kick);local k=self.logo_scale0*s.logo_scale
    gui.set_scale(self.logo,vmath.vector3(k,k,1));tint(self.logo,view.white,s.logo_alpha)
    place(self.underline,640-self.logo_w/2,UNDERLINE_Y);gui.set_size(self.underline,vmath.vector3(self.logo_w*s.underline,4,0))
    place(self.tag,640,TAG_Y-motion.travel((1-s.tag)*8));tint(self.tag,view.muted,s.tag)
    for i,line in ipairs(self.lines) do
        gui.set_rotation(line,vmath.vector3(0,0,-23));tint(line,{.22,.32,.5},.08+.04*math.sin(self.time*.4+i))
        local x=self.f.x1-30-(i-1)*70+math.sin(self.time*.2+i*1.3)*12;place(line,x,390)
    end
    gui.set_color(self.hint,vmath.vector4(1,1,1,s.hint))
    tint(self.flash,{.85,.95,1},math.min(1,s.flash*2.0));tint(self.fade,BG,s.fade)
    if probe() then
        local light=self.light or {flash=0,sweep=0,scale=0};self.light=light
        light.flash=math.max(light.flash,math.min(1,s.flash*2.0));light.sweep=light.sweep+(s.sweep and 1 or 0);if s.logo_alpha>0 then light.scale=math.max(light.scale,s.logo_scale) end
    end
    if self.time>=timeline.TOTAL then
        if probe() then print(string.format("SHELL_INTRO_LIGHT duration=%.2f flash_max=%.3f sweep_frames=%d logo_scale_max=%.3f flashes=%s motion=%s",self.time,self.light.flash,self.light.sweep,self.light.scale,tostring(calm),tostring(motion.reduced))) end
        finish(self,true)
    end
end
-- Any press skips (confirm, back/ESC/B, direction, click); the hint advertises ESC / B.
function M.action(self) finish(self,false) end
return M
