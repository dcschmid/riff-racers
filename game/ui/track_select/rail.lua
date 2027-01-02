-- Five live track tiles (UI sprint 2, package 06): every track of the world shows its own validated preview image next to its number AND its name, so the player
-- sees all five circuits at once. Selection, trophy, open diamond and lock never rely on colour alone: the selected tile has a gold frame, a marker bar AND a gold
-- name, a locked tile is dimmed AND carries a lock, a raced tile carries its trophy. The names stand under the tiles at the 18 unit floor, in two lines when one
-- does not fit ("CATHEDRAL CIRCUIT" is the only one today; layout.name_lines).
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local skin=require "game.ui.common.setup.skin"
local L=require "game.ui.track_select.layout"
local T=require("game.ui.common.setup.tokens").neutral
local M={}
local FRAME=3
local DARK={.012,.017,.045,.82}
local LOCK_TINT={.62,.68,.82}
function M.build(self,m,selected,new_id)
    local n=#m.rows
    local w,h=L.tile(n)
    local left=L.rail_x-(n*w+(n-1)*L.rail_gap)/2
    local y=L.rail_y
    self.measure=self.measure or require("game.ui.credits.measure").new()
    local rail={y=y,w=w,h=h,x={},nodes={},tiles={},selected=selected}
    for i,row in ipairs(m.rows) do
        local x=left+w/2+(i-1)*(w+L.rail_gap);rail.x[i]=x
        local on=i==selected
        if new_id and row.track.id==new_id then rail.pulse=glow.node(self,"glow",x,y,w+40,h+40,{.04,.85,1,0},true) end
        -- frame (also the hit area of the pointer), then the track's own picture
        local box=view.box(self,x,y,w+2*FRAME,h+2*FRAME,{1,1,1,1})
        gui.set_color(box,vmath.vector4(unpack(on and T.gold or T.navy)));rail.nodes[i]=box
        local image=view.image(self,x,y,w,h,row.track.texture)
        local tile={id=row.track.id,image=image,locked=row.locked,names={}}
        rail.tiles[i]=tile
        if row.locked then
            gui.set_color(image,vmath.vector4(LOCK_TINT[1],LOCK_TINT[2],LOCK_TINT[3],1))
            view.box(self,x,y,w,h,{.02,.03,.07,.32})
            icons.lock(self,x,y,38,T.pale)
        end
        -- number badge, top left: dark plate under the digits so they read on any picture
        view.box(self,x-w/2+23,y+h/2-14,46,24,DARK)
        skin.display(self,x-w/2+8,y+h/2-14,string.format("%02d",i),20,on and T.gold or row.locked and T.pale or T.white)
        -- the track that was just unlocked says NEW, top right
        if new_id and row.track.id==new_id then
            view.box(self,x+w/2-29,y+h/2-14,52,24,DARK)
            skin.display(self,x+w/2-50,y+h/2-14,"NEW",18,T.cyan)
        end
        -- state icon, bottom right (the lock of a locked tile already sits in the middle)
        if not row.locked then
            view.box(self,x+w/2-19,y-h/2+19,34,34,DARK)
            if row.trophy then icons.trophy(self,x+w/2-19,y-h/2+19,34,row.trophy,row.track.id)
            else icons.diamond(self,x+w/2-19,y-h/2+19,22,T.cyan) end
        end
        -- the name under the tile, centred on it
        local color=on and T.gold or row.locked and T.pale or T.white
        for k,line in ipairs(L.name_lines(row.track.name,n,self.measure)) do
            local node=skin.display(self,x,y-h/2-FRAME-16-(k-1)*L.name_step,line,18,color)
            gui.set_pivot(node,gui.PIVOT_CENTER);tile.names[k]=node
        end
    end
    rail.marker=view.box(self,rail.x[selected or 1],y-h/2-FRAME-5,w-18,3,T.orange)
    if not selected then gui.set_enabled(rail.marker,false) end
    return rail
end
function M.update(rail,e,Tm,prev)
    if rail.selected then
        local from=rail.x[prev or rail.selected]
        local x=motion.lerp(from,rail.x[rail.selected],motion.seg(e,0,T.motion.swap,motion.outcubic))
        gui.set_position(rail.marker,vmath.vector3(x-640,rail.y-rail.h/2-FRAME-5-360,0))
    end
    if rail.pulse then
        local k=motion.seg(e,.20,1.3)
        local a=k>0 and k<1 and .18*math.max(0,math.sin(k*math.pi*2)) or 0
        gui.set_color(rail.pulse,vmath.vector4(.04,.85,1,a))
    end
end
return M
