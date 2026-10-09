-- Focus previews a tier; the filled radio and warm frame mark the independently committed tier.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local motion=require "game.ui.common.motion"
local L=require "game.ui.difficulty.layout"
local M={}
function M.build(self,m)
    self.cards={}
    local c=L.card
    for i,row in ipairs(m.rows) do
        local tone=L.TONES[row.tone] or L.TONES.standard
        local y=L.card_y(i)
        local b=skin.button(self,c.x,y,c.w,row.name,"difficulty:"..row.id,{h=c.h,size=tone.size,pad=62,dy=9,row=true})
        local ring=view.extra(b,glow.node(self,"disc",c.x+30,y,16,16,T.muted),c.x+30,y)
        view.extra(b,glow.node(self,"disc",c.x+30,y,10,10,T.navy),c.x+30,y)
        local dot=view.extra(b,glow.node(self,"disc",c.x+30,y,8,8,T.orange),c.x+30,y)
        local caption=row.racers.." RACERS  -  "..(row.recommended and "RECOMMENDED" or row.feel)
        view.extra(b,skin.text(self,c.x+62,y-15,caption,15,row.recommended and T.orange or tone.caption,c.w-157),c.x+62,y-15)
        local fans=skin.display(self,c.x+c.w-25,y,row.fans,25,tone.fans)
        gui.set_pivot(fans,gui.PIVOT_E);view.extra(b,fans,c.x+c.w-25,y)
        self.cards[i]={button=b,dot=dot,ring=ring}
    end
end
function M.mark(self,committed)
    for i,card in ipairs(self.cards) do
        local on=i==committed;card.button.selected=on
        gui.set_enabled(card.dot,on)
        local c=on and T.orange or T.muted
        gui.set_color(card.ring,vmath.vector4(c[1],c[2],c[3],1))
    end
end
function M.update(self,Tm)
    local p=self.commit_at and 1-motion.seg(Tm-self.commit_at,0,T.motion.swap,motion.outcubic) or 0
    for i,card in ipairs(self.cards) do
        local s=i==self.m.committed and 1+.08*p or 1
        gui.set_scale(card.dot,vmath.vector3(s,s,1))
    end
end
return M
