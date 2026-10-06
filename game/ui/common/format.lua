-- Number formatting shared by menu screens (results, Garage). Pure Lua.
local M={}
-- 1234567 -> "1,234,567"; rounds to a whole number and treats anything that is not a number as 0.
function M.thousands(n)
    local s=tostring(math.floor((tonumber(n) or 0)+.5))
    return (s:reverse():gsub("(%d%d%d)","%1,"):reverse():gsub("^,",""))
end
return M
