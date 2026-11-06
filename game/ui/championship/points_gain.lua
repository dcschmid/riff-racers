-- A read-only visualization of the already accepted finish transaction.
local P=require "game.ui.championship.presentation"
local M={}
function M.build(self,run)
    local own
    for _,r in ipairs(require("game.core.championship.rules").movements(run)) do if r.driver_id==run.driver_id then own=r end end
    if not own then return end
    local label=P.display(self,60,252,"+"..own.last_points.." CHAMPIONSHIP POINTS",28,P.gold,530)
    local from=own.position+(own.change or 0)
    P.text(self,60,215,"CHAMPIONSHIP POSITION / "..(from~=own.position and "#"..from.."  >  " or "").."#"..own.position,19,P.cyan,530)
    return {node=label,total=own.last_points}
end
function M.update(counter,t)
    if not counter then return end
    local k=math.max(0,math.min(1,(t-.45)/.65));k=1-(1-k)^3
    gui.set_text(counter.node,"+"..math.floor(counter.total*k+.5).." CHAMPIONSHIP POINTS")
end
return M
