-- Confetti rain in three depth layers. Never built in calm mode; positions derive from the clock only.
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local M={}
-- opts: count, colors, x0,x1, top, bottom, start (clock time the rain begins)
function M.build(self,o)
    local out={o=o,items={}}
    for i=1,o.count do
        local layer=i%3+1
        local c=o.colors[i%#o.colors+1]
        local w,h=(3+layer*1.5),(6+layer*3)
        out.items[i]={node=view.box(self,0,0,w,h,{c[1],c[2],c[3],.55+.15*layer}),layer=layer,x=o.x0+(o.x1-o.x0)*motion.hash(i,1),phase=motion.hash(i,2)*60,spin=40+motion.hash(i,3)*160}
        gui.set_enabled(out.items[i].node,false)
    end
    return out
end
function M.update(c,t)
    local o=c.o;local span=o.top-o.bottom
    for _,p in ipairs(c.items) do
        local live=t>=o.start
        gui.set_enabled(p.node,live)
        if live then
            local fall=(40+p.layer*38)
            local y=o.top-((t-o.start)*fall+p.phase*6)%(span+30)
            gui.set_position(p.node,vmath.vector3(p.x-640+math.sin(t*(.8+p.layer*.3)+p.phase)*(10+p.layer*8),y-360,0))
            gui.set_rotation(p.node,vmath.vector3(0,0,t*p.spin+p.phase*40))
        end
    end
end
return M
