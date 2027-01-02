-- "Track result" card on the final results page: trophy earned this race, new best / upgrade, and what
-- unlocks next. Reads result.campaign (core/progression/campaign.lua report); hidden without one (DNF).
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local content=require "game.content.catalog"
local model=require "game.ui.track_select.model"
local M={}
local function name(id) local t=id and content.track(id);return t and string.upper(t.name) or "" end
function M.build(self,r)
    local cp=r and r.campaign
    if not cp then return end
    local x=620
    widgets.panel(self,x,322,560,284)
    view.text(self,x+24,436,"TRACK RESULT",18,view.accent)
    icons.trophy(self,x+90,352,132,cp.race_trophy,cp.track_id)
    view.text(self,x+170,384,model.ordinal(cp.position).." PLACE",34)
    local tone=cp.race_trophy and icons.colors[cp.race_trophy] or view.muted
    view.text(self,x+170,344,cp.race_trophy and (string.upper(cp.race_trophy).." TROPHY") or "NO TROPHY THIS TIME",22,tone)
    if cp.improved then widgets.chip(self,x+170,304,"TROPHY UPGRADED",{tone[1],tone[2],tone[3],1})
    elseif cp.new_best then widgets.chip(self,x+170,304,"NEW BEST FINISH",{view.accent[1],view.accent[2],view.accent[3],1})
    else view.text(self,x+170,304,"BEST FINISH "..model.ordinal(cp.previous_best or cp.position),18,view.muted) end
    view.box(self,x+280,266,512,2,{.2,.28,.42,1})
    if cp.unlocked_id then
        view.text(self,x+24,236,"NEXT TRACK UNLOCKED",18,view.accent)
        view.text(self,x+24,204,name(cp.unlocked_id),28)
    elseif cp.next_id and cp.completed then
        view.text(self,x+24,236,"NEXT TRACK READY",18,view.accent)
        view.text(self,x+24,204,name(cp.next_id),28)
    elseif cp.next_id then
        view.text(self,x+24,236,"FINISH IN THE TOP "..model.threshold().." TO UNLOCK",18,view.muted)
        view.text(self,x+24,204,name(cp.next_id),28,view.muted)
    else
        view.text(self,x+24,236,cp.completed and "FINAL TRACK OF THE WORLD CLEARED" or "FINISH IN THE TOP "..model.threshold().." TO CLEAR IT",18,cp.completed and view.accent or view.muted)
    end
end
return M
