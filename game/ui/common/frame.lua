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
-- Safe-area margins in canvas units, measured from the visible bounds (x0..x1, y0..y1) inward. Three tiers, all defined here so a screen
-- never carries its own number (docs/engineering/ui-ux-sprint-2/02-design-system.md part C):
--   menu   text and controls of the shell screens (main menu, title, Settings, Credits, Controls, Pause): 70 left (the shared editorial margin),
--          44 right, 40 top, 34 bottom.
--   setup  the race-setup screens (World/Track, Difficulty, Driving Assists; common/setup): 52 left and right, 40 top, 34 bottom.
--   hud    the race HUD's corner clusters: 52 left/right, 38 top/bottom.
-- Rule: mandatory information stays at least 3 % of the canvas height (21.6 units) from every window edge (MIN_MARGIN); every margin below is above
-- that. Backgrounds and bands ("bleed") may reach the real edge, text and controls may not enter the margin. The one exception inside the margin is the
-- help bar: its centre sits FOOTER units above the real bottom edge. The key caps are KEYCAP_H high, so they start FOOTER-KEYCAP_H/2 = 22 units above the edge,
-- above MIN_MARGIN (they were 17 with the old FOOTER of 30, which the surface audit found); the capitals of the words end 28.7 px above it (4 % at 720p).
M.MARGIN={menu={l=70,r=44,t=40,b=34},setup={l=52,r=52,t=40,b=34},hud={l=52,r=52,t=38,b=38}}
M.MIN_MARGIN=REF_H*.03
M.FOOTER=35
M.KEYCAP_H=26
-- Safe-area edges in canvas units (menu tier); the 70 unit left margin matches the other shell screens.
function M.safe(f)
    local m=M.MARGIN.menu
    return {left=f.x0+m.l,right=f.x1-m.r,bottom=f.y0+m.b,top=f.y1-m.t}
end
return M
