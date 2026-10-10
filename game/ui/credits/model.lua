-- Credits state contains no GUI nodes or loaded legal bodies.
local M={}
function M.clamp(n,value) return math.max(1,math.min(math.max(1,n),value)) end
function M.section(c,n,delta)
    c.section=M.clamp(n,(c.section or 1)+delta)
    c.mode,c.scroll,c.file="sections",1,1
end
function M.scroll(c,total,visible,delta)
    c.scroll=M.clamp(total-visible+1,(c.scroll or 1)+delta)
end
function M.back(c)
    if c.mode=="license" then c.mode,c.scroll="detail",1
    elseif c.mode=="detail" then c.mode,c.scroll="list",1
    elseif c.mode=="list" then c.mode="sections"
    else return "credits_back" end
end
return M
