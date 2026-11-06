-- Shared identity row for race results, series standings and the final ceremony broadcast.
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local view=require "game.ui.common.view"
local M={}
function M.build(self,row,g)
    local own=row.driver_id==g.player
    if g.panel then P.panel(self,g.x,g.y,g.w,g.h,own and "player_cool" or "panel")
    elseif own then view.box(self,g.x+g.w/2,g.y,g.w-16,g.h,{.07,.22,.29,.95}) end
    if own and g.edge then view.box(self,g.x+2,g.y,4,g.h-1,P.cyan) end
    local tone=row.position<=(g.medals or 3) and P.gold or g.rank_rest or P.white
    local rank=g.rank_text and P.text or P.display
    rank(self,g.x+g.rank_x,g.y,string.format("%02d",row.position),g.rank_size,tone,40)
    P.art(self,g.x+g.portrait_x,g.y,g.portrait_size,g.portrait_size,row.driver_id.."_head")
    P.text(self,g.x+g.name_x,g.y,C.driver(row.driver_id)..(own and g.you_tag and " / YOU" or ""),g.name_size,own and P.cyan or P.white,g.name_w)
    return own
end
return M
