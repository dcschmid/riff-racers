-- Draws one paginated credits page (rows and panels from paginate.lua) into a fresh group. Nodes created here are kept
-- out of view.nodes (a page is replaced many times) and counted instead. Colours follow credits/layout.lua.
local view=require "game.ui.common.view"
local L=require "game.ui.credits.layout"
local M={}
local function color(self,tone)
    local name=L.tone[tone] or "white"
    return name=="accent" and self.accent or L.color[name]
end
-- Returns the group node, the node count and (when `measure_overflow`) how many rows reach past their column.
function M.build(self,book,index,measure_overflow)
    local page=book.pages[index]
    local saved=self.nodes
    self.nodes={}
    local group=view.group(self)
    self.into=group
    for _,r in ipairs(page.rects) do
        local top,bottom=L.top-r.y0,L.top-r.y1
        view.box(self,L.x+L.w/2,(top+bottom)/2,L.w,top-bottom,L.color.card)
        view.box(self,L.x+L.bar_w/2,(top+bottom)/2,L.bar_w,top-bottom,self.accent)
    end
    local chapter=book.chapters[page.chapter]
    view.text(self,L.x,L.head_y,chapter.title,14,self.accent)
    local count=view.text(self,L.x+L.w,L.head_y,string.format("%d / %d",page.n,page.of),14,L.color.label)
    gui.set_pivot(count,gui.PIVOT_E)
    view.box(self,L.x+L.w/2,L.rule_y,L.w,1,{.25,.34,.52,.5})
    local overflow=0
    for _,r in ipairs(page.rows) do
        local node=view.text(self,r.x,L.top-r.y,r.t,r.size,color(self,r.tone))
        if r.right then gui.set_pivot(node,gui.PIVOT_E) end
        if measure_overflow then
            local w=view.text_width(node)
            if (r.right and r.x-w<L.x) or (not r.right and r.x+w>L.x+L.w) then overflow=overflow+1 end
        end
    end
    self.into=nil
    local made=#self.nodes
    self.nodes=saved
    return group,made,overflow
end
return M
