-- Championship hub ("Meisterschaftszentrale"): the world, your driver (3D, with kart), difficulty, the five-race route, your series
-- standing and ONE big primary action. Nothing here awards or saves; commands go through championship_flow.
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local state=require "game.app.state"
local model=require "game.ui.championship.hub_model"
local route=require "game.ui.championship.hub_route"
local select_view=require "game.ui.presentation.select_view"
local glow=require "game.ui.common.glow"
local beams=require "game.ui.stage.beams"
local motion=require "game.ui.common.motion"
local difficulty=require "game.core.race.difficulty"
local M={}
local LEFT=60
local W=560
local TIER_DESC={warm_up="RELAXED",opening_act="BALANCED",headliner="CHALLENGING",encore="INTENSE",legendary_set="LEGEND"}
local function accent(self) return self.m.driver.accent end
local function driver_card(self,m,y)
    local d=m.driver;local a=d.accent
    local b
    if m.locked then
        P.panel(self,LEFT,y,W,116)
    else
        b=P.button(self,LEFT,y,W,d.name,"champ_driver_select",false,{h=116,size=32,pad=130,dy=34})
    end
    view.box(self,LEFT+5,y,6,112,{a[1],a[2],a[3],1})
    local portrait=P.art(self,LEFT+74,y+2,92,92,d.id.."_head")
    if b then gui.move_above(portrait,b.skin.active);gui.move_above(b.label,portrait) end
    if m.locked then P.display(self,LEFT+130,y+34,d.name,32,P.white,380) end
    P.text(self,LEFT+130,y+6,d.title,20,P.gold,300)
    P.text(self,LEFT+130,y-18,d.genre,18,P.muted,400)
    if b then
        local hint=P.text(self,LEFT+W-16,y+38,"A  CHANGE",18,P.cyan);gui.set_pivot(hint,gui.PIVOT_E)
    else
        local lock=P.text(self,LEFT+W-16,y+38,"LOCKED FOR THIS SERIES",18,P.gold,240);gui.set_pivot(lock,gui.PIVOT_E)
    end
    P.text(self,LEFT+130,y-42,d.kart..(d.own_kart and "" or " (placeholder)"),18,P.white,250)
    local style=P.text(self,LEFT+W-16,y-42,d.style,18,P.cyan,200);gui.set_pivot(style,gui.PIVOT_E)
    return b
end
local function difficulty_row(self,m,y)
    local pips={}
    local b
    if m.locked then P.panel(self,LEFT,y,W,72) else b=P.button(self,LEFT,y,W,string.upper(m.tier.name),"champ_difficulty_cycle",false,{h=72,size=30,pad=26,dy=10}) end
    if m.locked then self.tier_label=P.display(self,LEFT+26,y+10,string.upper(m.tier.name),30,P.white,300) else self.tier_label=b.label end
    self.tier_sub=P.text(self,LEFT+26,y-20,m.tier.laps.." LAPS  /  "..(TIER_DESC[m.tier.id] or ""),18,P.muted,300)
    for i=1,m.tier.count do
        local on=i<=m.tier.index
        pips[i]=view.box(self,LEFT+W-120+i*18,y+10,12,12,on and P.gold or {.25,.3,.45,1})
    end
    self.pips=pips
    local arrows=P.text(self,LEFT+W-22,y-16,m.locked and "LOCKED" or "<  >",18,m.locked and P.gold or P.cyan);gui.set_pivot(arrows,gui.PIVOT_E)
    return b
