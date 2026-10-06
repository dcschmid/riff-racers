-- Visible area of the 1280 x 720 shell canvas for the real window.
-- The shell root is ADJUST_FIT, so the canvas scales by u=min(w/1280,h/720) and is centred;
-- nodes outside 0..1280 / 0..720 still draw. Screens that need full-bleed layers or left/right
-- aligned content read the bounds here instead of using anchors or extra root nodes.
local M={rev=0}
local REF_W,REF_H=1280,720
function M.compute(w,h)
    if not w or not h or w<1 or h<1 then w,h=REF_W,REF_H end
    local u=math.min(w/REF_W,h/REF_H)
    local vw,vh=w/u,h/u
    return {w=w,h=h,u=u,vw=vw,vh=vh,x0=REF_W/2-vw/2,x1=REF_W/2+vw/2,y0=REF_H/2-vh/2,y1=REF_H/2+vh/2}
end
local last
-- Cached; `rev` increments only when the window size changes.
function M.get()
    local w,h=REF_W,REF_H
    if window and window.get_size then w,h=window.get_size() end
    if not last or last.w~=w or last.h~=h then
        M.rev=M.rev+1
        last=M.compute(w,h);last.rev=M.rev
    end
    return last
end
-- Safe-area edges in canvas units; the 70 unit left margin matches the other shell screens.
function M.safe(f)
    return {left=f.x0+70,right=f.x1-44,bottom=f.y0+34,top=f.y1-40}
end
return M
