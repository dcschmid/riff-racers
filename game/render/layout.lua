local M={}
function M.update(views,width,height,split)
    local bottom=math.floor(height/2)
    views[1].x=0;views[1].y=split and bottom or 0;views[1].width=width;views[1].height=split and height-bottom or height
    if split then views[2].x=0;views[2].y=0;views[2].width=width;views[2].height=bottom end
end
return M
