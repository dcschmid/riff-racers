local view=require "game.ui.common.view"
local standings=require "game.core.results.standings"
local M={}
function M.performance(self,r)
    for slot,p in ipairs(r.players) do
        local x=70+(slot-1)*620
        view.text(self,x,490,"P"..slot.." / PLACE "..p.player_position,30,view.accent)
        view.text(self,x,447,"RIFF SCORE "..p.riff_score.." / "..p.rating_name,23)
        view.text(self,x,415,"TIME "..standings.time(p.total_time).." / BEST "..standings.time(p.best_lap),19,view.muted)
    end
    view.text(self,70,345,r.team_result,36,{1,.79,.38,1})
    view.text(self,70,300,"TEAM RIFF SCORE "..r.team_riff_score,32,view.accent)
    for i,b in ipairs(r.team_bonuses) do view.text(self,70,258-(i-1)*30,b.name.." +"..b.points,21,view.muted) end
    view.text(self,740,260,"+"..r.progression_earned.." FANS / SHARED REWARD",30,view.accent)
    view.button(self,880,105,330,"CONTINUE","results_next")
end
function M.actions(self,r,profile)
    local run=r.tour_summary
    if run then
        view.text(self,70,490,run.completed and "TOUR COMPLETE / "..string.upper(run.rating) or "METAL WORLD 1 / NEXT SET",32,view.accent)
        view.text(self,70,440,string.format("%d / %d RACES    P1 %d POINTS    P2 %d POINTS",#run.legs,#require("game.core.coop.tour").tracks(run.id),run.p1_points,run.p2_points),25)
        view.text(self,70,400,"TEAM "..run.team_points.." POINTS / RIFF "..run.riff_score,26)
        view.text(self,70,360,"TOUR FANS "..run.fans.." / PROFILE FANS "..profile.fans,23,view.muted)
        if not run.completed then view.button(self,70,275,520,"NEXT TOUR RACE","tour_next") end
        view.button(self,70,190,520,"MAIN MENU / PROGRESS SAVED","main_menu")
    else
        view.text(self,70,470,"THE CROWD IS WITH YOUR BAND.",28,view.accent)
        view.text(self,70,420,profile.fans.." TOTAL FANS",36)
        for i,a in ipairs({{"RETRY","retry"},{"TRACK SELECT","track_select"},{"MAIN MENU","main_menu"}}) do view.button(self,70,325-(i-1)*76,470,a[1],a[2]) end
        require("game.ui.results.campaign").build(self,r)
    end
end
return M
