-- Native HUD components keep view.button's command, focus and hit-testing contract.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local glow=require "game.ui.common.glow"
local surface=require "game.ui.common.setup.surface"
local T=require "game.ui.common.setup.tokens"
local hud=require "game.ui.title.hud"
local core=require "game.ui.common.tokens"
local buttons=require "game.ui.common.buttons"
local M={}
local WHITE={1,1,1,1}
function M.text(self,x,y,text,size,c,maxw)
    local n=view.text(self,x,y,text,size or T.body_size,c or T.white)
    gui.set_outline(n,vmath.vector4(.012,.017,.045,.18))
    if maxw then controls.fit(n,maxw) end
    return n
end
function M.display(self,x,y,text,size,c,maxw)
    size=math.max(size,core.type.min)
    local n=M.text(self,x,y,text,size,c)
    gui.set_font(n,"display");gui.set_scale(n,vmath.vector3(size/56,size/56,1))
    if maxw then controls.fit(n,maxw) end
    return n
end
function M.panel(self,x,y,w,h)
    if self.core_style then return view.box(self,x+w/2,y,w,h,core.surface.panel) end
    local n=view.box(self,x+w/2,y,w,h,WHITE);surface.apply(n,"panel");return n
end
function M.button(self,x,y,w,label,command,o)
    o=o or {};local h=o.h or T.button_h
    if self.core_style then return buttons.build(self,x,y,w,label,command,o) end
    local b=view.button(self,x,y,w,label,command,{h=h,size=o.size or 28,pad=o.pad or 30,dy=o.dy,
        marker=false,nudge=o.nudge~=false,disabled=o.disabled,palette={box={WHITE,WHITE},label={T.pale,T.white},bar=T.cyan}})
    b.skin={row=o.row,primary=o.primary,size=o.size or 28}
    surface.apply(b.box,o.row and "row" or o.primary and "primary" or "button")
    b.skin.glow=view.extra(b,glow.node(self,"glow",x+w/2,y,w+60,h+46,{.04,.85,1,0},true),x+w/2,y)
    gui.move_below(b.skin.glow,b.box)
    b.skin.active=view.extra(b,view.box(self,x+w/2,y,w,h,WHITE),x+w/2,y)
    surface.apply(b.skin.active,o.row and "row_focus" or o.primary and "primary" or "focus")
    gui.move_above(b.label,b.skin.active)
    gui.set_enabled(b.bar,false)
    gui.set_font(b.label,"display");gui.set_outline(b.label,vmath.vector4(.012,.017,.045,.18))
    if not o.row then
        b.skin.arrow=view.extra(b,M.display(self,x+17,y,">",24,T.cyan),x+17,y)
        b.pad=o.pad or 38
    end
    return b
end
function M.update(self,dt)
    view.animate_buttons(self,dt,T.motion.focus)
    local contrast=require("game.core.preferences.runtime").get("accessibility.high_contrast")
    for _,b in ipairs(self.buttons) do if b.skin then
        local s,k=b.skin,b.k
        local a=b.selected and T.orange or s.primary and T.orange or T.cyan
        surface.apply(s.active,s.row and (b.selected and "row_selected" or "row_focus") or s.primary and "primary" or "focus")
        hud.tint(b.box,WHITE,b.disabled and .72 or s.primary and .72 or self.settings_skin and .58+.25*k or 1)
        hud.tint(s.active,WHITE,b.disabled and .22*k or math.max(k,b.category_selected and .82 or b.selected and .72 or 0))
        hud.tint(s.glow,a,b.disabled and 0 or (.18*k+(b.selected and .06 or 0)))
        hud.tint(b.label,b.disabled and T.locked or b.selected and T.gold or (contrast or k>.1 or b.category_selected) and T.white or T.pale,1)
        gui.set_enabled(b.bar,contrast and k>.1);if contrast then gui.set_size(b.bar,vmath.vector3(4,b.bh,0)) end
        local scale=(s.size/56)*(1+.015*k)
        gui.set_scale(b.label,vmath.vector3(scale,scale,1))
        if s.arrow then hud.tint(s.arrow,a,s.primary and 1 or k) end
    end end
end
function M.card(self,c,texture)
    if self.core_style then
        local card={cx=c.x,cy=c.y,w=c.w,h=c.h}
        card.glow=glow.node(self,"glow",c.x,c.y,c.w+30,c.h+25,{self.ui_theme.accent[1],self.ui_theme.accent[2],self.ui_theme.accent[3],.06},true)
        view.box(self,c.x,c.y,c.w+8,c.h+8,core.surface.raised)
        card.image=view.image(self,c.x,c.y,c.w,c.h,texture)
        return card
    end
    local card={cx=c.x,cy=c.y,w=c.w,h=c.h}
    card.glow=glow.node(self,"glow",c.x,c.y,c.w+60,c.h+55,{1,.06,.65,.16},true)
    view.box(self,c.x+6,c.y-8,c.w+12,c.h+12,{.006,.01,.026,.7})
    card.image=view.image(self,c.x,c.y,c.w,c.h,texture)
    local border=view.box(self,c.x,c.y,c.w+12,c.h+12,WHITE);surface.apply(border,"frame")
    return card
end
function M.header(self,kicker,title,context)
    local P=self.core_style and T.neutral or T
    M.display(self,T.safe,669,kicker,self.core_style and 18 or 17,P.pale,1080)
    local maxw=context and 875 or 1120
    self.heading=M.display(self,T.safe-2,613,title,T.title_size,P.white,maxw)
    local w=math.min(maxw,view.text_width(self.heading)+12)
    for i,c in ipairs(self.ui_theme and self.ui_theme.colors or {T.cyan,T.magenta,T.orange}) do
        local x=T.safe+(i-1)*w/3
        view.box(self,x+w/6,573,w/3+1,2,c)
    end
    glow.node(self,"glow",T.safe+w*.5,574,w+30,24,{.2,.3,1,.10},true)
    if context then
        local block=controls.context(self,1228,620,context)
        for _,node in ipairs(block) do controls.fit(node,280);gui.set_outline(node,vmath.vector4(0,0,0,.18)) end
        return block
    end
end
function M.chevrons(self,c,active)
    local nodes={}
    for i,sign in ipairs({-1,1}) do
        local x=c.x+sign*(c.w/2+21)
        local box=view.box(self,x,c.y,32,54,self.core_style and core.surface.panel or WHITE)
        if not self.core_style then surface.apply(box,"row_focus") end
        local text=M.display(self,x-11,c.y,sign<0 and "<" or ">",36,self.core_style and core.action.primary or T.cyan)
        for _,n in ipairs({box,text}) do hud.tint(n,n==box and (self.core_style and core.surface.panel or WHITE) or (self.core_style and core.action.primary or T.cyan),active and 1 or .28) end
        nodes[i]=box
    end
    return nodes
end
return M
