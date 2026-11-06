local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local controls=require "game.ui.common.controls"
local glow=require "game.ui.common.glow"
local M={}
function M.build(self,m)
    view.box(self,744,358,1,366,{.15,.88,1,.7});view.box(self,1220,358,1,366,{.15,.88,1,.7})
    view.box(self,982,541,476,1,{.15,.88,1,.7})
    self.hero_light=glow.node(self,"glow",1050,404,440,480,{.09,.43,1,.22},true)
    self.preview_wipe=view.box(self,1050,405,338,292,{.018,.025,.061,0})
    self.hero_number=P.display(self,767,465,"01",94,{.17,.28,.45},155)
    P.shade(self,982,253,476,172,true)
    P.text(self,766,524,"YOUR HEADLINER",14,P.cyan)
    self.hero_name=P.display(self,764,298,"",34,P.white,240)
    self.hero_title=P.text(self,766,264,"",20,P.gold)
    self.hero_genre=P.text(self,766,239,"",14,P.muted)
    self.model_notice=P.text(self,766,494,"",14,P.gold,430)
    self.hero_bio={}
    for i=1,3 do self.hero_bio[i]=P.text(self,766,218-(i-1)*17,"",14,P.muted) end
end
function M.show(self,m)
    local d=m.drivers[m.driver_index];local bio=require("game.content.driver_bios")[d.id]
    if self.hero_driver==d.id then return end
    self.hero_swap=self.hero_driver and (self.time or 0) or nil
    self.hero_driver=d.id
    self.has_model=require("game.ui.presentation.catalog")[d.id]~=nil
    gui.set_text(self.model_notice,self.has_model and "LIVE 3D" or "APPROVED 3D MODEL REQUIRED")
    local c=d.color or P.cyan;gui.set_color(self.hero_light,vmath.vector4(c[1],c[2],c[3],.28))
    gui.set_text(self.hero_number,string.format("%02d",d.number))
    gui.set_text(self.hero_name,d.name);gui.set_scale(self.hero_name,vmath.vector3(34/56,34/56,1));controls.fit(self.hero_name,240)
    gui.set_text(self.hero_title,bio.title)
    local entry=require("game.core.racers.roster").resolve(12,{{driver_id=d.id}})[1]
    local kart=require("game.content.racers").karts[entry.kart]
    gui.set_text(self.hero_genre,bio.genre.." / "..kart.display_name);controls.fit(self.hero_genre,428)
    local lines=require("game.ui.common.widgets").wrap(bio.bio,58)
    for i,node in ipairs(self.hero_bio) do gui.set_text(node,lines[i] or "");controls.fit(node,428) end
end
function M.update(self)
    local reduced=require("game.core.preferences.runtime").get("accessibility.reduced_flashing")
    local t=self.hero_swap and ((self.time or 0)-self.hero_swap) or 1
    local alpha=not reduced and math.max(0,1-math.abs(t-.08)/.10)*.85 or 0
    gui.set_color(self.preview_wipe,vmath.vector4(.018,.025,.061,alpha))
end
return M
