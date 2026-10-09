-- Collection tiles are real catalog totals and route to a specific slot.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local icons=require "game.ui.common.icons"
local T=require "game.ui.common.setup.tokens"
local L=require "game.ui.garage.layout"
local M={}
local function icon(self,id,x,y,c)
    if id=="kart" then icons.kart(self,x,y,65,c)
    elseif id=="driver" then icons.players(self,x,y,39,c)
    elseif id=="badge" then icons.badge(self,x,y,33,c)
    elseif id=="wheel" then
        icons.wheel(self,x,y,37,c)
    else
        for i=1,3 do local n=view.box(self,x-16+i*9,y,6,32-i*4,c);gui.set_rotation(n,vmath.vector3(0,0,id=="paint" and -42 or -24)) end
    end
end
function M.build(self,m)
    self.tiles={};local C=L.tiles;local pitch=C.w/#m.tiles
    for i,t in ipairs(m.tiles) do
        local x=C.x+(i-1)*pitch;local w=pitch-6
        local b=skin.button(self,x,C.y,w,t.label,"slot:"..t.id,{h=C.h,size=15,pad=10,dy=-19,nudge=false})
        b.selected=t.id==m.slot
        local old=self.into;local g=view.group(self);gui.set_parent(g,old,false);self.into=g
        icon(self,t.icon,x+w/2,C.y+20,b.selected and T.cyan or T.pale)
        view.text(self,x+w/2,C.y-41,t.owned.." / "..t.total,14,T.pale,true)
        local mark=view.text(self,x+w-14,C.y+42,"!",18,T.orange,true);gui.set_enabled(mark,t.new>0)
        b.new_mark=mark
        self.into=old;view.extra(b,g,640,360)
        self.tiles[i]={button=b,data=t}
    end
end
function M.refresh_new(self,newset)
    local rewards=require "game.core.progression.rewards"
    for _,tile in ipairs(self.tiles) do
        local any=false
        for _,r in ipairs(rewards.data) do if r.type==tile.data.id and newset[r.id] then any=true end end
        gui.set_enabled(tile.button.new_mark,any)
    end
end
return M
