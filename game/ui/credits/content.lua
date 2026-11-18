-- Only the active section or selected legal file creates reading nodes.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local icons=require "game.ui.credits.icons"
local wrap=require "game.ui.credits.wrap"
local L=require "game.ui.credits.layout"
local M={}
local function text(self,x,y,s,size,c) return skin.text(self,x,y,s,size,c) end
local function lines(self,s,width)
    return wrap.lines(s,18,width or L.w,self.measure)
end
local function paragraph(self,s,y,c)
    for _,line in ipairs(lines(self,s)) do text(self,L.x,y,line,18,c or T.pale);y=y-25 end
    return y
end
function M.header(self,section,title,subtitle)
    icons.draw(self,section.icon,98,518,32,T.cyan)
    skin.display(self,128,522,title or section.title,26,T.white,574)
    text(self,128,492,subtitle or section.subtitle,18,T.pale,574)
    view.box(self,395,471,626,1,{.22,.36,.52,.75})
end
function M.normal(self,s)
    M.header(self,s)
    if s.cards then
        paragraph(self,s.description,438)
        for i,card in ipairs(s.cards) do
            local y=363-(i-1)*103
            skin.panel(self,L.x,y,L.w,85)
            view.box(self,L.x+2,y,4,85,({T.cyan,T.magenta,T.orange})[i])
            skin.display(self,L.x+24,y+15,card.title,26,T.white)
            text(self,L.x+24,y-17,card.body,18,T.pale)
        end
        return
    end
    skin.panel(self,L.x,413,L.w,91)
    view.box(self,L.x+2,413,4,91,T.cyan)
    skin.display(self,L.x+24,429,s.headline,32,T.white,L.w-48)
    text(self,L.x+24,394,s.role,17,s.id=="music" and T.magenta or T.orange)
    local y=paragraph(self,s.description,338)
    if s.items then
        y=y-24
        for i,item in ipairs(s.items) do
            local x=L.x+((i-1)%2)*318;local row=y-math.floor((i-1)/2)*45
            skin.panel(self,x,row,298,36)
            view.box(self,x+14,row,3,14,T.magenta)
            text(self,x+28,row,item,18,T.white)
        end
    elseif s.id=="thanks" then
        icons.draw(self,"heart",391,222,72,T.magenta)
    end
    if s.note then paragraph(self,s.note,L.note_y,T.pale) end
end
function M.list(self,data,s)
    M.header(self,s)
    local item=self.carry.item or 1
    local first=math.max(1,math.min(item-2,#data-L.list_visible+1))
    for index=first,math.min(#data,first+L.list_visible-1) do
        local e=data[index];local y=441-(index-first)*51
        local b=skin.button(self,L.x,y,L.w,e.name,"item:"..index,{row=true,h=46,size=21,pad=18,dy=11,nudge=false})
        b.category_selected=index==item
        view.extra(b,text(self,L.x+18,y-13,tostring(e.type or "").." / "..tostring(e.license or ""),18,T.pale),L.x+18,y-13)
        if index==item then self.focus=#self.buttons end
    end
    text(self,L.x,L.list_counter_y,string.format("%02d / %02d",item,#data),18,T.cyan)
    text(self,L.x+148,L.list_counter_y,"SELECT AN ENTRY FOR ITS DETAILS",18,T.pale)
    paragraph(self,s.note,L.list_note_y,T.muted)
end
local function append(self,out,s)
    for _,line in ipairs(lines(self,s)) do out[#out+1]=line end
end
function M.detail_lines(self,e)
    local out={}
    for _,field in ipairs({{"CREATOR",e.creator},{"USED FOR",e.usage},{"LICENSE",e.license}}) do
        append(self,out,field[1]);append(self,out,tostring(field[2] or "NOT RECORDED"));out[#out+1]=""
    end
    append(self,out,"SOURCE")
    for _,url in ipairs(e.sources or {}) do append(self,out,tostring(url)) end
    return out
end
function M.legal_lines(self,path)
    local raw=sys.load_resource("/"..path)
    local out={}
    if not raw then
        -- A damaged install must not take the screen down: say so, name the file and keep Back working.
        append(self,out,"THIS NOTICE FILE COULD NOT BE LOADED.");out[#out+1]=""
        append(self,out,tostring(path))
        return out
    end
    -- Preserve original line order, paragraph breaks and all non-whitespace characters.
    for line in (raw.."\n"):gmatch("([^\n]*)\n") do
        if line:match("%S") then append(self,out,line) else out[#out+1]="" end
    end
    return out
end
function M.scrollbar(self,total)
    self.scroll_label=text(self,L.x,136,"",18,T.cyan)
    view.box(self,715,302,3,300,{.14,.23,.37,1})
    self.scroll_thumb=view.box(self,715,302,3,300,T.cyan)
    self.reader_nodes={}
    for i=1,L.visible do self.reader_nodes[i]=text(self,L.x,L.top-(i-1)*L.pitch,"",18,T.white) end
end
function M.populate(self)
    local first=self.carry.scroll or 1;local total=#self.reader_lines
    for i,node in ipairs(self.reader_nodes) do gui.set_text(node,self.reader_lines[first+i-1] or "") end
    local last=math.min(total,first+L.visible-1)
    gui.set_text(self.scroll_label,string.format("LINES %d - %d / %d",first,last,total))
    local h=300*math.min(1,L.visible/math.max(1,total))
    local k=(first-1)/math.max(1,total-L.visible)
    gui.set_size(self.scroll_thumb,vmath.vector3(3,h,0))
    gui.set_position(self.scroll_thumb,vmath.vector3(715-640,452-h/2-k*(300-h)-360,0))
end
return M
