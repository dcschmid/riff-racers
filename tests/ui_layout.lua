-- Responsive layout rules (UI sprint 2, package 03). Pure Lua: the shared safe-area margins of common/frame.lua, the rectangle maths and
-- audit of common/layout.lua (the same code the engine-side layout audit uses), and the rendered glyph heights at the three reference
-- windows. Native evidence (real text rectangles, screenshots) comes from ./tools/defold layout-shots, see
-- docs/engineering/ui-ux-sprint-2/02-design-system.md part C.
local frame=require "game.ui.common.frame"
local layout=require "game.ui.common.layout"
local tokens=require "game.ui.common.tokens"
local checks=0
local function check(ok,message) checks=checks+1;assert(ok,message) end
local function near(a,b,e) return math.abs(a-b)<=(e or 1e-6) end

-- 1. Rectangles.
local r=layout.rect(100,50,40,10,"W");check(r[1]==100 and r[3]==140 and r[2]==45 and r[4]==55,"W pivot: text grows right of the anchor")
r=layout.rect(100,50,40,10,"E");check(r[1]==60 and r[3]==100,"E pivot: text grows left of the anchor")
r=layout.rect(100,50,40,10,"C");check(r[1]==80 and r[3]==120 and r[2]==45,"C pivot is centred")
check(layout.overlap({0,0,10,10},{5,5,15,15})==25,"overlap area")
check(layout.overlap({0,0,10,10},{10,0,20,10})==0,"touching rectangles do not overlap")
check(layout.overlap({0,0,10,10},{20,20,30,30})==0,"disjoint rectangles do not overlap")
local s=layout.spill({-3,2,12,18},{0,0,10,10});check(s.l==3 and s.r==2 and s.t==8 and s.b==0,"spill reports each side")
check(layout.inside({1,1,9,9},{0,0,10,10}) and not layout.inside({1,1,11,9},{0,0,10,10}),"inside")
local inset=layout.inset({0,0,100,50},{l=10,r=20,t=5,b=3});check(inset[1]==10 and inset[3]==80 and inset[4]==45 and inset[2]==3,"inset by side")
inset=layout.inset({0,0,100,50},4);check(inset[1]==4 and inset[3]==96 and inset[2]==4 and inset[4]==46,"inset by one number")

-- Ink rectangle: capitals start at the baseline, descenders reach below it, the pivot decides which side the width grows to.
local ink=layout.ink_rect(100,50,80,"label",1,1,"HELLO","W");local cap=layout.cap_px("label",1,1)
check(near(ink[1],100) and near(ink[3],180),"ink width follows the pivot")
check(near(ink[4]-ink[2],cap,1e-9),"capitals are exactly cap high")
check(near((ink[2]+ink[4])/2,50-layout.BASELINE*cap,1e-9),"the ink sits BASELINE x cap below the node centre")
local low=layout.ink_rect(100,50,80,"label",1,1,"jumpy","W");check(low[2]<ink[2] and near(low[4],ink[4],1e-9),"descenders reach below the baseline")
ink=layout.ink_rect(100,50,80,"label",1,1,"HELLO","E");check(near(ink[1],20) and near(ink[3],100),"E pivot")
check(layout.overlap_size({0,0,10,10},{9,9,20,20})==1 and select(2,layout.overlap_size({0,0,10,10},{9,9,20,20}))==1,"overlap size")

-- 2. Rendered capital height: font size x node scale x window scale x cap ratio of Lato.
check(near(layout.cap_px("label",18/22,1),18*1446/2000,1e-9),"an 18 unit label at u=1")
check(near(layout.cap_px("label",18/22,1.5),1.5*layout.cap_px("label",18/22,1),1e-9),"the glyph height grows with the window scale")
check(near(layout.cap_px("display",1,1),56*1457/2000,1e-9),"display font at scale 1")
check(near(layout.cap_px("label",layout.scale_for_cap("label",12,1.3),1.3),12,1e-9),"scale_for_cap inverts cap_px")

-- 3. Safe areas at the reference windows and the unusual ones.
local SIZES={{1280,800},{1280,720},{1920,1080},{2560,1440},{2560,1600},{1366,768},{1920,1200},{1024,768},{2560,1080},{3440,1440},{800,1280}}
for tier,m in pairs(frame.MARGIN) do
    for _,side in ipairs({"l","r","t","b"}) do check(m[side]>=frame.MIN_MARGIN,tier.." margin "..side.." is at least 3 % of the canvas height") end
