local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local surface=require "game.ui.common.setup.surface"
local model=require "game.ui.championship.setup_model"
local difficulty=require "game.core.race.difficulty"
local icons=require "game.ui.common.icons"
local M={}
function M.drivers(self,m)
    P.text(self,60,536,"THE LINEUP",17,P.white)
    P.text(self,490,536,"12 DRIVERS. FIND YOUR RHYTHM.",13,P.muted)
    self.driver_cards={}
    for i,d in ipairs(m.drivers) do
        local r=model.driver_rect(i)
        local b=view.button(self,r.x,r.y,r.w,"","champ_driver:"..d.id,{h=r.h,marker=false,nudge=false})
        surface.apply(b.box,"player_cool");gui.set_enabled(b.bar,false)
        local wash=P.panel(self,r.x,r.y,r.w,r.h,"player_cool")
        local portrait=P.art(self,r.x+r.w/2+9,r.y+6,94,94,d.id.."_head")
        view.box(self,r.x+r.w/2,r.y-36,r.w-4,27,{.022,.030,.071,.95})
        P.text(self,r.x+11,r.y+33,string.format("%02d",d.number),13,P.cyan)
        local label=P.display(self,r.x+10,r.y-36,d.name,17,P.white,r.w-20)
        local edge=P.panel(self,r.x,r.y,r.w,r.h,"frame_warm")
        local check=icons.check(self,r.x+r.w-15,r.y+32,16,P.gold)
        self.driver_cards[i]={button=b,wash=wash,portrait=portrait,label=label,edge=edge,check=check}
    end
end
function M.tiers(self,m)
    self.tier_cards={}
    for i,d in ipairs(difficulty.data) do
        local r=model.tier_rect(i)
        local b=P.button(self,r.x,r.y,r.w,d.name,"champ_difficulty:"..d.id,false,{h=r.h,size=19,dy=7,pad=17,row=true})
        P.text(self,r.x+17,r.y-13,d.lap_count.." LAPS / "..({"RELAXED","BALANCED","CHALLENGING","INTENSE","LEGEND"})[i],13,i==5 and P.gold or P.muted)
        self.tier_cards[i]=b
    end
    local into=self.into;self.tier_check=view.group(self);self.into=self.tier_check
    icons.check(self,640,360,12,P.gold);self.into=into
end
function M.mark(self,m)
    for i,c in ipairs(self.driver_cards) do
        local selected=i==m.driver_index
        c.button.selected=selected
        gui.set_enabled(c.edge,selected)
        for _,n in ipairs(c.check.nodes) do gui.set_enabled(n,selected) end
        gui.set_color(c.wash,vmath.vector4(1,1,1,selected and 1 or .40))
    end
    for i,b in ipairs(self.tier_cards) do b.selected=i==m.tier_index end
    local r=model.tier_rect(m.tier_index)
    gui.set_position(self.tier_check,vmath.vector3(r.x+r.w-14-640,r.y+7-360,0))
end
function M.update(self)
    for i,c in ipairs(self.driver_cards or {}) do
        local focus=i==self.focus
        gui.set_color(c.portrait,vmath.vector4(1,1,1,(focus or c.button.selected) and 1 or .78))
        gui.set_enabled(c.button.bar,focus)
    end
end
return M
