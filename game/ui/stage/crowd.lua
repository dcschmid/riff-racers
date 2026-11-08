-- Foreground audience: dark silhouettes along the bottom edge with raised arms and light sticks that sway to a pulse.
-- Pure GUI nodes built from the generated disc/glow textures; all motion is a function of the view clock (no timers).
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local M={}
local function rnd(i,j) return motion.hash(i,j) end
-- opts: x0,x1 (canvas span), y (baseline), accent colours, count, energy (0..1)
function M.build(self,o)
    glow.ensure()
    local crowd={items={},sticks={},o=o,energy=o.energy or .7}
    local palette=o.colors or {{.1,.85,1},{1,.22,.45},{1,.8,.35}}
    local n=o.count or 34
    for row=1,2 do
        local back=row==1
        local shade=back and {.055,.075,.17,1} or {.012,.017,.045,1}
        for i=1,n do
            local u=(i-1+rnd(i,row)*.8)/n
            local x=o.x0+(o.x1-o.x0)*u
            local s=(back and .8 or 1.05)*(o.scale or 1)
            local y=o.y+(back and 22 or 0)+rnd(i,row+3)*10
            local body=glow.node(self,"disc",x,y-8*s,76*s,64*s,shade)
            local head=glow.node(self,"disc",x,y+25*s,40*s,44*s,shade)
            local item={body=body,head=head,x=x,y=y,s=s,seed=i*7+row}
            -- every third silhouette raises an arm with a light stick
            if not back and i%3==0 or back and i%4==0 then
                local c=palette[(i+row)%#palette+1]
                local arm=view.box(self,x,y+40*s,12*s,46*s,shade);gui.set_pivot(arm,gui.PIVOT_S)
                local stick=glow.node(self,"glow",x,y+88*s,46*s,46*s,{c[1],c[2],c[3],.9},true)
                item.arm,item.stick,item.color=arm,stick,c
                crowd.sticks[#crowd.sticks+1]=item
            end
            crowd.items[#crowd.items+1]=item
        end
    end
    return crowd
end
function M.update(crowd,t,reduced)
    local k=reduced and 0 or 1
    for _,it in ipairs(crowd.items) do
        local bob=k*math.sin(t*3.2+it.seed)*2.4*crowd.energy
        gui.set_position(it.head,vmath.vector3(it.x-640,it.y+24*it.s-360+bob,0))
        gui.set_position(it.body,vmath.vector3(it.x-640,it.y-8*it.s-360+bob*.5,0))
    end
    for _,it in ipairs(crowd.sticks) do
        local sway=k*math.sin(t*2.6+it.seed*1.3)*.32*crowd.energy
        local a,length=sway,46*it.s
        gui.set_rotation(it.arm,vmath.vector3(0,0,-math.deg(a)))
        gui.set_position(it.arm,vmath.vector3(it.x-640,it.y+40*it.s-360,0))
        gui.set_position(it.stick,vmath.vector3(it.x-640+math.sin(a)*length,it.y+40*it.s-360+math.cos(a)*length,0))
        local pulse=reduced and .75 or (.55+.45*motion.pulse(t,1.9,it.seed))
        gui.set_color(it.stick,vmath.vector4(it.color[1],it.color[2],it.color[3],pulse))
    end
end
return M
