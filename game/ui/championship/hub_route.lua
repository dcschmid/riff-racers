-- The five-race route of the hub: real track pictures, the player's real result for races already driven, the next race highlighted.
local P=require "game.ui.championship.presentation"
local view=require "game.ui.common.view"
local M={}
local W,H,GAP=224,126,10
function M.build(self,m,x0,y)
    local cards={}
    for i,r in ipairs(m.route) do
        local x=x0+(i-1)*(W+GAP)
        P.preview(self,x,y,W,H,r.texture)
        if r.state=="later" then view.box(self,x+W/2,y,W,H,{.01,.014,.035,.50}) end
        P.shade(self,x+W/2,y-H*.18,W,H*.62,true)
        local frame=P.panel(self,x,y,W,H,r.state=="next" and "frame_warm" or "frame_cool")
        view.box(self,x+W/2,y+H/2-16,W-8,26,{.01,.014,.035,.5})        -- a dark plate behind the race number and the state word: legible over a bright photograph
        P.text(self,x+12,y+H/2-16,string.format("RACE %02d",i),18,r.state=="next" and P.gold or P.cyan)
        P.display(self,x+12,y-H/2+44,r.name,20,P.white,W-24)
        local label=r.label       -- hub_model: "2ND  /  +20 PTS", "DNF  /  +0 PTS", "NEXT RACE", "LATER" (a series that cannot continue: "ON HOLD")
        P.text(self,x+12,y-H/2+20,label,18,r.state=="later" and P.muted or P.gold,W-24)
        if r.chip then local chip=P.text(self,x+W-12,y+H/2-16,r.chip,18,P.cyan);gui.set_pivot(chip,gui.PIVOT_E) end
        cards[i]={frame=frame,state=r.state,label=label,chip=r.chip}
    end
    return cards
end
return M
