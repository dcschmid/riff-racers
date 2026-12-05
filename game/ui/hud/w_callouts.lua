-- Top-centre cluster: short callouts. The main lane pops in over the road's sky line (tag, title, sub line,
-- optional progress bar) between two accent flank bars that wipe outward and end in small equalizer ticks; the info
-- lane is a single quiet line below it. Both are driven entirely by the callout queue's views (alpha, scale, dy).
-- Local coordinates: origin at the top-centre safe edge, y negative downward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local motion=require "game.ui.common.motion"
local calm=require "game.ui.common.calm"
local M={}
local MAIN_Y=-66
local FLANK=90
local TICKS=3
-- S5-23 (O-94): the quiet info line (section names such as CLOISTER, checkpoints) was the accent colour at 18 px, dark purple on a night sky. It now stands on the same soft
-- navy plate as the route hint line, in a lighter colour, one step larger (20 px, above the 18 px floor). Position unchanged.
local INFO_Y=-134
local INFO_SCALE=20/22
local INFO_PLATE_H,INFO_MIN_W,INFO_PLATE_PAD,INFO_PLATE_ALPHA=34,150,64,.8
local INFO_LIGHT=.5
local tint={1,1,1,1}
function M.build(scene,g)
    local w={last={},lt={},rt={}}
    w.main=ui.group(scene,g,0,MAIN_Y)
    w.tag=ui.text(scene,w.main,0,40,{scale=18/22,maxw=300,pivot=gui.PIVOT_CENTER})
    w.title=ui.text(scene,w.main,0,0,{font="display",scale=.9,maxw=260,pivot=gui.PIVOT_CENTER,shadow=true})
    w.sub=ui.text(scene,w.main,0,-38,{scale=18/22,maxw=340,pivot=gui.PIVOT_CENTER})
    w.bar_bg=ui.box(scene,w.main,0,-58,160,4,{pivot=gui.PIVOT_CENTER})
    w.bar=ui.box(scene,w.main,-80,-58,0,4,{pivot=gui.PIVOT_W})
    w.fl=ui.box(scene,w.main,0,0,0,3,{pivot=gui.PIVOT_E})
    w.fr=ui.box(scene,w.main,0,0,0,3,{pivot=gui.PIVOT_W})
    for i=1,TICKS do
        w.lt[i]=ui.box(scene,w.main,0,0,3,6,{pivot=gui.PIVOT_S})
        w.rt[i]=ui.box(scene,w.main,0,0,3,6,{pivot=gui.PIVOT_S})
    end
    w.info_plate=ui.shape(scene,g,"soft",0,INFO_Y,INFO_MIN_W,INFO_PLATE_H,{pivot=gui.PIVOT_CENTER})     -- built before the text, so it sits behind it
    w.info=ui.text(scene,g,0,INFO_Y,{scale=INFO_SCALE,maxw=400,pivot=gui.PIVOT_CENTER,shadow=true})
    ui.show(w.main,false);ui.show(w.info,false);ui.show(w.info_plate,false)
    return w
end
local function main(w,s,t,accent)
    ui.show(w.main,s~=nil)
    if not s then return end
    local last=w.last
    local c=s.color or accent
    if last.title~=s.title then
        last.title=s.title;ui.put(w.title,s.title)
        last.half=ui.width(w.title,.9)/2+16       -- flank bars start just outside the title
    end
    ui.tint(w.title,s.color or tokens.white,s.alpha)
    ui.scale(w.title,.9)
    local has_tag,has_sub,has_bar=s.tag~=nil,s.sub~=nil,s.progress~=nil
    ui.show(w.tag,has_tag);ui.show(w.sub,has_sub);ui.show(w.bar_bg,has_bar);ui.show(w.bar,has_bar)
    if has_tag then
        if last.tag~=s.tag then last.tag=s.tag;ui.put(w.tag,s.tag) end
        ui.tint(w.tag,c,s.alpha)
    end
    if has_sub then
        if last.sub~=s.sub then last.sub=s.sub;ui.put(w.sub,s.sub) end
        ui.tint(w.sub,tokens.white,s.alpha*.9)
    end
    if has_bar then
        ui.tint(w.bar_bg,tokens.dim,s.alpha);ui.tint(w.bar,c,s.alpha)
        ui.size(w.bar,160*math.min(1,math.max(0,s.progress)),4)
    end
    -- flank bars wipe outward from the title and end in a few equalizer ticks
    local half=last.half or 60
    local len=math.min(FLANK,math.max(0,190-half-22))*s.wipe
    ui.at(w.fl,-half,0);ui.at(w.fr,half,0)
    ui.size(w.fl,len,3);ui.size(w.fr,len,3)
    ui.tint(w.fl,c,s.alpha*.9);ui.tint(w.fr,c,s.alpha*.9)
    local still=calm()      -- REDUCED STAGE FLASHES / MOTION: the flank ticks hold one height
    for i=1,TICKS do
        local h=4+9*(still and .5 or motion.pulse(t,1.3+i*.37,i*1.9))
        local dx=len+5+(i-1)*6
        ui.at(w.lt[i],-half-dx,-1);ui.at(w.rt[i],half+dx,-1)
        ui.size(w.lt[i],3,h);ui.size(w.rt[i],3,h)
        local a=s.alpha*s.wipe*.8
        ui.tint(w.lt[i],c,a);ui.tint(w.rt[i],c,a)
    end
    ui.fade(w.main,1,0,s.dy)
    ui.gscale(w.main,s.scale)
end
function M.apply(w,v,t)
    local c=v.callouts
    main(w,c.main,t,v.accent)
    local s=c.info
    ui.show(w.info,s~=nil);ui.show(w.info_plate,s~=nil)
    if s then
        if w.last.info~=s.title then
            w.last.info=s.title;ui.put(w.info,s.title)
            ui.size(w.info_plate,math.max(INFO_MIN_W,ui.width(w.info)+INFO_PLATE_PAD),INFO_PLATE_H)
        end
        ui.tint(w.info,ui.mix(tint,s.color or tokens.muted,tokens.white,INFO_LIGHT),s.alpha)
        ui.tint(w.info_plate,tokens.scrim,s.alpha*INFO_PLATE_ALPHA)
        ui.at(w.info,0,INFO_Y+s.dy);ui.at(w.info_plate,0,INFO_Y+s.dy)
    end
end
return M
