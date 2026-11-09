-- Bottom-right cluster (above the speed numerals): one small line for the racer's rubber and the pit machine.
-- Racing: `DRY 84%` (the compound and the condition, cyan when the rubber is thin). On the lane: the machine
-- in plain words (PIT IN / SLOW DOWN / TO THE BAY / IN QUEUE / SERVICE 45% / MERGE). Hidden on a track
-- without a lane. Local coordinates as w_speed (origin at the bottom-right safe corner, y up).
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
function M.build(scene,g)
    local w={last={}}
    -- while the assistant or the lane speaks, its two lines stand on a dark leaning band (the rubber line alone needs none)
    w.band=ui.shape(scene,g,"slant",-124,122,310,52,{pivot=gui.PIVOT_CENTER})
    ui.tint(w.band,tokens.scrim,.74);ui.show(w.band,false)
    w.line=ui.text(scene,g,0,132,{scale=18/22,pivot=gui.PIVOT_E})
    ui.tint(w.line,tokens.muted);ui.show(w.line,false)
    -- the small second line: the estimate (EST. REJOIN P7-8) and the rubber, only while the assistant speaks
    w.sub=ui.text(scene,g,0,112,{scale=18/22,pivot=gui.PIVOT_E})
    ui.tint(w.sub,tokens.muted);ui.show(w.sub,false)
    return w
end
function M.apply(w,v,t)
    local s,last=v.pit,w.last
    if not s.show then ui.show(w.line,false);ui.show(w.sub,false);ui.show(w.band,false);return end
    ui.show(w.band,(s.advice or (s.sub or "")~="") and true or false)
    if last.line~=s.line then last.line=s.line;ui.put(w.line,s.line) end
    ui.show(w.line,true)
    ui.show(w.sub,s.sub~="")
    if s.sub~="" and last.sub~=s.sub then last.sub=s.sub;ui.put(w.sub,s.sub) end
    -- the advisor speaks in the same two voices: PLAN warns, NOW asks; thin rubber stays cyan
    ui.tint(w.line,s.warn and tokens.warm or s.hot and tokens.cyan or tokens.muted)      -- PLAN amber (readable on the dark backing), NOW cyan, thin rubber amber
end
return M
