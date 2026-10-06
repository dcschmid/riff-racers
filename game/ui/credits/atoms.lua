-- Credits blocks -> placeable items. An item is a run of wrapped lines that is never split further:
--   {h, before, rows, glue?, cont_label?}   rows = {t,x,dy,size,tone,right?}, dy = centre offset from the item top.
-- `glue` keeps an item on the same page as the next one (headings, a card's title with its first field, widow control).
-- An atom is {frame, title, items}; framed atoms (cards, license texts) are drawn on a panel and may split between items.
local L=require "game.ui.credits.layout"
local wrap=require "game.ui.credits.wrap"
local T=L.type
local M={}
local FX,FW=L.x+L.pad_x,L.w-2*L.pad_x

local function stack(measure,text,kind,x,width,tone)
    local t,rows=T[kind],{}
    for i,line in ipairs(wrap.lines(text,t.size,width,measure)) do
        rows[#rows+1]={t=line,x=x,dy=(i-.5)*t.pitch,size=t.size,tone=tone or kind}
    end
    return rows,#rows*t.pitch
end
local function item(rows,h,before,glue) return {h=h,rows=rows,before=before or 0,glue=glue or nil} end

-- A paragraph keeps two lines together at each end so a page break never leaves a lone line.
local function para_items(measure,text,kind,x,width,before)
    local t=T[kind]
    local lines=wrap.lines(text,t.size,width,measure)
    local n,groups=#lines,{}
    if n==0 then return {} end
    if n<=4 then groups[1]={1,n}
    else
        groups[1]={1,2}
        for i=3,n-2 do groups[#groups+1]={i,i} end
        groups[#groups+1]={n-1,n}
    end
    local out={}
    for gi,g in ipairs(groups) do
        local rows={}
        for i=g[1],g[2] do rows[#rows+1]={t=lines[i],x=x,dy=(i-g[1]+.5)*t.pitch,size=t.size,tone=kind} end
        out[#out+1]=item(rows,(g[2]-g[1]+1)*t.pitch,gi==1 and before or 0)
    end
    return out
end

local function label_rows(measure,label,x,first_center)
    local t,rows=T.label,{}
    for i,line in ipairs(wrap.lines(label,t.size,L.label_w,measure)) do
        rows[#rows+1]={t=line,x=x,dy=first_center+(i-1)*t.pitch,size=t.size,tone="label"}
    end
    return rows,#rows*t.pitch
end

-- One field of a card: label column + wrapped value column, a note line, or a label with a list of entries.
local function field_items(measure,f,out)
    local vx,vw=FX+L.value_dx,FW-L.value_dx
    local kind=f.s==1 and "second" or "value"
    if f.n then
        local rows,h=stack(measure,f.n,"second",FX,FW)
        out[#out+1]=item(rows,h,6)
    elseif f.items then
        local n=#f.items
        for i,text in ipairs(f.items) do
            local rows,h=stack(measure,text,"item",vx,vw)
            if i==1 then
                local lrows,lh=label_rows(measure,f.l,FX,T.item.pitch/2)
                for _,r in ipairs(lrows) do rows[#rows+1]=r end
                h=math.max(h,lh)
            end
            local it=item(rows,h,i==1 and 6 or 2,(i==1 and n>=2) or (i==n-1 and n>=3))
            it.cont_label=f.l
            out[#out+1]=it
        end
    else
        local rows,h=stack(measure,f.v,kind,vx,vw)
        local lrows,lh=label_rows(measure,f.l,FX,T[kind].pitch/2)
        for _,r in ipairs(lrows) do rows[#rows+1]=r end
        out[#out+1]=item(rows,math.max(h,lh),6)
    end
end

local function head_item(measure,block)
    local kind="head"..math.min(block.l or 2,3)
    local rows,h=stack(measure,block.t,kind,L.x,L.w-(block.d and 120 or 0))
    if block.d then rows[#rows+1]={t=block.d,x=L.x+L.w,dy=T[kind].pitch/2,size=T.date.size,tone="date",right=true} end
    return item(rows,h,block.l and block.l<=2 and 20 or 14,true)
end

local function card_atom(measure,block,title)
    local items={}
    local rows,h,y={},0,0
    if block.kick then
        local k=T.kick;rows[#rows+1]={t=string.upper(block.kick),x=FX,dy=k.pitch/2,size=k.size,tone="kick"};y=k.pitch
    end
    if title then
        local trows,th=stack(measure,title,"title",FX,FW)
        for _,r in ipairs(trows) do r.dy=r.dy+y;rows[#rows+1]=r end
        y=y+th
    end
    if #rows>0 then items[1]=item(rows,y,0,true) end
    for _,f in ipairs(block.f or {}) do field_items(measure,f,items) end
    return {frame=true,title=title or block.kick,items=items}
end

local function legal_items(measure,body,items)
    local pending=14      -- air between the license's own fields and its text
    for _,b in ipairs(body) do
        if b.k=="gap" then pending=math.max(pending,8)
        elseif b.k=="rule" then pending=math.max(pending,12)
        elseif b.k=="h" then
            local rows,h=stack(measure,b.t,"legal_h",FX,FW)
            items[#items+1]=item(rows,h,math.max(pending,12),true);pending=0
        elseif b.k=="p" then
            for i,it in ipairs(para_items(measure,b.t,"legal",FX,FW,math.max(pending,0))) do
                if i>1 then it.before=0 end
                items[#items+1]=it
            end
            pending=0
        else
            local rows,h=stack(measure,b.t,"legal",FX,FW)
            items[#items+1]=item(rows,h,pending);pending=0
        end
    end
end

function M.build(measure,block)
    local k=block.k
    if k=="head" then return {items={head_item(measure,block)}}
    elseif k=="para" then return {items=para_items(measure,block.t,"para",L.x,L.w,12)}
    elseif k=="list" then
        local items={}
        for i,text in ipairs(block.items) do
            local rows,h=stack(measure,text,"value",L.x+18,L.w-18)
            rows[#rows+1]={t="\226\128\162",x=L.x+4,dy=T.value.pitch/2,size=T.value.size,tone="second"}
            items[#items+1]=item(rows,h,i==1 and 10 or 4)
        end
        return {items=items}
    elseif k=="card" then return card_atom(measure,block,block.t)
    elseif k=="legal" then
        local atom=card_atom(measure,{kick="License",f=block.f},block.t)
        legal_items(measure,block.body or {},atom.items)
        return atom
    end
    return {items={}}
end
return M
