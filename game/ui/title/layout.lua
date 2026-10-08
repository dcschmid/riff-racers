-- FIT canvas: grow the hero gently with visible width; never stretch artwork.
local frame=require "game.ui.common.frame"
local M={LOGO_RATIO=2048/682}
function M.get(f)
    local safe=frame.safe(f)
    local width=math.min(730,f.vw*.51)
    return {left=safe.left-18,right=safe.right,bottom=safe.bottom,
        width=width,logo_y=466,logo_h=width/M.LOGO_RATIO,
        headline_y=604,subtitle_y=312,prompt_y=207,prompt_w=math.min(418,width-24)}
end
return M
