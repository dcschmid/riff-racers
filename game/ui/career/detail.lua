local P=require "game.ui.championship.presentation"
local view=require "game.ui.common.view"
local C=require "game.ui.championship.common"
local career=require "game.core.progression.career"
local difficulty=require "game.core.race.difficulty"
local content=require "game.content.catalog"
local M={}
local function poster(self,profile,w,filter)
    local record=career.record(profile,w.world_id,filter)
    local image=P.world(self,w,60,337,300,350)
    gui.set_color(image,vmath.vector4(.47,.55,.77,1))
    P.shade(self,210,270,300,215,true)
    P.panel(self,60,337,300,350,"frame_warm")
    P.text(self,82,484,"CHAMPION TROPHY",16,P.gold)
    local won=0;for _ in pairs(record.won) do won=won+1 end
    P.art(self,209,365,198,198,"career-trophy",won>0 and 1 or .46)
    P.display(self,82,254,record.best_points and tostring(record.best_points.points).." PTS" or "YOUR NEXT TITLE",29,P.white,255)
    P.text(self,82,219,record.best_finish and "BEST FINISH  /  "..record.best_finish.position.." OF 12" or "FIVE RACES. GIVE IT YOUR ALL.",13,P.muted,255)
    P.text(self,82,186,won.." DIFFICULTY "..(won==1 and "TROPHY" or "TROPHIES"),13,P.gold)
end
local function row(self,d,b,y,wide)
    local points,finish,trophy=b.best_points,b.best_finish,b.trophy
    P.panel(self,388,y,832,wide and 98 or 61,d.id=="legendary_set" and "player_warm" or "panel")
    P.display(self,407,y+6,d.name,21,d.id=="legendary_set" and P.gold or P.white,189)
    P.text(self,407,y-17,d.lap_count.." LAPS / 12 DRIVERS",11,P.muted)
    P.display(self,629,y+9,points and tostring(points.points) or "—",27,P.gold)
    P.text(self,629,y-17,points and C.driver(points.driver_id) or "No completed set",13,P.muted,220)
    P.display(self,879,y+9,finish and "#"..finish.position or "—",27,P.white)
    P.text(self,879,y-17,finish and C.driver(finish.driver_id) or "—",13,P.muted,180)
    local image=P.art(self,1157,y+5,53,53,"career-trophy",trophy and 1 or .22)
    if not trophy then gui.set_color(image,vmath.vector4(.5,.6,.8,.28)) end
    if trophy then
        local label=P.text(self,1157,y-25,C.driver(trophy.driver_id),10,P.gold,108)
        gui.set_pivot(label,gui.PIVOT_CENTER)
    end
end
local function best_races(self,p)
    if not p then
        P.display(self,410,324,"MAKE THIS YOUR STAGE",31,P.white,740)
        P.text(self,410,282,"Complete a championship to set your first record.",17,P.muted,740)
        return
    end
    P.text(self,407,338,"BEST POINTS SET  /  "..C.driver(p.driver_id),15,P.cyan)
    for i,r in ipairs(p.races) do
        local x=407+(i-1)*161;local t=content.track(r.track_id)
        if t and t.texture then P.preview(self,x,262,149,94,t.texture) end
        P.shade(self,x+74.5,243,149,57,true)
        P.display(self,x+10,239,r.status=="finished" and "#"..r.position or string.upper(r.status),24,P.white,125)
        P.text(self,x+9,198,"RACE "..i.."  /  "..r.points.." PTS",11,P.muted)
    end
end
function M.build(self,profile,w,filter)
    poster(self,profile,w,filter)
    P.text(self,407,524,"DIFFICULTY",12,P.muted)
    P.text(self,629,524,"BEST POINTS / DRIVER",12,P.muted)
    P.text(self,879,524,"BEST FINISH / DRIVER",12,P.muted)
    P.text(self,1124,524,"TROPHY",12,P.muted)
    local index=0
    for _,d in ipairs(difficulty.data) do
        if not filter or filter==d.id then
            index=index+1
            local b=(profile.career.worlds[w.world_id] or {})[d.id] or {}
            row(self,d,b,filter and 455 or 477-(index-1)*69,filter~=nil)
            if filter then best_races(self,b.best_points) end
        end
    end
    local run=profile.championships.active[w.world_id];local active=run and not run.completed
    if active then
        local points=0
        for _,r in ipairs(require("game.core.championship.rules").table(run)) do if r.driver_id==run.driver_id then points=r.points end end
        P.text(self,60,135,"ACTIVE: "..C.driver(run.driver_id).." / "..difficulty.get(run.difficulty).name.." / "..#run.results.." OF 5 / "..points.." CURRENT POINTS",13,P.cyan,1150)
    else P.text(self,60,135,w.trophy_name.." / Every difficulty keeps its own award.",13,P.muted,1150) end
    P.button(self,60,88,340,active and "CONTINUE CHAMPIONSHIP" or "WORLD CHAMPIONSHIP",active and "champ_resume:"..w.world_id or "championship",true,{size=20})
    P.button(self,423,88,310,"CAREER OVERVIEW","career_overview",false,{size=22})
    P.button(self,1040,88,180,"MAIN MENU","main_menu",false,{size=20})
end
return M
