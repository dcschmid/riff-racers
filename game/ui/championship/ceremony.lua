-- Championship finale. Native 3D owns the giant trophy, stage, actors and cameras (presentation/podium_scene); this GUI adds the
-- broadcast layer: reveal line, champion headline, plates on the real steps, the player's own verdict, light shafts, audience,
-- confetti and fireworks. Everything comes from the series table (ceremony_model); Confirm/Back skips the show once.
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local model=require "game.ui.championship.ceremony_model"
local tables=require "game.ui.championship.finish_tables"
local podium=require "game.ui.presentation.podium"
local moments=require "game.core.audio.moments"
local shade=require "game.ui.stage.shade"
local beams=require "game.ui.stage.beams"
local crowd=require "game.ui.stage.crowd"
local confetti=require "game.ui.stage.confetti"
local fireworks=require "game.ui.stage.fireworks"
local motion=require "game.ui.common.motion"
local focus_model=require "game.ui.common.focus"
local devices=require "game.core.input.devices"
local M={}
local TIER={{1,.79,.38},{.78,.84,.95},{.9,.55,.32}}
local PLATE_Y=250
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
local function catalog() return require "game.ui.presentation.catalog" end
local function plate(self,slot,i)
    local g=view.group(self);self.into=g
    local own=slot.driver_id==self.run.driver_id
    local c=TIER[i]
    P.panel(self,515,360,250,100,own and "player_cool" or "panel")
    view.box(self,517,360,5,96,{c[1],c[2],c[3],1})
    P.display(self,530,378,tostring(i),50,c,36)
    P.display(self,562,388,string.upper(require("game.core.racers.definitions").short_name(slot.driver_id)),22,P.white,own and 130 or 176)
    P.text(self,562,360,slot.points.." PTS / "..model.wins(slot.wins),18,own and P.cyan or P.muted,176)
    if not catalog()[slot.driver_id] then P.text(self,562,334,"CONCEPT ART",18,P.gold,176) end
    if own then view.box(self,735,394,44,20,P.cyan);local you=P.text(self,735,394,"YOU",18,P.ink,40);gui.set_pivot(you,gui.PIVOT_CENTER) end
    self.into=nil
    return {node=g}
end
local function standee(self,id)
    local n=view.box(self,0,0,192,256,{1,1,1,1});gui.set_texture(n,"concept_art");gui.play_flipbook(n,id)
    gui.set_pivot(n,gui.PIVOT_S);return n
