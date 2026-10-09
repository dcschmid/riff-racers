-- Five live track chips. Selection, trophy, open diamond and lock never rely on colour alone.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local skin=require "game.ui.common.setup.skin"
local surface=require "game.ui.common.setup.surface"
local T=require "game.ui.common.setup.tokens"
local M={}
local GAP,HEIGHT=12,46
function M.build(self,m,cx,y,width,selected,new_id)
    local n=#m.rows
    local w=math.min(128,(width-GAP*(n-1))/n)
    local left=cx-(n*w+(n-1)*GAP)/2
    local rail={y=y,w=w,x={},nodes={},selected=selected}
    for i,row in ipairs(m.rows) do
        local x=left+w/2+(i-1)*(w+GAP);rail.x[i]=x
        local on=i==selected
        if new_id and row.track.id==new_id then
            rail.pulse=glow.node(self,"glow",x,y,w+40,HEIGHT+40,{.04,.85,1,0},true)
            skin.display(self,x-16,y+31,"NEW",13,T.cyan)
        end
        local box=view.box(self,x,y,w,HEIGHT,{1,1,1,1})
        surface.apply(box,on and "primary" or "button");rail.nodes[i]=box
        skin.display(self,x-w/2+14,y,string.format("%02d",i),23,row.locked and T.muted or T.white)
        local ix=x+w/2-23
        if row.locked then icons.lock(self,ix,y,23,T.muted)
        elseif row.trophy then icons.trophy(self,ix,y,29,row.trophy)
        else icons.diamond(self,ix,y,24,T.orange) end
    end
    rail.marker=view.box(self,rail.x[selected or 1],y-HEIGHT/2-4,w-18,2,T.cyan)
    if not selected then gui.set_enabled(rail.marker,false) end
    return rail
end
function M.update(rail,e,Tm,prev)
    if rail.selected then
        local from=rail.x[prev or rail.selected]
        local x=motion.lerp(from,rail.x[rail.selected],motion.seg(e,0,T.motion.swap,motion.outcubic))
        gui.set_position(rail.marker,vmath.vector3(x-640,rail.y-HEIGHT/2-4-360,0))
    end
    if rail.pulse then
        local k=motion.seg(e,.20,1.3)
        local a=k>0 and k<1 and .18*math.max(0,math.sin(k*math.pi*2)) or 0
        gui.set_color(rail.pulse,vmath.vector4(.04,.85,1,a))
    end
end
return M
