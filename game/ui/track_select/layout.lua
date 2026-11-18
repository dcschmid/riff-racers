-- Shared geometry and tones for the select screens (1280 x 720 canvas, y up).
local T=require "game.ui.common.setup.tokens"
local M={
    -- The card is 16:9 and 600 wide (it was 660): the track tiles below it carry the track names (UI sprint 2, package 06, follow-up), which needs two name lines
    -- of vertical room. Its top edge stays at y 544.
    card={x=854,y=375.25,w=600,h=337.5},
    -- The strip of five tiles spans the whole free width right of the left column (x 480 .. 1228): at the 18 unit text floor a name is 117-179 units wide, so a
    -- tile must be about 143 wide for the names to stand under their tiles without touching (tests/ui_text_fit.lua measures it). rail_y is the tile centre,
    -- rail_top the upper frame edge, rail_bottom the lowest ink of a two line name; the help bar band starts at y 60.
    rail_x=854,rail_y=151,rail_w=748,rail_top=194.5,rail_bottom=64,rail_gap=8,rail_max=150,name_step=21,
    -- BACK on the track stage: the header row, left of SAVED HIGHLIGHTS (x 900 .. 1190); the left column has no room for a third button.
    back={x=730,y=620,w=150,h=40},
    col=T.safe,panel_w=414,
}
-- Tile width and height (16:9 like the preview images) for `count` tracks.
function M.tile(count)
    local w=math.min(M.rail_max,(M.rail_w-M.rail_gap*(count-1))/count)
    return w,math.floor(w*9/16+.5)
end
-- The lines of one track name under its tile (18 units, upper case): one line when it fits tile width + gap, else two lines split at the space that balances them
-- (measure(text,size) -> width). A word is never split: THUNDERFORGE is one word of about 147 units and stands on one line.
function M.name_lines(name,count,measure)
    local text=string.upper(name)
    local limit=M.tile(count)+M.rail_gap
    if measure(text,18)<=limit then return {text} end
    local best,best_width
    for at in text:gmatch("()%s") do
        local a,b=text:sub(1,at-1),text:sub(at+1)
        local width=math.max(measure(a,18),measure(b,18))
        if not best_width or width<best_width then best,best_width={a,b},width end
    end
    return best or {text}
end
return M
