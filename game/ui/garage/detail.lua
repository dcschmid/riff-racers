-- Detail card for the highlighted row: type chip, state chip (with a big lock / check / diamond icon), NEW chip, name, what it
-- is, what equipping does, the unlock requirement (or how it was earned) with a progress bar, and the real challenge list when
-- the requirement is a set of challenges. Built once; show() rewrites the nodes in place, so moving the highlight never
-- rebuilds the screen. The EQUIP button is a normal button owned by screen.lua (see M.action).
local view=require "game.ui.common.view"
local icons=require "game.ui.common.icons"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local chrome=require "game.ui.common.chrome"
local L=require "game.ui.garage.layout"
local M={}
local D=L.detail
local X0,W=D.x+18,D.w-36
local MAX_ITEMS=6
local NAME_SCALE=30/22
local FILL={equipped=nil,unlocked={.9,.93,1,1},locked={.34,.39,.52,1},complete=nil,progress={.34,.39,.52,1}}
local WORD={equipped="EQUIPPED",unlocked="UNLOCKED",locked="LOCKED",complete="COMPLETE",progress="IN PROGRESS"}
local function icon_group(self,build)
    local g=view.group(self);gui.set_parent(g,self.into,false)
    local previous=self.into;self.into=g;build();self.into=previous
    return g
end
function M.build_panel(self)
    view.box(self,D.x+D.w/2,(D.top+D.bottom)/2,D.w,D.top-D.bottom,{.05,.065,.11,.94})
    view.box(self,D.x+2,(D.top+D.bottom)/2,4,D.top-D.bottom,self.accent)
end
-- Built into the content layer (self.into), which slides and fades on every highlight change.
function M.build(self)
    local a=self.accent
    local d={}
    d.kind=L.chip(self,X0,D.top-28);d.state=L.chip(self,X0,D.top-28);d.new=L.chip(self,X0,D.top-28)
    local ix,iy=D.x+D.w-26,D.top-30
    d.icons={lock=icon_group(self,function() icons.lock(self,ix,iy,30,L.slate) end),
        check=icon_group(self,function() icons.check(self,ix,iy,34,a) end),
        diamond=icon_group(self,function() icons.diamond(self,ix,iy,26,view.white) end)}
    d.name=view.text(self,X0,D.top-62,"",30)
    -- The reward's own color, in the room the name leaves free at the right (kart colors and trails only).
    d.swatch={border=view.box(self,D.x+D.w-32,D.top-62,30,30,{.9,.93,1,.9}),fill=view.box(self,D.x+D.w-32,D.top-62,24,24,{1,1,1,1})}
    d.blurb=L.wrapped(self,X0,D.top-80,"",17,{.86,.88,.95,1},W)
    d.effect_label=view.text(self,X0,D.top-138,"",13,a)
    d.effect=L.wrapped(self,X0,D.top-148,"",16,view.muted,W)
    d.req_label=view.text(self,X0,D.top-204,"",13,a)
    d.req=L.wrapped(self,X0,D.top-214,"",17,view.white,W)
    d.bar=widgets.bar(self,X0,D.top-268,W,8,{.2,.32,.5,1},a)
    d.progress=view.text(self,X0,D.top-286,"",15,view.muted)
    d.items={}
    for i=1,MAX_ITEMS do
        local y=D.top-310-(i-1)*19
        d.items[i]={dot=view.text(self,X0+6,y,"",14,view.white,true),text=view.text(self,X0+22,y,"",15,view.white),
            tier=controls.text_right(self,X0+W,y,"",13,view.muted)}
    end
    self.det=d
    return d
end
local function req_label(row)
    if row.kind=="challenges" then return "CHALLENGES" end
    if row.default then return "AVAILABILITY" end
    return row.state=="locked" and "UNLOCK REQUIREMENT" or "EARNED BY"
end
local function req_text(row)
    if row.kind=="challenges" then return "Finish each one on any difficulty." end
    local texts={}
    for i,req in ipairs(row.requirements) do texts[i]=req.text end
    return table.concat(texts,"  and  ")
end
-- is_new: the row still carries its NEW flag this visit.
function M.show(self,row,is_new)
    local d,a=self.det,self.accent
    local kind_w=L.chip_set(d.kind,row.kind_label..(row.default and "  -  DEFAULT" or ""),{.2,.26,.4,1},view.white)
    local fill=FILL[row.state] or a
    local state_w=L.chip_set(d.state,WORD[row.state] or "",fill,row.state=="locked" and view.white or L.ink,X0+kind_w+8)
    gui.set_enabled(d.new.box,is_new and true or false);gui.set_enabled(d.new.text,is_new and true or false)
    if is_new then L.chip_set(d.new,"NEW",L.gold,L.ink,X0+kind_w+8+state_w+8) end
    local mark=row.state=="locked" and "lock" or (row.state=="equipped" or row.state=="complete") and "check" or "diamond"
    for id,group in pairs(d.icons) do gui.set_enabled(group,id==mark) end
    gui.set_text(d.name,row.name);gui.set_scale(d.name,vmath.vector3(NAME_SCALE,NAME_SCALE,1));controls.fit(d.name,W-44)
    gui.set_enabled(d.swatch.border,row.color~=nil);gui.set_enabled(d.swatch.fill,row.color~=nil)
    if row.color then gui.set_color(d.swatch.fill,vmath.vector4(row.color[1],row.color[2],row.color[3],1)) end
    gui.set_text(d.blurb,row.blurb or "")
    gui.set_text(d.effect_label,row.kind=="challenges" and "REWARDS" or row.default and "WHAT IT DOES" or "WHERE IT'S USED");gui.set_text(d.effect,row.effect or "")
    gui.set_text(d.req_label,req_label(row));gui.set_text(d.req,req_text(row))
    local p=row.progress
    local fraction=p and p.fraction
    gui.set_enabled(d.progress,p~=nil);gui.set_text(d.progress,p and p.text or "")
    d.fraction=fraction or 0
    for _,node in ipairs({d.bar.track,d.bar.soft,d.bar.fill}) do gui.set_enabled(node,fraction~=nil) end
    local items
    for _,req in ipairs(row.requirements) do if req.items then items=req.items end end
    for i,slot in ipairs(d.items) do
        local item=items and items[i]
        for _,node in pairs(slot) do gui.set_enabled(node,item~=nil) end
        if item then
            gui.set_text(slot.dot,item.met and "●" or "○");gui.set_color(slot.dot,item.met and L.color(a) or L.color(L.dim))
            gui.set_text(slot.text,item.text);gui.set_color(slot.text,item.met and L.color(view.white) or L.color(view.muted))
            gui.set_text(slot.tier,item.tier or "")
        end
    end
end
-- k: 0..1 ease of the progress bar after a change.
function M.bars(self,k)
    local d=self.det
    if d.fraction then widgets.bar_set(d.bar,d.fraction,d.fraction,k) end
end
-- The EQUIP button reflects the row: EQUIP (primary), EQUIPPED (accent, no action) or a dimmed LOCKED / VIEW ONLY.
function M.action(self,button,row)
    local a=self.accent
    if row.kind=="challenges" then button.text,button.disabled,button.palette,button.command="VIEW ONLY",true,nil,"noop"
    elseif row.state=="locked" then button.text,button.disabled,button.palette,button.command="LOCKED",true,nil,"locked"
    elseif row.equipped then button.text,button.disabled,button.palette,button.command="EQUIPPED",nil,L.palette("equipped",a),"noop"
    else button.text,button.disabled,button.palette,button.command="EQUIP",nil,chrome.primary(a),"equip" end
    gui.set_text(button.label,button.text)
end
return M
