-- Bottom-centre cluster: the next-checkpoint arrow with distance (only with the track-guidance assist) and, while a special
-- route is active, ONE line with its name and the "hold the line" hint (Sprint 5 S5-21, O-83: it used to be two lines with the
-- same name, 14 units high, right over the kart; now a single 22-unit line one row above the arrow, clear of the kart). The arrow is drawn from boxes (the HUD
-- fonts have no arrow glyphs) on a pivot group that rotates counter-clockwise when the target is to the left.
-- Local coordinates: origin at the bottom-centre safe edge, y positive upward; it sits above the player's kart.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local ARROW_Y=282
local HOLD_Y=ARROW_Y+110    -- the route line: well above the arrow (at 1280x800 the arrow stands lower than the kart's head; +84 put the line on the helmet, S5-22 O-86)
local tmp={0,0,0,1}
-- S5-22/S5-23 (O-94): on the pale stone decks of Cathedral Circuit the thin magenta line had no contrast. A soft navy pool (the corner clusters' own shape) sits behind it and the
-- magenta is lifted towards white; the pool follows the width of the text.
local PLATE_H,PLATE_MIN_W,PLATE_PAD,PLATE_ALPHA=44,170,80,.85
local HOLD_COLOR=tokens.mix(tokens.amplify,tokens.white,.4)
function M.build(scene,g)
    local w={last={}}
    w.pivot=ui.group(scene,g,0,ARROW_Y)
    w.shaft=ui.box(scene,w.pivot,0,13,7,26,{pivot=gui.PIVOT_N})
    w.arm_l=ui.box(scene,w.pivot,0,16,6,19,{pivot=gui.PIVOT_N})
    w.arm_r=ui.box(scene,w.pivot,0,16,6,19,{pivot=gui.PIVOT_N})
    ui.rotate(w.arm_l,-45);ui.rotate(w.arm_r,45)     -- from the tip: down-left and down-right
    w.dist=ui.text(scene,g,34,ARROW_Y,{scale=.82,shadow=true})
    w.plate=ui.shape(scene,g,"soft",0,HOLD_Y,PLATE_MIN_W,PLATE_H,{pivot=gui.PIVOT_CENTER})     -- built before the text, so it sits behind it
    ui.tint(w.plate,tokens.scrim,PLATE_ALPHA)
    w.hold=ui.text(scene,g,0,HOLD_Y,{scale=1,maxw=340,shadow=true,pivot=gui.PIVOT_CENTER})
    ui.tint(w.hold,HOLD_COLOR)
    return w
end
function M.apply(w,v)
    local gd,last=v.guidance,w.last
    local on=gd.on
    ui.show(w.pivot,on);ui.show(w.dist,on)
    if on then
        ui.rotate(w.pivot,math.deg(gd.angle))
        local c=gd.bright and tokens.cyan or ui.mix(tmp,tokens.white,tokens.cyan,.25)
        ui.tint(w.shaft,c);ui.tint(w.arm_l,c);ui.tint(w.arm_r,c)
        if last.meters~=gd.meters then last.meters=gd.meters;ui.put(w.dist,gd.meters.." M") end
        ui.tint(w.dist,tokens.white)
    end
    ui.show(w.hold,gd.hold~=nil);ui.show(w.plate,gd.hold~=nil)
    if gd.hold and last.hold~=gd.hold then
        last.hold=gd.hold;ui.put(w.hold,gd.hold)
        ui.size(w.plate,math.max(PLATE_MIN_W,ui.width(w.hold)+PLATE_PAD),PLATE_H)
    end
end
return M
