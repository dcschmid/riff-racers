-- Fixed FIT canvas: cards retain their proportions; ultrawide space belongs to the workshop.
local view=require "game.ui.common.view"
local T=require "game.ui.common.setup.tokens"
local M={}
M.left={x=40,w=396}
M.tabs={y=554,h=40,x={40,141,265,443},w={96,119,173,118}}
M.rows={x=40,w=396,h=49,y0=495,pitch=55,count=6}
function M.row_y(i) return M.rows.y0-(i-1)*M.rows.pitch end
M.fans={x=40,y=124,w=284,h=114}
M.stage={cx=686,name_y=231,sub_y=211}
M.detail={x=936,w=304,top=620,bottom=330}
M.pill={x=936,y=665,w=304,h=62}
M.actions={y=304,equip={x=936,w=196},back={x=1138,w=102}}
M.tiles={x=340,y=124,w=900,h=114}
M.ink=T.ink;M.slate=T.pale
function M.wrapped(self,x,top,text,size,c,width)
 local n=view.text(self,x,top,text,size,c);gui.set_pivot(n,gui.PIVOT_NW);gui.set_line_break(n,true)
 gui.set_size(n,vmath.vector3(width/(size/22),size*4,0));gui.set_outline(n,vmath.vector4(.012,.017,.045,.18));return n
end
function M.color(c,a) return vmath.vector4(c[1],c[2],c[3],a or c[4] or 1) end
function M.chip(self,x,y,h)
 local chip={x=x,y=y,h=h or 22};chip.box=view.box(self,x,y,10,chip.h,M.slate);gui.set_pivot(chip.box,gui.PIVOT_W)
 chip.text=view.text(self,x+8,y,"",12,M.ink);gui.set_outline(chip.text,vmath.vector4(0,0,0,0));return chip
end
function M.chip_set(chip,text,fill,ink,x)
 chip.x=x or chip.x;gui.set_text(chip.text,text);gui.set_color(chip.text,M.color(ink or M.ink));gui.set_color(chip.box,M.color(fill))
 local w=view.text_width(chip.text)+16;gui.set_size(chip.box,vmath.vector3(w,chip.h,0))
 gui.set_position(chip.box,vmath.vector3(chip.x-640,chip.y-360,0));gui.set_position(chip.text,vmath.vector3(chip.x+8-640,chip.y-360,0));chip.w=w;return w
end
return M
