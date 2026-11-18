-- Geometry of the tyre panels on the grid (pure: no engine state), shared by the widget that draws them (w_tyres.lua) and the input router that hit-tests a click.
-- Local coordinates of the right panel GR: origin at the bottom-right corner of the HUD safe area, x runs left, y up. A card is a leaning box 262 wide and
-- CARD_H high; rows are PITCH apart; while the grid waits (race.hold) a START RACE row sits under the hint and the panel grows by HOLD_EXTRA.
local layout=require "game.ui.hud.layout"
local M={CARD_W=262,CARD_H=50,PITCH=56,CARD_X=-139,HOLD_EXTRA=50,START_H=34,GL_H=160}
-- The height of the right panel for n compound rows: the title row (34), the rows, the hint row (36 to the last row's bottom edge), the START row while it waits.
function M.gr_height(n,hold) return 120+(math.max(n,1)-1)*M.PITCH+(hold and M.HOLD_EXTRA or 0) end
function M.card_y(height,i) return height-59-(i-1)*M.PITCH end
function M.hint_y(hold) return 16+(hold and M.HOLD_EXTRA or 0) end
M.START_Y=34           -- centre of the START RACE row
M.TIMER_Y=8            -- the thin bar under it: the seconds left before the countdown starts by itself
-- Canvas rectangles {x0,y0,x1,y1} of the clickable parts for a frame, the HUD scale and the number of compound rows (the leaning box is hit as its rectangle).
function M.rects(f,scale,n,hold)
    local e=layout.edges(f)
    local ax,ay=e.r,e.b
    local height=M.gr_height(n,hold)
    local out={cards={}}
    for i=1,n do
        local cy=M.card_y(height,i)
        out.cards[i]={ax+(M.CARD_X-M.CARD_W/2)*scale,ay+(cy-M.CARD_H/2)*scale,ax+(M.CARD_X+M.CARD_W/2)*scale,ay+(cy+M.CARD_H/2)*scale}
    end
    if hold then
        out.start={ax+(M.CARD_X-M.CARD_W/2)*scale,ay+(M.START_Y-M.START_H/2)*scale,ax+(M.CARD_X+M.CARD_W/2)*scale,ay+(M.START_Y+M.START_H/2)*scale}
    end
    return out
end
-- A pointer position as the engine reports it in an input action -> canvas coordinate of the FIT root (frame.lua). Input actions carry the PROJECT display's
-- coordinates (game.project display 1280 x 720, origin bottom left, stretched over the whole window whatever its shape; measured: a click at window pixel
-- (1634,772) of a 1920 x 1080 window arrives as 1090,205), so the window pixel is x * w / 1280, y * h / 720 before the uniform FIT scale of the canvas is undone.
M.DISPLAY_W,M.DISPLAY_H=1280,720
function M.canvas(f,x,y)
    local wx,wy=x*f.w/M.DISPLAY_W,y*f.h/M.DISPLAY_H
    return 640+(wx-f.w/2)/f.u,360+(wy-f.h/2)/f.u
end
-- Which part an input action's pointer position (x, y as above) hits: "start", the index of a card, or nil.
function M.hit(f,scale,n,hold,ax,ay)
    local x,y=M.canvas(f,ax,ay)
    local r=M.rects(f,scale,n,hold)
    local function inside(b) return x>=b[1] and x<=b[3] and y>=b[2] and y<=b[4] end
    if r.start and inside(r.start) then return "start" end
    for i,b in ipairs(r.cards) do if inside(b) then return i end end
end
return M
