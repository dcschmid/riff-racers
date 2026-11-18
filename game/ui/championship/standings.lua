local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local rules=require "game.core.championship.rules"
local manager=require "game.core.championship.manager"
local M={}
function M.enter(self)
    local run=manager.active(state.settings,state.champ_world)
    if not run then C.begin(self,"WORLD CHAMPIONSHIP","NO ACTIVE CHAMPIONSHIP");C.button(self,60,88,360,"World Selection","championship",true);C.finish(self);return end
    local w=require("game.core.championship.worlds").get(run.world_id)
    P.begin(self,string.upper(w.world_name).." / "..require("game.core.race.difficulty").get(run.difficulty).name,"CHAMPIONSHIP STANDINGS",run.world_id)
    P.text(self,935,659,#run.results.." / 5 RACES COMPLETE",18,P.cyan)
    -- The same verdict as the hub's notice and the main menu's CONTINUE row (main_menu.resumable, pinned against the flow's continue()): a series the flow would
    -- refuse is on hold, so this page does not offer NEXT RACE (it would end in an error line); the hub explains and offers the new series.
    local ok=require("game.ui.main_menu.model").resumable(run,w,require("game.core.racers.definitions").available)
    local held=not run.completed and ok==false
    local movements=rules.movements(run);self.rank_rows={}
    P.text(self,76,542,"POS    DRIVER",18,P.muted)
    P.text(self,562,542,"LAST",18,P.muted);P.text(self,662,542,"TOTAL",18,P.muted);P.text(self,755,542,"MOVE",18,P.muted)
    for i,row in ipairs(movements) do
        local y=507-(i-1)*30
        local group=view.group(self);self.into=group
        require("game.ui.championship.row").build(self,row,{player=run.driver_id,x=60,y=y,w=766,h=28,panel=true,edge=true,
            rank_x=16,rank_size=21,medals=1,portrait_x=85,portrait_size=30,name_x=111,name_size=19,name_w=365,you_tag=true})
        P.text(self,569,y,"+"..row.last_points,18,P.white)
        local points=P.display(self,664,y,tostring(row.points),22,P.gold,80)
        local delta=row.change or 0
        P.text(self,752,y,delta>0 and "UP "..delta or delta<0 and "DN "..-delta or "—",18,delta>0 and P.cyan or P.muted,64)
        self.into=nil
        self.rank_rows[i]={node=group,from=-delta*30,points=points,total=row.points,last=row.last_points}
    end
    local next_id=manager.next(run);local next_index=math.min(#run.results+1,5)
    P.text(self,856,542,run.completed and "THE SET IS COMPLETE" or held and "SERIES ON HOLD" or "YOUR NEXT STAGE",18,P.cyan)
    require("game.ui.championship.track_card").build(self,run,next_index,856,417,364,200,held)
    P.text(self,856,287,"THE CHAMPIONSHIP ROUTE",18,P.muted)
    for i=1,5 do
        local x=856+(i-1)*74
        P.panel(self,x,254,65,34,i<=#run.results and "player_warm" or "panel")
        P.text(self,x+10,254,string.format("%02d",i)..(i<=#run.results and "  OK" or ""),13,i<=#run.results and P.gold or P.muted)
    end
    P.text(self,856,210,C.driver(run.driver_id),21,P.white,355)
    P.text(self,856,180,run.completed and "FINAL CLASSIFICATION" or held and "THE HUB SAYS WHY AND WHAT TO DO." or "All five races stay in their fixed order.",18,P.muted,360)
    if held then P.button(self,60,88,390,"CHAMPIONSHIP HUB","championship",true)
    else P.button(self,60,88,390,run.completed and "WATCH THE PODIUM" or "NEXT RACE",""..(run.completed and "champ_ceremony" or "champ_continue"),true) end
    P.button(self,475,88,340,"MY RACING CAREER","career")
    if not held then P.button(self,950,88,270,"CHAMPIONSHIP HUB","championship",false,{size=20}) end
    self.carry.keep_clock=true
    P.finish(self)
end
function M.update(self,dt)
    if not self.rank_rows then return end
    P.update(self,dt)
    local reduced=require("game.ui.common.calm")()
    local k=reduced and 1 or math.min(1,(self.time or 0)/.55);k=k*k*(3-2*k)
    for _,r in ipairs(self.rank_rows or {}) do
        gui.set_position(r.node,vmath.vector3(0,r.from*(1-k),0))
        gui.set_text(r.points,tostring(math.floor(r.total-r.last*(1-k)+.5)))
    end
end
function M.action(self,name,action) C.action(self,name,action,"championship") end
return M
