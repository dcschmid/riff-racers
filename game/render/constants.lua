-- Values for a constant buffer that hardly ever change (the look of a track, the quality tier, the window): a buffer keeps what it was given, so a value is only sent again when one of its numbers changed.
-- `sent` is a table of the caller, one per buffer. Every vector that is not made is one less for the garbage collector (docs/performance.md).
local M={}
function M.send(buffer,sent,name,x,y,z,w)
    local last=sent[name]
    if last then
        if last[1]==x and last[2]==y and last[3]==z and last[4]==w then return false end
    else last={};sent[name]=last end
    last[1],last[2],last[3],last[4]=x,y,z,w
    buffer[name]=vmath.vector4(x,y,z,w)
    return true
end
return M
