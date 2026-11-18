-- Progression banner of the PERFORMANCE page: NEW TRACK UNLOCKED (with the track preview and "Heavy Metal — Track 02"),
-- WORLD COMPLETE or PERFECT SET (all gold). World and perfect banners are larger and brighter. The banner fills the rectangle
-- it is given (the page stacks it under the other sections); everything is laid out from its left edge.
local view=require "game.ui.common.view"
local icons=require "game.ui.common.icons"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local L=require "game.ui.results.layout"
local M={}
local BARS=16
local function at(dx,dy) return 640+dx,360+dy end
local function text(self,dx,dy,...) local x,y=at(dx,dy);return view.text(self,x,y,...) end
local function box(self,dx,dy,w,h,c) local x,y=at(dx,dy);return view.box(self,x,y,w,h,c) end
-- rect: {x,y,w,h} with y the vertical centre (canvas, y up). Returns nil when there is nothing to announce.
function M.build(self,m,rect)
    local b=m.banner
    if b.kind=="none" then return end
    local B=rect
    local strong=b.kind=="world" or b.kind=="perfect"
    local tone=b.kind=="perfect" and icons.colors.gold or self.accent
    local P={kind=b.kind,strong=strong,h=B.h,tone={tone[1],tone[2],tone[3],1},bars={},calm=require("game.ui.common.calm")()}
    local cx,cy=B.x+B.w/2,B.y
    local lx=-B.w/2
    P.glow=glow.node(self,"glow",cx,cy,B.w*1.15,B.h*1.9,{tone[1],tone[2],tone[3],0},true)
    P.g=L.pivot(self,cx,cy);self.into=P.g
    box(self,0,0,B.w,B.h,{.07,.09,.15,.96});box(self,lx+3,0,6,B.h,P.tone)
    if b.kind=="track" then
        local ih=B.h-16;local iw=math.floor(ih*1.75)
        local ix=lx+22+iw/2
        box(self,ix,0,iw+8,ih+8,P.tone)
        if b.texture then local x,y=at(ix,0);view.image(self,x,y,iw,ih,b.texture) end
        local tx=lx+22+iw+24
        text(self,tx,B.h/2-24,b.kicker,18,P.tone)
        L.fit(text(self,tx,B.h/2-56,b.title,32,view.white),B.w-(tx-lx)-20)
        L.fit(text(self,tx,B.h/2-86,b.sub,19,L.bright),B.w-(tx-lx)-20)
        if b.detail and b.detail~="" then L.fit(text(self,tx,B.h/2-108,b.detail,18,view.muted),B.w-(tx-lx)-20) end
    else
        if b.kind=="perfect" then local x,y=at(lx+74,4);icons.trophy(self,x,y,B.h-30,"gold") end
        local tx=lx+(b.kind=="perfect" and 150 or 36)
        text(self,tx,B.h/2-26,b.kicker,18,P.tone)
        L.fit(text(self,tx,B.h/2-62,b.title,46,view.white),B.w-(tx-lx)-20)
        L.fit(text(self,tx,B.h/2-98,b.sub,20,b.kind=="perfect" and P.tone or view.muted),B.w-(tx-lx)-20)
        -- The equalizer sits in the free right part of the banner, clear of the text lines.
        local bx=-lx-24-BARS*18
        for i=1,BARS do
            local base=8+16*math.abs(math.sin(i*.6))
            P.bars[i]={base=base,node=box(self,bx+(i-1)*18,-B.h/2+10,8,base,{P.tone[1],P.tone[2],P.tone[3],.5})}
        end
    end
    self.into=nil
    return P
end
function M.update(P,e,tl)
    if not P then return end
    local t0=tl.banner[1]
    local g=motion.seg(e,t0,t0+.2)
    local sc=.92+.08*L.stage(e,tl.banner,motion.outback)
    gui.set_scale(P.g,vmath.vector3(sc,sc,1));gui.set_color(P.g,vmath.vector4(1,1,1,g))
    -- Brief glow; world/perfect last longer and peak higher, then settle to a faint steady value.
    local env=L.env(e,t0,P.strong and 1.6 or 1.0)
    local peak=P.strong and .45 or .28
    L.alpha(P.glow,P.tone,g*(.08+peak*env))
    for i,bar in ipairs(P.bars) do
        local k=.25+.75*env*(P.calm and .5 or .5+.5*math.sin(e*13+i*.9))
        local hh=bar.base*k
        gui.set_size(bar.node,vmath.vector3(8,hh,0))
        local x,y=gui.get_position(bar.node).x,-P.h/2+10+hh/2
        gui.set_position(bar.node,vmath.vector3(x,y,0))
    end
end
return M