end
check(near(frame.MIN_MARGIN,21.6,1e-9),"3 % of the 720 unit canvas")
for _,size in ipairs(SIZES) do
    local f=frame.compute(size[1],size[2]);local safe=frame.safe(f)
    local label=size[1].."x"..size[2]
    check(safe.left>f.x0 and safe.right<f.x1 and safe.bottom>f.y0 and safe.top<f.y1,label..": the safe area lies inside the visible bounds")
    check(safe.right-safe.left>=700 and safe.top-safe.bottom>=500,label..": the safe area keeps a usable size")
    -- the canvas scale makes every margin at least 3 % of the *shorter* window side in pixels once the canvas fills that side
    local px=math.min(f.w,f.h)*0.03
    check(frame.MARGIN.menu.b*f.u>=px-1e-6 or f.vh>720,label..": bottom margin in pixels")
end
-- At 1280x800 the 16:10 window is the 16:9 canvas plus 40 units above and below: the margins are measured from the window, not the canvas.
local f=frame.compute(1280,800);check(near(f.y0,-40) and near(f.y1,760),"1280x800 shows 40 extra units above and below the canvas")
check(near(frame.safe(f).bottom,-40+34) and near(frame.safe(f).top,760-40),"menu safe edges at 1280x800")
f=frame.compute(1280,720);check(near(frame.safe(f).bottom,34) and near(frame.safe(f).top,680),"menu safe edges at 1280x720")

-- The HUD takes its margins from the same table (one source for every screen) and its corner anchors follow the visible bounds.
local hud=require "game.ui.hud.layout"
check(hud.SAFE_X==frame.MARGIN.hud.l and hud.SAFE_Y==frame.MARGIN.hud.t and frame.MARGIN.hud.l==frame.MARGIN.hud.r and frame.MARGIN.hud.t==frame.MARGIN.hud.b,"HUD margins come from frame.MARGIN.hud")
for _,size in ipairs(SIZES) do
    local fr=frame.compute(size[1],size[2]);local e=hud.edges(fr)
    check(near(e.l,fr.x0+frame.MARGIN.hud.l) and near(e.r,fr.x1-frame.MARGIN.hud.r) and near(e.t,fr.y1-frame.MARGIN.hud.t) and near(e.b,fr.y0+frame.MARGIN.hud.b),
        size[1].."x"..size[2]..": HUD anchors sit on the hud tier")
end