end
function M.enter(self)
    local manager=require "game.core.championship.manager"
    local run=manager.active(state.settings,state.champ_world)
    if not run or not run.completed then C.begin(self,"WORLD CHAMPIONSHIP","RESULTS UNAVAILABLE");C.button(self,60,88,350,"Back to Career","career");C.finish(self);return end
    local world=require("game.core.championship.worlds").get(run.world_id)
    local m=model.build(run,world,state.settings)
    state.podium_hush=false;self.run,self.m=run,m;self.carry.keep_clock=true;self.no_pop=true;self.animated=true;self.custom_footer=true
    self.accent=P.cyan;self.ui_theme=require("game.ui.common.theme").resolve(run.world_id,nil,self.theme_definitions)
    require("game.ui.common.setup.surface").ensure();require("game.ui.common.glow").ensure()
    local reduced=require("game.ui.common.calm")()
    local frame=require("game.ui.common.frame").get();self.f=frame
    local width=frame.vw+120
    local gold,cyan,pink=P.gold,P.cyan,{1,.25,.5}
    self.beams=beams.build(self,{{x=250,tilt=-20,w=240,h=640,color=cyan,alpha=.26,sweep=9,speed=.4},{x=1030,tilt=20,w=240,h=640,color=pink,alpha=.26,sweep=9,speed=.34},
        {x=640,tilt=0,w=300,h=660,color=gold,alpha=.18,sweep=4,speed=.22},{x=470,tilt=-8,w=160,h=620,color=pink,alpha=.14,sweep=11,speed=.5},{x=810,tilt=8,w=160,h=620,color=cyan,alpha=.14,sweep=11,speed=.45}},frame.y1+10)
    shade.top(self,frame.y1+20,230,{.01,.014,.035,.9},width);shade.bottom(self,frame.y0-20,250,{.01,.014,.035,.97},width)
    self.crowd=crowd.build(self,{x0=frame.x0-20,x1=frame.x1+20,y=frame.y0+74,count=30,scale=1.2,energy=1})
    P.text(self,60,frame.y1-44,m.kicker,18,P.cyan)
    -- Act 1: the reveal line, centred over the giant trophy.
    self.reveal=P.display(self,640,172+(frame.y0<0 and 0 or 0),m.reveal,40,gold,1000);gui.set_pivot(self.reveal,gui.PIVOT_CENTER)
    self.head={}
    self.head.title=P.display(self,60,646,m.title,38,gold,380)
    self.head.name=P.display(self,60,604,m.champion.name,34,P.white,380)
    self.head.sub=P.text(self,62,574,m.sub,18,m.player_is_champion and gold or P.muted,380)
    self.plates,self.standees={},{}
    for i,slot in ipairs(m.slots) do
        self.plates[i]=plate(self,slot,i)
        if not catalog()[slot.driver_id] then self.standees[i]={node=standee(self,slot.driver_id),slot=podium.SLOT[i]} end
    end
    local outside=m.you and m.you.place>3 and not catalog()[run.driver_id]
    if outside then self.standees.out={node=standee(self,run.driver_id),slot=podium.OUTSIDE} end
    -- The player's own verdict: real place, points and what separated them from the title.
    self.card=view.group(self);self.into=self.card
    P.panel(self,60,432,262,168)
    if m.you then
        view.box(self,64,432,4,164,m.player_is_champion and gold or cyan)
        P.text(self,82,500,"YOUR CHAMPIONSHIP",18,cyan)
        P.display(self,80,462,m.you.ordinal,50,m.player_is_champion and gold or P.white,160)
        P.text(self,82,420,m.you.points.." PTS / "..model.wins(m.you.wins),18,P.white,232)
        P.text(self,82,394,m.verdict,18,m.player_is_champion and gold or cyan,236)
    end
    self.into=nil
    self.tables=tables.build(self,{table_rows=m.rows,stages=m.stages,you=m.you,trophy=m.trophy},run.driver_id)
    local c={gold,cyan,pink,{1,1,1}}
    self.confetti=confetti.build(self,{count=reduced and 0 or 90,colors=c,x0=frame.x0,x1=frame.x1,top=frame.y1+20,bottom=frame.y0,start=podium.FINAL.enter[1]})
    self.confetti.o.enabled=true
    local bursts={};for i=1,6 do bursts[i]={x=250+i*130+(i%2)*40,y=470+(i*53)%170,at=podium.FINAL.enter[1]+.3+i*.42,color=c[i%3+1]} end
    self.fireworks=reduced and {} or fireworks.build(self,bursts,12)
    P.button(self,60,88,430,m.player_is_champion and "CELEBRATE & CONTINUE" or "CONTINUE","champ_done",true,{size=24,h=54})
    self.table_button=P.button(self,515,88,330,model.WORDS.recap,"tables",false,{size=20})
    P.button(self,870,88,350,"MY RACING CAREER","champ_finish",false,{size=20})
    self.tables_open=require("game.core.build_info").dev_config("racing.show_tables","")=="1"   -- development captures only
    P.finish(self,model.footer(self.tables_open,true))
    -- (S4-31) The sounds of the finale are bound to what is on screen, on the show's own clock: the champion appears (the chime, and the victory stinger when the player won the title) and the cup catches
    -- the light (the trophy chime and the unlock stinger, when this very series earned the trophy). Before, both chimes sounded together the moment the screen was built, before the 3D scene was
    -- even ready, and again on every visit. A skipped or repeated show (the finale watched before, or the press that skips it) consumes them silently: moments.lua.
    local bucket=(state.settings.career.worlds[run.world_id] or {})[run.difficulty]
    self.trophy_new=bucket and bucket.trophy and bucket.trophy.instance_id==run.instance_id and not run.ceremony_seen
    self.carry.moments=self.carry.moments or moments.new({{name="champion",at=podium.FINAL.enter[1],skip=true},{name="trophy",at=podium.GLINT.at}})       -- (in the carry: a screen that is built again does not fire its moments again)
    if self.carry.replay==nil then self.carry.replay=state.ceremony_skip==true end        -- the finale watched before (championship_flow.lua sets the skip from `ceremony_seen`): it is a repeat
    if not self.carry.cue then
        self.carry.cue=true
        require("game.core.audio.service").music_hook("menu",{world_id=run.world_id,scene=m.player_is_champion and "champion" or "podium"})
    end
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        print("SHOW_FINALE champion="..m.champion.driver_id.." player_place="..tostring(m.you and m.you.place).." player_champion="..tostring(m.player_is_champion))
        -- What the recap says, for the probe, which compares it with the saved series: stage (track id : winner id : the player's result : points), season, trophy.
        local stages={}
        for i,s in ipairs(m.stages) do stages[i]=table.concat({s.track_id,tostring(s.winner_id),tostring(s.result),tostring(s.points)},":") end
        print(string.format("SHOW_RECAP stages=%s season=%s trophy=%s",table.concat(stages,"|"),
            m.you and (m.you.wins.."/"..m.you.podiums.."/"..m.you.points) or "none",m.trophy and (m.trophy.kind.."/"..m.trophy.title:gsub("%s","_").."/"..m.trophy.line:gsub("%s","_")) or "none"))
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
    local pos,target,fov=podium.camera("final",t,reduced)
    local sx,sy,depth=podium.project({s.slot.x,s.slot.y,s.slot.z},pos,target,fov)
    if not sx then gui.set_enabled(s.node,false);return end
    local scale=1.85*360/(math.tan(fov/2)*depth)/256
    gui.set_enabled(s.node,t>=podium.FINAL.enter[3])
    gui.set_scale(s.node,vmath.vector3(scale,scale,1));gui.set_position(s.node,vmath.vector3(sx-640,sy-360,0))
end
function M.update(self,dt)
    if not self.m then return end
    P.update(self,dt)
    local reduced=require("game.ui.common.calm")()
    local t=stage_time(self);local F=podium.FINAL
    for _,name in ipairs(moments.step(self.carry.moments,t,self.carry.replay and "replay" or state.ceremony_skip and "skip" or nil) or {}) do
        if probe() then print(string.format("SHOW_MOMENT %s scene=%.2f champion=%s trophy_new=%s skipped=%s",name,t,tostring(self.m.player_is_champion),tostring(self.trophy_new==true),tostring(state.ceremony_skip==true))) end
        local audio=require "game.ui.championship.audio"
        local service=require "game.core.audio.service"
        if name=="champion" then
            audio.play("championship_victory")
            if self.m.player_is_champion then service.music_hook("victory",{result=self.run.instance_id});service.play_ui("crowd_podium_cheer") end
        elseif self.trophy_new and self.m.player_is_champion then
            audio.play("trophy_unlocked");service.music_hook("reward_unlock",{result=self.run.instance_id})
        end
    end
    beams.update(self.beams,self.time or 0,reduced);crowd.update(self.crowd,self.time or 0,reduced)
    confetti.update(self.confetti,t);fireworks.update(self.fireworks,t)
    -- Act 1 line fades in, holds over the trophy, leaves as the trophy does.
    local reveal=motion.seg(t,.5,1.2,motion.outquad)*(1-motion.seg(t,F.trophy_out-.4,F.trophy_out+.2))
    gui.set_color(self.reveal,vmath.vector4(1,.79,.39,reveal))
    self.table_k=motion.damp(self.table_k or 0,self.tables_open and 1 or 0,dt,.06)
    local hide=1-math.min(1,self.table_k*1.4)
    local a=motion.seg(t,F.enter[1],F.enter[1]+.6,motion.outquad)*hide
    for _,n in pairs(self.head) do gui.set_color(n,vmath.vector4(1,1,1,a)) end
    -- The plates hang under the real steps. In the wide shot of the finale the steps are closer than a plate is wide, and the champion's plate was covered by the two
    -- others (measured: "MIKA BLAZE 120 PTS / 4 WINS" cut from 4.7 s, when it appears, to 8.3 s): podium.spread keeps them one plate apart, anchored on the winner's.
    local at_x,at_y={},{}
    for i in pairs(self.plates) do
        local sx,sy=podium.plate(i,"final",t,reduced,PLATE_Y)
        at_x[i],at_y[i]=sx or 640,sy or PLATE_Y
    end
    at_x=podium.spread(at_x)
    for i,p in pairs(self.plates) do
        local k=motion.seg(t,F.enter[i]+.3,F.enter[i]+.9,motion.outcubic)*hide
        gui.set_position(p.node,vmath.vector3(at_x[i]-640,at_y[i]-360-motion.travel((1-k)*28),0));gui.set_color(p.node,vmath.vector4(1,1,1,k))
    end
    local k=motion.seg(t,F.enter[1]+1,F.enter[1]+1.7,motion.outquad)*hide
    gui.set_color(self.card,vmath.vector4(1,1,1,k));gui.set_position(self.card,vmath.vector3(motion.travel(-26)*(1-k),0,0))
    for _,s in pairs(self.standees) do place_standee(self,s,t,reduced);if self.table_k>.3 then gui.set_enabled(s.node,false) end end
    gui.set_enabled(self.tables,self.table_k>.02);gui.set_color(self.tables,vmath.vector4(1,1,1,self.table_k))
    self.table_button.text=self.tables_open and model.WORDS.close or model.WORDS.recap
    gui.set_text(self.table_button.label,self.table_button.text)
    -- Esc / B means a different thing in each state (skip the show, close the recap, leave); the help line says which.
    local running=t<F.done
    local mode=self.tables_open and "open" or running and "show" or "calm"
    if self.footer_mode~=mode then
        self.footer_mode=mode;gui.set_text(self.footer,model.footer(self.tables_open,running))
        if probe() then print("SHOW_FOOTER mode="..mode.." text="..model.footer(self.tables_open,running):gsub("%s+","_")) end
    end
end
local function toggle(self)
    self.tables_open=not self.tables_open
    if probe() then print("SHOW_RECAP_VIEW open="..tostring(self.tables_open)) end
end
local function skip(self)
    if state.ceremony_skip or (self.t0 and (self.time or 0)-self.t0>podium.FINAL.done) then return false end
    state.ceremony_skip=true
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHOW_CEREMONY_SKIP") end
    return true
end
function M.action(self,name,action)
    if not self.m then return C.action(self,name,action,"career") end
    if name=="page_next" or name=="page_prev" then toggle(self);return end
    -- The press that skips the show and the presses that follow it in the same rhythm (each within the double-tap window of the last one swallowed) are one intention:
    -- measured on the unchanged build, five Esc taps in 0.6 s took the player from the finale through the hub and the main menu to the title screen (the second tap
    -- already left for the hub: champ_done also marks the ceremony seen), and five Enter taps left for the hub after the skip, before the final state was on screen:
    -- the same defect as package 12's mashed Enter on the race finish. A press after a pause is deliberate. Clicks are never judged this way.
    local function swallowed(skipped)
        local now=devices.clock()
        if skipped then self.mash_at=now;return true end
        if focus_model.double_tap(self.mash_at,now) then self.mash_at=now;return true end
        return false
    end
    if name=="back" then
        if swallowed(skip(self)) then return end
        if self.tables_open then toggle(self) else view.send("champ_done") end
        return
    end
    if name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap that opened the ceremony must not skip its reveal
        local pointer=action and action.x
        local skipped=skip(self)
        if pointer then if skipped then self.mash_at=devices.clock() end
        elseif swallowed(skipped) then return end
        local command=view.target(self,action)
        if command=="tables" then toggle(self) elseif command then view.send(command) end
        return
    end
    C.action(self,name,action,"champ_done")
end
return M
