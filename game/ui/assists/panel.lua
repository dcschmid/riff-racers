-- State-specific assist consequences, with one large readable switch.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local L=require "game.ui.difficulty.layout"
local core=require "game.ui.common.tokens"
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local M={}
-- Line budgets and widths (canvas units) of the three wrapped texts, measured on the real font: effect 3 lines of 20 units beside the switch,
-- the alternative 2 lines of 18 units in the note box.
local EFFECT={lines=3,size=20,w=L.panel.x+L.panel.w-24-(L.panel.x+24+203)}
local ALT={lines=2,size=18,w=L.panel.w-48-28}
M.BOX={card={lines=2,size=18,w=512-50},effect=EFFECT,alt=ALT}      -- the card text boxes (width of the card minus its padding) for tests/ui_text_fit.lua
function M.build(self)
    local p=L.panel
    local cx,cy,top=p.x+p.w/2,p.y+p.h/2,p.y+p.h
    self.into=self.panelg;skin.panel(self,p.x,cy,p.w,p.h)
    self.into=self.detailg
    local x0=p.x+24
    local d={}
    d.kicker=skin.display(self,x0,top-31,"",18,T.orange)
    d.chips={on=widgets.chip(self,x0+135,top-31,"ON BY DEFAULT",T.pale),off=widgets.chip(self,x0+135,top-31,"OFF BY DEFAULT",T.pale)}
    d.name=skin.display(self,x0,top-80,"",43,T.white)
    d.big=controls.toggle(self,x0+84,top-155,168,66,self.m.rows[self.shown].on,{size=31,round=true,tau=T.motion.switch,on_color=T.orange,
        label_on=core.surface.base,label_off=core.text.primary})
    d.effect={}
    for i=1,3 do d.effect[i]=skin.text(self,x0+203,top-138-(i-1)*25,"",20,T.white) end
    view.box(self,cx,L.note_y+15,p.w-48,84,{.018,.025,.067,.8})
    d.alt_label=skin.display(self,x0+14,L.note_y+40,"",18,T.orange)
    d.alt={}
    for i=1,2 do d.alt[i]=skin.text(self,x0+14,L.note_y+14-(i-1)*23,"",18,T.pale) end
    self.into=nil;self.d=d
end
function M.show(self,index)
    local row,d=self.m.rows[index],self.d
    gui.set_text(d.kicker,string.format("ASSIST %d OF %d",row.index,self.m.count))
    for key,chip in pairs(d.chips) do
        local show=(key=="on")==row.default
        gui.set_enabled(chip.box,show);gui.set_enabled(chip.text,show)
    end
    gui.set_text(d.name,row.name)
    gui.set_scale(d.name,vmath.vector3(43/56,43/56,1));controls.fit(d.name,L.panel.w-48)
    local effect=layout.paragraph(words.lines,row.effect,EFFECT.size,EFFECT.w,EFFECT.lines,self.measure)
    for i,node in ipairs(d.effect) do gui.set_text(node,effect[i] or "") end
    gui.set_text(d.alt_label,row.alt_label)
    local alt=layout.paragraph(words.lines,row.alt_effect,ALT.size,ALT.w,ALT.lines,self.measure)
    for i,node in ipairs(d.alt) do gui.set_text(node,alt[i] or "") end
end
return M
