-- Keycaps and controller glyphs built from box nodes and text (the UI fonts have no key or button symbols).
-- Controller face buttons are drawn by POSITION, a four-diamond cluster with the pressed one lit, because no
-- controller-family detection exists and letters differ per vendor (A/B/X/Y versus cross/circle/square/triangle).
local view=require "game.ui.common.view"
local M={CAP_H=28}
local CAP,WORD,DIM={.13,.17,.28,1},{.11,.2,.3,1},{.2,.26,.4,1}
local FACE={{"north",0,1},{"west",-1,0},{"east",1,0},{"south",0,-1}}
-- Chip with its left edge at x (the widgets.help keycap look); returns its width.
function M.cap(self,x,y,text,fill)
    local box=view.box(self,x,y,10,M.CAP_H,fill or CAP);gui.set_pivot(box,gui.PIVOT_W)
    local label=view.text(self,x+11,y,text,16,view.white)
    gui.set_outline(label,vmath.vector4(0,0,0,0))
    local w=view.text_width(label)+22
    gui.set_size(box,vmath.vector3(w,M.CAP_H,0))
    return w
end
-- Diamond cluster, `at` = "south" | "east" | "west" | "north" is the lit button; returns its width.
function M.face(self,x,y,at,s)
    s=s or 26
    local d,side=s*.3,s*.34
    for _,f in ipairs(FACE) do
        local node=view.box(self,x+s/2+f[2]*d,y+f[3]*d,side,side,f[1]==at and self.accent or DIM)
        gui.set_rotation(node,vmath.vector3(0,0,45))
    end
    return s
end
-- Lays a cell's tokens (controls/model.lua) out from x; returns the total width.
function M.row(self,x,y,tokens)
    local cx=x
    for _,t in ipairs(tokens) do
        if t.cap then cx=cx+M.cap(self,cx,y,t.cap)+6
        elseif t.word then cx=cx+M.cap(self,cx,y,t.word,WORD)+6
        elseif t.face then
            cx=cx+M.face(self,cx,y,t.face)+6
            if t.text then cx=cx+view.text_width(view.text(self,cx,y,t.text,14,view.muted))+8 end
        elseif t.sep then view.text(self,cx+4,y,"/",18,view.muted);cx=cx+22
        elseif t.note then cx=cx+view.text_width(view.text(self,cx,y,t.note,15,view.muted))+6 end
    end
    return cx-x
end
return M
