-- Bottom-right cluster (above the speed numerals): the racer's rubber and the pit machine, in up to three rows (local coordinates as w_speed: origin at the bottom-right safe corner, y up).
--   kicker row (only while a recommendation, an advice or a request is up): the status word on the left (OPTIONAL: the game has no mandatory stop; ADVICE: not about a stop) and the
--   pit button's own word on the right ("T: PIT", "LEFT FACE: CANCEL"). UI sprint 2, package 10.
--   message row: the assistant's message, or the machine in plain words (PIT IN / SLOW DOWN / TO THE BAY / IN QUEUE / SERVICE 45% / MERGE), or while racing the rubber (`SPEED 84%`).
--   second row: the rejoin estimate (EST. REJOIN P7-8) with the rubber gauge beside it. The gauge also stands beside the rubber text in the steady state, so the wear is a picture and
--   a number in every state (it used to vanish while the assistant spoke). The plain rubber line stands on a one row dark backing. Hidden on a track without a lane.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local layout=require "game.ui.hud.layout"
local M={}
local ROWS=layout.PIT_ROWS
local G=layout.PIT_GAUGE
local N,SEG_W,PITCH,SEG_H,GAP,GAUGE_W=G.n,G.seg_w,G.pitch,G.seg_h,G.gap,G.width
local EDGE=layout.PIT_BAND.x0+14             -- the left end of the text rows (-266)
local PCT_W=44
local TONES={ok=tokens.soft,worn=tokens.warm,low=tokens.warn}
function M.build(scene,g)
    local w={last={},segs={}}
    -- while the assistant or the lane speaks, its lines stand on a dark leaning band; the plain rubber line gets a one row backing of the same kind (layout.PIT_ROW_BAND)
    local band=layout.PIT_BAND
    w.band=ui.shape(scene,g,"slant",(band.x0+band.x1)/2,122,band.x1-band.x0,52,{pivot=gui.PIVOT_CENTER})
    ui.tint(w.band,tokens.scrim,.74);ui.show(w.band,false)
    w.line=ui.text(scene,g,0,ROWS.line,{scale=layout.scale("value"),pivot=gui.PIVOT_E,maxw=layout.PIT_LINE_W})
    ui.tint(w.line,tokens.muted);ui.show(w.line,false)
    -- the small second line: the estimate (EST. REJOIN P7-8) while the assistant speaks, "NEXT SET RAIN" or "FITTING SPEED" in the lane
    w.sub=ui.text(scene,g,0,ROWS.sub,{scale=18/22,pivot=gui.PIVOT_E})
    ui.tint(w.sub,tokens.muted);ui.show(w.sub,false)
    -- the kicker row
    w.kick=ui.text(scene,g,EDGE,ROWS.kick,{scale=18/22,pivot=gui.PIVOT_W,maxw=120})
    w.hint=ui.text(scene,g,0,ROWS.kick,{scale=18/22,pivot=gui.PIVOT_E,maxw=layout.PIT_LINE_W})
    ui.tint(w.kick,tokens.soft);ui.tint(w.hint,tokens.cyan);ui.show(w.kick,false);ui.show(w.hint,false)
    -- the rubber gauge and, beside it while the assistant speaks, the percentage; a small dark backing keeps the segments readable where no band stands behind them (the plain rubber line)
    w.gback=ui.shape(scene,g,"slant",EDGE+GAUGE_W/2,ROWS.sub,GAUGE_W+14,SEG_H+8,{pivot=gui.PIVOT_CENTER})
    ui.tint(w.gback,tokens.scrim,.62);ui.show(w.gback,false)
    for i=1,N do
        w.segs[i]=ui.shape(scene,g,"seg",EDGE+(i-1)*PITCH,ROWS.sub-SEG_H/2,SEG_W,SEG_H,{pivot=gui.PIVOT_SW})
        ui.show(w.segs[i],false)
    end
    w.pct=ui.text(scene,g,EDGE+GAUGE_W+G.pct_gap,ROWS.sub,{scale=18/22,pivot=gui.PIVOT_W,maxw=PCT_W})
    ui.tint(w.pct,tokens.soft);ui.show(w.pct,false)
    return w
end
local function hide_gauge(w)
    for _,seg in ipairs(w.segs) do ui.show(seg,false) end
    ui.show(w.pct,false);ui.show(w.gback,false)
end
function M.hide(w)
    ui.show(w.line,false);ui.show(w.sub,false);ui.show(w.band,false);ui.show(w.kick,false);ui.show(w.hint,false);hide_gauge(w)
