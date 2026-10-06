-- Credits reader: wrapping and pagination with a fake variable-width font. Pure Lua; it does not prove the GUI
-- draws the same widths (the engine probe logs SHELL_CREDITS overflow for that).
hash=hash or function(v) return v end
local L=require "game.ui.credits.layout"
local wrap=require "game.ui.credits.wrap"
local paginate=require "game.ui.credits.paginate"
local model=require "game.ui.credits.model"
local chapters=require "game.content.credits"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

-- Narrow punctuation, wide m/w, caps/digits wider, multibyte bytes cheap (3 bytes ~ 0.8 em).
local NARROW,WIDE="il.,:;'|! ","mwMW@"
local function measure(text,size)
    local w=0
    for i=1,#text do
        local b=text:byte(i)
        local ch=text:sub(i,i)
        if b>=128 then w=w+.27
        elseif NARROW:find(ch,1,true) then w=w+.3
        elseif WIDE:find(ch,1,true) then w=w+.85
        elseif ch:match("%u") then w=w+.68
        elseif ch:match("%d") then w=w+.6
        else w=w+.54 end
    end
    return w*size
end
local function squash(s) return (s:gsub("%s+","")) end
local function utf8_ok(s)
    local i,n=1,#s
    while i<=n do
        local b=s:byte(i)
        local len=b<128 and 1 or (b>=194 and b<224) and 2 or (b>=224 and b<240) and 3 or (b>=240 and b<245) and 4 or 0
        if len==0 or i+len-1>n then return false end
        for k=i+1,i+len-1 do local c=s:byte(k);if c<128 or c>=192 then return false end end
        i=i+len
    end
    return true
end

