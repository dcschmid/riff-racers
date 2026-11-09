-- The tyre choice before the start (cluster GP, below the centre cluster; a soft pool of shadow behind it, leaning cards): the sky and the track, the forecast in three coloured
-- stretches (marked as an estimate) and the compounds the track offers - SPEED amber, RAIN blue, FROST ice - with the recommendation
-- underlined in gold and the selection filled. Visible only on the grid (the opening and the countdown); the recommendation is already
-- selected, so the panel never has to be answered. Origin: the cluster's anchor (canvas centre); y runs up, the panel hangs from
-- y=-166 down to -266.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local CARD_W,CARD_H,GAP=176,34,14
local CARD_Y,TAG_Y,CHIP_Y=-229,-257,-200
local COLORS={dry={1,.80,.30,1},wet={.45,.72,1,1},snow={.85,.95,1,1}}
local KINDS={dry=COLORS.dry,rain=COLORS.wet,snow=COLORS.snow}
function M.build(scene,g)
    local w={last={},cards={},chips={}}
    -- a dark leaning banner (not a box): the panel carries information, so it gets a firm backing over the busy grid
    w.back=ui.shape(scene,g,"slant",0,-214,700,112,{pivot=gui.PIVOT_CENTER})
    ui.tint(w.back,tokens.scrim,.86)
    w.edge_top=ui.shape(scene,g,"bar",0,-158,694,6,{pivot=gui.PIVOT_CENTER})
    w.edge_bottom=ui.shape(scene,g,"bar",0,-270,694,6,{pivot=gui.PIVOT_CENTER})
    w.title=ui.text(scene,g,-288,-178,{scale=18/22,maxw=360})
    w.hint=ui.text(scene,g,288,-178,{scale=18/22,pivot=gui.PIVOT_E,maxw=216})
    for i=1,3 do
        local x=(i-2)*196
        w.chips[i]={dot=ui.shape(scene,g,"disc",x-84,CHIP_Y,12,12,{pivot=gui.PIVOT_CENTER}),text=ui.text(scene,g,x-72,CHIP_Y,{scale=18/22,maxw=150})}
    end
    for i=1,3 do
        local x=(i-2)*(CARD_W+GAP)
        w.cards[i]={box=ui.shape(scene,g,"slant",x,CARD_Y,CARD_W,CARD_H,{pivot=gui.PIVOT_CENTER}),
            label=ui.text(scene,g,x,CARD_Y,{font="display",scale=.36,pivot=gui.PIVOT_CENTER,maxw=CARD_W-12}),
            tag=ui.text(scene,g,x,TAG_Y,{scale=18/22,pivot=gui.PIVOT_CENTER,maxw=CARD_W}),
            bar=ui.shape(scene,g,"bar",x,CARD_Y-CARD_H/2-4,CARD_W,8,{pivot=gui.PIVOT_CENTER})}
    end
    ui.tint(w.title,tokens.white);ui.tint(w.hint,tokens.muted)
    M.hide(w)
    return w
end
function M.hide(w)
    ui.show(w.back,false);ui.show(w.title,false);ui.show(w.hint,false);ui.show(w.edge_top,false);ui.show(w.edge_bottom,false)
    for _,c in ipairs(w.chips) do ui.show(c.dot,false);ui.show(c.text,false) end
    for _,c in ipairs(w.cards) do ui.show(c.box,false);ui.show(c.label,false);ui.show(c.tag,false);ui.show(c.bar,false) end
end
function M.apply(w,v)
    local t,last=v.tyres,w.last
    if not t or not t.show then if last.shown then last.shown=false;M.hide(w) end return end
    if not last.shown then last.shown=true;ui.show(w.back,true);ui.show(w.title,true);ui.show(w.hint,true);ui.show(w.edge_top,true);ui.show(w.edge_bottom,true) end
    if last.title~=t.title then last.title=t.title;ui.put(w.title,t.title) end
    if last.hint~=t.hint then last.hint=t.hint;ui.put(w.hint,t.hint) end
    local alpha=t.alpha or 1
    ui.tint(w.back,tokens.scrim,.86*alpha)
    ui.tint(w.edge_top,tokens.gold,.9*alpha);ui.tint(w.edge_bottom,tokens.gold,.9*alpha)
    ui.tint(w.title,tokens.white,alpha);ui.tint(w.hint,tokens.muted,alpha)
    for i,c in ipairs(w.chips) do
        local chip=t.chips and t.chips[i]
        ui.show(c.dot,chip~=nil);ui.show(c.text,chip~=nil)
        if chip then
            local color=KINDS[chip.kind] or tokens.white
            ui.put(c.text,chip.text);ui.tint(c.text,color,alpha);ui.tint(c.dot,color,alpha)
        end
    end
    for i,c in ipairs(w.cards) do
        local card=t.cards[i]
        ui.show(c.box,card~=nil);ui.show(c.label,card~=nil);ui.show(c.tag,card~=nil);ui.show(c.bar,card~=nil and card.recommended)
        if card then
            -- cards are centred as a group: two compounds sit at +-half a card, three fill the row
            local x=(i-(#t.cards+1)/2)*(CARD_W+GAP)
            ui.at(c.box,x,CARD_Y);ui.at(c.label,x,CARD_Y);ui.at(c.tag,x,TAG_Y);ui.at(c.bar,x,CARD_Y-CARD_H/2-4)
            local color=COLORS[card.id] or tokens.cyan
            ui.put(c.label,card.label);ui.put(c.tag,card.tag)
            ui.tint(c.box,card.selected and color or tokens.dim,card.selected and .95*alpha or .6*alpha)
            ui.tint(c.label,card.selected and tokens.ink or color,alpha)
            ui.tint(c.tag,card.recommended and tokens.gold or card.selected and tokens.white or tokens.muted,alpha)
            ui.tint(c.bar,tokens.gold,alpha)
        end
    end
end
return M
