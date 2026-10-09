-- Selected and equipped are separate: browsing rewrites this card, never the profile.
local view=require "game.ui.common.view"
local skin=require "game.ui.common.setup.skin"
local widgets=require "game.ui.common.widgets"
local controls=require "game.ui.common.controls"
local L=require "game.ui.garage.layout"
local T=require "game.ui.common.setup.tokens"
local M={}
local D=L.detail
local X,W=D.x+20,D.w-40
function M.build_panel(self)
    skin.panel(self,D.x,(D.top+D.bottom)/2,D.w,D.top-D.bottom)
    view.box(self,D.x+2,(D.top+D.bottom)/2,3,D.top-D.bottom,T.cyan)
end
function M.build(self)
    local d={}
    d.kind=L.chip(self,X,594);d.state=L.chip(self,X,569)
    d.name=skin.text(self,X,541,"",23,T.white,W)
    d.blurb=L.wrapped(self,X,524,"",14,T.pale,W)
    view.box(self,X+W/2,482,W,1,{.08,.36,.52,.6})
    skin.text(self,X,466,"WHAT IT DOES",12,T.cyan)
    d.effect=L.wrapped(self,X,453,"",13,T.muted,W)
    d.req_label=skin.text(self,X,414,"",12,T.cyan)
    d.req=L.wrapped(self,X,401,"",14,T.white,W)
    d.bar=widgets.bar(self,X,360,W,5,{.16,.24,.4,1},T.cyan)
    d.progress=skin.text(self,X,343,"",12,T.pale,W)
    self.det=d
end
function M.show(self,row,is_new)
    local d=self.det
    L.chip_set(d.kind,row.kind_label.." / "..row.rarity,{.09,.14,.25,1},T.pale)
    local status=row.equipped and "EQUIPPED" or row.state=="locked" and "LOCKED / PREVIEW" or "UNLOCKED / PREVIEW"
    if is_new then status="NEW / "..status end
    L.chip_set(d.state,status,row.equipped and T.cyan or {.12,.17,.28,1},row.equipped and T.ink or T.white)
    gui.set_text(d.name,row.name);gui.set_scale(d.name,vmath.vector3(23/22,23/22,1));controls.fit(d.name,W)
    gui.set_text(d.blurb,row.blurb or "");gui.set_text(d.effect,row.effect or "")
    gui.set_text(d.req_label,row.default and "AVAILABILITY" or row.state=="locked" and "UNLOCK REQUIREMENT" or "EARNED BY")
    local parts={};for i,r in ipairs(row.requirements) do parts[i]=r.text end
    gui.set_text(d.req,table.concat(parts," and "))
    local p=row.progress;d.fraction=p and p.fraction
    for _,n in ipairs({d.bar.track,d.bar.soft,d.bar.fill}) do gui.set_enabled(n,d.fraction~=nil) end
    gui.set_text(d.progress,p and p.text or "")
end
function M.bars(self,k)
    if self.det.fraction then widgets.bar_set(self.det.bar,self.det.fraction,self.det.fraction,k) end
end
function M.action(self,button,row)
    button.disabled=row.state=="locked" or row.compatible==false
    button.text=button.disabled and (row.compatible==false and "INCOMPATIBLE" or "LOCKED") or row.equipped and "EQUIPPED" or "EQUIP"
    button.command=button.disabled and "locked" or row.equipped and "noop" or "equip"
    button.selected=row.equipped;gui.set_text(button.label,button.text)
end
return M
