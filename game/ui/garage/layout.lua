-- Garage geometry (1280 x 720 canvas, y up), palette and text helpers. Three columns: tabs + reward list + Fans card on the
-- left, the live kart (3D, drawn by the showcase stage) with a caption in the middle, the detail card on the right.
-- ui/showcase/pose.lua keeps the kart inside the middle column; tests/ui_motion.lua pins that.
local view=require "game.ui.common.view"
local M={col=70}
M.left={x=70,w=360}
M.tabs={y=512,h=40,x={70,166,282},w={92,110,148}}
M.rows={x=70,w=360,h=48,y0=458,pitch=54,count=5}
function M.row_y(i) return M.rows.y0-(i-1)*M.rows.pitch end
M.fans={x=70,y=149,w=360,h=112}
M.stage={cx=632,name_y=262,sub_y=238,card_y=236,note_y=196}
M.detail={x=860,w=376,top=550,bottom=146}
M.pill={x=900,y=588,w=336,h=62}
M.actions={y=112,equip={x=860,w=250},back={x=1116,w=120}}
M.dim={.5,.55,.68,1}
M.ink={.035,.045,.09,1}
M.gold={1,.79,.38,1}
M.slate={.55,.6,.72,1}
-- Row looks. A locked row stays selectable (so it can be previewed and read) but is visibly dimmer and carries a lock icon.
function M.palette(state,accent)
    if state=="locked" then
        return {box={{.05,.06,.1,.82},{.13,.17,.27,1}},label={{.5,.54,.66,1},view.white},bar=M.slate}
    elseif state=="equipped" or state=="complete" then
        return {box={{accent[1]*.14+.03,accent[2]*.14+.04,accent[3]*.14+.06,.92},{accent[1]*.3+.06,accent[2]*.3+.08,accent[3]*.3+.1,1}},
            label={view.white,view.white},bar=accent}
    end
    return nil
end
-- Wrapped text: top-left anchored at (x,top), laid out `width` canvas units wide. Text nodes lay out unscaled, so the box is
-- widened by the inverse of the node scale. Returns the node.
function M.wrapped(self,x,top,text,size,c,width)
    local node=view.text(self,x,top,text,size,c)
    gui.set_pivot(node,gui.PIVOT_NW)
    gui.set_line_break(node,true)
    gui.set_size(node,vmath.vector3(width/(size/22),size*3,0))
    return node
end
function M.set_wrapped(node,text) gui.set_text(node,text or "") end
function M.color(c,a) return vmath.vector4(c[1],c[2],c[3],a or c[4] or 1) end
-- Pill: a small label chip whose width follows its text. set(chip,text,fill,ink) restyles it.
function M.chip(self,x,y,h)
    local chip={x=x,y=y,h=h or 26}
    chip.box=view.box(self,x,y,10,chip.h,M.slate);gui.set_pivot(chip.box,gui.PIVOT_W)
    chip.text=view.text(self,x+10,y,"",15,M.ink);gui.set_outline(chip.text,vmath.vector4(0,0,0,0))
    return chip
end
function M.chip_set(chip,text,fill,ink,x)
    chip.x=x or chip.x
    gui.set_text(chip.text,text);gui.set_color(chip.text,M.color(ink or M.ink));gui.set_color(chip.box,M.color(fill))
    local w=view.text_width(chip.text)+20
    gui.set_size(chip.box,vmath.vector3(w,chip.h,0))
    gui.set_position(chip.box,vmath.vector3(chip.x-640,chip.y-360,0));gui.set_position(chip.text,vmath.vector3(chip.x+10-640,chip.y-360,0))
    chip.w=w
    return w
end
return M
