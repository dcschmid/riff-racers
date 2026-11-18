-- The tyre choice on the grid, in the two bottom corners (clusters GL and GR). The corners are free on the grid (the Groove meter and the speed numeral have
-- nothing to say before GO, so the HUD hides them), and they leave the middle of the screen to the person's own kart and the start lights: the old single band
-- hung across the centre and hid the kart it was about (UI sprint 2, package 07).
--   GL, bottom left: what the sky and the road are doing now (two lines), the forecast of the three stretches of the race (coloured, marked as an estimate).
--   GR, bottom right: the compounds the track offers, one row each: its name, what it is for, what the forecast makes of its grip next to the best compound on
--   offer, and the state (RECOMMENDED underlined in gold, the selection filled). Line one of a row: name and state; line two: what it is for and the grip. Nothing here waits for an answer: the recommendation is already selected.
-- A card is a leaning box (the top edge sits 20 units right of the bottom edge): the text of its two lines stays inside the slant on both lines.
-- Card text has no dark outline: the outline is as dark as the ink of a selected card, so dark text on the bright fill smeared into it (owner's review of the first capture).
-- While the grid waits for the person (race.hold, a weather call to make) a START RACE button sits under the hint: gold, with the key (ENTER / A) and a thin bar of the
-- seconds left before the countdown starts by itself (cyan, so it does not melt into the gold edge); the title's right word counts them. Geometry shared with the router's click test: tyre_layout.lua.
-- Origin of both: the corner of the safe area, y up; GL runs to the right, GR to the left. Visible only on the grid (`ready` while it waits, the countdown).
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local geometry=require "game.ui.hud.tyre_layout"
local M={}
local SMALL=18/22
local CARD_H,PITCH=geometry.CARD_H,geometry.PITCH
local COLORS={dry={1,.80,.30,1},wet={.45,.72,1,1},snow={.85,.95,1,1}}
local KINDS={dry=COLORS.dry,rain=COLORS.wet,snow=COLORS.snow}
local GL_H=geometry.GL_H
M.GL_H=GL_H
M.gr_height=geometry.gr_height
local MAX_CARDS=3
local TIMER_W=246
function M.build(scene,g,groups)
    local gr=groups.GR
    local w={last={},cards={},chips={},gr=gr}
    -- left: dark leaning band (not a box: the panel carries information, so it gets a firm backing over the busy grid)
    w.l_back=ui.shape(scene,g,"slant",140,GL_H/2,300,GL_H,{pivot=gui.PIVOT_CENTER})
    w.l_top=ui.shape(scene,g,"bar",140,GL_H-2,290,5,{pivot=gui.PIVOT_CENTER})
    w.l_bottom=ui.shape(scene,g,"bar",140,2,290,5,{pivot=gui.PIVOT_CENTER})
    w.now=ui.text(scene,g,24,GL_H-20,{scale=SMALL,maxw=240})
    w.road=ui.text(scene,g,24,GL_H-44,{scale=SMALL,maxw=240})
    w.sure=ui.text(scene,g,24,16,{scale=SMALL,maxw=240})
    for i=1,3 do
        local y=GL_H-70-(i-1)*26
        w.chips[i]={dot=ui.shape(scene,g,"disc",30,y,12,12,{pivot=gui.PIVOT_CENTER}),text=ui.text(scene,g,44,y,{scale=SMALL,maxw=222})}
    end
    -- right
    w.r_back=ui.shape(scene,gr,"slant",-140,0,300,10,{pivot=gui.PIVOT_CENTER})
    w.r_top=ui.shape(scene,gr,"bar",-140,0,290,5,{pivot=gui.PIVOT_CENTER})
    w.r_bottom=ui.shape(scene,gr,"bar",-140,2,290,5,{pivot=gui.PIVOT_CENTER})
    w.head=ui.text(scene,gr,-254,0,{scale=SMALL,maxw=130})
    w.lock=ui.text(scene,gr,-26,0,{scale=SMALL,pivot=gui.PIVOT_E,maxw=160})
    w.hint=ui.text(scene,gr,-254,16,{scale=SMALL,maxw=228})
    for i=1,MAX_CARDS do
        w.cards[i]={box=ui.shape(scene,gr,"slant",-139,0,262,CARD_H,{pivot=gui.PIVOT_CENTER}),
            label=ui.text(scene,gr,-248,0,{font="display",scale=.34,maxw=76,outline=0}),
            tag=ui.text(scene,gr,-30,0,{scale=SMALL,pivot=gui.PIVOT_E,maxw=150,outline=0}),
            suits=ui.text(scene,gr,-248,0,{scale=SMALL,maxw=120,outline=0}),
            grip=ui.text(scene,gr,-30,0,{scale=SMALL,pivot=gui.PIVOT_E,maxw=100,outline=0}),
            bar=ui.shape(scene,gr,"bar",-139,0,262,5,{pivot=gui.PIVOT_CENTER})}
    end
    -- the START RACE row (only while the grid waits)
    w.start_box=ui.shape(scene,gr,"slant",geometry.CARD_X,geometry.START_Y,geometry.CARD_W,geometry.START_H,{pivot=gui.PIVOT_CENTER})
    w.start_label=ui.text(scene,gr,-248,geometry.START_Y,{font="display",scale=.34,maxw=130,outline=0})
    w.start_key=ui.text(scene,gr,-30,geometry.START_Y,{scale=SMALL,pivot=gui.PIVOT_E,maxw=100,outline=0})
    w.timer=ui.shape(scene,gr,"bar",-262,geometry.TIMER_Y,TIMER_W,5,{pivot=gui.PIVOT_W})
    ui.tint(w.now,tokens.white);ui.tint(w.road,tokens.white);ui.tint(w.sure,tokens.muted);ui.tint(w.head,tokens.white);ui.tint(w.lock,tokens.muted);ui.tint(w.hint,tokens.muted)
    M.hide(w)
    return w
end
local function left_items(w)
    local items={w.l_back,w.l_top,w.l_bottom,w.now,w.road,w.sure}
    for _,c in ipairs(w.chips) do items[#items+1]=c.dot;items[#items+1]=c.text end
    return items
end
local function right_items(w)
    local items={w.r_back,w.r_top,w.r_bottom,w.head,w.lock,w.hint,w.start_box,w.start_label,w.start_key,w.timer}
    for _,c in ipairs(w.cards) do for _,key in ipairs({"box","label","grip","suits","tag","bar"}) do items[#items+1]=c[key] end end
    return items
end
function M.hide(w)
    for _,item in ipairs(left_items(w)) do ui.show(item,false) end
    for _,item in ipairs(right_items(w)) do ui.show(item,false) end
end
function M.apply(w,v)
    local t,last=v.tyres,w.last
    if not t or not t.show then if last.shown then last.shown=false;M.hide(w) end return end
    local alpha=t.alpha or 1
    local n=math.min(#t.cards,MAX_CARDS)
    if not last.shown then
        last.shown=true
        for _,item in ipairs({w.l_back,w.l_top,w.l_bottom,w.now,w.road,w.sure,w.r_back,w.r_top,w.r_bottom,w.head,w.lock,w.hint}) do ui.show(item,true) end
    end
    -- left: the sky now and the three stretches
    if last.now~=t.now then last.now=t.now;ui.put(w.now,t.now) end
    if last.road~=t.road then last.road=t.road;ui.put(w.road,t.road) end
    if last.sure~=t.sure then last.sure=t.sure;ui.put(w.sure,t.sure) end
    ui.tint(w.l_back,tokens.scrim,.86*alpha)
    ui.tint(w.l_top,tokens.gold,.9*alpha);ui.tint(w.l_bottom,tokens.gold,.9*alpha)
    ui.tint(w.now,tokens.white,alpha);ui.tint(w.road,tokens.white,alpha);ui.tint(w.sure,tokens.muted,alpha)
    for i,c in ipairs(w.chips) do
        local chip=t.chips and t.chips[i]
        ui.show(c.dot,chip~=nil);ui.show(c.text,chip~=nil)
        if chip then
            local color=KINDS[chip.kind] or tokens.white
            ui.put(c.text,chip.text);ui.tint(c.text,color,alpha);ui.tint(c.dot,color,alpha)
        end
    end
    -- right: the panel is as tall as its rows (and the START row while the grid waits)
    local hold=t.hold~=nil
    local height=geometry.gr_height(n,hold)
    if last.height~=height then
        last.height=height
        ui.at(w.r_back,-140,height/2);ui.size(w.r_back,300,height)
        ui.at(w.r_top,-140,height-2);ui.at(w.r_bottom,-140,2)
        ui.at(w.head,-254,height-18);ui.at(w.lock,-26,height-18);ui.at(w.hint,-254,geometry.hint_y(hold))
    end
    if last.head~=t.head then last.head=t.head;ui.put(w.head,t.head) end
    if last.lock~=t.lock then last.lock=t.lock;ui.put(w.lock,t.lock) end
    if last.hint~=t.hint then last.hint=t.hint;ui.put(w.hint,t.hint) end
    for _,item in ipairs({w.start_box,w.start_label,w.start_key,w.timer}) do ui.show(item,hold) end
    if hold then
        if last.start~=t.start then last.start=t.start;ui.put(w.start_label,t.start) end
        if last.start_key~=t.start_key then last.start_key=t.start_key;ui.put(w.start_key,t.start_key) end
        ui.tint(w.start_box,tokens.gold,.95*alpha)
        ui.tint(w.start_label,tokens.ink,alpha);ui.tint(w.start_key,tokens.ink,alpha)
        ui.size(w.timer,math.max(1,TIMER_W*t.hold.k),5);ui.tint(w.timer,tokens.cyan,.95*alpha)
    end
    ui.tint(w.r_back,tokens.scrim,.86*alpha)
    ui.tint(w.r_top,tokens.gold,.9*alpha);ui.tint(w.r_bottom,tokens.gold,.9*alpha)
    ui.tint(w.head,tokens.white,alpha);ui.tint(w.lock,tokens.muted,alpha);ui.tint(w.hint,tokens.muted,alpha)
    for i,c in ipairs(w.cards) do
        local card=i<=n and t.cards[i] or nil
        for _,key in ipairs({"box","label","grip","suits","tag"}) do ui.show(c[key],card~=nil) end
        ui.show(c.bar,card~=nil and card.recommended)
        if card then
            local cy=geometry.card_y(height,i)
            ui.at(c.box,-139,cy);ui.at(c.label,-248,cy+13);ui.at(c.tag,-30,cy+13);ui.at(c.suits,-248,cy-13);ui.at(c.grip,-30,cy-13);ui.at(c.bar,-139,cy-CARD_H/2-1)
            local color=COLORS[card.id] or tokens.cyan
            ui.put(c.label,card.label);ui.put(c.grip,card.grip);ui.put(c.suits,card.suits);ui.put(c.tag,card.tag)
            local on=card.selected
            ui.tint(c.box,on and color or tokens.dim,on and .95*alpha or .6*alpha)
            ui.tint(c.label,on and tokens.ink or color,alpha)
            ui.tint(c.grip,on and tokens.ink or tokens.white,alpha)
            ui.tint(c.suits,on and tokens.ink or tokens.muted,alpha)
            ui.tint(c.tag,on and tokens.ink or card.recommended and tokens.gold or tokens.muted,alpha)
            ui.tint(c.bar,tokens.gold,alpha)
        end
    end
end
return M
