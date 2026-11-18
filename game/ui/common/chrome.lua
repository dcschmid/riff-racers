-- Shared scaffold for the polished shell screens (Pause, Controls, Settings, Credits): bleed-aware background, soft
-- focus cursor, an entrance-animated header layer, any number of further animated layers, the device-aware keycap
-- help bar and the per-frame housekeeping that goes with them. It owns no input and no state; every motion is a
-- pure function of view.time (see transition.lua), so a rebuilt view leaves nothing running.
--   chrome.begin(self,o)   o: accent, kicker, title, subtitle, context, opacity/tint/motif or scrim={dim,ramp,tint}
--   chrome.layer(self,name,{delay,dx,dy})  -> {node,x,y,a}; build into it with self.into=layer.node
--   chrome.finish(self,words,hook,o)       help bar + view.finish (call after every button exists); o.error=false: no plain-text device warning
--   chrome.update(self,dt)                 call from the screen's update; returns entrance k, leave progress
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local transition=require "game.ui.common.transition"
local motion=require "game.ui.common.motion"
local scrim=require "game.ui.common.scrim"
local theme=require "game.ui.common.theme"
local M={col=70,bar_y=112}
-- Decorative world colour; callers keep focus/status roles in the Core palette.
function M.world_accent(world,data)
    return theme.resolve(world,nil,data).accent_text
end
-- Primary-action palette (the START RACE look): accent-tinted box, white label.
function M.primary(a)
    return {box={{a[1]*.22+.03,a[2]*.22+.04,a[3]*.22+.06,.95},{a[1]*.55,a[2]*.55,a[3]*.55,1}},label={view.white,view.white},bar=a}
end
M.WARM={box={{.16,.08,.07,.92},{.44,.19,.13,1}},label={{.95,.82,.78,1},view.white},bar={1,.5,.34,1}}
function M.layer(self,name,o)
    o=o or {}
    local layer={node=view.group(self),name=name,delay=o.delay or 0,dx=o.dx or 0,dy=o.dy or 0,x=0,y=0,a=1}
    self.layers[#self.layers+1]=layer
    return layer
end
function M.begin(self,o)
    self.carry.keep_clock=true
    self.f=frame.get();self.layers={}
    self.ui_theme=o.theme or theme.resolve(nil,nil,self.theme_definitions)
    self.accent=o.accent or require("game.ui.common.tokens").action.primary
    if o.scrim then scrim.build(self,o.scrim)
    else view.background(self,o.opacity or .94,o.tint or self.ui_theme.background,o.motif or self.ui_theme.motif,true) end
    for _,bar in ipairs(self.eq or {}) do
        local c=self.ui_theme.accent;gui.set_color(bar.node,vmath.vector4(c[1],c[2],c[3],.18))
    end
    self.cursor=controls.cursor(self,self.accent)
    self.ui=M.layer(self,"ui",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    self.into=self.ui.node
    if o.header then o.header(self,o.kicker,o.title,o.context) else view.header(self,o.kicker,o.title,o.subtitle) end
    if o.context then self.context=controls.context(self,1236,590,o.context) end
    self.into=nil
end
function M.finish(self,words,hook,o)
    local help=M.layer(self,"help")
    self.into=help.node
    self.help=widgets.help(self,M.col,self.f.y0+frame.FOOTER,words and #(words.keyboard or {}),o)
    self.into=nil
    self.help.mode(words)
    self.help.set(view.input_kind(self))
    self.custom_footer,self.animated,self.no_pop=true,true,true
    self.on_device=function(v,device)
        v.help.set(view.input_kind(v))
        if hook then hook(v,device) end
    end
    view.finish(self,self.device)
end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then
        self.f=f;view.layout_background(self,f);scrim.layout(self,f)
        self.help.move(f.y0+frame.FOOTER)
        if self.on_layout then self.on_layout(self,f) end
    end
    local T,leave=self.time,transition.leave(self.time,self.carry.leave_at)
    local main
    for _,l in ipairs(self.layers) do
        local k=transition.enter(T,l.delay)
        main=main or k
        gui.set_position(l.node,vmath.vector3(l.x+motion.travel((1-k)*l.dx),l.y+motion.travel((1-k)*l.dy),0))
        gui.set_color(l.node,vmath.vector4(1,1,1,k*(1-leave)*l.a))
    end
    scrim.fade(self,1-leave)
    view.animate_buttons(self,dt)
    controls.cursor_update(self.cursor,self.buttons[self.focus],dt,T,(main or 1)*(1-leave))
    controls.eq_update(self,T)
    return main or 1,leave
end
return M
