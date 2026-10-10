-- Park–Miller RNG: integer products stay exact in Lua numbers. One stream per entrant.
local M={}
function M.seed(seed,id)
    return ((math.floor(tonumber(seed) or 1)%2147483646)+(id or 1)*7919)%2147483646+1
end
function M.next(ai)
    ai.random=(ai.random*48271)%2147483647
    return ai.random/2147483647
end
function M.choice(seed,id,lap,index)
    local s=M.seed(seed+(lap or 0)*104729,index+(id or 0)*31)
    return ((s*48271)%2147483647)/2147483647
end
return M
