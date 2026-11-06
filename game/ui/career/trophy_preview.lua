local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local M={}
function M.build(self)
    local worlds=require("game.core.championship.worlds").available()
    local w=require("game.core.championship.worlds").get(state.career_world or state.champ_world) or worlds[1]
    local diff=require("game.core.race.difficulty").get(state.career_trophy)
    local bucket=(state.settings.career.worlds[w.world_id] or {})[diff.id] or {}
    local award=bucket.trophy
    P.begin(self,"MY RACING CAREER / TROPHY COLLECTION",award and "YOUR CHAMPION TROPHY" or "YOUR NEXT WORLD TITLE",w.world_id)
    P.text(self,430,510,string.upper(w.name),18,P.cyan)
    P.display(self,427,456,diff.name,48,P.white,740)
    P.text(self,430,406,award and "EARNED / WORLD CHAMPION" or "LOCKED / FINISH THE CHAMPIONSHIP IN FIRST PLACE",20,P.gold,740)
    if award then
        P.display(self,427,343,tostring(award.points).." POINTS",56,P.gold,740)
        P.text(self,430,286,"CHAMPION / "..C.driver(award.driver_id),25,P.white,740)
        P.text(self,430,245,diff.lap_count.." LAPS / FIVE RACES / TWELVE DRIVERS",18,P.muted)
        P.text(self,430,202,bucket.completed..(bucket.completed==1 and " COMPLETED SET / " or " COMPLETED SETS / ")..bucket.titles..(bucket.titles==1 and " WORLD TITLE" or " WORLD TITLES"),17,P.cyan)
    else
        P.display(self,427,329,"MAKE THIS YOUR STAGE",37,P.white,740)
        P.text(self,430,278,"Win the world title on "..diff.name.." to earn this trophy.",20,P.muted,740)
        P.text(self,430,235,"Your existing records and points stay with you.",18,P.muted)
    end
    P.button(self,60,88,330,"BACK TO TROPHY ROOM","career_trophy_back",true,{size=21})
    P.button(self,910,88,310,"WORLD CHAMPIONSHIP","championship",false,{size=20})
    P.finish(self)
end
return M
