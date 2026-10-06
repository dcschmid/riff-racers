-- Reward list: up to five ordinary buttons (focus 4..) with command "item:<row index>". Each card carries a state icon (lock /
-- check / diamond, so state never depends on colour alone), a caption with the reward type, a state word and, while the reward
-- has not been viewed yet, a NEW chip over a soft pulsing glow. Everything that must follow the focus nudge is registered
-- with view.extra; the icon lives in a group (view.extra on the group with the canvas centre as its origin).
local view=require "game.ui.common.view"
local icons=require "game.ui.common.icons"
local glow=require "game.ui.common.glow"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local L=require "game.ui.garage.layout"
local M={}
local STATE_WORD={equipped="EQUIPPED",unlocked="UNLOCKED",locked="LOCKED",complete="COMPLETE"}
local function state_word(row)
    if row.state=="progress" then return row.count.." / "..row.total end
    return STATE_WORD[row.state] or ""
end
local function icon(self,button,row,x,y)
    local g=view.group(self);gui.set_parent(g,self.into,false)
    local previous=self.into;self.into=g
    if row.state=="locked" then icons.lock(self,x,y,21,L.slate)
    elseif row.state=="equipped" or row.state=="complete" then icons.check(self,x,y,24,self.accent)
    elseif row.state=="progress" then icons.diamond(self,x,y,16,L.dim)
    else icons.diamond(self,x,y,18,view.white) end
    self.into=previous
    view.extra(button,g,640,360)
end
-- m.rows[offset+1 .. offset+count]; call with self.into set to the list layer.
function M.build(self,m,offset)
    self.cards={}
    local R=L.rows
    glow.ensure()
    for i=1,math.min(R.count,#m.rows-offset) do
        local row=m.rows[offset+i];local y=L.row_y(i)
        local card={row=row,index=offset+i}
        if row.new then card.glow=glow.node(self,"glow",R.x+R.w/2,y,R.w+50,R.h+40,{self.accent[1],self.accent[2],self.accent[3],.12},true) end
        local b=view.button(self,R.x,y,R.w,row.name,"item:"..(offset+i),{h=R.h,size=20,pad=46,dy=7,marker=false,palette=L.palette(row.state,self.accent)})
        controls.fit(b.label,R.w-46-100)
        icon(self,b,row,R.x+24,y)
        local dim=row.state=="locked"
        local caption=row.kind_label..(row.default and "  -  DEFAULT" or "")
        view.extra(b,view.text(self,R.x+46,y-13,caption,14,dim and L.dim or view.muted),R.x+46,y-13)
        local on=row.state=="equipped" or row.state=="complete"
        view.extra(b,controls.text_right(self,R.x+R.w-14,y-12,state_word(row),13,on and self.accent or dim and L.dim or view.white),R.x+R.w-14,y-12)
        if row.new then
            local x0=R.x+R.w-14-34
            card.chip=view.extra(b,view.box(self,x0,y+10,34,16,self.accent),x0,y+10);gui.set_pivot(card.chip,gui.PIVOT_W)
            card.chip_text=view.extra(b,view.text(self,x0+17,y+10,"NEW",12,L.ink,true),x0+17,y+10)
            gui.set_outline(card.chip_text,vmath.vector4(0,0,0,0))
        end
        self.cards[i]=card
    end
    if #m.rows>R.count then
        self.range=controls.text_right(self,R.x+R.w,L.row_y(R.count)-38,string.format("%d-%d / %d",offset+1,offset+#self.cards,#m.rows),14,view.muted)
    end
end
-- The row stops being NEW once the player has looked at it and moved on.
function M.clear_new(self,index)
    for _,card in ipairs(self.cards) do
        if card.index==index and card.chip then
            for _,node in ipairs({card.chip,card.chip_text,card.glow}) do gui.set_enabled(node,false) end
            card.chip,card.chip_text,card.glow=nil,nil,nil
        end
    end
end
function M.update(self,T)
    for _,card in ipairs(self.cards) do
        if card.glow then
            local a=self.accent
            gui.set_color(card.glow,vmath.vector4(a[1],a[2],a[3],.07+.1*motion.pulse(T,.7)))
        end
    end
end
return M
