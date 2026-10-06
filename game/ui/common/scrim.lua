-- Backdrop for screens drawn over a live 3D scene (Pause): a light navy dim over the whole window plus a soft left-to-right
-- ramp so the menu column stays readable while the paused race stays recognisable on the right. Bleeds to the real
-- window (see frame.lua) and fades out with the screen's leave progress. No blur: it would need a render target.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local M={}
local RAMP_END=900     -- canvas x where the ramp reaches zero (o.ramp_end overrides it)
function M.build(self,o)
    glow.ensure()
    self.scrim_base={dim=o.dim or .26,ramp=o.ramp or .72,tint=o.tint or {.024,.032,.07},stop=o.ramp_end or RAMP_END}
    view.background(self,self.scrim_base.dim,self.scrim_base.tint,o.motif or "waveform",true)
    self.scrim=glow.node(self,"ramp",0,360,100,100,{0,0,0,self.scrim_base.ramp})
    gui.set_pivot(self.scrim,gui.PIVOT_W)
    M.layout(self,self.f)
end
function M.layout(self,f)
    if not self.scrim then return end
    gui.set_size(self.scrim,vmath.vector3(self.scrim_base.stop-f.x0+40,f.vh+80,0))
    gui.set_position(self.scrim,vmath.vector3(f.x0-40-640,0,0))
end
-- k: 1 = fully shown, 0 = gone.
function M.fade(self,k)
    local b=self.scrim_base
    if not b or not self.scrim then return end
    local t=b.tint
    gui.set_color(self.backdrop.back,vmath.vector4(t[1],t[2],t[3],b.dim*k))
    gui.set_color(self.scrim,vmath.vector4(0,0,0,b.ramp*k))
end
return M
