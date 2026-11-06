local P=require "game.ui.championship.presentation"
local state=require "game.app.state"
local C=require "game.ui.championship.common"
local M={}
function M.build(self)
    P.begin(self,"WORLD CHAMPIONSHIP / THE WORLD TOUR","FIND YOUR NEXT STAGE",state.champ_world)
    local worlds=require("game.core.championship.worlds").available()
    for i,w in ipairs(worlds) do
        local single=#worlds==1
        local x=60+(i-1)%2*590;local y=single and 400 or 412-math.floor((i-1)/2)*245
        local width,height=single and 1160 or 570,single and 300 or 230
        local run=state.settings.championships.active[w.world_id]
        P.world(self,w,x,y,width,height);P.shade(self,x+width/2,y-40,width,height*.75,true)
        P.panel(self,x,y,width,height,"frame_cool")
        P.text(self,x+22,y+89,string.upper(w.genre or w.world_name).." / WORLD "..string.format("%02d",i),15,P.cyan)
        P.display(self,x+20,y+46,w.name,35,P.white,530)
        local record=require("game.core.progression.career").record(state.settings,w.world_id)
        local won=next(record.won)~=nil
        P.text(self,x+22,y+8,won and "WORLD CHAMPION TROPHY EARNED" or run and run.completed and "CHAMPIONSHIP COMPLETE" or "YOUR NEXT WORLD TITLE",16,P.gold)
        P.text(self,x+22,y-23,(run and #run.results or 0).." / 5 RACES COMPLETE",15,P.white)
        P.button(self,x+20,y-80,530,run and not run.completed and "CONTINUE / SELECT WORLD" or "SELECT WORLD","champ_world:"..w.world_id,true,{h=38,size=19})
        if single then
            local route=run or {track_ids=w.track_ids,results={},driver_id=state.champ_driver}
            for j=1,5 do require("game.ui.championship.track_card").build(self,route,j,60+(j-1)*236,181,216,94) end
        end
    end
    P.button(self,60,84,290,"BACK TO SETUP","champ_back")
end
function M.action(self,name,action) C.action(self,name,action,"champ_back") end
return M
