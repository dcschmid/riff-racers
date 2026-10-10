-- Credits-specific symbols use the same native box/disc vocabulary as shared menu icons.
local common=require "game.ui.common.icons"
local view=require "game.ui.common.view"
local M={}
local function box(self,x,y,w,h,c,r)
    local n=view.box(self,x,y,w,h,c)
    if r then gui.set_rotation(n,vmath.vector3(0,0,r)) end
    return n
end
function M.draw(self,name,x,y,s,c)
    if common[name] then return common[name](self,x,y,s,c) end
    if name=="cube" then
        box(self,x,y,s*.65,s*.65,c,30);box(self,x,y,s*.44,s*.44,{.02,.03,.07,1},30)
        box(self,x,y-s*.12,s*.055,s*.48,c);box(self,x-s*.15,y+s*.08,s*.055,s*.36,c,-60);box(self,x+s*.15,y+s*.08,s*.055,s*.36,c,60)
    elseif name=="music" then
        box(self,x-s*.16,y,s*.09,s*.7,c);box(self,x+s*.24,y+s*.1,s*.09,s*.7,c)
        box(self,x+s*.04,y+s*.38,s*.48,s*.12,c,12)
        box(self,x-s*.24,y-s*.3,s*.24,s*.17,c,15);box(self,x+s*.16,y-s*.2,s*.24,s*.17,c,15)
    elseif name=="heart" then
        box(self,x,y-s*.07,s*.48,s*.48,c,45)
        box(self,x-s*.17,y+s*.13,s*.38,s*.38,c,45);box(self,x+s*.17,y+s*.13,s*.38,s*.38,c,45)
    end
end
return M
