-- Detail panel for the focused assist: name, a large toggle, what the current state does and what switching it
-- would do. Same frame/geometry as the difficulty panel (static frame in self.panelg, rewritable content in
-- self.detailg). The large toggle is eased by the screen's update.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local L=require "game.ui.difficulty.layout"
local M={}
local NAME_SCALE=54/56
function M.build(self)
    local p=L.panel
    local cx,cy,top=p.x+p.w/2,p.y+p.h/2,p.y+p.h
    local a=self.accent
    self.into=self.panelg
    view.box(self,cx,cy,p.w,p.h,{.05,.065,.11,.93})
    view.box(self,p.x+2,cy,4,p.h,a)
    self.into=self.detailg
    local x0=p.x+26
    local d={}
    d.kicker=view.text(self,x0,top-30,"",16,a)
    -- Neutral slate: the default is information, not a call to action.
    d.chips={on=widgets.chip(self,x0+128,top-30,"ON BY DEFAULT",{.62,.67,.8,1}),
        off=widgets.chip(self,x0+128,top-30,"OFF BY DEFAULT",{.62,.67,.8,1})}
    d.name=view.text(self,x0,top-80,"",54)
    d.big=controls.toggle(self,x0+80,top-150,160,72,self.m.rows[self.shown].on,{size=28})
    d.effect={}
    for i=1,3 do d.effect[i]=view.text(self,x0+190,top-134-(i-1)*28,"",22,view.white) end
    -- What a switch would do: an inset strip like the difficulty panel's challenge note.
    view.box(self,cx,L.note_y+9,p.w-52,82,{.08,.1,.17,.9})
    d.alt_label=view.text(self,x0+14,L.note_y+33,"",14,a)
    d.alt={}
    for i=1,2 do d.alt[i]=view.text(self,x0+14,L.note_y+8-(i-1)*24,"",19,view.muted) end
    self.into=nil
    self.d=d
end
function M.show(self,index)
    local row=self.m.rows[index]
    local d=self.d
    gui.set_text(d.kicker,string.format("ASSIST %d OF %d",row.index,self.m.count))
    for key,chip in pairs(d.chips) do
        local show=(key=="on")==row.default
        gui.set_enabled(chip.box,show);gui.set_enabled(chip.text,show)
    end
    gui.set_text(d.name,row.name)
    gui.set_scale(d.name,vmath.vector3(NAME_SCALE,NAME_SCALE,1));controls.fit(d.name,L.panel.w-52)
    local effect=widgets.wrap(row.effect,34)
    for i,node in ipairs(d.effect) do gui.set_text(node,effect[i] or "") end
    gui.set_text(d.alt_label,row.alt_label)
    local alt=widgets.wrap(row.alt_effect,56)
    for i,node in ipairs(d.alt) do gui.set_text(node,alt[i] or "") end
end
return M