end
function M.enter(self)
    local m=model.build(state,state.settings);self.m=m
    if not m.world then require("game.ui.championship.common").begin(self,"WORLD CHAMPIONSHIP","NO INSTALLED WORLDS");self.m=nil;view.finish(self,self.device);return end
    local frame=require("game.ui.common.frame").get();self.f=frame
    self.carry.keep_clock=true;self.animated=true;self.no_pop=true;self.custom_footer=true
    glow.ensure();require("game.ui.common.setup.surface").ensure()
    self.ui_theme=require("game.ui.common.theme").resolve(m.world.world_id,nil,self.theme_definitions);self.accent=P.cyan
    view.background(self,0,{.035,.043,.086},nil,true)
    self.beams=beams.build(self,{{x=980,tilt=14,w=240,h=600,color=accent(self),alpha=.16,sweep=6,speed=.3},{x=700,tilt=-12,w=200,h=560,color={1,.25,.5},alpha=.10,sweep=6,speed=.26}},frame.y1+10)
    glow.node(self,"ramp",360,360,740,frame.vh+120,{.012,.016,.042,.95})
    P.text(self,LEFT,676,"WORLD CHAMPIONSHIP",18,P.cyan)
    P.display(self,LEFT-2,628,string.upper(m.world.name),48,P.white,W)
    view.box(self,100,594,80,3,P.cyan);view.box(self,162,594,36,3,{1,.32,.46,1})
    local meta=m.total.." RACES  /  12 DRIVERS  /  "..m.points_max.." POINTS"
    P.text(self,LEFT+2,566,meta,18,P.muted,W)
    local driver_b=driver_card(self,m,490)
    local diff_b=difficulty_row(self,m,392)
    local primary=P.button(self,LEFT,296,W,m.primary.label,m.primary.command,true,{h=84,size=30,pad=44,dy=16})
    P.text(self,LEFT+44,296-20,m.primary.sub,18,P.muted,W-70)
    self.secondary={}
    local widths,gap=model.secondary_layout(m.secondary,W)
    local x=LEFT
    for i,s in ipairs(m.secondary) do
        self.secondary[i]=P.button(self,x,212,widths[i],s.label,s.command,false,{h=50,size=18,pad=18,nudge=false});x=x+widths[i]+gap
    end
    self.route=route.build(self,m,LEFT,124)
    self.card=require("game.ui.championship.hub_card").build(self,m)       -- series standing, or what is wrong with a saved series
    -- Concept-art standee for drivers without an own rig (the 3D stage then shows the trophy and kart-less podium only).
    if m.driver.has_concept then
        self.standee=view.box(self,0,0,192,256,{1,1,1,1});gui.set_texture(self.standee,"concept_art");gui.play_flipbook(self.standee,m.driver.id);gui.set_pivot(self.standee,gui.PIVOT_S)
        self.standee_tag=P.text(self,0,0,"CONCEPT ART  /  3D MODEL IN PRODUCTION",18,P.muted);gui.set_pivot(self.standee_tag,gui.PIVOT_CENTER)
    end
    self.driver_b,self.diff_b,self.primary_b=driver_b,diff_b,primary
    for i,b in ipairs(self.buttons) do if b==primary then self.start_focus=i end end
    self.focus=self.start_focus
    self.shown_tier=m.difficulty
    P.finish(self,"ARROWS / D-PAD  MOVE    LEFT / RIGHT  DIFFICULTY    ENTER / A  SELECT    ESC / B  BACK")
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local commands={};for _,b in ipairs(self.buttons) do commands[#commands+1]=b.command end
        print("SHELL_HUB "..table.concat(commands,"|").." focus="..self.focus)
        -- the texts the hub really draws (package 08 measurement; spaces become underscores so a line splits on blanks)
        local function enc(text) return (tostring(text or ""):gsub("%s","_")) end
        local route={};for i,card in ipairs(self.route) do route[i]=m.route[i].name:gsub("%s","_")..":"..card.state..":"..enc(card.label)..":"..enc(card.chip) end
        local secondary={};for i,s in ipairs(m.secondary) do secondary[i]=enc(s.label) end
        local card={};for i,t in ipairs(self.card.texts or {}) do card[i]=enc(t) end
        print("SHELL_HUB_FACTS meta="..enc(meta).." primary="..enc(m.primary.label).." sub="..enc(m.primary.sub).." secondary="..table.concat(secondary,"|")
            .." route="..table.concat(route,"|").." card="..(self.card.kind or "none")..":"..table.concat(card,"~").." error="..enc(state.error))
    end
end
local function button_of(self,row,col)
    local rows=model.rows(self.m);local r=rows[row]
    if r.kind=="driver" then return self.driver_b elseif r.kind=="difficulty" then return self.diff_b
    elseif r.kind=="primary" then return self.primary_b else return self.secondary[col] end
end
local function locate(self)
    local b=self.buttons[self.focus]
    for row,r in ipairs(model.rows(self.m)) do
        if r.kind=="secondary" then for col,s in ipairs(self.secondary) do if s==b then return row,col end end
        elseif button_of(self,row,1)==b then return row,1 end
    end
    return 1,1
end
local function refresh_tier(self)
    local m=self.m;local tier=state.champ_difficulty or m.difficulty
    if tier==self.shown_tier then return end
    self.shown_tier=tier;local data=difficulty.get(tier);local index=difficulty.index(tier)
    m.tier_index=index;m.difficulty=tier      -- the cycle always continues from what is shown
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_CHAMP_TIER "..tier) end
    gui.set_text(self.tier_label,string.upper(data.name));if self.diff_b then self.diff_b.text=string.upper(data.name) end
    gui.set_text(self.tier_sub,data.lap_count.." LAPS  /  "..(TIER_DESC[tier] or ""))
    for i,n in ipairs(self.pips) do gui.set_color(n,i<=index and vmath.vector4(P.gold[1],P.gold[2],P.gold[3],1) or vmath.vector4(.25,.3,.45,1)) end
end
function M.update(self,dt)
    if not self.m then return end
    P.update(self,dt)
    local reduced=require("game.ui.common.calm")()
    beams.update(self.beams,self.time or 0,reduced)
    refresh_tier(self)
    if self.standee then
        local x,y,ppm=select_view.actor_screen(1.85,1,self.time or 0,reduced)
        if x then
            local scale=1.85*ppm/256
            gui.set_scale(self.standee,vmath.vector3(scale,scale,1));gui.set_position(self.standee,vmath.vector3(x-640,y-360,0))
            gui.set_position(self.standee_tag,vmath.vector3(x-640+40,y-360-18,0))
        end
    end
end
function M.action(self,name,action)
    if not self.m then return require("game.ui.championship.common").action(self,name,action,"champ_back") end
    local row,col=locate(self);local r=model.rows(self.m)[row]
    if name=="left" or name=="right" then
        if r.kind=="difficulty" and not self.m.locked then
            local id=model.cycle_tier(self.m,name)
            view.send("champ_difficulty:"..id,false);return
        end
    end
    if name=="up" or name=="down" or name=="left" or name=="right" then
        local nr,nc=model.move(self.m,row,col,name)
        if nr~=row or nc~=col then view.focus(self,(function() for i,b in ipairs(self.buttons) do if b==button_of(self,nr,nc) then return i end end end)()) end
        return
    end
    if name=="page_next" or name=="page_prev" then
        view.focus(self,self.start_focus);return
    end
    if name=="back" then view.send("champ_back");return end
    if name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap on WORLD CHAMPIONSHIP must not start the series unseen
        local command=view.target(self,action)
        if command=="champ_difficulty_cycle" then view.send("champ_difficulty:"..model.cycle_tier(self.m,"right"),false)
        elseif command then view.send(command) end
    end
end
return M
