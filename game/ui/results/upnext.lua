-- WHAT'S NEXT page: the Fans total, the next-track card (or why the next track is still locked / that the final track is
-- cleared). The shared action row is built by reveal.lua on every detail page.
-- The unlock banner belongs to Performance; this page reads the existing campaign report.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local M={}
local gold={1,.79,.38,1}
local function track_card(self,t,C)
    local ih=150;local iw=math.floor(ih*1.75)
    local ix,top=C.x+18+iw/2,C.y+C.h/2
    local tone=t.open and self.accent or {.34,.4,.54,1}
    view.box(self,ix,C.y,iw+8,ih+8,tone)
    view.image(self,ix,C.y,iw,ih,t.texture)
    if not t.open then
        view.box(self,ix,C.y,iw,ih,{.02,.03,.07,.7})
        icons.lock(self,ix,C.y,56,L.dim)
    end
    local tx=C.x+18+iw+28
    local room=C.w-(tx-C.x)-18
    view.text(self,tx,top-36,t.open and "NEXT TRACK" or "LOCKED",18,tone)
    L.fit(view.text(self,tx,top-80,t.name,34,view.white),room)
    L.fit(view.text(self,tx,top-118,t.line,19,L.bright),room)
    if t.detail~="" then L.fit(view.text(self,tx,top-144,t.detail,18,view.muted),room) end
end
local function hint_card(self,n,C)
    local cx,cy=C.x+70,C.y
    if n.hint==require("game.ui.results.pages").copy.cleared then icons.trophy(self,cx,cy,96,"gold") else icons.lock(self,cx,cy,64,L.dim) end
    for i,line in ipairs(layout.paragraph(words.lines,n.hint,26,C.w-140-18,3,self.measure)) do view.text(self,C.x+140,cy+22-(i-1)*34,line,26,L.bright) end
end
function M.build(self,m)
    local P,n,C={},m.next,L.next_card
    self.measure=self.measure or require("game.ui.credits.measure").new()
    P.fans=view.group(self);self.into=P.fans
    view.text(self,L.left,598,"TOTAL FANS",18,view.muted)
    if n.total then
        P.total=view.text(self,L.left,544,n.total,64,view.white)
        view.text(self,L.left+view.text_width(P.total)+16,534,"FANS",26,view.muted)
    end
    if n.earned then view.text(self,L.left,488,n.earned.." THIS RACE",22,self.accent) end
    self.into=nil
    P.track=view.group(self);self.into=P.track
    if n.track or n.hint then
        widgets.panel(self,C.x,C.y,C.w,C.h)
        if n.track then
            track_card(self,n.track,C)
            if n.hint then
                for i,line in ipairs(layout.paragraph(words.lines,n.hint,18,C.w-36,2,self.measure)) do view.text(self,C.x+18,C.y-C.h/2-24-(i-1)*22,line,18,gold) end
            end
        else hint_card(self,n,C) end
    end
    self.into=nil
    return P
end
function M.update(P,m,e,tl)
    local f=L.stage(e,tl.fans,motion.outcubic)
    gui.set_position(P.fans,vmath.vector3(0,motion.travel((1-f)*-14),0));gui.set_color(P.fans,vmath.vector4(1,1,1,f))
    local t=L.stage(e,tl.track,motion.outcubic)
    gui.set_position(P.track,vmath.vector3(motion.travel((1-t)*-24),0,0));gui.set_color(P.track,vmath.vector4(1,1,1,t))
end
return M
