-- Shared timings and curves for shell screen motion. Pure functions of time, so a rebuilt or skipped view leaves
-- no timer or tween behind. Every duration stays inside the 150-300 ms window the shell menus use.
local motion=require "game.ui.common.motion"
local M={ENTER=.24,PANEL_DELAY=.05,LEAVE=.15,SWAP=.16,PAGE=.2,SHAKE=.35}
M.OFFSET={x=-28,y=-12}      -- where a screen's main layer starts before it slides in
M.PANEL_DX=40               -- secondary layers slide in from the right by this much
-- Entrance progress 0..1 for a layer that starts `delay` seconds after the screen.
function M.enter(T,delay)
    return motion.seg(T,delay or 0,(delay or 0)+M.ENTER,motion.outcubic)
end
-- Leave progress 0..1 once a screen has started leaving at time `at` (nil = not leaving).
function M.leave(T,at)
    return at and motion.seg(T-at,0,M.LEAVE,motion.inquad) or 0
end
-- Horizontal wobble that decays to nothing: amplitude `amp` at t=0, zero at `dur`.
function M.shake(t,amp,dur)
    if motion.reduced then return 0 end
    dur=dur or M.SHAKE
    if t<0 or t>=dur then return 0 end
    local k=1-t/dur
    return amp*k*k*math.sin(t*60)
end
return M
