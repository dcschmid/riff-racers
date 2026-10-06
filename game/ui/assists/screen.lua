-- Driving Assists ("YOUR DRIVE"): two assist cards with sliding ON/OFF toggles, a detail panel for the focused
-- assist, a progression-promise strip and a bottom bar with the race-difficulty context. Reached from Race Setup
-- (world accent, step-numbered kicker) and from Settings (cyan). Toggling saves through the normal profile path;
-- focus order is unchanged (assists 1-2, BACK 3) and left/right never leave the screen.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local motion=require "game.ui.common.motion"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local icons=require "game.ui.common.icons"
local state=require "game.app.state"
local model=require "game.ui.assists.model"
local panel=require "game.ui.assists.panel"
local dmodel=require "game.ui.difficulty.model"
local L=require "game.ui.difficulty.layout"
local M={}
local CARD={x=70,w=500,h=108,y=451,pitch=120}
local function build_cards(self)
    self.toggles={}
    for i,row in ipairs(self.m.rows) do
        local y=CARD.y-(i-1)*CARD.pitch
        view.button(self,CARD.x,y,CARD.w,row.name,row.id,{h=CARD.h,size=28,pad=24,dy=28,marker=false,nudge=false})
        for j,line in ipairs(widgets.wrap(row.description,40)) do
            if j<=2 then view.text(self,CARD.x+24,y-(j-1)*22,line,16,view.muted) end
        end
        self.toggles[i]=controls.toggle(self,CARD.x+CARD.w-70,y+28,96,40,row.on,{size=18})
    end
end
-- Reassurance, not a warning: a check icon and two short lines.
local function build_promise(self)
    local y=226
    view.box(self,CARD.x+CARD.w/2,y,CARD.w,72,{.06,.1,.14,.92})
    view.box(self,CARD.x+2,y,4,72,self.accent)
    icons.check(self,CARD.x+38,y,34,self.accent)
    view.text(self,CARD.x+66,y+14,model.PROMISE[1],18,view.white)
    view.text(self,CARD.x+66,y-10,model.PROMISE[2],16,view.muted)
    if self.m.tour then view.text(self,CARD.x+66,y-28,model.TOUR_NOTE,14,self.accent) end
end
-- Bottom-left: the committed race difficulty (and the track when opened from Race Setup).
local function build_context(self,world,track)
    local row=self.dm.rows[self.dm.committed]
    view.text(self,L.col,154,"RACE DIFFICULTY",16,self.accent)
    local name=view.text(self,L.col,126,row.name,32)
    local c=(L.TONES[row.tone] or L.TONES.standard).label[2]
    gui.set_color(name,vmath.vector4(c[1],c[2],c[3],1))
    view.text(self,L.col,100,(self.m.from_setup and row.racers.." RACERS  -  " or "").."FANS "..row.fans,18,L.bright)
    if self.m.tour then view.text(self,L.col,78,"CO-OP TOUR",16,view.muted)
    elseif self.m.from_setup then view.text(self,L.col,78,string.upper(track.name).."  -  "..string.upper(world.config.name),16,view.muted) end
end
local function help_words(self)
    local category=self.focus<=self.m.count and "row" or "back"
    if category~=self.category then self.category=category;self.help.mode(category=="row" and model.ROW_HELP or nil) end
end
local function toggle(self,index)
    local row=self.m.rows[index]
    if not row then return end
    model.flip(state.settings,row.id)
    view.send("save_settings")
    self.m=model.build(state.settings,self.opts)
    self.shown=index;panel.show(self,index);self.changed=self.time
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_ASSIST "..row.id.."="..tostring(self.m.rows[index].on)) end
end
function M.enter(self)
    local world,track=require("game.app.flow").selected()
    local c=self.carry;c.keep_clock=true
    -- Opened from Pause: show the paused race's world, and say that assists only change from the next race.
    local paused,launch=state.pause_ui,state.launch
    if paused and launch then
        local catalog=require "game.content.catalog"
        world,track=catalog.world(launch.world_id) or world,catalog.track(launch.track_id) or track
    end
    self.opts={origin=state.assists_return,tour=state.tour_pending,paused=paused,locked=paused and launch and launch.locked}
    self.m=model.build(state.settings,self.opts)
    self.dm=dmodel.build{track=track.runtime,mode=state.mode,committed=state.settings.difficulty,tour=state.tour_pending}
    self.accent=(self.m.from_setup or paused) and L.accent(world) or view.accent
    self.f=frame.get();self.changed=-10
    self.shown=math.max(1,math.min(self.focus,self.m.count))
    view.background(self,paused and .8 or .96,world.menu_background or world.config.environment.sky,"waveform",true)
    self.cursor=controls.cursor(self,self.accent)
    self.ui=view.group(self);self.into=self.ui
    view.header(self,model.kicker(self.m.from_setup and "DIFFICULTY" or nil),"DRIVING ASSISTS")
    controls.context(self,1236,590,self.m.from_setup and dmodel.context{track_name=track.name,world_name=world.config.name,laps=track.laps,tour=self.m.tour}
        or model.context(self.m))
    build_cards(self);build_promise(self);build_context(self,world,track)
    view.button(self,L.buttons.back.x,L.bar_y,L.buttons.back.w,"BACK","assists_back",{size=24,pad=22,nudge=false})
    if state.error then view.text(self,L.panel.x,166,state.error,16,self.accent) end
    self.into=nil
    self.panelg=view.group(self);self.detailg=view.group(self)
    panel.build(self)
    self.custom_footer=true;self.animated=true;self.no_pop=true
    self.help=widgets.help(self,L.col,self.f.y0+30)
    self.help.set(view.input_kind(self))
    self.on_device=function(v) v.help.set(view.input_kind(v)) end
    panel.show(self,self.shown)
    view.finish(self,self.device)
    help_words(self)
end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then self.f=f;view.layout_background(self,f);self.help.move(f.y0+30) end
    local T=self.time
    local k,k2=motion.seg(T,0,.34,motion.outcubic),motion.seg(T,.06,.42,motion.outcubic)
    -- BACK keeps showing the assist that was last in focus.
    local preview=self.focus<=self.m.count and self.focus or self.shown
    if preview~=self.shown then self.shown=preview;panel.show(self,preview);self.changed=T end
    local kp=motion.seg(T-self.changed,0,.22,motion.outcubic)
    gui.set_position(self.ui,vmath.vector3(-(1-k)*30,-(1-k)*14,0));gui.set_color(self.ui,vmath.vector4(1,1,1,k))
    gui.set_position(self.panelg,vmath.vector3((1-k2)*50,0,0));gui.set_color(self.panelg,vmath.vector4(1,1,1,k2))
    gui.set_position(self.detailg,vmath.vector3((1-k2)*50+(1-kp)*18,0,0));gui.set_color(self.detailg,vmath.vector4(1,1,1,k2*kp))
    for i,row in ipairs(self.m.rows) do controls.toggle_set(self.toggles[i],row.on,dt) end
    controls.toggle_set(self.d.big,self.m.rows[self.shown].on,dt)
    help_words(self)
    view.animate_buttons(self,dt)
    controls.cursor_update(self.cursor,self.buttons[self.focus],dt,T,k)
    controls.eq_update(self,T)
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    if name=="back" then view.send("assists_back")
    elseif name=="left" or name=="right" then
        if self.focus<=self.m.count then toggle(self,self.focus) end
    elseif name=="confirm" then
        local command=view.target(self,action)
        for i,row in ipairs(self.m.rows) do
            if row.id==command then toggle(self,i);return end
        end
        view.send(command)
    end
end
return M
