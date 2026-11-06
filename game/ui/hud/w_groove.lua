-- Bottom-left cluster: the Groove meter (ten ascending equalizer segments, a cost marker at the Amplify
-- threshold, a time bar while Amplify or a boost runs), the riff/style row, drift pips and the Groove feed.
-- Local coordinates: origin at the bottom-left safe corner, y positive upward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
local SEG_W,GAP=24,4
local PITCH=SEG_W+GAP
local WIDTH=10*PITCH-GAP
local BAR_Y=32
local AMP={build=.05,ready=.12,amplify=.22}   -- how hard the segments bounce on the beat per state
local tmp,tmp2,white={0,0,0,1},{0,0,0,1},{1,1,1,1}
local function seg_h(i) return 10+(i-1)*1.4 end
function M.build(scene,g)
    local w={last={},segs={},pips={}}
    w.meter=ui.group(scene,g,0,0)
    for i=1,10 do w.segs[i]=ui.box(scene,w.meter,(i-1)*PITCH,0,SEG_W,seg_h(i),{pivot=gui.PIVOT_SW}) end
    w.marker=ui.box(scene,w.meter,0,0,2,26,{pivot=gui.PIVOT_S})
    w.cap=ui.box(scene,w.meter,0,26,10,3,{pivot=gui.PIVOT_S})
    w.bar_bg=ui.box(scene,g,0,BAR_Y,WIDTH,3,{pivot=gui.PIVOT_SW})
    w.bar=ui.box(scene,g,0,BAR_Y,0,3,{pivot=gui.PIVOT_SW})
    w.label=ui.text(scene,g,0,50,{scale=18/22,maxw=276})
    w.state=ui.text(scene,g,88,50,{scale=18/22,maxw=184})
    w.riff=ui.text(scene,g,0,80,{scale=18/22,maxw=276})
    for i=1,3 do w.pips[i]=ui.box(scene,g,(i-1)*36,108,30,6,{pivot=gui.PIVOT_SW}) end
    w.drift=ui.text(scene,g,118,111,{scale=18/22,maxw=158})
    w.feed=ui.text(scene,g,0,128,{scale=18/22,maxw=276,shadow=true})
    ui.put(w.label,"GROOVE");ui.tint(w.label,tokens.muted);ui.tint(w.riff,tokens.white)
    return w
end
function M.apply(w,v,t)
    local gr,dr,last=v.groove,v.drift,w.last
    local base=gr.state=="amplify" and tokens.amplify or gr.state=="ready" and tokens.ready or tokens.warm
    ui.fade(w.meter,1,gr.use_k>0 and 3*gr.use_k*math.sin(t*90) or 0,0)   -- a short shake when Amplify fires
    local amp=AMP[gr.state]
    for i,seg in ipairs(w.segs) do
        local f=math.min(1,math.max(0,gr.fill*10-(i-1)))
        local c=tokens.dim
        if f>=1 then c=base elseif f>0 then c=ui.mix(tmp,tokens.dim,base,f) end
        if f>0 and gr.gain_k>0 then c=ui.mix(tmp2,c,white,gr.gain_k*.55) end   -- gain flash
        if f>0 and gr.full then c=ui.mix(tmp2,c,white,.18*(.5+.5*math.sin(t*6))) end
        ui.tint(seg,c)
        local bounce=0
        if f>0 and gr.beat then bounce=(1-(gr.beat+(i-1)*.05)%1)^3*amp end   -- ripple travelling along the meter
        ui.size(seg,SEG_W,seg_h(i)*(1+bounce))
    end
    -- Amplify cost marker
    ui.show(w.marker,gr.marker~=nil);ui.show(w.cap,gr.marker~=nil)
    if gr.marker then
        local x=gr.marker*WIDTH
        ui.at(w.marker,x,0);ui.at(w.cap,x-4,26)
        local c=gr.ready_k>0 and ui.mix(tmp,tokens.ready,white,gr.ready_k) or tokens.ready
        ui.tint(w.marker,c,.9);ui.tint(w.cap,c,.9)
        ui.size(w.cap,10+8*gr.ready_k,3)
    end
    -- time bar: Amplify remaining, otherwise the current boost
    local frac,color=0,nil
    if gr.amp_frac>0 then frac,color=gr.amp_frac,tokens.amplify elseif gr.boost_frac>0 then frac,color=gr.boost_frac,tokens.cyan end
    ui.show(w.bar_bg,frac>0);ui.show(w.bar,frac>0)
    if frac>0 then ui.size(w.bar,WIDTH*frac,3);ui.tint(w.bar,color);ui.tint(w.bar_bg,tokens.dim) end
    if last.label~=gr.label then last.label=gr.label;ui.put(w.state,gr.label) end
    ui.tint(w.state,base,gr.state=="ready" and (.75+.25*math.sin(t*12.5)) or 1)   -- ready pulses at 2 Hz
    ui.scale(w.label,(18/22)*gr.pulse)
    -- riff / style
    local r=v.riff
    if last.score~=r.score or last.style~=r.style then
        last.score,last.style=r.score,r.style
        ui.put(w.riff,string.format("RIFF %d   STYLE x%.1f",math.floor(r.score),r.style))
    end
    -- drift pips and label
    for i,pip in ipairs(w.pips) do
        ui.show(pip,dr.active)
        ui.tint(pip,dr.pips[i] and tokens.tiers[i] or tokens.pip_off)
    end
    if last.drift~=dr.label then last.drift=dr.label;ui.put(w.drift,dr.label) end
    ui.at(w.drift,dr.active and 118 or 0,111)   -- beside the pips while drifting, flush left for BOOST
    ui.show(w.drift,dr.label~="")
    ui.tint(w.drift,dr.active and (tokens.tiers[dr.tier] or tokens.muted) or tokens.cyan)
    -- Groove feed: rises and fades
    if last.feed~=v.feed.text then last.feed=v.feed.text;ui.put(w.feed,v.feed.text) end
    ui.show(w.feed,v.feed.text~="")
    if v.feed.text~="" then ui.at(w.feed,0,128+v.feed.dy);ui.tint(w.feed,tokens.warm,v.feed.alpha) end
end
return M
