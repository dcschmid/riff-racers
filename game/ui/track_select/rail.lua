-- Track rail under the preview card: one chip per track (number plus lock / trophy / open marker).
-- Locked tracks stay visible here; the selected chip is highlighted and an accent marker eases between chips.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local M={}
local GAP,HEIGHT=8,40
-- selected = row index or nil (world screen: a read-only overview). new_id pulses that track's chip.
function M.build(self,m,cx,y,width,selected,new_id)
    local n=#m.rows
    local w=math.min(120,(width-GAP*(n-1))/n)
    local left=cx-(n*w+(n-1)*GAP)/2
    local rail={y=y,w=w,x={},shines={},selected=selected,accent=self.accent}
    for i,row in ipairs(m.rows) do
        local x=left+w/2+(i-1)*(w+GAP);rail.x[i]=x
        local on=i==selected
        if new_id and row.track.id==new_id then
            rail.pulse=glow.node(self,"glow",x,y,w*1.9,HEIGHT*3.2,{self.accent[1],self.accent[2],self.accent[3],0},true)
            rail.tag=view.text(self,x,y+30,"NEW",15,self.accent,true)
        end
        view.box(self,x,y,w,HEIGHT,on and {.2,.29,.43,1} or {.07,.09,.15,.92})
        view.text(self,x-w/2+12,y,string.format("%02d",i),20,row.locked and {.42,.46,.56,1} or on and view.white or view.muted)
        local ix=x+w/2-22
        local icon
        if row.locked then icon=icons.lock(self,ix,y,22)
        elseif row.trophy then icon=icons.trophy(self,ix,y,26,row.trophy)
        else icon=icons.diamond(self,ix,y,24,self.accent) end
        if icon.shine then rail.shines[#rail.shines+1]=icon.shine end
    end
    rail.marker=view.box(self,rail.x[selected or 1],y-HEIGHT/2-5,w,4,self.accent)
    if not selected then gui.set_enabled(rail.marker,false) end
    return rail
end
-- e: seconds since this view appeared; prev: previously selected index (marker slides from it).
function M.update(rail,e,T,prev)
    if rail.selected then
        local from=rail.x[prev or rail.selected]
        local x=motion.lerp(from,rail.x[rail.selected],motion.seg(e,0,.22,motion.outcubic))
        gui.set_position(rail.marker,vmath.vector3(x-640,rail.y-HEIGHT/2-5-360,0))
    end
    for i,node in ipairs(rail.shines) do
        gui.set_color(node,vmath.vector4(1,1,1,.2+.4*motion.pulse(T,.45,i*1.3)))
    end
    if rail.pulse then
        -- Three soft pulses, then rest: a freshly unlocked track draws the eye without looping forever.
        local k=motion.seg(e,.35,2.0)
        local a=k>0 and k<1 and .5*math.max(0,math.sin(k*math.pi*3)) or 0
        local c=rail.accent;gui.set_color(rail.pulse,vmath.vector4(c[1],c[2],c[3],a))
    end
end
return M
