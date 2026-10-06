-- Right rail of the Credits reader: the contents list (current chapter highlighted, clickable), the big page counter,
-- a progress bar with chapter ticks and the PREVIOUS / NEXT / BACK buttons. Static nodes, updated in place per page.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local motion=require "game.ui.common.motion"
local L=require "game.ui.credits.layout"
local M={}
local IDLE,ON={.06,.075,.125,.8},{.14,.2,.3,1}
local function vec(x,y) return vmath.vector3(x-640,y-360,0) end
local function mix(a,b,k) return vmath.vector4(a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k,(a[4] or 1)+((b[4] or 1)-(a[4] or 1))*k) end
local function range(c) return c.first==c.last and string.format("%02d",c.first) or string.format("%02d-%02d",c.first,c.last) end
function M.build(self,book)
    local x,w=L.rail.x,L.rail.w
    local r={rows={},x=x}
    view.text(self,x,540,"CONTENTS",14,self.accent)
    for i,c in ipairs(book.chapters) do
        local y=500-(i-1)*54
        local row={k=0}
        row.box=view.box(self,x+w/2,y,w,46,IDLE)
        row.bar=view.box(self,x+2,y,4,46,self.accent)
        row.title=view.text(self,x+22,y+2,c.title,20,view.muted)
        row.range=view.text(self,x+w-14,y+2,range(c),15,L.color.label)
        gui.set_pivot(row.range,gui.PIVOT_E)
        r.rows[i]=row
    end
    view.text(self,x,288,"PAGE",14,L.color.label)
    r.num=view.text(self,x,250,"",64,self.accent)
    r.total=view.text(self,x,246,"",28,view.muted)
    r.bar=widgets.bar(self,x,206,w,6,{.3,.45,.7,.5},self.accent)
    for i=2,#book.chapters do
        view.box(self,x+w*(book.chapters[i].first-1)/book.total,206,2,14,{.5,.6,.8,.7})
    end
    view.button(self,x,112,164,"< PREVIOUS","previous",{size=22,pad=18,marker=false,nudge=false})
    view.button(self,x+174,112,120,"NEXT >","next",{size=22,pad=18,marker=false,nudge=false})
    view.button(self,1116,112,120,"BACK","main_menu",{size=22,pad=18,marker=false,nudge=false})
    return r
end
-- Counter, progress and chapter target for `page`.
function M.show(r,book,page)
    local chapter=book.pages[page].chapter
    r.chapter=chapter
    gui.set_text(r.num,string.format("%02d",page))
    gui.set_text(r.total,"/ "..book.total)
    gui.set_position(r.total,vec(r.x+view.text_width(r.num)+14,246))
    widgets.bar_set(r.bar,book.chapters[chapter].last/book.total,page/book.total)
end
function M.update(r,dt)
    for i,row in ipairs(r.rows) do
        row.k=motion.damp(row.k,i==r.chapter and 1 or 0,dt,.07)
        gui.set_color(row.box,mix(IDLE,ON,row.k))
        gui.set_color(row.title,mix(view.muted,view.white,row.k))
        gui.set_enabled(row.bar,row.k>.02)
    end
end
-- Chapter index under a click, or nil.
function M.hit(r,x,y)
    for i,row in ipairs(r.rows) do if gui.pick_node(row.box,x,y) then return i end end
end
return M
