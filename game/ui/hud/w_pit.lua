-- Bottom-right cluster (above the speed numeral): one small line for the racer's rubber and the pit machine.
-- Racing: `DRY 84%` (the compound and the condition, cyan when the rubber is thin). On the lane: the machine
-- in plain words (PIT IN / SLOW DOWN / TO THE BAY / IN QUEUE / SERVICE 45% / MERGE). Hidden on a track
-- without a lane. Local coordinates as w_speed (origin at the bottom-right safe corner, y up).
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local M={}
function M.build(scene,g)
    local w={last={}}
    w.line=ui.text(scene,g,0,112,{scale=18/22,pivot=gui.PIVOT_E})
    ui.tint(w.line,tokens.muted);ui.show(w.line,false)
    return w
end
function M.apply(w,v,t)
    local s,last=v.pit,w.last
    if not s.show then ui.show(w.line,false);return end
    if last.line~=s.line then last.line=s.line;ui.put(w.line,s.line) end
    ui.show(w.line,true)
    -- the advisor speaks in the same two voices: PLAN warns, NOW asks; thin rubber stays cyan
    ui.tint(w.line,s.warn and tokens.warn or s.hot and tokens.cyan or tokens.muted)
end
return M
