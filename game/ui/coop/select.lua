-- Co-op Mode Select ("YOUR NEXT SET"): the modes as selectable cards (name, what it is, how it is structured), a preview
-- of the focused mode and a short "how co-op counts" strip. Focus order is pinned by tools/validation/coop_probe.py:
-- SINGLE RACE, TOUR, RESUME TOUR (only with a saved tour), BACK TO LOBBY. Copy and numbers come from model.lua.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local audio=require "game.ui.common.audio"
local state=require "game.app.state"
local devices=require "game.core.input.devices"
local model=require "game.ui.coop.model"
local layout=require "game.ui.coop.layout"
local identity=require "game.ui.coop.identity"
local card=require "game.ui.coop.card"
local S=layout.select
local M={}
local CAUTION,INK,DIM={1,.75,.38,1},{.035,.045,.09,1},{.45,.5,.62,1}
local function group(self,layer) local g=view.group(self);gui.set_parent(g,layer.node,false);self.into=g;return g end
local function caption(self,m)
    local cx=S.preview.cx
    view.text(self,cx,S.caption_y,m.caption,24,nil,true)
    controls.fit(view.text(self,cx,S.caption_y-24,m.detail,18,view.muted,true),S.right_w)
end
-- Single Race: the next track's picture, the two racers, and how many tracks are open.
local function single(self,m,layer,accent)
    local g,p=group(self,layer),S.preview
    widgets.card(self,p.cx,p.cy,p.w,p.h,m.single.track.texture,accent)
    local x,y=p.cx-p.w/2+14,p.cy+p.h/2-22
    local c1=widgets.chip(self,x,y,"P1",identity.color(1))
    widgets.chip(self,x+c1.w+8,y,"P2",identity.color(2))
    caption(self,m.single)
    self.into=nil;return g
end
-- Tour: the world's picture with the five-race path laid over its lower edge (done / next / open).
local function tour(self,m,layer,accent)
    local g,p=group(self,layer),S.preview
    widgets.card(self,p.cx,p.cy,p.w,p.h,m.tour.world.texture,accent)
    local sy,n=p.cy-p.h/2+24,#m.tour.stops
    view.box(self,p.cx,sy,p.w,44,{.02,.03,.07,.8})
    local x0,dx=p.cx-p.w/2+40,(p.w-80)/math.max(1,n-1)
    for i,stop in ipairs(m.tour.stops) do
        local x=x0+(i-1)*dx
        if i>1 then view.box(self,x-dx/2,sy,dx-34,2,m.tour.stops[i-1].state=="done" and self.accent or {.3,.35,.5,1}) end
        local d=view.box(self,x,sy,20,20,stop.state=="done" and self.accent or stop.state=="next" and view.white or {.3,.35,.5,1})
        gui.set_rotation(d,vmath.vector3(0,0,45))
        gui.set_outline(view.text(self,x,sy,tostring(stop.number),14,INK,true),vmath.vector4(0,0,0,0))
    end
    caption(self,m.tour)
    self.into=nil;return g
end
local function rules(self,m,layer)
    self.into=layer.node
    local y=S.rules_y
    view.box(self,S.right+S.right_w/2,y,S.right_w,122,{.07,.09,.15,.92});view.box(self,S.right+3,y,6,122,self.accent)
    view.text(self,S.right+24,y+46,"HOW CO-OP COUNTS",18,self.accent)
    for i,line in ipairs(m.rules) do controls.fit(view.text(self,S.right+24,y+24-(i-1)*21,line,18,view.muted),S.right_w-48) end
    for n,b in ipairs(m.band) do
        local row,lost=594-(n-1)*26,b.status=="lost"
        local label=controls.text_right(self,1210,row,lost and b.label.."  DISCONNECTED" or b.label,18,lost and card.WARN or view.white)
        controls.text_right(self,1210-view.text_width(label)-16,row,"PLAYER "..n,14,identity.color(n))
    end
    self.into=nil
end
function M.enter(self)
    local snap=model.snapshot()
    local m=model.select{profile=state.settings,cards=snap.cards,ready=devices.ready(),missing=devices.missing(),
        unlock_all=require("game.ui.track_select.model").unlock_all()}
    self.m=m
    chrome.begin(self,{kicker="YOUR NEXT SET",title="CO-OP RACING",subtitle="Race individually. Earn Fans together.",opacity=.96})
    local left,right,ribbon=chrome.layer(self,"left",{delay=.03,dy=-12}),chrome.layer(self,"right",{delay=.09,dx=40}),chrome.layer(self,"ribbon",{delay=.12,dy=10})
    self.into=left.node
    for i,mc in ipairs(m.cards) do
        local y=S.ys[i]
        local b=view.button(self,S.col,y,S.w,mc.title,mc.command,{h=S.card_h,size=28,pad=26,dy=30,marker=false,nudge=false,disabled=m.blocked or nil})
        view.extra(b,view.text(self,S.col+26,y-2,mc.desc,17,m.blocked and DIM or view.muted),S.col+26,y-2)
        view.extra(b,view.text(self,S.col+26,y-30,mc.meta,15,m.blocked and DIM or mc.warn and CAUTION or self.accent),S.col+26,y-30)
    end
    view.button(self,S.col,S.back_y,300,"BACK TO LOBBY","coop_back",{size=24,nudge=false})
    self.into=nil
    rules(self,m,right)
    self.previews={single=single(self,m,right,self.accent),tour=tour(self,m,right,chrome.world_accent(m.tour.world,self.theme_definitions))}
    if m.banner then
        self.into=ribbon.node
        view.box(self,640,S.banner_y,1140,38,{.16,.09,.08,.95});view.box(self,73,S.banner_y,6,38,card.WARN)
        controls.fit(view.text(self,96,S.banner_y,m.banner,18,view.white),1090)
        self.into=nil
        self.focus=#self.buttons    -- the way out of a broken band is the lobby
    end
    chrome.finish(self,model.SELECT_HELP)
end
function M.update(self,dt)
    chrome.update(self,dt)
    local c,T=self.carry,self.time
    local want=self.focus==1 and "single" or self.focus<=#self.m.cards and "tour" or c.shown or "single"
    if want~=c.shown then c.changed=c.shown and T or -10;c.shown=want end
    local k=motion.seg(T-c.changed,0,.2,motion.outcubic)
    for id,g in pairs(self.previews) do
        local on=id==c.shown
        gui.set_position(g,vmath.vector3(on and motion.travel((1-k)*18) or 0,0,0));gui.set_color(g,vmath.vector4(1,1,1,on and k or 0))
    end
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    if name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap on CONTINUE in the lobby must not choose a mode unseen
        local command,why=view.target(self,action)
        if command then view.send(command) elseif why=="disabled" then audio.play("disabled") end
    elseif name=="back" then view.send("coop_back") end
end
return M
