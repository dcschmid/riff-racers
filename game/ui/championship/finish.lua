-- Championship race finish: one screen with the real 3D podium, the player's result and ONE bold next step.
-- Full tables open on this same screen. The 3D scene (ui/presentation/podium_scene) and this GUI share a clock that starts when
-- the presentation proxy is ready; Confirm/Back during the reveal skips it (state.ceremony_skip drives both).
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local model=require "game.ui.championship.finish_model"
local tables=require "game.ui.championship.finish_tables"
local card=require "game.ui.championship.finish_card"
local finish_call=require "game.ui.championship.finish_call"
local podium=require "game.ui.presentation.podium"
local moments=require "game.core.audio.moments"
local shade=require "game.ui.stage.shade"
local beams=require "game.ui.stage.beams"
local crowd=require "game.ui.stage.crowd"
local confetti=require "game.ui.stage.confetti"
local motion=require "game.ui.common.motion"
local focus_model=require "game.ui.common.focus"
local devices=require "game.core.input.devices"
local M={}
local TIER={{1,.79,.38},{.78,.84,.95},{.9,.55,.32}}
local ENTER=podium.RACE_ENTER
local PLATE_Y=250
local function catalog() return require "game.ui.presentation.catalog" end
-- Built around the canvas centre (640,360) so the group can be moved onto its podium step with one position.
local function plate(self,slot,i,player)
    local g=view.group(self);self.into=g
    local own=slot.driver_id==player
    local c=TIER[i]
    P.panel(self,515,360,250,100,own and "player_cool" or "panel")
    view.box(self,517,360,5,96,{c[1],c[2],c[3],1})
    P.display(self,530,378,tostring(i),50,c,36)
    P.display(self,562,388,string.upper(require("game.core.racers.definitions").short_name(slot.driver_id)),22,P.white,own and 130 or 176)
    P.text(self,562,360,slot.time..(slot.gap and "   "..slot.gap or ""),18,own and P.cyan or P.muted,176)
    -- A driver shown from concept art says so on its own line, never instead of the result.
    if not catalog()[slot.driver_id] then P.text(self,562,334,"CONCEPT ART",18,P.gold,176) end
    if own then
        view.box(self,735,394,44,20,P.cyan);local you=P.text(self,735,394,"YOU",18,P.ink,40);gui.set_pivot(you,gui.PIVOT_CENTER)
    end
    self.into=nil
    return {node=g,slot=slot,place=i}
end
-- A driver without an own approved 3D model stands as clean concept art (backdrop removed), never as another character.
local function standee(self,id)
    local n=view.box(self,0,0,192,256,{1,1,1,1});gui.set_texture(n,"concept_art");gui.play_flipbook(n,id)
    gui.set_pivot(n,gui.PIVOT_S);return n
