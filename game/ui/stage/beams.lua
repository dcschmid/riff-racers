-- Overhead spotlight shafts (additive generated beam texture) that slowly sweep over the stage.
local glow=require "game.ui.common.glow"
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local M={}
-- list: {{x=,tilt=deg,w=,h=,color=,sweep=deg,speed=}}; beams hang from the top of the frame (y=top).
function M.build(self,list,top)
    glow.ensure();local out={}
    for i,b in ipairs(list) do
        local n=glow.node(self,"beam",b.x,top,b.w,b.h,{b.color[1],b.color[2],b.color[3],b.alpha or .22},true)
        gui.set_pivot(n,gui.PIVOT_N);gui.set_rotation(n,vmath.vector3(0,0,180+b.tilt))
        out[i]={node=n,b=b,top=top}
    end
    return out
end
function M.update(beams,t,reduced)
    for i,e in ipairs(beams) do
        local b=e.b
        local sweep=reduced and 0 or math.sin(t*(b.speed or .35)+i*1.7)*(b.sweep or 6)
        gui.set_rotation(e.node,vmath.vector3(0,0,180+b.tilt+sweep))
        local a=(b.alpha or .22)*(reduced and 1 or (.85+.15*motion.pulse(t,.5,i)))
        local c=b.color;gui.set_color(e.node,vmath.vector4(c[1],c[2],c[3],a))
    end
end
return M
