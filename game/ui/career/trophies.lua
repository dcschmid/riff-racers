local P=require "game.ui.championship.presentation"
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local difficulty=require "game.core.race.difficulty"
local M={}
function M.shelf(self,profile,w,x,y,width)
    P.shade(self,x+width/2,y-14,width,162,true)
    P.text(self,x,y+68,"CHAMPION TROPHIES",18,P.white)
    local tiers=profile.career.worlds[w.world_id] or {}
    local step=width/5
    for i,d in ipairs(difficulty.data) do
        local bucket=tiers[d.id] or {};local won=bucket.trophy
        local cx=x+step*(i-.5)
        local b=P.button(self,cx-step/2+3,y+4,step-6,"","career_trophy:"..d.id,false,{h=118,marker=false})
        b.selected=false
        if d.id=="legendary_set" then glow.node(self,"glow",cx,y+3,132,126,{.65,.23,1,won and .4 or .18},true) end
        glow.node(self,"disc",cx,y+5,90,90,won and {.35,.23,.09,.38} or {.11,.15,.28,.42})
        local image=P.art(self,cx,y+5,92,92,"career-trophy",won and 1 or .38)
        if not won then gui.set_color(image,vmath.vector4(.56,.66,.87,.44)) end
        local label=P.text(self,cx,y-54,d.name,12,won and P.gold or P.muted)
        gui.set_pivot(label,gui.PIVOT_CENTER)
        P.text(self,cx-20,y-74,won and "EARNED" or "LOCKED",18,won and P.gold or P.muted)
    end
end
return M
