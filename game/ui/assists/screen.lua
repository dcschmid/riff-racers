-- The profile API and Settings/Pause origins are preserved; only presentation and departures are shared.
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local controls=require "game.ui.common.controls"
local icons=require "game.ui.common.icons"
local state=require "game.app.state"
local setup=require "game.ui.common.setup.flow"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local model=require "game.ui.assists.model"
local panel=require "game.ui.assists.panel"
local dmodel=require "game.ui.difficulty.model"
local core=require "game.ui.common.tokens"
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local L=require "game.ui.difficulty.layout"
local M={}
local CARD={x=L.col,w=512,h=104,y=479,pitch=122}
local function build_cards(self)
    self.toggles={}
    for i,row in ipairs(self.m.rows) do
        local y=CARD.y-(i-1)*CARD.pitch
        skin.button(self,CARD.x,y,CARD.w,row.name,row.id,{h=CARD.h,size=29,pad=25,dy=27,row=true,nudge=false})
        -- measured wrap on the real font (credits/wrap.lua), two lines; a longer copy ends in "..." instead of losing its tail
        local lines=layout.paragraph(words.lines,row.description,panel.BOX.card.size,CARD.w-50,panel.BOX.card.lines,self.measure)
        for j,line in ipairs(lines) do skin.text(self,CARD.x+25,y-5-(j-1)*22,line,18,T.pale,CARD.w-50) end
        -- ON is dark ink on the orange track (white on orange measured 2.5:1), OFF is white on the dark track; the word and the knob side say it too
        self.toggles[i]=controls.toggle(self,CARD.x+CARD.w-72,y+27,108,43,row.on,{size=21,round=true,tau=T.motion.switch,on_color=T.orange,
            label_on=core.surface.base,label_off=core.text.primary})
    end
end
local function build_promise(self)
    local y=250
    skin.panel(self,CARD.x,y,CARD.w,72)
    icons.check(self,CARD.x+33,y,30,T.orange)
    skin.text(self,CARD.x+63,y+13,model.PROMISE[1],18,T.white,CARD.w-85)
    skin.text(self,CARD.x+63,y-10,model.PROMISE[2],18,T.pale,CARD.w-85)
    if self.m.tour then skin.text(self,CARD.x+63,y-28,model.TOUR_NOTE,18,T.orange) end
end
local function build_context(self,world,track)
    local row=self.dm.rows[self.dm.committed]
    skin.display(self,L.col,177,"RACE DIFFICULTY",18,T.orange)
    skin.display(self,L.col,148,row.name,31,(L.TONES[row.tone] or L.TONES.standard).label[2],512)
    skin.text(self,L.col,121,(self.m.from_setup and row.racers.." RACERS / "..row.laps.." LAPS / " or "").."FANS "..row.fans,18,T.pale)
    if self.m.tour then skin.text(self,L.col,96,"CO-OP TOUR",18,T.muted)
    elseif self.m.from_setup then skin.text(self,L.col,96,string.upper(track.name).."  -  "..string.upper(world.config.name),18,T.muted,512) end
end
local function help_words(self)
    local category=self.focus<=self.m.count and "row" or "back"
    if category~=self.category then self.category=category;self.help.mode(category=="row" and model.ROW_HELP or nil) end
end
local function toggle(self,index)
    local row=self.m.rows[index]
    if not row then return end
    model.flip(state.settings,row.id);view.send("save_settings")
    self.m=model.build(state.settings,self.opts)
    self.shown=index;panel.show(self,index)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_ASSIST "..row.id.."="..tostring(self.m.rows[index].on)) end
end
function M.enter(self)
    local world,track=require("game.app.flow").selected()
    local paused,launch=state.pause_ui,state.launch
    if paused and launch then
        local catalog=require "game.content.catalog"
        world,track=catalog.world(launch.world_id) or world,catalog.track(launch.track_id) or track
    end
    self.opts={origin=state.assists_return,tour=state.tour_pending,paused=paused,locked=paused and launch and launch.locked}
    self.m=model.build(state.settings,self.opts)
    self.measure=require("game.ui.credits.measure").new()
    self.dm=dmodel.build{track=track.runtime,mode=state.mode,committed=state.settings.difficulty,tour=state.tour_pending}
    self.changed=-10;self.shown=math.max(1,math.min(self.focus,self.m.count))
    setup.begin(self,{identity="assists",paused=paused,world=(self.m.from_setup or paused) and world or nil,
        environment=(self.m.from_setup or paused) and track.overlay and track.overlay.environment})
    skin.header(self,model.kicker(self.m.from_setup and "DIFFICULTY" or nil),"DRIVING ASSISTS",self.m.from_setup and
        dmodel.context{track_name=track.name,world_name=world.config.name,laps=self.dm.rows[self.dm.committed].laps,tour=self.m.tour} or model.context(self.m))
    build_cards(self);build_promise(self);build_context(self,world,track)
    skin.button(self,L.buttons.back.x,L.bar_y,L.buttons.back.w,"BACK","assists_back",{size=24,nudge=false,pad=30})
    if state.error then skin.text(self,L.panel.x,151,state.error,18,T.orange,L.panel.w) end
    self.panelg=setup.layer(self,T.motion.stagger);self.detailg=setup.layer(self,T.motion.stagger)
    panel.build(self);panel.show(self,self.shown)
    setup.finish(self);help_words(self)
end
function M.update(self,dt)
    local command=setup.update(self,dt)
    local preview=self.focus<=self.m.count and self.focus or self.shown
    if preview~=self.shown then self.shown=preview;panel.show(self,preview);self.changed=self.time end
    local kp=motion.seg(self.time-self.changed,0,T.motion.swap,motion.outcubic)
    local pos=gui.get_position(self.detailg);pos.x=pos.x+motion.travel((1-kp)*12);gui.set_position(self.detailg,pos)
    local col=gui.get_color(self.detailg);col.w=col.w*kp;gui.set_color(self.detailg,col)
    for i,row in ipairs(self.m.rows) do controls.toggle_set(self.toggles[i],row.on,dt) end
    controls.toggle_set(self.d.big,self.m.rows[self.shown].on,dt);help_words(self)
    if command then view.send(command,true) end
end
function M.action(self,name,action)
    if setup.blocked(self) then return end
    if name=="hover" then view.hover(self,action.x,action.y);return end
    if view.move(self,name) then return end
    if name=="back" then setup.leave(self,"assists_back",true)
    elseif name=="left" or name=="right" then
        if self.focus<=self.m.count then toggle(self,self.focus) end
    elseif name=="confirm" then
        if action and action.x and controls.toggle_hit(self.d.big,action.x,action.y) then
            view.focus(self,self.shown);toggle(self,self.shown);return
        end
        local command=view.target(self,action)
        for i,row in ipairs(self.m.rows) do if row.id==command then toggle(self,i);return end end
        setup.leave(self,command,true)
    end
end
return M
