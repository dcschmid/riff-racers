-- The previewed tier updates in place inside one persistent frame.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local model=require "game.ui.difficulty.model"
local L=require "game.ui.difficulty.layout"
local M={}
function M.build(self,track)
    local p=L.panel
    local cx,cy,top=p.x+p.w/2,p.y+p.h/2,p.y+p.h
    self.into=self.panelg
    skin.panel(self,p.x,cy,p.w,p.h)
    self.into=self.detailg
    local x0=p.x+24
    local d={}
    d.kicker=skin.display(self,x0,top-25,"",16,T.orange)
    d.state=controls.text_right(self,p.x+p.w-24,top-25,"",15,T.pale)
    gui.set_outline(d.state,vmath.vector4(0,0,0,.18))
    d.name=skin.display(self,x0,top-68,"",45,T.white)
    -- A clipped slice preserves the preview's source aspect ratio.
    local clip=view.box(self,cx,top-143,p.w-36,102,{1,1,1,1})
    gui.set_clipping_mode(clip,gui.CLIPPING_MODE_STENCIL);gui.set_clipping_visible(clip,false)
    local image=view.image(self,cx,top-143-((p.w-36)*9/16-102)/2,p.w-36,(p.w-36)*9/16,track.texture)
    gui.set_parent(image,clip,true)
    view.box(self,cx,top-143,p.w-36,102,{.012,.017,.045,.18})
    local ty=top-235
    d.tiles={controls.stat_tile(self,x0+94,ty,188,87,{bar=T.orange}),controls.stat_tile(self,x0+294,ty,188,87,{bar=T.cyan}),
        controls.stat_tile(self,x0+494,ty,188,87,{size=32,bar=T.pale})}
    for _,tile in ipairs(d.tiles) do
        gui.set_outline(tile.value,vmath.vector4(0,0,0,.18));gui.set_outline(tile.caption,vmath.vector4(0,0,0,.18))
        gui.set_position(tile.value,vmath.vector3(tile.x-tile.w/2+16-640,ty+14-360,0))
        gui.set_position(tile.caption,vmath.vector3(tile.x-tile.w/2+16-640,ty-15-360,0))
    end
    view.box(self,cx,L.note_y,p.w-48,55,{.018,.025,.067,.75})
    d.lines={}
    for i=1,2 do d.lines[i]=skin.text(self,x0+10,L.note_y,"",17,T.pale) end
    self.into=nil;self.d=d
end
function M.show(self,index)
    local row,d=self.m.rows[index],self.d
    local tone=L.TONES[row.tone] or L.TONES.standard
    gui.set_text(d.kicker,string.format("TIER %d OF %d%s",row.rank,row.count,row.recommended and "   /   RECOMMENDED" or ""))
    gui.set_text(d.name,row.name)
    gui.set_scale(d.name,vmath.vector3(45/56,45/56,1));controls.fit(d.name,L.panel.w-48)
    local c=tone.label[2];gui.set_color(d.name,vmath.vector4(c[1],c[2],c[3],1))
    controls.stat_set(d.tiles[1],tostring(row.racers),row.note and ("RACERS ("..row.note..")") or "RACERS")
    controls.stat_set(d.tiles[2],row.fans,row.reward_note)
    controls.stat_set(d.tiles[3],row.feel~="" and row.feel or "-","RIVAL SKILL")
    d.fractions={row.racers_frac,row.fans_frac,row.skill}
    local lines=widgets.wrap(row.description,62)
    for i,node in ipairs(d.lines) do
        gui.set_text(node,lines[i] or "")
        gui.set_position(node,vmath.vector3(L.panel.x+34-640,L.note_y+(#lines-1)*10-(i-1)*21-360,0))
    end
    M.label(self)
end
function M.label(self)
    local index=self.shown
    gui.set_text(self.d.state,model.state_label(self.m,index,view.input_kind(self)))
    local c=index==self.m.committed and T.orange or T.pale
    gui.set_color(self.d.state,vmath.vector4(c[1],c[2],c[3],1))
end
function M.bars(self,k)
    for i,tile in ipairs(self.d.tiles) do controls.stat_bar(tile,self.d.fractions[i],k) end
end
return M
