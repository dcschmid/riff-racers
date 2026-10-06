-- Fills fixed-size pages with the items from atoms.lua. Predictable pagination, no scrolling and no font shrinking:
--   * every chapter starts on a new page;
--   * a framed entry that fits in KEEP of a page is never split; a taller one splits between items and each
--     continuation page repeats its title ("... - CONTINUED") inside a fresh panel;
--   * glued items (headings, a card's title with its first field, paragraph ends) never separate.
-- Page: {chapter, n, of, rows={t,x,y,size,tone,right?,dup?}, rects={y0,y1,tone}, used}; y is measured down from the frame top.
local L=require "game.ui.credits.layout"
local atoms=require "game.ui.credits.atoms"
local T=L.type
local M={}

local function close_seg(S)
    local seg=S.seg
    if not seg then return end
    S.y=S.y+L.pad_bottom
    S.page.rects[#S.page.rects+1]={y0=seg.y0,y1=S.y,tone="card"}
    S.seg=nil
end
local function start_page(S)
    S.page={chapter=S.ci,rows={},rects={},used=0};S.pages[#S.pages+1]=S.page
    S.y,S.top=0,true
end
local function next_page(S)
    close_seg(S);S.page.used=S.y;start_page(S)
end
local function open_seg(S,atom,cont)
    if S.y>0 then S.y=S.y+L.block_gap end
    S.seg={y0=S.y}
    S.y=S.y+L.pad_top;S.top=true
    if cont then
        local c=T.cont
        S.page.rows[#S.page.rows+1]={t=string.upper(atom.title or "").." - CONTINUED",x=L.x+L.pad_x,y=S.y+c.pitch/2,size=c.size,tone="cont",dup=true}
        S.y=S.y+c.pitch
    end
end
-- Height needed to place items i..j now (opening a panel first when the atom is framed and none is open).
local function need(S,atom,i,j,opening,cont)
    local items,top,h=atom.items,S.top,0
    if opening then h=(S.y>0 and L.block_gap or 0)+L.pad_top+(cont and T.cont.pitch or 0);top=true end
    for k=i,j do h=h+((k==i and top) and 0 or items[k].before)+items[k].h end
    return h+(atom.frame and L.pad_bottom or 0)
end
local function place_run(S,atom,i,j)
    for k=i,j do
        local it=atom.items[k]
        S.y=S.y+(S.top and 0 or it.before)
        local rows=S.page.rows
        for _,r in ipairs(it.rows) do rows[#rows+1]={t=r.t,x=r.x,y=S.y+r.dy,size=r.size,tone=r.tone,right=r.right} end
        -- A list that continues on a new page repeats its label.
        if S.top and atom.started and it.cont_label then
            rows[#rows+1]={t=it.cont_label,x=L.x+L.pad_x,y=S.y+T.item.pitch/2,size=T.label.size,tone="label",dup=true}
        end
        S.y=S.y+it.h;S.top=false
    end
end
local function whole_height(atom)
    local h=L.pad_top+L.pad_bottom
    for k,it in ipairs(atom.items) do h=h+it.h+(k>1 and it.before or 0) end
    return h
end

local function place(S,atom)
    local items,n=atom.items,#atom.items
    if n==0 then return end
    local keep=atom.frame and whole_height(atom)<=L.keep*L.H
    local i=1
    while i<=n do
        local j=i
        if keep then j=n else while items[j].glue and j<n do j=j+1 end end
        local opening,cont=atom.frame and not S.seg,atom.frame and atom.started
        if need(S,atom,i,j,opening,cont)>L.H-S.y and S.y>0 then
            next_page(S);opening,cont=atom.frame and not S.seg,atom.frame and atom.started
        end
        if need(S,atom,i,j,opening,cont)>L.H-S.y and j>i then j=i end
        if opening then open_seg(S,atom,cont) end
        place_run(S,atom,i,j)
        atom.started=true;i=j+1
    end
    close_seg(S)
end

function M.build(chapters,measure)
    local pages,info={},{}
    for ci,chapter in ipairs(chapters) do
        local S={pages=pages,ci=ci}
        start_page(S)
        local first=#pages
        for _,block in ipairs(chapter.blocks) do place(S,atoms.build(measure,block)) end
        close_seg(S);S.page.used=S.y
        info[ci]={id=chapter.id,title=chapter.title,first=first,last=#pages}
        for p=first,#pages do pages[p].n,pages[p].of=p-first+1,#pages-first+1 end
    end
    return {pages=pages,chapters=info,total=#pages}
end
return M
