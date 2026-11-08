-- Vertical scrims for broadcast-style screens: opaque at the screen edge, fading toward the picture.
local glow=require "game.ui.common.glow"
local M={}
local function band(self,y,h,rotation,color,width)
    glow.ensure()
    local n=glow.node(self,"ramp",640,y,h,width or 1500,color)
    gui.set_rotation(n,vmath.vector3(0,0,rotation));return n
end
function M.top(self,y_top,h,color,width) return band(self,y_top-h/2,h,-90,color,width) end
function M.bottom(self,y_bottom,h,color,width) return band(self,y_bottom+h/2,h,90,color,width) end
return M