-- 4. The audit: clipped, margin, small, tight, overlapping.
local function item(text,cap,rect) return {text=text,cap=cap,rect=rect,font="label"} end
local win={w=1280,h=720}
local clean={item("A",13,{100,100,200,120}),item("B",13,{100,200,200,220})}
local result=layout.audit(clean,win,{margin=40})
check(#result.clipped==0 and #result.margin==0 and #result.small==0 and #result.overlaps==0 and #result.tight==0,"a clean layout has no findings")
check(near(result.min_cap,13),"minimum cap is reported")
result=layout.audit({item("edge",13,{-10,100,60,120}),item("right",13,{1250,100,1300,120})},win)
check(#result.clipped==2,"text leaving the window is clipped")
result=layout.audit({item("near",13,{20,100,80,120})},win,{margin={l=40,r=40,t=40,b=40}})
check(#result.clipped==0 and #result.margin==1,"text inside the margin is reported, not clipped")
result=layout.audit({item("hug",13,{10,100,60,120}),item("ok",13,{30,100,60,120})},win,{edge=21.6,margin=40})
check(#result.edge==1 and result.edge[1].item.text=="hug" and #result.margin==2 and #result.clipped==0,"edge is the hard limit, margin the tier value")
result=layout.audit({item("tiny",8.9,{100,100,150,110}),item("tight",10.5,{100,200,150,210}),item("fine",12,{100,300,150,310})},win)
check(#result.small==1 and result.small[1].text=="tiny" and #result.tight==1 and result.tight[1].text=="tight","9 px minimum, 12 px preferred")
check(near(result.min_cap,8.9) and result.min_item.text=="tiny","the smallest item is named")
result=layout.audit({item("one",13,{100,100,200,120}),item("two",13,{150,110,250,130})},win)
check(#result.overlaps==1 and result.overlaps[1].area==50*10,"overlapping text rectangles")
result=layout.audit({item("one",13,{100,100,200,120}),item("two",13,{200.5,100,300,120})},win)
check(#result.overlaps==0,"rectangles that only touch within the tolerance are no overlap")
result=layout.audit({item("one",13,{100,100,200,120}),item("two",13,{100,119,200,140})},win)
check(#result.overlaps==0,"a one pixel graze in one direction is no overlap")
-- pieces of one number touch by a few pixels (italic digits, whole + fraction): below 8 % of the smaller rectangle that is not an overlap
result=layout.audit({item("1:01",40,{1063,703,1169,743}),item(".20",31,{1167,713,1226,744})},win)
check(#result.overlaps==0,"adjacent pieces of one number are no overlap")
result=layout.audit({item("one",13,{100,100,200,120}),item("two",13,{130,108,230,128})},win)
check(#result.overlaps==1,"a real overlap (about half of the rectangle) is reported")
result=layout.audit({item("one",13,{100,100,200,120})},win,{tol=0})
check(#result.clipped==0,"a tolerance of zero still accepts a rectangle inside the window")

-- Button rectangles join the clip, edge and margin checks but never overlap or glyph-size findings (they carry text by design).
local function box(text,rect) return {text=text,font="box",box=true,rect=rect} end
result=layout.audit({item("BACK",13,{70,100,130,115}),box("[BACK]",{52,80,250,136})},win,{edge=21.6})
check(#result.overlaps==0 and #result.small==0 and #result.clipped==0 and #result.edge==0,"a button box around its label is no overlap")
result=layout.audit({box("[WIDE]",{-12,80,250,136}),box("[CLOSE]",{10,300,200,356})},win,{edge=21.6})
check(#result.clipped==1 and result.clipped[1].item.text=="[WIDE]" and #result.edge==1 and result.edge[1].item.text=="[CLOSE]","a box outside the window is clipped, a box inside the hard margin is an edge finding")
check(result.min_cap==nil,"boxes have no glyph height")

-- Text on surfaces: when at least half of the text stands on some surface (taken together: a switch is a track plus two ends) but not all of it, it spills.
local function surface(rect) return {text="[surface]",font="box",surface=true,rect=rect} end
result=layout.audit({item("SETTINGS",13,{100,300,200,315}),surface({90,290,400,330})},win)
check(#result.spill==0,"text inside its card is fine")
result=layout.audit({item("A LABEL THAT RUNS PAST THE CARD",13,{100,300,420,315}),surface({90,290,400,330})},win)
check(#result.spill==1 and result.spill[1].coverage>.85 and result.spill[1].coverage<.95,"text sticking out of its card is a spill (about 94 % on the surface)")
result=layout.audit({item("outside",13,{500,300,560,315}),surface({90,290,400,330})},win)
check(#result.spill==0,"text on no surface is not judged")
result=layout.audit({item("ON",13,{150,300,190,315}),surface({100,290,160,330}),surface({150,290,250,330})},win)
check(#result.spill==0,"two surfaces that together carry the text (switch track and round end) are no spill")
result=layout.audit({item("ON",13,{150,300,190,315}),surface({100,290,170,330})},win)
check(#result.spill==1,"the same text on only the first of them spills")
result=layout.audit({item("BACK",13,{70,100,130,115}),box("[BACK]",{52,80,250,136}),surface({40,60,300,150})},win)
check(#result.spill==0 and #result.overlaps==0,"a label inside a button inside a panel")
result=layout.audit({surface({-12,100,200,160}),surface({10,300,300,360})},win,{edge=21.6})
check(#result.clipped==1 and #result.edge==1,"surfaces are judged for clip and edge like text")

-- The help bar clears the hard margin: its key caps start FOOTER - KEYCAP_H/2 units above the real bottom edge.
check(frame.FOOTER-frame.KEYCAP_H/2>=frame.MIN_MARGIN,"the key caps of the help bar are above the 3 % limit")
check(frame.FOOTER<=frame.MARGIN.menu.b+10 and frame.FOOTER+frame.KEYCAP_H/2<60,"the help bar stays inside the 60 unit bottom band")

-- The default confirmation card (Pause) and its buttons stay inside the menu tier at every reference window.
local dialog=require "game.ui.common.dialog"
for _,size in ipairs(SIZES) do
    local fr=frame.compute(size[1],size[2]);local safe=frame.safe(fr)
    check(dialog.x>=safe.left-.01 and dialog.x+dialog.w<=safe.right and dialog.bottom>=safe.bottom and dialog.top<=safe.top,size[1].."x"..size[2]..": the default dialog card lies inside the menu tier")
end

-- Decorative copies (shadow, extrusion layers) count once: the last one stays; different strings or sizes are kept.
local function copy(text,cap,dx,dy) return {text=text,font="display",cap=cap,rect={70+dx,650+dy,131+dx,731+dy}} end
local kept=layout.dedupe({copy("3",81.6,-12,15),copy("3",81.6,-9,11),copy("3",81.6,-6,7),copy("3",81.6,0,0),copy("4",81.6,0,0),copy("3",60,0,0)})
check(#kept==3,"three groups remain")
local texts={};for _,k in ipairs(kept) do texts[#texts+1]=k.text..":"..k.cap end
table.sort(texts);check(texts[1]=="3:60" and texts[2]=="3:81.6" and texts[3]=="4:81.6","copies of one string collapse, other strings and sizes stay")
check(#layout.dedupe({copy("3",81.6,0,0),copy("3",81.6,300,0)})==2,"the same string far apart is two nodes")

-- Line clamp: nothing is dropped silently, a longer copy ends in "..." inside the width.
local function measure(text,size) return #text*size*.5 end      -- fake metric: half an em per character
local lines,cut=layout.clamp({"one","two"},3,measure,18,1000);check(#lines==2 and not cut,"a short copy passes untouched")
lines,cut=layout.clamp({"alpha beta","gamma delta","epsilon"},2,measure,18,1000);check(#lines==2 and cut and lines[2]=="gamma delta...","a longer copy ends in an ellipsis")
lines,cut=layout.clamp({"a short first line","a rather long second line that must give way"},2,measure,18,180)
check(not cut and #lines==2,"two lines fit the budget whatever their width (the caller wrapped them)")
lines,cut=layout.clamp({"first","a rather long second line that must give way","third"},2,measure,18,180)
check(cut and measure(lines[2],18)<=180 and lines[2]:sub(-3)=="...","the cut line fits the width with its ellipsis")
lines,cut=layout.clamp({"first","日本語のとても長い行です","third"},2,measure,18,120)
check(cut and lines[2]:sub(-3)=="..." and not lines[2]:sub(1,-4):find("[\194-\244]$"),"the cut never leaves half a UTF-8 character before the ellipsis")

-- Widow control: a last line of one word is rebalanced by narrowing the width; two-word and single-line results stay.
local words=require "game.ui.credits.wrap"
local text="Recover manually when stuck. Falling out of the world still resets you."
local greedy=words.lines(text,18,640,function(t,size) return #t*size*.5 end)   -- fake metric: 9 units per character at 18, 69 characters per line at this width
check(#greedy==2 and not greedy[2]:find("%s"),"the greedy wrap leaves the widow this test is about: "..greedy[2])
local balanced=layout.balanced(words.lines,text,18,640,function(t,size) return #t*size*.5 end)
check(#balanced==2 and balanced[2]:find("%s"),"balanced: two words on the last line ("..balanced[2]..")")
check(table.concat(balanced," ")==text,"balancing never changes the copy")
local one=layout.balanced(words.lines,"A short line.",18,562,function(t,size) return #t*size*.5 end);check(#one==1,"one line stays one line")
local none=layout.balanced(words.lines,"Averyveryverylongwordthatcannotbebalancedbecauseitisonlyoneword and more",18,200,function(t,size) return #t*size*.5 end)
check(#none>=2,"copy that cannot be balanced is still wrapped")

-- Toggle labels: ON is dark ink on the accent track, OFF is white on the dark track; both are at least 4.5:1 (white on the orange track measured 2.5:1).
local theme_color=require "game.ui.common.theme_color"
local setup_tokens=require "game.ui.common.setup.tokens"
check(theme_color.contrast(tokens.text.primary,setup_tokens.orange)<3,"white on the orange track is below the target (the reason for label_on)")
check(theme_color.contrast(tokens.surface.base,setup_tokens.orange)>=4.5,"ink on the orange track")
check(theme_color.contrast(tokens.surface.base,setup_tokens.cyan)>=4.5,"ink on the cyan track (Settings)")
check(theme_color.contrast(tokens.text.primary,{.15,.18,.27})>=4.5,"white on the dark OFF track")
check(setup_tokens.safe==frame.MARGIN.setup.l and setup_tokens.footer==frame.FOOTER and frame.MARGIN.setup.l==frame.MARGIN.setup.r,"the setup tokens read the setup tier")

-- 5. Rendered glyph heights of the type scale at the reference windows: capitals >= 9 px everywhere (Valve minimum), >= 12 px at
-- 1280x800 and 1280x720 for every shell text size (tokens.type.min = 18 units -> 13.0 px).
for _,size in ipairs({{1280,800},{1280,720},{1920,1080},{2560,1440}}) do
    local u=frame.compute(size[1],size[2]).u
    for role,units in pairs({caption=tokens.type.caption,min=tokens.type.min,body=tokens.type.body,button=tokens.type.button}) do
        local cap=layout.cap_px("label",units/22,u)
        check(cap>=layout.MIN_CAP,role.." capitals at "..size[1].."x"..size[2])
        if size[2]<=800 then check(cap>=layout.PREFERRED_CAP,role.." capitals reach 12 px at "..size[1].."x"..size[2]) end
    end
end
print("UI LAYOUT "..checks.." checks passed")
