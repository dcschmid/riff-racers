-- Build Your Band: shared pre-race presentation, existing device ownership and a rebuild-safe state ledger.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local flow=require "game.ui.common.setup.flow"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local hud=require "game.ui.title.hud"
local ambience=require "game.ui.main_menu.ambience"
local state=require "game.app.state"
local devices=require "game.core.input.devices"
local model=require "game.ui.coop.model"
local layout=require "game.ui.coop.layout"
local cues=require "game.ui.coop.cues"
local card=require "game.ui.coop.card"
local panels=require "game.ui.coop.panels"
local M={}
local function input_kind()
    local connected=false
    for _,pad in pairs(devices.pads) do if pad.connected and not pad.unknown then connected=true;break end end
    if state.lobby_input_kind=="gamepad" and not connected then return "keyboard" end
    return state.lobby_input_kind or (connected and "both" or "keyboard")
end
local function track(self,m)
    local c=self.carry;local tm=self.time;local prev=c.ledger
    local led={band=m.status.level=="band",band_at=prev and prev.band_at or -100,notice_at=prev and prev.notice_at or -1}
    local events={}
    for n,mc in ipairs(m.cards) do
        local p=prev and prev[n]
        if p and p.status==mc.status then led[n]=p
        else
            led[n]={status=mc.status,from=p and p.status,at=prev and tm or -100}
            if prev then events[#events+1]=cues.transition(p and p.status or "empty",mc.status) end
        end
    end
    if prev and led.band and not prev.band then led.band_at=tm;events[#events+1]="band" end
    local notice=state.lobby_notice
    if notice then
        if prev and notice.at>prev.notice_at then events[#events+1]="refused" end
        led.notice_at=math.max(led.notice_at,notice.at)
    end
    c.ledger=led
    for _,event in ipairs(events) do cues.play(event) end
end
local function notice_banner(self)
    local n=state.lobby_notice;local words=n and model.NOTICE[n.reason]
    if not words then return end
    self.notice=view.group(self);self.into=self.notice
    skin.panel(self,675,543,553,34)
    controls.fit(skin.text(self,694,543,words,16,card.WARN),515)
    self.into=nil;hud.tint(self.notice,{1,1,1},0)
end
function M.enter(self)
    local m=model.lobby(model.snapshot())
    flow.begin(self,{identity="coop_lobby"});self.accent=T.cyan
    track(self,m)
    skin.header(self,"BUILD YOUR BAND","LOCAL CO-OP")
    skin.text(self,52,539,"Join with your own device. Confirm again when you're ready.",21,T.pale,1120)
    local rects,racers=layout.cards(m.slots),require "game.content.racers"
    self.m,self.cards=m,{}
    for n,mc in ipairs(m.cards) do
        local parent=flow.layer(self,T.motion.stagger*n,n==1 and -26 or 26)
        self.cards[n]=card.build(self,mc,rects[n],{parent=parent,racer=model.racer(n,racers)})
    end
    panels.status(self,m,flow.layer(self,.09,-12))
    panels.devices(self,m,flow.layer(self,.135,12))
    notice_banner(self)
    flow.finish(self,model.HELP)
    self.help.set(input_kind())
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local parts={}
        for n,mc in ipairs(m.cards) do parts[n]="p"..n.."="..mc.status..":"..(mc.label or "-") end
        print("SHELL_LOBBY "..table.concat(parts," ").." level="..m.status.level)
    end
end
function M.update(self,dt)
    flow.update(self,dt)
    local tm,led=self.time,self.carry.ledger
    for n,c in ipairs(self.cards) do card.update(c,tm,led[n]) end
    if self.m.status.can_continue then
        local age=tm-led.band_at
        local sweep=1-motion.seg(age,0,.3,motion.outcubic)
        hud.tint(self.continue_glow,T.orange,.10+.04*(require("game.ui.common.calm").flashes() and .5 or motion.pulse(tm,.65))+.12*sweep)
        ambience.update(self,tm,.68)
    else
        hud.tint(self.continue.skin.arrow,T.locked,.4)
    end
    if self.notice then
        local age=devices.clock()-state.lobby_notice.at
        hud.tint(self.notice,{1,1,1},motion.seg(age,0,.12)*(1-motion.seg(age,2.2,2.6)))
    end
end
return M
