local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local points=require "game.ui.championship.points_gain"
local M={}
function M.enter(self)
    local r=state.result
    local run=require("game.core.championship.manager").active(state.settings,r.world_id)
    self.champ_results=true;self.carry.keep_clock=true
    self.replay=self.carry.result_id==r.race_id;self.carry.result_id=r.race_id
    local pos=r.player_position or r.position
    local personal
    for _,row in ipairs(r.standings) do if row.driver_id==r.driver_id then personal=row end end
    local finished=personal and personal.status=="finished"
    local ordinal=require("game.ui.track_select.model").ordinal(pos)
    local track=require("game.content.catalog").track(r.track_id)
    P.begin(self,string.upper(track.name).." / RACE "..#run.results.." OF 5",finished and ordinal.." PLACE" or string.upper(personal and personal.status or "UNCLASSIFIED"),r.world_id)
    P.text(self,62,554,finished and pos==1 and "RACE WINNER!" or finished and pos<=3 and "PODIUM FINISH!" or "KEEP PUSHING!",24,finished and pos<=3 and P.gold or P.cyan)
    P.preview(self,60,410,528,230,track.texture)
    P.shade(self,324,365,528,140,true)
    P.art(self,437,430,176,235,r.driver_id)
    P.display(self,80,353,C.driver(r.driver_id),33,P.white,460)
    P.text(self,80,317,require("game.core.race.difficulty").get(r.difficulty).name.." / "..r.lap_count.." LAPS",16,P.white,470)
    self.counter=points.build(self,run)
    self.result_rows={}
    P.text(self,627,665,"FINAL CLASSIFICATION / 12 DRIVERS",15,P.cyan)
    P.text(self,627,618,"POS    DRIVER",13,P.muted);P.text(self,998,618,"TIME",13,P.muted);P.text(self,1150,618,"PTS",13,P.muted)
    for i,row in ipairs(r.standings) do
        local y=579-(i-1)*33
        local g=view.group(self);self.into=g
        require("game.ui.championship.row").build(self,row,{player=r.driver_id,x=615,y=y,w=605,h=30,panel=true,
            rank_x=14,rank_size=21,portrait_x=78,portrait_size=30,name_x=101,name_size=18,name_w=270,you_tag=true})
        local status=row.status
        local value=status=="finished" and require("game.core.results.standings").time(row.total_time) or string.upper(status)
        P.text(self,999,y,value,16,P.white,130)
        P.text(self,1152,y,"+"..(row.championship_points or 0),18,P.gold)
        self.into=nil;self.result_rows[i]=g
    end
    P.button(self,60,88,390,run.completed and "FINAL CHAMPIONSHIP TABLE" or "NEXT RACE",run.completed and "champ_standings" or "champ_next",true,{size=22})
    P.button(self,475,88,370,"CHAMPIONSHIP STANDINGS","champ_standings",false,{size=20})
    P.button(self,910,88,310,"PERFORMANCE","results_next",false,{size=20})
    P.finish(self,"ENTER / A  CONTINUE    PAGE DOWN / BUMPER  SKIP REVEAL    ESC / B  STANDINGS")
    if not self.carry.results_cue then require("game.ui.championship.audio").play("race_results");self.carry.results_cue=true end
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_RESULT_ACTIONS "..(run.completed and "champ_standings" or "champ_next").."|champ_standings|results_next") end
end
function M.update(self,dt)
    P.update(self,dt)
    local reduced=require("game.core.preferences.runtime").get("accessibility.reduced_flashing")
    local t=(self.replay or self.fast or reduced) and 8 or self.time
    points.update(self.counter,t)
    for i,g in ipairs(self.result_rows) do
        local k=math.min(1,math.max(0,(t-(i-1)*.025)/.22))
        gui.set_position(g,vmath.vector3((1-k)*25,0,0));gui.set_color(g,vmath.vector4(1,1,1,k))
    end
    if t>.5 and not self.carry.points_cue then
        self.carry.points_cue=true
        if not self.replay and not self.fast and self.counter and self.counter.total>0 then require("game.ui.championship.audio").play("championship_points") end
    end
end
function M.action(self,name,action)
    if name=="page_next" or name=="page_prev" then self.fast=true;return end
    C.action(self,name,action,"champ_standings")
end
return M
