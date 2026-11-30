-- Main-menu geometry in the existing FIT canvas. Extra width belongs to the stage.
local frame=require "game.ui.common.frame"
local M={LOGO_RATIO=2048/682,PANEL_H=40,STEP=46}
function M.get(f)
    local s=frame.safe(f)
    local left=s.left-2
    local width=math.min(500,f.vw*.40)
    return {left=left,width=width,logo_h=width/M.LOGO_RATIO,logo_y=563,
        kicker_y=662,tagline_y=461,panel_w=418,first_y=408,
        bottom=s.bottom+2,right=s.right,theme_x=s.right-248,theme_y=135,notice_y=250,
        -- the QUIT question takes the place of the list: its card spans the first row down to 228 units below it
        dialog_top=428,dialog_bottom=200,dialog_w=470,
        -- the update notice (ALPHA-14): card on the right above the refusal banner, its two buttons under it
        update_w=420,protect_y=462,update_left=s.right-420-8,update_y=380,update_buttons_y=318,update_visit_w=300,update_later_w=110}
end
return M
