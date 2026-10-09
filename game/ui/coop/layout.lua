-- Geometry of the co-op shell screens in 1280 x 720 canvas units (y up). The lobby cards for N racers come from one
-- function, so a third or fourth slot would only need a wider table of colours, not new constants.
local M={col=52,right=1228,gap=34,card_y=355,card_h=288,panel_y=133,panel_h=106}
-- Equal-width player cards across the content column.
function M.cards(n)
    n=math.max(1,n or 2)
    local w=(M.right-M.col-M.gap*(n-1))/n
    local rects={}
    for i=1,n do rects[i]={cx=M.col+w/2+(i-1)*(w+M.gap),cy=M.card_y,w=w,h=M.card_h} end
    return rects
end
-- Co-op Mode Select: mode cards on the left (focus order SINGLE, TOUR, RESUME, BACK), preview and rules on the right.
M.select={col=70,w=580,card_h=104,ys={452,340,228},back_y=118,
    right=700,right_w=510,preview={cx=955,cy=398,w=380,h=214},caption_y=258,rules_y=150,banner_y=64}
return M
