-- Bottom-right cluster: the speed numeral (big italic digits with an accent extrusion, cyan while boosting), the unit, and the
-- speed bar: sixteen leaning segments that rise from left to right and glow while they are lit (accent, then amber, then red
-- near the top speed, cyan during a boost), plus the OFF TRACK hint. Local coordinates: origin at the bottom-right safe
-- corner, y positive upward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local layout=require "game.ui.hud.layout"
local M={}
local N,PITCH,SEG_W,BASE_Y=16,9.8,8.5,2
local NUM_SCALE,NUM_Y=1.5,68
local function seg_h(i) return 6+i*1.45 end
function M.build(scene,g)
    local w={last={},halos={},segs={}}
    w.num=ui.text(scene,g,-4,NUM_Y,{font="display",scale=NUM_SCALE,pivot=gui.PIVOT_E,shadow=true,depth=3})
    w.unit=ui.text(scene,g,-(N*PITCH)-12,14,{scale=layout.scale("value"),pivot=gui.PIVOT_E})
    for i=1,N do
        local x=-(N-i+1)*PITCH
        w.halos[i]=ui.shape(scene,g,"halo",x+SEG_W/2,BASE_Y+seg_h(i)/2,SEG_W+22,seg_h(i)+22,{pivot=gui.PIVOT_CENTER,add=true})
    end
    for i=1,N do
        w.segs[i]=ui.shape(scene,g,"seg",-(N-i+1)*PITCH,BASE_Y,SEG_W,seg_h(i),{pivot=gui.PIVOT_SW})
    end
    w.off=ui.text(scene,g,-170,NUM_Y,{scale=layout.scale("value"),pivot=gui.PIVOT_E})
    ui.put(w.unit,tokens.copy.kmh)
    ui.put(w.off,tokens.copy.off_track);ui.tint(w.off,tokens.warn);ui.show(w.off,false)
    return w
end
function M.apply(w,v,t)
    local s,last=v.speed,w.last
    if last.kmh~=s.kmh then
        last.kmh=s.kmh;ui.put(w.num,tostring(s.kmh))
        ui.at(w.off,-4-ui.width(w.num,NUM_SCALE)-layout.OFF_GAP,NUM_Y)       -- the hint stands left of the numerals, whatever their width
    end
    local numeral=s.boosted and tokens.cyan or tokens.white
    ui.tint(w.num,numeral)
    ui.extrude(w.num,s.boosted and tokens.ready or v.accent)
    ui.tint(w.unit,s.boosted and tokens.cyan or tokens.soft)
    local lit=math.min(N,math.floor(s.kmh/130*N+.5))
    for i,seg in ipairs(w.segs) do
        local on=i<=lit
        local color=s.boosted and tokens.cyan or i<=9 and v.accent or i<=13 and tokens.warm or tokens.warn
        if on then ui.tint(seg,color,1);ui.tint(w.halos[i],color,.5) else ui.tint(seg,tokens.dim,.6);ui.tint(w.halos[i],color,0) end
        ui.show(w.halos[i],on)
    end
    ui.show(w.off,s.off_track)
end
return M
