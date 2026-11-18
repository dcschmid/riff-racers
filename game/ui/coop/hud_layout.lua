-- FIT-canvas positions for the two real split-screen viewports. Pure geometry, no engine state.
local M={left_w=320,right_w=276,top_h=112,bottom_h=68,tyre_lift=8,tyre_w=540}
function M.get(f)
    local left,right=f.x0+32,f.x1-32
    local out={}
    for slot=1,2 do
        local top=slot==1 and f.y1-26 or 360-26
        local bottom=slot==1 and 360+26 or f.y0+26
        out[slot]={left=left,right=right,top=top,bottom=bottom,mid=(top+bottom)/2}
    end
    return out
end
function M.rects(f,scale)
    local out={}
    for slot,v in ipairs(M.get(f)) do
        out[slot]={
            TL={v.left,v.top-M.top_h*scale,v.left+M.left_w*scale,v.top},
            TR={v.right-M.right_w*scale,v.top-86*scale,v.right,v.top},
            BL={v.left,v.bottom,v.left+M.left_w*scale,v.bottom+M.bottom_h*scale},
            BR={v.right-M.right_w*scale,v.bottom,v.right,v.bottom+M.bottom_h*scale},
        }
    end
    return out
end
return M
