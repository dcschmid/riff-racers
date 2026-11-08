-- Shared setup surfaces and roster renders. Clock-derived motion survives same-screen rebuilds.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local skin=require "game.ui.common.setup.skin"
local surface=require "game.ui.common.setup.surface"
local T=require "game.ui.common.setup.tokens"
local hud=require "game.ui.title.hud"
local identity=require "game.ui.coop.identity"
local M={WARN={1,.38,.3}}
local strength={empty=.38,joined=.72,ready=1,lost=.45}
local brightness={empty=.72,joined=.91,ready=1,lost=.46}
local strip={empty=.48,joined=.75,ready=1,lost=.48}
local function blend(values,status,previous,k)
    local from=values[previous] or values[status];return from+(values[status]-from)*k
end
local function alpha(c,a) return {c[1],c[2],c[3],a} end
local function box(self,x,y,w,h,c) return view.box(self,640+x,360+y,w,h,c) end
local function text(self,x,y,s,size,c,w) return skin.text(self,640+x,360+y,s,size,c,w) end
local function display(self,x,y,s,size,c,w) return skin.display(self,640+x,360+y,s,size,c,w) end
local function device(self,m,x,pc)
    local tone=m.status=="lost" and M.WARN or T.pale
    if m.status=="empty" then
        if m.accepts.keyboard then
            icons.keyboard(self,640+x+21,392,34,T.pale)
            text(self,x+49,32,"/",22,T.muted)
            icons.gamepad(self,640+x+84,392,38,T.pale)
        else icons.gamepad(self,640+x+55,392,44,T.pale) end
        text(self,x,3,m.accepts.keyboard and "KEYBOARD OR" or "CONTROLLER",18,T.pale,160)
        if m.accepts.keyboard then text(self,x,-19,"CONTROLLER",18,T.pale) end
        text(self,x,-43,m.eligibility,18,m.available and pc or T.muted,160)
    else
        if m.kind=="keyboard" then icons.keyboard(self,640+x+23,392,40,pc)
        else icons.gamepad(self,640+x+23,392,44,tone) end
        text(self,x,-6,m.label or "",19,T.white,174)
        text(self,x,-30,m.status=="lost" and "DISCONNECTED" or "ASSIGNED TO P"..m.number,18,tone,174)
        if m.name and m.status~="lost" then text(self,x,-47,m.name,18,T.muted,174) end
    end
end
function M.build(self,m,rect,ctx)
    local w,h,status=rect.w,rect.h,m.status
    local pc=identity.color(m.number);local tone=status=="lost" and M.WARN or pc
    local warm=m.number%2==0
    local g=view.group(self);gui.set_parent(g,ctx.parent,false)
    gui.set_position(g,vmath.vector3(rect.cx-640,rect.cy-360,0));self.into=g
    local c={group=g,status=status,number=m.number,color=tone,w=w,h=h}
    c.glow=glow.node(self,"glow",640,360,w+70,h+80,alpha(tone,.07),true)
    local base=box(self,0,0,w,h,{1,1,1,1});surface.apply(base,warm and "player_warm" or "player_cool")
    c.frame=box(self,0,0,w,h,{1,1,1,.5});surface.apply(c.frame,warm and "frame_warm" or "frame_cool")
    box(self,-w/2+42,h/2-2,65,5,pc)
    display(self,-w/2+30,h/2-38,"PLAYER "..m.number,44,pc,w-134)
    local badge=box(self,w/2-52,h/2-38,66,38,{1,1,1,1});surface.apply(badge,warm and "primary" or "focus")
    display(self,w/2-72,h/2-38,"P"..m.number,27,T.white)
    text(self,w/2-190,h/2-75,status=="empty" and "OPEN SLOT" or status=="ready" and "LOCKED IN" or status=="lost" and "DEVICE LOST" or "NOT READY",18,status=="lost" and M.WARN or T.pale,165)
    -- One sprite per actual roster assembly; no extra cameras, models or render targets.
    local px=-w/2+178
    glow.node(self,"glow",640+px,264,275,36,alpha(pc,.16),true)
    c.preview=box(self,px,-17,420,236,{1,1,1,1})
    gui.set_texture(c.preview,"coop_previews");gui.play_flipbook(c.preview,"coop-player-"..m.number)
    c.preview_light=glow.node(self,"glow",640+px,375,290,175,alpha(pc,0),true)
    local dx=w/2-184
    device(self,m,dx,pc)
    if status=="lost" then
        text(self,dx,-67,"RECONNECT / TAKE OVER",18,T.pale,170)
        text(self,dx,-87,"CONFIRM TO REJOIN",18,T.pale,170)
    elseif ctx.racer then
        text(self,dx,-67,ctx.racer.driver,18,T.white,170)
        text(self,dx,-87,ctx.racer.kart,18,T.muted,170)
    end
    local sy=-h/2+24
    c.cta=box(self,0,sy,w-38,44,{1,1,1,1});surface.apply(c.cta,warm and "primary" or "focus")
    c.cta_edge=box(self,-w/2+22,sy,4,31,pc)
    if status=="ready" then
        c.check=view.group(self);gui.set_parent(c.check,g,false);gui.set_position(c.check,vmath.vector3(-57,sy,0))
        self.into=c.check;icons.check(self,640,360,27,T.white);self.into=g
        c.prompt=display(self,-25,sy,"READY",32,T.white)
    else
        display(self,-w/2+37,sy,">",32,tone)
        c.prompt=display(self,-w/2+74,sy,m.prompt,24,status=="lost" and M.WARN or T.white,w-110)
    end
    self.into=nil
    return c
end
function M.update(c,tm,led)
    local age=math.max(0,tm-led.at);local s=c.status
    local eased=motion.seg(age,0,T.motion.enter,motion.outcubic)
    local change=1-eased;local flash=(s=="empty" or s=="lost") and 0 or change
    local active,light=blend(strength,s,led.from,eased),blend(brightness,s,led.from,eased)
    hud.tint(c.frame,s=="lost" and M.WARN or {1,1,1},active+.18*flash)
    hud.tint(c.glow,c.color,.035+active*.075+flash*.13)
    hud.tint(c.cta,{1,1,1},blend(strip,s,led.from,eased))
    hud.tint(c.preview,{light,light,light},1)
    hud.tint(c.preview_light,c.color,s=="ready" and .07+.08*change or .05*flash)
    if c.check then local k=motion.seg(age,0,.18,motion.outcubic);gui.set_scale(c.check,vmath.vector3(k,k,1)) end
    local k=motion.seg(age,0,.30,motion.outcubic)
    hud.place(c.cta_edge,640-c.w/2+22+(s=="ready" and k*(c.w-44) or 0),360-c.h/2+24)
end
return M
