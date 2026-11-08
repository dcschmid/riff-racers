-- Firework bursts for the finale: sparks fly radially from fixed centres and fall with gravity. Pure function of the stage clock.
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local M={}
-- bursts: {{x=,y=,at=,color=}}; each has `sparks` nodes
function M.build(self,bursts,sparks)
    local out={}
    for b,burst in ipairs(bursts) do
        for i=1,sparks do
            local angle=(i/sparks)*math.pi*2+motion.hash(b,i)*.3
            local speed=150+motion.hash(i,b)*130
            local n=view.box(self,0,0,6,6,{burst.color[1],burst.color[2],burst.color[3],1});gui.set_blend_mode(n,gui.BLEND_ADD);gui.set_enabled(n,false)
            out[#out+1]={node=n,burst=burst,dx=math.cos(angle)*speed,dy=math.sin(angle)*speed}
        end
    end
    return out
end
function M.update(list,t)
    for _,s in ipairs(list) do
        local e=t-s.burst.at
        local live=e>=0 and e<1.8
        gui.set_enabled(s.node,live)
        if live then
            local k=1-math.exp(-e*2.2)
            gui.set_position(s.node,vmath.vector3(s.burst.x-640+s.dx*k,s.burst.y-360+s.dy*k-e*e*55,0))
            local c=s.burst.color;gui.set_color(s.node,vmath.vector4(c[1],c[2],c[3],math.max(0,1-e/1.8)))
        end
    end
end
return M