end
function M.enter(self)
    local r=state.result
    local manager=require "game.core.championship.manager"
    local catalog_=require "game.content.catalog"
    local quick=not r.championship
    local run=not quick and manager.active(state.settings,r.world_id) or nil
    local m
    if quick then m=model.quick(r,{catalog=catalog_,difficulty=require("game.core.race.difficulty"),profile=state.settings})
    else
        local following=not run.completed and catalog_.track(manager.next(run)) or nil
        m=model.build(r,run,catalog_.track(r.track_id),following)
    end
    self.champ_results=true;self.m=m;self.run=run;self.carry.keep_clock=true;self.animated=true;self.no_pop=true;self.custom_footer=true
    -- Back from the PERFORMANCE page (same race): the primary action is focused again, not the button whose index the other page left behind.
    if self.carry.page then self.focus=1;self.carry.page=nil end
    self.replay=model.replay(self.carry.result_id,state.finish_seen,r.race_id);self.carry.result_id=r.race_id;state.finish_seen=r.race_id
    state.ceremony_skip=self.replay or false
    -- (S4-31) the victory stinger belongs to the moment the winner steps up on the podium (the same clock as the plates, the confetti and the stage flash); a skipped or a repeated show consumes it silently
    self.carry.moments=self.carry.moments or moments.new(m.you and m.you.tone=="win" and {{name="victory",at=ENTER[1],skip=true}} or {})       -- (in the carry: a screen that is built again does not fire its moments again; `skip`: a player who jumps to the final picture still hears that they won)
    state.podium_hush=false         -- Esc / B on the calm page ends the podium's gestures (below); a new finish starts with them on
    self.accent=P.cyan
    require("game.ui.common.setup.surface").ensure();require("game.ui.common.glow").ensure()
    local reduced=require("game.ui.common.calm")()
    local frame=require("game.ui.common.frame").get();self.f=frame
    local width=frame.vw+120
    self.beams=beams.build(self,{{x=300,tilt=-18,w=210,h=620,color=P.cyan,sweep=7,speed=.31},{x=980,tilt=18,w=210,h=620,color={1,.25,.5},sweep=7,speed=.27},
        {x=640,tilt=0,w=260,h=640,color={1,.8,.4},alpha=.14,sweep=3,speed=.2}},frame.y1+10)
    shade.top(self,frame.y1+20,230,{.01,.014,.035,.92},width);shade.bottom(self,frame.y0-20,250,{.01,.014,.035,.97},width)
    self.crowd=crowd.build(self,{x0=frame.x0-20,x1=frame.x1+20,y=frame.y0+74,count=30,scale=1.2,energy=m.you and m.you.tone=="win" and 1 or .7})
    P.text(self,60,frame.y1-44,m.kicker,18,P.cyan,900)
    self.plates,self.standees={},{}
    local player=r.driver_id
    for i=1,3 do
        local s=m.slots[i]
        if s.filled then
            self.plates[i]=plate(self,s,i,player)
            if not catalog()[s.driver_id] then self.standees[i]={node=standee(self,s.driver_id),slot=podium.SLOT[i]} end
        end
    end
    if m.you and (m.you.position>3 or m.you.status~="finished") and not catalog()[player] then
        self.standees.out={node=standee(self,player),slot=podium.OUTSIDE}
    end
    local card_texts=card.build(self,m,frame)
    local call_texts=finish_call.build(self,m)       -- PHOTO FINISH / RACE TO THE LINE of the podium, nothing after an ordinary finish (package 13)
    self.tables=tables.build(self,m,player)   -- m.table_rows is absent for a Quick Race: its classification alone
    self.confetti=confetti.build(self,{count=reduced and 0 or 54,colors={P.gold,P.cyan,{1,.28,.5},{1,1,1}},x0=frame.x0,x1=frame.x1,top=frame.y1+20,bottom=frame.y0,start=2.4})
    self.confetti.o.enabled=m.you and (m.you.tone=="win" or m.you.tone=="podium")
    if quick then
        -- Same exits as every solo results page (results model): Race Again first, then the rest in a row.
        for i,g in ipairs(model.exit_row(#m.buttons)) do
            local b=m.buttons[i]
            P.button(self,g.x,88,g.w,b.label,b.command,i==1,{size=g.size,h=model.EXIT.h,pad=g.pad,nudge=false})
        end
        -- Under the card (and its rival lines): FULL RESULTS, then the saved highlights. Both stay left of the podium's second step (model.SIDE).
        local side=model.SIDE
        local y=self.side_bottom-24
        self.table_button=P.button(self,side.x,y,side.w,"FULL RESULTS","tables",false,{h=side.h,size=side.size,pad=side.pad,nudge=false})
        if m.library then
            P.button(self,side.x,y-side.h-side.gap,side.w,m.library.label,m.library.command,false,{h=side.h,size=side.size,pad=side.pad,nudge=false})
        end
    else
        P.button(self,60,88,430,m.primary.label,m.primary.command,true,{size=24,h=54})
        self.table_button=P.button(self,515,88,330,"FULL RESULTS","tables",false,{size=20})
        P.button(self,870,88,350,"PERFORMANCE","results_next",false,{size=20})
        if m.primary.hint~="" then self.hint=P.text(self,62,134,m.primary.hint,18,P.muted,430) end
    end
    self.tables_open=require("game.core.build_info").dev_config("racing.show_tables","")=="1"   -- development captures only
    P.finish(self,model.footer(m.primary.label,self.tables_open))
    -- A quick race's title/kicker come from its own model.
    -- (S4-32) the chime of a finish is heard once: a screen that is shown again (back from the saved highlights, from the performance page) is a repeat and only brings the music scene back
    if not self.carry.results_cue then
        if not self.replay then require("game.ui.championship.audio").play("race_results") end
        self.carry.results_cue=true;require("game.core.audio.service").music_hook("menu",{world_id=r.world_id,scene="podium"})
    end
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local commands={};for _,b in ipairs(self.buttons) do commands[#commands+1]=b.command end
        print("SHELL_RESULT_ACTIONS "..table.concat(commands,"|"))
        print("SHELL_FINISH "..m.title.." you="..tostring(m.you and m.you.position))
        -- What the card says, for the probe (spaces become "_", the lines of the card are joined with "~").
        local function flat(text) return (tostring(text):gsub("%s","_")) end
        local lines={};for i,t in ipairs(card_texts) do lines[i]=flat(t) end
        local s=m.series
        print(string.format("SHELL_FINISH_FACTS title=%s primary=%s footer=%s card=%s series=%s rival=%s call=%s",flat(m.title),m.primary.command,flat(model.footer(m.primary.label,self.tables_open)),
            table.concat(lines,"~"),s and string.format("%d/%d/%d/%s/%s/%s",s.position,s.points,s.gained,tostring(s.lead),flat(s.line or "-"),flat(s.move or "-")) or "none",
            m.rival and (flat(m.rival.title).."/"..flat(m.rival.detail)) or "none",call_texts and (flat(call_texts[1]).."/"..flat(call_texts[2])) or "none"))
    end
end
local function stage_time(self)
    if state.ceremony_skip then return 99 end
    if not self.t0 then
        if state.scene_ready then self.t0=self.time or 0 else return 0 end
    end
    local t=(self.time or 0)-self.t0
    local hold=tonumber(require("game.core.build_info").dev_config("racing.show_hold",""))
    return hold and math.min(t,hold) or t
end
local function place_standee(self,s,t,reduced)
    local pos,target,fov=podium.camera("race",t,reduced)
    local sx,sy,depth=podium.project({s.slot.x,s.slot.y,s.slot.z},pos,target,fov)
    if not sx then gui.set_enabled(s.node,false);return end
    local scale=1.85*360/(math.tan(fov/2)*depth)/256
    gui.set_enabled(s.node,true)
    gui.set_scale(s.node,vmath.vector3(scale,scale,1));gui.set_position(s.node,vmath.vector3(sx-640,sy-360,0))
end
function M.update(self,dt)
    if not self.m then return end
    P.update(self,dt)
    local reduced=require("game.ui.common.calm")()
    local t=stage_time(self)
    -- live: at the moment; skipped by the player: once, when the final picture appears; the show shown again (SAVED HIGHLIGHTS and back, PERFORMANCE and back): not at all (moments.lua)
    if moments.step(self.carry.moments,t,self.replay and "replay" or state.ceremony_skip and "skip" or nil) then
        local service=require "game.core.audio.service"
        service.music_hook("victory",{result=self.carry.result_id})
        service.play_ui("crowd_podium_cheer")
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print(string.format("SHELL_MOMENT victory scene=%.2f skipped=%s",t,tostring(state.ceremony_skip==true))) end
    end
    beams.update(self.beams,self.time or 0,reduced);crowd.update(self.crowd,self.time or 0,reduced)
    if self.confetti.o.enabled then confetti.update(self.confetti,t) end
    -- Probes wait for this instead of sleeping: the reveal is over (or was skipped) and every control is live.
    if t>=3.4 and not self.ready_logged then
        self.ready_logged=true
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_REVEAL ready") end
    end
    self.table_k=motion.damp(self.table_k or 0,self.tables_open and 1 or 0,dt,.06)
    local hide=1-math.min(1,self.table_k*1.4)      -- the tables are a full panel: the layer beneath steps back
    card.update(self,t,hide)
    finish_call.update(self,t,ENTER[1]+.35,hide)
    for i,p in pairs(self.plates) do
        local k=motion.seg(t,ENTER[i]+.3,ENTER[i]+.8,motion.outcubic)*hide
        local sx,sy=podium.plate(i,"race",t,reduced,PLATE_Y)
        gui.set_position(p.node,vmath.vector3((sx or 640)-640,(sy or PLATE_Y)-360-motion.travel((1-k)*28),0));gui.set_color(p.node,vmath.vector4(1,1,1,k))
    end
    for _,s in pairs(self.standees) do place_standee(self,s,t,reduced);if self.table_k>.3 then gui.set_enabled(s.node,false) end end
    gui.set_enabled(self.tables,self.table_k>.02);gui.set_color(self.tables,vmath.vector4(1,1,1,self.table_k))
    self.table_button.text=self.tables_open and "CLOSE TABLES" or "FULL RESULTS"
    gui.set_text(self.table_button.label,self.table_button.text)
    if self.footer_open~=self.tables_open then
        self.footer_open=self.tables_open
        gui.set_text(self.footer,model.footer(self.m.primary.label,self.tables_open))
    end
end
local function toggle(self)
    self.tables_open=not self.tables_open
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_FINISH_TABLES open="..tostring(self.tables_open)) end
end
-- The reveal is skippable once; after it every press does what its button says.
local function skip(self)
    if state.ceremony_skip or (self.t0 and (self.time or 0)-self.t0>3.4) then return false end
    state.ceremony_skip=true;return true
end
function M.action(self,name,action)
    if name=="page_next" or name=="page_prev" then toggle(self);return end
    if name=="back" then
        if skip(self) then return end
        -- The reveal is over but the runners-up may still be reacting (their gestures start at 3.3 s and plan up to about 10 s): Esc / B on the calm page ends them, as
        -- a skip would have. Enter / A keep what their button says. With the tables open Esc only closes them.
        if self.tables_open then toggle(self) else state.podium_hush=true end
        return
    end
    if name=="confirm" then
        local pointer=action and action.x
        local skipped=skip(self)
        -- A mashed Confirm: the press that skipped the reveal, and the presses that follow it in the same rhythm (each within the double-tap window of the
        -- last), are all one intention. Measured on the unchanged build: the second Enter, 0.12 s after the first, started the next race before the result card
        -- was on screen. The window follows the last swallowed press, so a steady mash is swallowed whole; a press after a pause is deliberate. A press on a
        -- screen that was only just entered (the double tap that brought the player here) is swallowed the same way. Clicks are never judged this way.
        if skipped then self.mash_at=devices.clock() end
        if not pointer then
            if skipped then return end
            if focus_model.mashed(action and action.double,view.carried(action),self.mash_at,devices.clock()) then self.mash_at=devices.clock();return end
        end
        local command=view.target(self,action)
        if command=="tables" then toggle(self) elseif command then view.send(command) end
        return
    end
    C.action(self,name,action,"champ_standings")
end
return M
