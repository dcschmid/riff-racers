-- Lobby readiness and connected-device feedback; presentation only, driven by the pure lobby model.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local surface=require "game.ui.common.setup.surface"
local icons=require "game.ui.common.icons"
local glow=require "game.ui.common.glow"
local controls=require "game.ui.common.controls"
local T=require "game.ui.common.setup.tokens"
local layout=require "game.ui.coop.layout"
local identity=require "game.ui.coop.identity"
local WARN=require("game.ui.coop.card").WARN
local M={}
function M.status(self,m,parent)
    local y=layout.panel_y;self.into=parent
    skin.panel(self,52,y,756,layout.panel_h)
    local tone=m.lost and WARN or T.cyan
    icons.players(self,89,y+3,42,tone)
    skin.display(self,124,y+21,m.status.headline,30,m.lost and WARN or T.white,415)
    skin.text(self,124,y-12,m.ready.." / "..m.slots.." RACERS READY",20,tone,310)
    if m.lost then skin.text(self,124,y-36,"Reconnect or confirm on an available device.",15,T.pale,420) end
    for n,c in ipairs(m.cards) do
        local x=443+(n-1)*44
        local b=view.box(self,x,y-17,32,32,{1,1,1,1});surface.apply(b,c.status=="ready" and "focus" or "button")
        if c.status=="ready" then icons.check(self,x,y-17,20,identity.color(n))
        else skin.display(self,x-8,y-17,c.status=="lost" and "!" or "P"..n,15,c.status=="lost" and WARN or T.muted) end
    end
    local on=m.status.can_continue
    self.continue=skin.button(self,568,y+4,215,"CONTINUE",nil,{h=56,size=29,primary=on,disabled=not on,nudge=false})
    skin.text(self,585,y-37,on and "CONFIRM TO CONTINUE" or "BOTH RACERS MUST BE READY",13,on and T.gold or T.muted,201)
    self.continue_glow=glow.node(self,"glow",675,y+5,265,90,{T.orange[1],T.orange[2],T.orange[3],0},true)
    gui.move_below(self.continue_glow,self.continue.box)
    self.into=nil
end
function M.devices(self,m,parent)
    local x,y,w=834,layout.panel_y,394;self.into=parent
    skin.panel(self,x,y,w,layout.panel_h)
    skin.text(self,x+21,y+36,"CONNECTED DEVICES",16,T.cyan)
    local rows=math.min(3,#m.devices)
    if #m.devices>3 then rows=2 end
    for i=1,rows do
        local d=m.devices[i];local cy=y+10-(i-1)*24
        local tone=(d.status=="DISCONNECTED" or d.unknown) and WARN or d.slot and identity.color(d.slot) or d.connected and T.cyan or T.muted
        if d.kind=="keyboard" then icons.keyboard(self,x+30,cy,23,T.pale) else icons.gamepad(self,x+30,cy,23,T.pale) end
        skin.text(self,x+51,cy,d.label,16,T.white,148)
        local label=controls.text_right(self,x+w-33,cy,d.status,14,tone)
        controls.fit(label,159)
        glow.node(self,"disc",x+w-20,cy,7,7,{tone[1],tone[2],tone[3],1})
    end
    if #m.devices>rows then skin.text(self,x+51,y-38,"+"..(#m.devices-rows).." MORE DEVICES",14,T.muted,325) end
    self.into=nil
end
return M
