-- Reserved visual tiers. All currently preserve the authored visuals and simulation.
local M={LOW="LOW",MEDIUM="MEDIUM",HIGH="HIGH"}
local current="HIGH"
function M.set(value)
    value=type(value)=="string" and value:upper() or "HIGH"
    current=(value==M.LOW or value==M.MEDIUM or value==M.HIGH) and value or M.HIGH
    return current
end
function M.get() return current end
return M
