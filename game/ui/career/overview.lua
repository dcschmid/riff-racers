local P=require "game.ui.championship.presentation"
local view=require "game.ui.common.view"
local surface=require "game.ui.common.setup.surface"
local career=require "game.core.progression.career"
local difficulty=require "game.core.race.difficulty"
local content=require "game.content.catalog"
local M={}
local function records(profile,worlds,filter)
    local earned=0
    for _,w in ipairs(worlds) do
        for _,d in ipairs(difficulty.data) do
            local b=(profile.career.worlds[w.world_id] or {})[d.id]
            if (not filter or filter==d.id) and b and b.best_points then earned=earned+1 end
        end
    end
    return earned,#worlds*(filter and 1 or #difficulty.data)
end
local function score(self,profile,worlds,filter)
    local s=career.overview(profile,filter)
    P.panel(self,60,337,406,350,"player_cool")
    P.art(self,393,463,88,88,"career-trophy",.20)
    P.text(self,84,481,"TOTAL CAREER POINTS",18,P.cyan)
    P.display(self,80,411,tostring(s.points),100,s.points>0 and P.gold or P.white,348)
    P.text(self,84,354,"YOUR BEST SETS. YOUR LASTING LEGACY.",12,P.muted)
    local completed,total=records(profile,worlds,filter)
    view.box(self,263,326,358,4,{.13,.19,.3,1})
    if total>0 and completed>0 then
        local bar=view.box(self,84,326,358*completed/total,4,P.cyan);gui.set_pivot(bar,gui.PIVOT_W)
    end
    P.text(self,84,304,completed.." / "..total.." SET RECORDS",14,P.white)
    for i,item in ipairs({{"WORLD TITLES",s.titles},{"RACE WINS",s.race_wins},{"PODIUMS",s.podiums}}) do
        local x=84+(i-1)*124
        P.display(self,x,250,tostring(item[2]),38,P.white,106)
        P.text(self,x,219,item[1],11,P.muted)
    end
    P.text(self,84,184,s.completed.." CHAMPIONSHIPS  /  "..s.races.." RACES COMPLETED",11,P.muted)
end
local function world_card(self,profile,w,i,filter,x,y,width,height,rich)
    local record=career.record(profile,w.world_id,filter)
    local run=profile.championships.active[w.world_id];local active=run and not run.completed
    local b=view.button(self,x,y,width,"","career_world:"..w.world_id,{h=height,marker=false,nudge=false})
    local image=P.world(self,w,x,y,width,height)
    P.shade(self,x+width/2,y,width,height)
    P.shade(self,x+width/2,y-height*.25,width,height*.5,true)
    if rich then
        local driver=record.best_points and record.best_points.driver_id or active and run.driver_id
        if driver and require("game.content.racers").drivers[driver] then
            local h=height-12
            P.art(self,x+width-95,y+4,h*.75,h,driver)
            P.panel(self,x+width-177,y-height/2+24,164,23,"panel")
            local n=P.text(self,x+width-95,y-height/2+24,require("game.ui.championship.common").driver(driver),13,P.white,156)
            gui.set_pivot(n,gui.PIVOT_CENTER)
        end
    end
    local edge=P.panel(self,x,y,width,height,"frame_cool")
    self.world_cards[#self.world_cards+1]={button=b,frame=edge,image=image}
    if rich then
        P.text(self,x+24,y+height/2-29,"WORLD "..string.format("%02d",i).."  /  "..string.upper(w.genre or w.world_name),13,P.cyan)
        P.display(self,x+22,y+height/2-67,w.name,36,P.white,width-55)
        local label=active and "YOUR SET IS LIVE  /  RACE "..(#run.results+1).." OF 5" or record.best_points and "PERSONAL BEST  /  "..record.best_points.points.." POINTS" or "FIVE TRACKS. ONE WORLD TITLE."
        P.text(self,x+24,y-height/2+54,label,15,P.gold,width-60)
        P.text(self,x+24,y-height/2+26,"VIEW WORLD RECORDS   >",15,P.white)
    else
        P.display(self,x+17,y+9,w.name,19,P.white,width-38)
        P.text(self,x+17,y-15,record.best_points and record.best_points.points.." PTS / BEST FINISH "..(record.best_finish and record.best_finish.position or "—") or active and "ACTIVE / "..#run.results.." OF 5" or "YOUR NEXT STAGE",11,P.muted,width-38)
    end
end
function M.build(self,profile,filter)
    local worlds=require("game.core.championship.worlds").available()
    score(self,profile,worlds,filter)
    P.text(self,490,528,"YOUR WORLD TOUR",17,P.white)
    self.world_cards={}
    for i,w in ipairs(worlds) do
        if #worlds==1 then world_card(self,profile,w,i,filter,490,410,730,204,true)
        elseif #worlds==2 then world_card(self,profile,w,i,filter,490,432-(i-1)*180,730,160,true)
        else world_card(self,profile,w,i,filter,490+math.floor((i-1)/5)*371,475-(i-1)%5*69,359,61,false) end
    end
    if #worlds==1 then require("game.ui.career.trophies").shelf(self,profile,worlds[1],490,220,730) end
    local active
    for _,w in ipairs(worlds) do local r=profile.championships.active[w.world_id];if r and not r.completed then active=r;break end end
    P.button(self,60,88,390,active and "CONTINUE CHAMPIONSHIP" or "WORLD CHAMPIONSHIP",active and "champ_resume:"..active.world_id or "championship",true,{size=22})
    P.button(self,1050,88,170,"MAIN MENU","main_menu",false,{size=20})
    P.text(self,480,98,"Points use your best completed set per world and difficulty.",13,P.muted,550)
    P.text(self,480,77,"Every new personal best moves your career forward.",13,P.muted,550)
end
function M.update(self)
    for _,c in ipairs(self.world_cards or {}) do
        local focus=self.buttons[self.focus]==c.button
        gui.set_color(c.frame,vmath.vector4(1,1,1,focus and 1 or .48))
    end
end
return M
