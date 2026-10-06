-- Race Difficulty ("03 / SET YOUR STAGE"): five tier cards on the left, a detail panel for the previewed tier on
-- the right and a bottom action bar with the committed summary. Focus order is unchanged (tiers 1-5, START RACE,
-- DRIVING ASSISTS, BACK); Enter on a tier commits it, moving focus only previews it. Layout lives in layout.lua,
-- data in model.lua (pure, unit-tested), cards.lua / detail.lua build the two halves. All motion derives from
-- view.time; the entrance and the preview slide run once and survive same-screen rebuilds (carry).
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local motion=require "game.ui.common.motion"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local state=require "game.app.state"
local difficulty=require "game.core.race.difficulty"
local model=require "game.ui.difficulty.model"
local L=require "game.ui.difficulty.layout"
local cards=require "game.ui.difficulty.cards"
local detail=require "game.ui.difficulty.detail"
local M={}
local GUIDANCE="Opponent strength and rewards. Driving Assists are independent."
local function build_pill(self)
    local p=L.pill
    view.box(self,L.col+280,p.y,560,p.h,{.07,.09,.15,.9})
    view.box(self,L.col+2,p.y,4,p.h,self.accent)
    view.text(self,L.col+18,p.y,GUIDANCE,18,view.muted)
end
local function build_summary(self)
    local s={}
    s.kicker=view.text(self,L.col,154,"SELECTED",16,self.accent)
    s.name=view.text(self,L.col,126,"",32)
    s.stats=view.text(self,L.col,100,"",18,L.bright)
    s.assists=view.text(self,L.col,78,"",16,view.muted)
    self.sum=s
end
local function build_actions(self)
    local a,B=self.accent,L.buttons
    local primary={box={{a[1]*.22+.03,a[2]*.22+.04,a[3]*.22+.06,.95},{a[1]*.55,a[2]*.55,a[3]*.55,1}},label={view.white,view.white},bar=a}
    -- The row is tightly packed, so a focused button does not nudge into its neighbour.
    view.button(self,B.start.x,L.bar_y,B.start.w,"START RACE","launch_race",{size=24,pad=22,nudge=false,palette=primary})
    view.button(self,B.assists.x,L.bar_y,B.assists.w,"DRIVING ASSISTS","assists",{size=24,pad=22,nudge=false})
    view.button(self,B.back.x,L.bar_y,B.back.w,"BACK","setup_back",{size=24,pad=22,nudge=false})
end
-- The committed tier: summary block, radio dots and the panel's SELECTED/hint line.
local function refresh(self)
    local row=self.m.rows[self.m.committed]
    local s=self.sum
    gui.set_text(s.name,row.name)
    local c=(L.TONES[row.tone] or L.TONES.standard).label[2]
    gui.set_color(s.name,vmath.vector4(c[1],c[2],c[3],1))
    gui.set_text(s.stats,row.racers.." RACERS  -  FANS "..row.fans..(row.note and ("  -  "..row.note) or ""))
    gui.set_text(s.assists,"ASSISTS  "..model.assists_line(state.settings.assists))
    cards.mark(self,self.m.committed)
    detail.label(self)
end
local function commit(self,id)
    state.settings.difficulty=id
    view.send("save_settings");view.focus(self,difficulty.index(id))
    self.m.committed=difficulty.index(id);self.commit_at=self.time
    refresh(self)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_DIFFICULTY "..id) end
end
-- Keycap words: tier rows say SELECT, the action buttons keep the widget's CONFIRM words.
local function help_words(self)
    local category=self.focus<=self.m.count and "tier" or "action"
    if category~=self.category then self.category=category;self.help.mode(category=="tier" and model.TIER_HELP or nil) end
end
function M.enter(self)
    local world,track=require("game.app.flow").selected()
    local c=self.carry;c.keep_clock=true
    self.accent=L.accent(world)
    self.m=model.build{track=track.runtime,mode=state.mode,committed=state.settings.difficulty,tour=state.tour_pending}
    -- First build focuses the committed tier; a same-screen rebuild (controller connect, failed save) keeps focus.
    if not c.entered then self.focus=self.m.committed;c.entered=true end
    self.f=frame.get();self.changed=-10
    view.background(self,.96,world.menu_background or world.config.environment.sky,"waveform",true)
    self.cursor=controls.cursor(self,self.accent)
    self.ui=view.group(self);self.into=self.ui
    view.header(self,"03 / SET YOUR STAGE","RACE DIFFICULTY")
    build_pill(self)
    controls.context(self,1236,590,model.context{track_name=track.name,world_name=world.config.name,laps=track.laps,tour=self.m.tour})
    cards.build(self,self.m)
    build_summary(self);build_actions(self)
    if state.error then view.text(self,L.panel.x,166,state.error,16,self.accent) end
    self.into=nil
    self.panelg=view.group(self);self.detailg=view.group(self)
    detail.build(self)
    self.custom_footer=true;self.animated=true;self.no_pop=true
    self.help=widgets.help(self,L.col,self.f.y0+30)
    self.help.set(view.input_kind(self))
    self.on_device=function(v) v.help.set(view.input_kind(v));detail.label(v) end
    self.shown=model.preview(self.m,self.focus)
    detail.show(self,self.shown)
    view.finish(self,self.device)
    refresh(self);help_words(self)
end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then self.f=f;view.layout_background(self,f);self.help.move(f.y0+30) end
    local T=self.time
    local k,k2=motion.seg(T,0,.34,motion.outcubic),motion.seg(T,.06,.42,motion.outcubic)
    local preview=model.preview(self.m,self.focus)
    if preview~=self.shown then self.shown=preview;detail.show(self,preview);self.changed=T end
    local kp=motion.seg(T-self.changed,0,.22,motion.outcubic)
    gui.set_position(self.ui,vmath.vector3(-(1-k)*30,-(1-k)*14,0));gui.set_color(self.ui,vmath.vector4(1,1,1,k))
    gui.set_position(self.panelg,vmath.vector3((1-k2)*50,0,0));gui.set_color(self.panelg,vmath.vector4(1,1,1,k2))
    gui.set_position(self.detailg,vmath.vector3((1-k2)*50+(1-kp)*18,0,0));gui.set_color(self.detailg,vmath.vector4(1,1,1,k2*kp))
    detail.bars(self,motion.seg(T-self.changed,.04,.5,motion.outcubic))
    cards.update(self,T);help_words(self)
    view.animate_buttons(self,dt)
    controls.cursor_update(self.cursor,self.buttons[self.focus],dt,T,k)
    controls.eq_update(self,T)
end
function M.action(self,name,action)
    if view.move(self,name) or view.move_row(self,name,self.m.count+1,#self.buttons) then return end
    if name=="back" then view.send("setup_back")
    elseif name=="confirm" then
        local command=view.target(self,action)
        local id=command and command:match("^difficulty:(.+)")
        if id then commit(self,id) else view.send(command) end
    end
end
return M
