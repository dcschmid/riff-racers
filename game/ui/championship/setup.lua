local view=require "game.ui.common.view"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local worlds=require "game.core.championship.worlds"
local model=require "game.ui.championship.setup_model"
local cards=require "game.ui.championship.setup_cards"
local hero=require "game.ui.championship.setup_hero"
local P=require "game.ui.championship.presentation"
local difficulty=require "game.core.race.difficulty"
local content=require "game.content.catalog"
local M={}
local function world_selection(self)
    require("game.ui.championship.world_cards").build(self)
end
local function setup(self,m)
    self.m=m
    P.begin(self,"WORLD CHAMPIONSHIP / SET YOUR STAGE","CHOOSE YOUR DRIVER",m.world.world_id)
    P.text(self,815,661,"YOUR NEXT CHAMPIONSHIP",13,P.muted)
    P.display(self,814,634,m.world.name,25,P.white,400)
    P.text(self,815,608,#m.world.track_ids.." RACES  /  12 DRIVERS  /  "..require("game.core.championship.rules").maximum(#m.world.track_ids).." POINTS",14,P.muted)
    cards.drivers(self,m);hero.build(self,m);cards.tiers(self,m)
    local active=m.run and not m.run.completed
    P.button(self,60,85,390,active and "START A NEW CHAMPIONSHIP" or "START CHAMPIONSHIP","champ_start",true,{size=22})
    if m.run then
        P.button(self,475,85,385,m.run.completed and "VIEW FINAL STANDINGS" or "CONTINUE CHAMPIONSHIP","champ_resume:"..m.world.world_id,false,{size=20})
        P.text(self,874,95,C.driver(m.run.driver_id),15,P.white,155)
        P.text(self,874,75,#m.run.results.." / 5 COMPLETE",11,P.muted)
    else
        P.text(self,482,94,"ONE DRIVER. FIVE RACES. YOUR WORLD TITLE.",16,P.white)
        P.text(self,482,73,"Driver and difficulty stay with you for the entire set.",13,P.muted)
    end
    P.button(self,1040,85,180,"BACK","champ_back",false,{size=21})
    if m.world_button or m.info_button then P.button(self,1045,559,175,"WORLD & ROUTE","champ_worlds",false,{h=30,size=16}) end
    self.focus=self.carry.step_key~="setup:"..m.world.world_id and m.start or self.focus
    self.carry.step_key="setup:"..m.world.world_id
    M.update(self,0)
end
function M.enter(self)
    local m=model.build(state,state.settings)
    if not m.world then
        C.begin(self,"WORLD CHAMPIONSHIP","NO INSTALLED WORLDS");C.button(self,70,89,260,"Main Menu","main_menu");self.focus=1
    elseif state.champ_step=="world" then self.focus=1;world_selection(self)
    elseif state.champ_step=="confirm" then
        self.focus=1;C.begin(self,m.world.name,"START A NEW SET?","Your career records and trophies stay yours.",m.world.world_id)
        require("game.ui.common.dialog").build(self,{kicker="NEW CHAMPIONSHIP",title="Replace active progress?",
            lines={"Only this world's current run is replaced.","Your new driver and difficulty start at zero points.","Completed career records stay saved."},no="Keep Progress",yes="Start New"},"champ_cancel","champ_restart")
    else setup(self,m) end
    if self.m then P.finish(self,"ARROWS / D-PAD  BROWSE    TAB / BUMPERS  JUMP SECTION    ENTER / A  SELECT    ESC / B  BACK")
    elseif state.champ_step=="world" then P.finish(self) else C.finish(self) end
end
function M.update(self,dt)
    if not self.m then if state.champ_step=="world" then P.update(self,dt or 0) end;return end
    local m=self.m;local driver=state.champ_driver or m.driver_id;local tier=state.champ_difficulty or m.difficulty
    local key=driver..":"..tier
    if self.selection~=key then
        self.selection=key;m.driver_id=driver;m.difficulty=tier;m.tier_index=difficulty.index(tier)
        for i,d in ipairs(m.drivers) do if d.id==driver then m.driver_index=i end end
        cards.mark(self,m);hero.show(self,m)
    end
    P.update(self,dt or 0);cards.update(self);hero.update(self)
end
local function selection(self,index,silent)
    local m=self.m
    if index<=12 then view.send("champ_driver:"..m.drivers[index].id,silent)
    elseif index<=m.last_tier then view.send("champ_difficulty:"..difficulty.data[index-m.first_tier+1].id,silent) end
end
function M.action(self,name,action)
    if not self.m then return C.action(self,name,action,state.champ_step=="confirm" and "champ_cancel" or "champ_back") end
    local to=model.move(self.m,self.focus,name)
    if to then view.focus(self,to);selection(self,to,true);return end
    if name=="back" then view.send("champ_back")
    elseif name=="confirm" then
        local command=view.target(self,action)
        if command and (command:match("^champ_driver:") or command:match("^champ_difficulty:")) then
            selection(self,self.focus,false);view.focus(self,self.m.start)
        else view.send(command) end
    end
end
return M
