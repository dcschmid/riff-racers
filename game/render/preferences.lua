-- One optional existing post pass, shared by glow and scene scaling. GUI always draws afterwards at window size.
local M={}
function M.apply(self,p)
    self.render_scale=math.max(.5,math.min(1,p.render_scale or 1))
    self.post_enabled=p.bloom or self.render_scale<1
    self.bloom=p.bloom and (p.reduced_brightness and .06 or .2) or 0
    self.grade=p.color_grade and 1 or 0
    for _,pass in ipairs(self.views) do
        pass.constants.toon.y=p.surface_detail and 1 or 0
        pass.constants.color_grade=vmath.vector4(self.post_enabled and 0 or self.grade,0,0,0)
        pass.constants.comfort=vmath.vector4(p.reduced_flashing and 0 or 1,p.reduced_brightness and .35 or 1,0,0)
    end
end
function M.dimensions(self,w,h)
    local scale=self.post_enabled and (self.render_scale or 1) or 1
    return math.max(1,math.floor(w*scale+.5)),math.max(2,math.floor(h*scale+.5))
end
return M
