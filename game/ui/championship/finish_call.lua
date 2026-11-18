-- The call of a close finish on the finish screen (UI sprint 2, package 13): a broadcast plate above the podium, "PHOTO FINISH" / "RACE TO THE LINE" and the margin that
-- decided it. What it says comes from close_finish.lua (the thresholds and words of Riff Rewind); this module only draws it. It follows the reveal clock the screen
-- already owns: it drops in a moment after the winner appears, and a skipped reveal shows it at once. No timer, no tween callback, nothing to cancel.
local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local motion=require "game.ui.common.motion"
local M={X=500,Y=628,W=360,H=66}
-- Builds the plate (nothing when the race had no close finish). Returns the two texts for the probe, or nil.
function M.build(self,m)
    local call=m.call
    self.call=nil
    if not call then return nil end
    local g=view.group(self);self.into=g
    local accent=call.kind=="photo" and P.gold or P.cyan
    P.panel(self,M.X,M.Y,M.W,M.H,"panel")
    view.box(self,M.X+3,M.Y,5,M.H-4,accent)
    P.display(self,M.X+22,M.Y+13,call.title,30,accent,M.W-40)
    -- The rule under the title is as long as the call is close: it draws itself once, the reveal after the winner.
    local rule=view.box(self,M.X+22,M.Y-4,M.W-44,3,accent)
    gui.set_pivot(rule,gui.PIVOT_W);gui.set_size(rule,vmath.vector3(0,3,0))
    P.text(self,M.X+22,M.Y-20,call.detail,18,P.white,M.W-40)
    self.into=nil
    self.call={node=g,rule=rule,width=M.W-44}
    return {call.title,call.detail}
end
-- t: the reveal clock of the screen (99 when skipped), at: when it starts, hide: 1 normally, 0 while the full tables cover the screen.
function M.update(self,t,at,hide)
    local c=self.call
    if not c then return end
    local k=motion.seg(t,at,at+.55,motion.outcubic)*(hide or 1)
    gui.set_color(c.node,vmath.vector4(1,1,1,k))
    gui.set_position(c.node,vmath.vector3(0,motion.travel(16)*(1-k),0))
    gui.set_size(c.rule,vmath.vector3(c.width*motion.seg(t,at+.2,at+.9,motion.outcubic),3,0))
end
return M
