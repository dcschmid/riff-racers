-- Local Co-op Lobby ("BUILD YOUR BAND"): one player card per slot, a shared band status with a CONTINUE chip, a small
-- CONNECTED DEVICES panel and a lobby-specific keycap bar. Device rules live in core/input/devices.lua and
-- app/input_router.lua; this module only draws them. The carry ledger keeps the entrance and the status-change
-- animations/sounds from replaying when every input rebuilds the view (the first build only records a baseline).
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local controls=require "game.ui.common.controls"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local state=require "game.app.state"
local devices=require "game.core.input.devices"
local model=require "game.ui.coop.model"
local layout=require "game.ui.coop.layout"
local identity=require "game.ui.coop.identity"
local cues=require "game.ui.coop.cues"
local card=require "game.ui.coop.card"
local M={}
local WARN=card.WARN
-- Lobby footer words follow what is connected, not the last menu device: the router never feeds this screen nav events.
local function input_kind()
    for _,pad in pairs(devices.pads) do if pad.connected and not pad.unknown then return "both" end end
    return "keyboard"
end
-- Per-slot status ledger and the sounds its changes imply (cues.lua). View time = clock - started (keep_clock).
local function track(self,m)
    local c=self.carry
    local T=devices.clock()-self.started
    local prev=c.ledger
    local led={band=m.status.level=="band",band_at=prev and prev.band_at or -100,notice_at=prev and prev.notice_at or -1}
    local events={}
    for n,mc in ipairs(m.cards) do
        local p=prev and prev[n]
        if p and p.status==mc.status then led[n]=p
        else
            led[n]={status=mc.status,at=prev and T or -100}
            if prev then events[#events+1]=cues.transition(p and p.status or "empty",mc.status) end
        end
    end
    if prev and led.band and not prev.band then led.band_at=T;events[#events+1]="band" end
    local notice=state.lobby_notice
    if notice then
        if prev and notice.at>prev.notice_at then events[#events+1]="refused" end
        led.notice_at=math.max(led.notice_at,notice.at)
    end
    c.ledger=led
    for _,event in ipairs(events) do cues.play(event) end
end
local function status_panel(self,m,layer)
    local L,s=layout,m.status
    local y,tone=L.panel_y,s.level=="lost" and WARN or s.level=="band" and self.accent or view.muted
    self.into=layer.node
    view.box(self,435,y,730,L.panel_h,{.07,.09,.15,.92})
    view.box(self,73,y,6,L.panel_h,tone)
    local headline=view.text(self,100,y+24,s.headline,34,s.level=="band" and self.accent or s.level=="lost" and WARN or view.white)
    controls.fit(headline,450)
    self.headline,self.headline_scale=headline,gui.get_scale(headline).x
    controls.fit(view.text(self,100,y-13,s.sub,18,view.muted),450)
    if s.hint then view.text(self,100,y-37,s.hint,15,self.accent) end
    -- [ CONTINUE ]: lit once every racer is ready; the keycap bar says which key does it.
    local on=s.can_continue
    self.pill=view.box(self,690,y+4,180,48,on and {.15,.32,.42,1} or {.06,.08,.13,.9})
    view.box(self,603,y+4,6,48,on and self.accent or {.3,.34,.44,1})
    view.text(self,690,y+4,"CONTINUE",24,on and view.white or {.45,.5,.62,1},true)
    self.into=nil
end
local function devices_panel(self,m,layer)
    local L,x=layout,830
    self.into=layer.node
    view.box(self,x+190,L.panel_y,380,L.panel_h,{.07,.09,.15,.92})
    view.text(self,x+22,L.panel_y+36,"CONNECTED DEVICES",14,self.accent)
    local list,rows=m.devices,4
    if #list>rows then rows=3 end
    for i=1,math.min(rows,#list) do
        local d=list[i];local y=L.panel_y+12-(i-1)*21
        if d.kind=="keyboard" then icons.keyboard(self,x+30,y,20,view.muted) else icons.gamepad(self,x+30,y,20,view.muted) end
        controls.fit(view.text(self,x+50,y,d.label,16,view.white),150)
        local owner=d.unknown and "UNMAPPED" or d.owner
        controls.text_right(self,x+362,y,owner,14,d.unknown and WARN or d.slot and identity.color(d.slot) or view.muted)
    end
    if #list>rows then view.text(self,x+50,L.panel_y+12-rows*21,"+"..(#list-rows).." MORE",14,view.muted) end
    self.into=nil
end
-- Transient refusal banner (keyboard blocked, slots full); update() fades it out by its age.
local function notice_banner(self)
    local n=state.lobby_notice
    local text=n and model.NOTICE[n.reason]
    if not text then return end
    self.notice=view.group(self);self.into=self.notice
    view.box(self,955,586,510,40,{.16,.09,.08,.95});view.box(self,703,586,6,40,WARN)
    controls.fit(view.text(self,722,586,text,16,view.white),470)
    self.into=nil
    gui.set_color(self.notice,vmath.vector4(1,1,1,0))
end
function M.enter(self)
    local m=model.lobby(model.snapshot())
    track(self,m)
    chrome.begin(self,{kicker="BUILD YOUR BAND",title="LOCAL CO-OP",subtitle="Join with your own device. Confirm again when you're ready.",opacity=.96})
    local cards,status=chrome.layer(self,"cards",{delay=.04,dy=-12}),chrome.layer(self,"status",{delay=.12,dy=-10})
    local rects,appearance,racers=layout.cards(m.slots),model.appearance(state.settings),require "game.content.racers"
    local first_empty
    for n,mc in ipairs(m.cards) do if mc.status=="empty" then first_empty=n;break end end
    self.m,self.cards=m,{}
    for n,mc in ipairs(m.cards) do
        self.cards[n]=card.build(self,mc,rects[n],{parent=cards.node,racer=model.racer(n,racers),appearance=appearance,is_next=n==first_empty})
    end
    status_panel(self,m,status);devices_panel(self,m,status);notice_banner(self)
    chrome.finish(self,model.HELP)
    self.help.set(input_kind())
    self.eq_kick=self.carry.ledger.band_at>=0 and self.carry.ledger.band_at or nil
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local parts={}
        for n,mc in ipairs(m.cards) do parts[n]="p"..n.."="..mc.status..":"..(mc.label or "-") end
        print("SHELL_LOBBY "..table.concat(parts," ").." level="..m.status.level)
    end
end
function M.update(self,dt)
    chrome.update(self,dt)
    local T,led=self.time,self.carry.ledger
    for n,c in ipairs(self.cards) do card.update(c,T,led[n]) end
    local age=T-led.band_at
    local pop=age>=0 and age<.5 and .1*(1-age/.5) or 0
    local k=self.headline_scale*(1+pop)
    gui.set_scale(self.headline,vmath.vector3(k,k,1))
    if self.m.status.can_continue then
        local a=.3+.08*motion.pulse(T,.7)
        gui.set_color(self.pill,vmath.vector4(.15+a*.2,.32+a*.15,.42+a*.1,1))
    end
    if self.notice then
        local n=devices.clock()-state.lobby_notice.at
        gui.set_color(self.notice,vmath.vector4(1,1,1,motion.seg(n,0,.12)*(1-motion.seg(n,2.2,2.6))))
    end
end
return M