end
-- The gauge at x0 on the row y: `lit` segments in the tone's colour, the rest pale (an empty segment must still show where the gauge ends, over a dark or a bright road alike).
-- `pill`: a small dark backing of its own; the plain rubber line has a whole-row backing instead (steady_band).
local function draw_gauge(w,x0,row,lit,tone,pill)
    local color=TONES[tone] or tokens.soft
    ui.show(w.gback,pill);if pill then ui.at(w.gback,x0+GAUGE_W/2,row) end
    for i,seg in ipairs(w.segs) do
        ui.show(seg,true)
        ui.at(seg,x0+(i-1)*PITCH,row-SEG_H/2)
        if i<=lit then ui.tint(seg,color,1) else ui.tint(seg,tokens.white,.3) end
    end
end
function M.apply(w,v,t)
    local s,last=v.pit,w.last
    if not s.show then M.hide(w);last.line,last.sub,last.kick,last.hint,last.pct,last.maxw=nil,nil,nil,nil,nil,nil;return end
    local kick=s.kicker~="" or s.hint~=""
    local on=s.advice or s.sub~="" or kick
    local beside=s.gauge=="line"
    -- kicker row
    ui.show(w.kick,s.kicker~="");ui.show(w.hint,s.hint~="")
    if s.kicker~="" and last.kick~=s.kicker then last.kick=s.kicker;ui.put(w.kick,s.kicker);last.hint=nil end
    -- the hint takes the rest of the row beside the status word (tests/ui_text_fit.lua: the widest binding word still fits)
    if s.hint~="" and last.hint~=s.hint then
        last.hint=s.hint
        w.hint.maxw=s.kicker~="" and layout.PIT_LINE_W-ui.width(w.kick)-GAP or layout.PIT_LINE_W;w.hint.str=nil
        ui.put(w.hint,s.hint)
    end
    -- message row; beside the rubber text the gauge takes GAUGE_W + GAP of the line, so the text shrinks into the rest (never below the 18 unit floor; the strings are checked in tests/ui_text_fit.lua)
    local maxw=beside and layout.PIT_LINE_W-GAUGE_W-GAP or layout.PIT_LINE_W
    if last.line~=s.line or last.maxw~=maxw then
        last.line,last.maxw=s.line,maxw
        w.line.maxw=maxw;w.line.str=nil
        ui.put(w.line,s.line)
        last.line_w=ui.width(w.line)
    end
    ui.show(w.line,true)
    -- the backing: the two or three row band while the assistant or the lane speaks; for the plain rubber line (UI sprint 2, package 10, on the owner's OK) a one row backing that hugs the gauge and the text,
    -- so the amber words and the segments read over a bright road too
    local mode=on and (kick and "kick" or "two") or (beside and "row" or nil)
    if not mode then ui.show(w.band,false);last.band=nil
    else
        ui.show(w.band,true)
        local key=mode=="row" and "row"..(last.line_w or 0) or mode
        if last.band~=key then
            last.band=key
            local band=layout.PIT_BAND
            if mode=="row" then
                local x0=-((last.line_w or 0)+GAP+GAUGE_W+layout.PIT_ROW_BAND.pad_l)
                ui.at(w.band,(x0+layout.PIT_ROW_BAND.x1)/2,ROWS.line);ui.size(w.band,layout.PIT_ROW_BAND.x1-x0,layout.PIT_ROW_BAND.h)
                ui.tint(w.band,tokens.scrim,layout.PIT_ROW_BAND.alpha)
            else
                local top=mode=="kick" and band.y1_kick or band.y1
                ui.at(w.band,(band.x0+band.x1)/2,(band.y0+top)/2);ui.size(w.band,band.x1-band.x0,top-band.y0)
                ui.tint(w.band,tokens.scrim,.74)
            end
        end
    end
    ui.show(w.sub,s.sub~="")
    if s.sub~="" and last.sub~=s.sub then last.sub=s.sub;ui.put(w.sub,s.sub) end
    -- the advisor speaks in the same two voices: PLAN warns, NOW asks; thin rubber stays amber (the words differ too: PIT RECOMMENDED / TYRES WORN / TYRE DAMAGE)
    ui.tint(w.line,s.warn and tokens.warm or s.hot and tokens.cyan or tokens.muted)
    -- the gauge: beside the second row's left end while the assistant speaks, left of the rubber text otherwise
    local tyre=s.tyre
    if s.gauge=="sub" then
        draw_gauge(w,EDGE,ROWS.sub,tyre.lit,tyre.tone,true)
        local pct=tyre.percent.."%"
        ui.show(w.pct,true)
        if last.pct~=pct then last.pct=pct;ui.put(w.pct,pct) end
    elseif beside then
        ui.show(w.pct,false)
        draw_gauge(w,-(last.line_w or 0)-GAP-GAUGE_W,ROWS.line,tyre.lit,tyre.tone,false)
    else hide_gauge(w) end
end
return M
