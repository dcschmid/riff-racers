-- Render-side application of the player's preferences. Quality itself lives in game.render.quality
-- (configured by core/preferences/runtime.lua); this module carries the accessibility flags and the
-- AUTO frame-time target. GUI always draws afterwards at window size.
local M={}
function M.apply(self,p)
    self.reduced_brightness=p.reduced_brightness==true
    self.reduced_flashing=p.reduced_flashing==true
    self.target_fps=p.target_fps or 60
    if self.auto then require("game.render.auto_quality").target(self.auto,self.target_fps) end
    for _,pass in ipairs(self.views) do
        pass.constants.comfort=vmath.vector4(p.reduced_flashing and 0 or 1,p.reduced_brightness and .35 or 1,0,0)
    end
end
-- Internal world resolution for a window size and render scale.
function M.dimensions(width,height,scale)
    return math.max(1,math.floor(width*scale+.5)),math.max(2,math.floor(height*scale+.5))
end
return M
