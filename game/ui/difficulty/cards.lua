-- The five tier cards: ordinary buttons 1..count (so focus, hit-testing and the probes' linear order are unchanged)
-- whose dot, caption and Fans value are registered as extras and nudge with the focused card.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local motion=require "game.ui.common.motion"
local L=require "game.ui.difficulty.layout"
local M={}
local DIM={.5,.55,.68,1}
-- Built inside the active group (self.into); every card is a button with command "difficulty:<id>".
function M.build(self,m)
    self.cards={}
    local c=L.card
    for i,row in ipairs(m.rows) do
        local tone=L.TONES[row.tone] or L.TONES.standard
        local y=L.card_y(i)
        local palette={box=tone.box,label=tone.label,bar=L.bar_color(row.tone,self.accent)}
        local b=view.button(self,c.x,y,c.w,row.name,"difficulty:"..row.id,
            {h=c.h,size=tone.size,pad=50,dy=8,marker=false,palette=palette})
        local dot=view.extra(b,view.text(self,c.x+26,y+8,"○",22,DIM,true),c.x+26,y+8)
        local caption=row.racers.." RACERS  -  "..(row.recommended and "RECOMMENDED" or row.feel)
        view.extra(b,view.text(self,c.x+50,y-16,caption,14,row.recommended and self.accent or tone.caption or self.accent),c.x+50,y-16)
        view.extra(b,controls.text_right(self,c.x+c.w-20,y+2,row.fans,24,tone.fans),c.x+c.w-20,y+2)
        self.cards[i]={button=b,dot=dot,row=row}
    end
end
-- Radio dots: a filled accent dot marks the committed tier (the one START RACE uses).
function M.mark(self,committed)
    for i,card in ipairs(self.cards) do
        local on=i==committed
        gui.set_text(card.dot,on and "●" or "○")
        local a=self.accent
        gui.set_color(card.dot,on and vmath.vector4(a[1],a[2],a[3],1) or vmath.vector4(DIM[1],DIM[2],DIM[3],1))
    end
end
-- A short pop on the committed dot right after Enter.
function M.update(self,T)
    local p=self.commit_at and 1-motion.seg(T-self.commit_at,0,.3,motion.outcubic) or 0
    for i,card in ipairs(self.cards) do
        local s=i==self.m.committed and 1+.5*p or 1
        gui.set_scale(card.dot,vmath.vector3(s,s,1))
    end
end
return M
