-- Credits wrapping, section bounds, scroll bounds and hierarchical Back. Native probes verify the GUI.
hash=hash or function(v) return v end
local L=require "game.ui.credits.layout"
local wrap=require "game.ui.credits.wrap"
local model=require "game.ui.credits.model"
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

-- Six sections and hierarchical Back, without retaining loaded legal bodies.
local data=require "game.content.credits"
check(#data.sections==6,"six real sections")
check(#data.third_party==16,"grouped external entries")      -- 16 since the two wind recordings of the Ice Bridge Winds (Sprint 6 F05-T10); 14 since the hot grate sizzle (Sprint 6 I01-T10); 13 since the tevy pit models (Sprint 6 A06); 12 since the iPoly3D concert props (Sprint 6 A03); 11 since the kerb recording (Sprint 4, S4-16 follow-up)
local c={section=1,mode="sections"}
model.section(c,#data.sections,-1);check(c.section==1,"first section clamps")
model.section(c,#data.sections,99);check(c.section==6,"last section clamps")
c.mode="license";c.scroll=30
check(model.back(c)==nil and c.mode=="detail" and c.scroll==1,"license Back returns to detail")
check(model.back(c)==nil and c.mode=="list","detail Back returns to list")
check(model.back(c)==nil and c.mode=="sections","list Back returns to section")
check(model.back(c)=="credits_back","top-level Back leaves Credits")
c.scroll=1;model.scroll(c,800,12,12);check(c.scroll==13,"page scrolling")
model.scroll(c,800,12,999);check(c.scroll==789,"reader end clamps")
model.scroll(c,4,12,99);check(c.scroll==1,"short content cannot scroll")
local navigation=require "game.ui.common.navigation"
local nav=navigation.new()
check(navigation.event(nav,"pad_drift",{pressed=true,gamepad=0})=="any","Credits controls are scoped")
nav.paging=true;nav.credits=true
check(navigation.event(nav,"pad_drift",{pressed=true,gamepad=0})=="section_next","bumper switches section")
check(navigation.event(nav,"page_down",{pressed=true})=="page_next","PageDown scrolls a page")
check(navigation.event(nav,"wheel_down",{pressed=true})=="wheel_down","wheel routed in Credits")

-- Notes sit clear of the panel's lower frame line (package 17: the Music & Audio note's second line and the list note were struck through by it).
-- A text line is 18 units, so its centre must stay 9 + 4 units above the line; the layout audit sees text against text only, this pins text against the frame.
local half=9
check(L.note_y-L.pitch-half>=L.border+4,"a two-line note keeps 4 units above the frame line")
check(L.list_note_y-half>=L.border+4,"the list note keeps 4 units above the frame line")
check(L.list_counter_y-half>=L.list_note_y+half,"the list counter does not touch the list note below it")
local sixth_row_bottom=441-(L.list_visible-1)*51-23
check(L.list_counter_y+half<=sixth_row_bottom-8,"the list counter stays 8 units under the sixth row")
check(L.border>=L.panel.y-L.panel.h/2,"the frame line is not below the panel's own bottom")
-- Every real note fits in two lines on the reading column with the test metrics, so the reserved room is enough.
local data=require "game.content.credits"
local longest=0
for _,s in ipairs(data.sections) do
    if s.note then longest=math.max(longest,#wrap.lines(s.note,18,L.w,measure)) end
end
check(longest<=2,"no section note needs more than the two reserved lines (longest: "..longest..")")
print(string.format("CREDITS UI PASS: %d assertions, six sections and lazy reader",count))
