-- Detail panel for the previewed tier: a static frame (self.panelg) plus content nodes (self.detailg) that the
-- screen slides/fades whenever the previewed tier changes. Content is rewritten in place, never rebuilt.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local model=require "game.ui.difficulty.model"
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
    d.chip=widgets.chip(self,x0+112,top-30,"RECOMMENDED",{a[1],a[2],a[3],1})
    d.state=controls.text_right(self,p.x+p.w-24,top-30,"",16,view.muted)
    d.name=view.text(self,x0,top-84,"",54)
    local ty=top-178
    d.tiles={controls.stat_tile(self,x0+94,ty,188,100),controls.stat_tile(self,x0+294,ty,188,100,{bar=view.accent}),
        controls.stat_tile(self,x0+494,ty,188,100,{size=32,bar=L.bright})}
    -- Challenge note: an inset strip so one- and two-line descriptions both sit centred in it.
    view.box(self,cx,L.note_y,p.w-52,58,{.08,.1,.17,.9})
    d.lines={}
    for i=1,2 do d.lines[i]=view.text(self,x0+14,L.note_y,"",20,L.bright) end
    self.into=nil
    self.d=d
end
-- Writes tier `index` into the panel.
function M.show(self,index)
    local row=self.m.rows[index]
    local d=self.d
    local tone=L.TONES[row.tone] or L.TONES.standard
    gui.set_text(d.kicker,string.format("TIER %d OF %d",row.rank,row.count))
    gui.set_enabled(d.chip.box,row.recommended);gui.set_enabled(d.chip.text,row.recommended)
    gui.set_text(d.name,row.name)
    gui.set_scale(d.name,vmath.vector3(NAME_SCALE,NAME_SCALE,1));controls.fit(d.name,L.panel.w-52)
    local c=tone.label[2]
    gui.set_color(d.name,vmath.vector4(c[1],c[2],c[3],1))
    controls.stat_set(d.tiles[1],tostring(row.racers),row.note and ("RACERS  ("..row.note..")") or "RACERS")
    controls.stat_set(d.tiles[2],row.fans,row.reward_note)
    controls.stat_set(d.tiles[3],row.feel~="" and row.feel or "-","RIVAL SKILL")
    d.fractions={row.racers_frac,row.fans_frac,row.skill}
    local lines=widgets.wrap(row.description,50)
    for i,node in ipairs(d.lines) do
        gui.set_text(node,lines[i] or "")
        gui.set_position(node,vmath.vector3(L.panel.x+40-640,L.note_y+(#lines-1)*12-(i-1)*24-360,0))
    end
    M.label(self)
end
-- "SELECTED" for the committed tier, otherwise the device-aware hint.
function M.label(self)
    local index=self.shown
    local on=index==self.m.committed
    gui.set_text(self.d.state,model.state_label(self.m,index,view.input_kind(self)))
    local a=self.accent
    gui.set_color(self.d.state,on and vmath.vector4(a[1],a[2],a[3],1) or vmath.vector4(view.muted[1],view.muted[2],view.muted[3],1))
end
-- Grows the thin bars (k 0..1) after a change.
function M.bars(self,k)
    for i,tile in ipairs(self.d.tiles) do controls.stat_bar(tile,self.d.fractions[i],k) end
end
return M