-- Wrapping: lines fit, nothing is lost, over-long tokens break without losing a character.
local text="Original generated distorted chord/drum loop; no recorded samples \226\128\148 Lukasz and more words follow here"
local lines=wrap.lines(text,18,300,measure)
check(#lines>1,"text wraps")
for _,line in ipairs(lines) do check(measure(line,18)<=300*L.slack+1e-6,"line fits: "..line);check(utf8_ok(line),"no split character") end
check(squash(table.concat(lines))==squash(text),"wrapping keeps every character")
local url="https://opengameart.org/sites/default/files/very/long/path/to/some_file_name_loop_0.wav"
local hex=string.rep("69d74b106509037ce547429e4c3f9ae906b0fffe88d0bb8b3b5a8b0cfc239048",1)
for _,token in ipairs({url,hex,"https://x.y","a"}) do
    local got=wrap.lines(token,16,200,measure)
    for _,line in ipairs(got) do check(measure(line,16)<=200*L.slack+1e-6,"token piece fits: "..line) end
    check(table.concat(got)==token,"token pieces concatenate to the token")
end
check(#wrap.lines(hex,16,200,measure)==math.ceil(measure(hex,16)/(200*L.slack)),"a hash splits into balanced pieces")
check(#wrap.lines("",16,200,measure)==0,"empty text has no lines")
local multi=wrap.lines(string.rep("\226\128\148",40),16,60,measure)
for _,line in ipairs(multi) do check(utf8_ok(line) and #line%3==0,"multi-byte characters stay whole") end

-- The real credits book.
local book=paginate.build(chapters,measure)
check(book.total>=#chapters and #book.chapters==#chapters,"every chapter has pages")
local previous=0
for i,c in ipairs(book.chapters) do
    check(c.first==previous+1 and c.last>=c.first,"chapter "..i.." pages are contiguous");previous=c.last
    check(book.pages[c.first].n==1 and book.pages[c.first].of==c.last-c.first+1,"chapter "..i.." starts on its own page")
end
check(previous==book.total,"chapters cover every page")
local nodes=0
for index,page in ipairs(book.pages) do
    check(page.used<=L.H,"page "..index.." fits the frame")
    check(#page.rows+#page.rects<=40,"page "..index.." stays within the node budget")
    nodes=math.max(nodes,#page.rows+#page.rects)
    for _,rect in ipairs(page.rects) do check(rect.y1<=L.H and rect.y0>=0 and rect.y1>rect.y0,"panel inside page "..index) end
    for _,row in ipairs(page.rows) do
        check(row.y+row.size/2<=L.H+1e-6 and row.y>=0,"row inside page "..index..": "..row.t)
        local width=measure(row.t,row.size)*1.015
        if row.right then check(row.x-width>=L.x,"right-aligned row fits: "..row.t)
        else check(row.x-L.x+width<=L.w,"row fits the column on page "..index..": "..row.t) end
    end
end

-- No word lost: rendered characters (minus repeated continuation rows) equal the source plus the added "License" kicker
-- and list bullets.
local function strings(v,out)
    if type(v)=="string" then out[#out+1]=v
    elseif type(v)=="table" then for key,x in pairs(v) do if key~="k" and key~="id" and key~="title" then strings(x,out) end end end
    return out
end
local function histogram(list,into)
    for _,s in ipairs(list) do for ch in s:lower():gsub("%s+",""):gmatch(".") do into[ch]=(into[ch] or 0)+1 end end
    return into
end
for ci,chapter in ipairs(chapters) do
    local want,got={},{}
    for _,block in ipairs(chapter.blocks) do
        histogram(strings(block,{}),want)
        if block.k=="legal" then histogram({"License"},want) end
        if block.k=="list" then histogram({string.rep("\226\128\162",#block.items)},want) end
    end
    for p=book.chapters[ci].first,book.chapters[ci].last do
        for _,row in ipairs(book.pages[p].rows) do if not row.dup then histogram({row.t},got) end end
    end
    for ch,n in pairs(want) do check(got[ch]==n,"chapter "..chapter.id.." keeps every '"..ch.."' ("..tostring(got[ch]).." of "..n..")") end
    for ch,n in pairs(got) do check(want[ch]==n,"chapter "..chapter.id.." adds nothing but its kickers ('"..ch.."')") end
end

-- Synthetic fixtures: cards stay whole, taller entries split with a repeated title, paragraphs keep two lines per side.
local function fixture(blocks) return paginate.build({{id="t",title="T",blocks=blocks}},measure) end
local cards={}
for i=1,24 do cards[i]={k="card",kick="Pack",t="CARD"..i,f={{l="Creator",v="Maker"..i},{l="Source",v="https://example.org/"..i},{l="Processed use",v="Used "..i.." for testing the page break"}}} end
local fx=fixture(cards)
check(fx.total>1,"cards fill several pages")
for i=1,24 do
    local title,last
    for p,page in ipairs(fx.pages) do for _,row in ipairs(page.rows) do
        if row.t=="CARD"..i then title=p end
        if row.t:find("Used "..i.." ",1,true) then last=p end
    end end
    check(title and title==last,"card "..i.." is not split across pages")
end
local items={}
for i=1,83 do items[i]="assets/audio/processed/kart/engine/engine_"..i..".wav" end
local tall=fixture({{k="card",t="BIG",f={{l="Creator",v="Someone"},{l="Runtime outputs",items=items,s=1}}}})
check(tall.total>=3,"a tall card paginates")
local seen=0
for p,page in ipairs(tall.pages) do
    local cont=false
    for _,row in ipairs(page.rows) do if row.t=="BIG - CONTINUED" then cont=true end;if row.t:find("engine_",1,true) then seen=seen+1 end end
    check(p==1 or cont,"continuation page "..p.." repeats the title")
    check(page.used<=L.H,"continuation page fits")
end
check(seen==83,"all 83 list entries are rendered")
local words={};for i=1,260 do words[i]="zeta"..i end
local para=fixture({{k="para",t="intro words"},{k="head",l=2,t="Heading"},{k="para",t=table.concat(words," ")}})
check(para.total>=2,"a long paragraph spills onto another page")
for p,page in ipairs(para.pages) do
    local n=0
    for _,row in ipairs(page.rows) do if row.t:find("zeta",1,true) then n=n+1 end end
    check(n==0 or n>=2,"page "..p.." has no single-line widow or orphan ("..n..")")
end
local first_head
for _,row in ipairs(para.pages[1].rows) do if row.t=="Heading" then first_head=true end end
check(first_head,"a heading stays with the text that follows it")
check(fixture({}).total==1,"an empty chapter still gets a page")
local legal=fixture({{k="legal",t="OFL-1.1",f={{l="Applies to",v="Someone"}},body={{k="h",t="PREAMBLE"},{k="p",t=table.concat(words," ")},{k="gap"},{k="line",t="Last line"}}}})
check(legal.total>=2,"a long license splits")
check(legal.pages[2].rows[1].t=="OFL-1.1 - CONTINUED","license continuation repeats the license id")
local again=fixture(cards)
check(again.total==fx.total and #again.pages[1].rows==#fx.pages[1].rows,"pagination is deterministic")

-- Page arithmetic: clamped, never wrapping.
check(select(1,model.step(10,1,-1))==1 and select(2,model.step(10,1,-1))==false,"first page clamps")
check(select(1,model.step(10,10,1))==10 and select(2,model.step(10,10,1))==false,"last page clamps")
check(select(1,model.step(10,4,1))==5 and select(2,model.step(10,4,1))==true,"normal turn moves")
model.reset();check(model.get(measure)==model.get(measure),"book is built once")
model.reset()

-- Contrast of the reading palette on the panel (WCAG 2 ratio >= 4.5).
local function lum(c)
    local function f(v) return v<=.03928 and v/12.92 or ((v+.055)/1.055)^2.4 end
    return .2126*f(c[1])+.7152*f(c[2])+.0722*f(c[3])
end
local function ratio(a,b) local x,y=lum(a),lum(b);if x<y then x,y=y,x end;return (x+.05)/(y+.05) end
for _,name in ipairs({"white","second","label"}) do
    check(ratio(L.color[name],L.color.panel)>=4.5,"palette "..name.." is readable on the panel")
    check(ratio(L.color[name],L.color.card)>=4.5,"palette "..name.." is readable on a card")
end
-- Bumpers and PageUp/PageDown turn pages only while the router opted this screen in; elsewhere they stay "any".
local navigation=require "game.ui.common.navigation"
local nav=navigation.new()
check(navigation.event(nav,"pad_drift",{pressed=true,gamepad=0})=="any" and navigation.event(nav,"pad_remix",{pressed=true,gamepad=0})=="any","bumpers are not paging outside Credits")
nav.paging=true
check(navigation.event(nav,"pad_drift",{pressed=true,gamepad=0})=="page_next" and navigation.event(nav,"pad_remix",{pressed=true,gamepad=0})=="page_prev","bumpers page in Credits")
check(navigation.event(nav,"page_down",{pressed=true})=="page_next" and navigation.event(nav,"page_up",{pressed=true})=="page_prev","PageUp/PageDown page in Credits")
check(navigation.event(nav,"start",{pressed=true})=="confirm" and navigation.event(nav,"back",{pressed=true})=="back","paging does not disturb confirm and back")
nav.paging=false
check(navigation.event(nav,"page_down",{pressed=true})=="any","paging is off again outside Credits")
print(string.format("CREDITS UI PASS: %d assertions, %d pages (%d chapters), widest page %d nodes",count,book.total,#book.chapters,nodes))
