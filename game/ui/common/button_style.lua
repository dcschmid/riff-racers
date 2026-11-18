-- Private rendering of existing button nodes; hit boxes and commands stay in view.lua.
local core=require "game.ui.common.tokens"
local palette=core.view
local feedback=require "game.ui.common.feedback"
local M={}
local function color(c) return vmath.vector4(c[1],c[2],c[3],c[4] or 1) end
local function lerp_color(a,b,k) return vmath.vector4(a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k,(a[4] or 1)+((b[4] or 1)-(a[4] or 1))*k) end
-- The look of an idle and a disabled button is the Core state token (tokens.state); only the colour roles are named here.
local STYLE={box=core.state.idle.box,label=core.state.idle.label,
    off_box=core.state.disabled.box,off_label=core.state.disabled.label,off_bar=core.state.disabled.bar}
-- Applies the look for each button's easing value b.k (0 = idle, 1 = focused); animate_buttons moves it.
function M.apply(self)
    for _,b in ipairs(self.buttons) do
        local off,pal=b.disabled,b.palette
        local box=off and STYLE.off_box or pal and pal.box or STYLE.box
        local label=off and STYLE.off_label or pal and pal.label or STYLE.label
        gui.set_color(b.box,lerp_color(box[1],box[2],b.k))
        gui.set_color(b.label,not off and require("game.core.preferences.runtime").get("accessibility.high_contrast") and color(b.contrast_label or palette.white) or lerp_color(label[1],label[2],b.k))
        gui.set_enabled(b.bar,b.k>.02)
        if off then gui.set_color(b.bar,color(STYLE.off_bar)) end
        if self.animated then
            local nudge=b.nudge==false and 0 or 8*b.k
            local pulse=feedback.value(self,b.command);local width=6*b.k+2*pulse
            gui.set_size(b.bar,vmath.vector3(width,b.bh,0));feedback.sample(self,b,pulse,width)
            gui.set_position(b.box,vmath.vector3(b.bx+b.bw/2+nudge-640,b.by-360,0))
            gui.set_position(b.bar,vmath.vector3(b.bx+3+nudge-640,b.by-360,0))
            gui.set_position(b.label,vmath.vector3(b.bx+b.pad+nudge-640,b.by+b.dy-360,0))
            for _,e in ipairs(b.extra) do gui.set_position(e.node,vmath.vector3(e.x+nudge-640,e.y-360,0)) end
        end
    end
end
return M
