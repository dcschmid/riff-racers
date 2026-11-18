-- The grid's tyre choice in the split-screen HUD (UI sprint 2, package 07 follow-up): one slim strip per viewport, bottom centre, for the person on that viewport.
-- The same data as the solo panels (core/pit/choice.lua view) and the same words (ui/hud/present.lua TYRE_WORDS): "P1 TYRES", the compounds as two cards (the selection filled,
-- RECOMMENDED underlined in gold; name and grip, then the state), "LOCKS AT GO", "STEER < > TO CHANGE". Steering picks it (the input router reads each device for its own slot); there is no wait on the
-- grid in co-op, the countdown is the window. Origin: the middle of the viewport's bottom edge (cluster T), y up.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local choice=require "game.core.pit.choice"
local present=require "game.ui.hud.present"
local M={W=require("game.ui.coop.hud_layout").tyre_w,H=88}
local SMALL=18/22
local CARD_W,CARD_H=240,46
local COLORS={dry={1,.80,.30,1},wet={.45,.72,1,1},snow={.85,.95,1,1}}
local function card(scene,g,x)
    return {box=ui.shape(scene,g,"slant",x,38,CARD_W,CARD_H,{pivot=gui.PIVOT_CENTER}),
        label=ui.text(scene,g,x-CARD_W/2+22,50,{font="display",scale=.3,maxw=76,outline=0}),
        grip=ui.text(scene,g,x+CARD_W/2-28,50,{scale=SMALL,pivot=gui.PIVOT_E,maxw=100,outline=0}),
        tag=ui.text(scene,g,x-CARD_W/2+22,28,{scale=SMALL,maxw=150,outline=0}),
        bar=ui.shape(scene,g,"bar",x,38-CARD_H/2-1,CARD_W,5,{pivot=gui.PIVOT_CENTER})}
end
local KEYS={"box","label","grip","tag","bar"}
-- g: the cluster T of one viewport. Two cards (a track offers two compounds).
function M.build(scene,g,slot)
    local w={slot=slot,shown=true}
    -- creation order is draw order: the band first, the cards and the words over it
    w.back=ui.shape(scene,g,"slant",0,36,M.W,M.H,{pivot=gui.PIVOT_CENTER})
    w.cards={card(scene,g,-126),card(scene,g,126)}
    w.head=ui.text(scene,g,-M.W/2+26,78,{scale=SMALL,maxw=250})
    w.lock=ui.text(scene,g,M.W/2-30,78,{scale=SMALL,pivot=gui.PIVOT_E,maxw=210})
    ui.tint(w.head,slot==1 and tokens.cyan or tokens.gold);ui.tint(w.lock,tokens.muted)
    M.hide(w)
    return w
end
local function items(w)
    local list={w.back,w.head,w.lock}
    for _,c in ipairs(w.cards) do for _,key in ipairs(KEYS) do list[#list+1]=c[key] end end
    return list
end
function M.hide(w)
    if w.shown==false then return end
    w.shown=false
    for _,item in ipairs(items(w)) do ui.show(item,false) end
end
-- Draws the strip for entrant `id` (or hides it when the session has no choice for it).
function M.apply(w,session,id)
    local view=session and choice.view(session,id)
    if not view then M.hide(w);return end
    local words=present.TYRE_WORDS
    if not w.shown then w.shown=true;for _,item in ipairs(items(w)) do ui.show(item,true) end end
    ui.tint(w.back,tokens.scrim,.86)
    ui.put(w.head,string.format("P%d  %s  /  %s",w.slot,words.head,words.lock));ui.put(w.lock,words.hint)
    for i,c in ipairs(w.cards) do
        local option=view.options[i]
        for _,key in ipairs(KEYS) do ui.show(c[key],option~=nil and (key~="bar" or option.recommended)) end
        if option then
            local color=COLORS[option.id] or tokens.cyan
            local on=option.selected
            ui.put(c.label,option.label);ui.put(c.grip,present.tyre_grip(option))
            ui.put(c.tag,option.recommended and words.recommended or (on and words.selected or ""))
            ui.tint(c.box,on and color or tokens.dim,on and .95 or .6)
            ui.tint(c.label,on and tokens.ink or color)
            ui.tint(c.grip,on and tokens.ink or tokens.white)
            ui.tint(c.tag,on and tokens.ink or option.recommended and tokens.gold or tokens.muted)
            ui.tint(c.bar,tokens.gold)
        end
    end
end
return M
