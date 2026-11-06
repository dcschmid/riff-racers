-- Geometry and small helpers shared by the results reveal modules (1280 x 720 canvas, y up).
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local M={
    left=70,hero_y=572,kicker_y=450,badge_y=412,best_y=360,
    stats={x=70,y=244,w=330,h=130},
    field={x=700,w=510,top=640,bottom=210,title_y=668},
    -- Page 2: the score card on the left, the stacked sections (Fans, challenges, unlock) on the right.
    perf={x=70,y=392,w=380,h=500},
    side={x=480,w=730,top=640,gap=12},
    -- Page 3: Fans total and the next-track card on the left, every way out stacked on the right.
    next_card={x=70,y=290,w=630,h=210},
    buttons={y=100,gap=20},
    bright={.84,.88,.96,1},dim={.5,.54,.64,1},
}
-- One stable action row across every finalized solo page, inside the central safe area.
function M.button_rect(page,i,count)
    count=count or 6
    local gap=12
    local w=(1176-gap*(count-1))/count
    return 52+(i-1)*(w+gap),100,w
end
-- Group whose origin sits at canvas (cx,cy). Build its children at (640+dx, 360+dy) while self.into is the group,
-- then scale or fade the group to animate around that point.
function M.pivot(self,cx,cy)
    local g=view.group(self);gui.set_position(g,vmath.vector3(cx-640,cy-360,0))
    return g
end
function M.shift(group,cx,cy,dx,dy) gui.set_position(group,vmath.vector3(cx-640+(dx or 0),cy-360+(dy or 0),0)) end
function M.alpha(node,c,a) gui.set_color(node,vmath.vector4(c[1],c[2],c[3],a)) end
-- Shrinks a text node so its string is at most maxw canvas units wide.
function M.fit(node,maxw)
    local s=gui.get_scale(node)
    local w=view.text_width(node,s.x)
    if w>maxw then local k=maxw/w;gui.set_scale(node,vmath.vector3(s.x*k,s.y*k,1)) end
end
function M.right(node) gui.set_pivot(node,gui.PIVOT_E);return node end
-- 1 at t0, fading to 0 over len seconds: the short accent-bar reaction that follows each reward.
function M.env(e,t0,len)
    if e<t0 then return 0 end
    return math.max(0,1-(e-t0)/(len or .7))
end
function M.stage(e,range,ease) return motion.seg(e,range[1],range[2],ease) end
return M
