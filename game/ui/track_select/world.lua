-- World stage: a featured world card plus a progress hub (tracks unlocked/completed, trophy tally).
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local campaign=require "game.core.progression.campaign"
local model=require "game.ui.track_select.model"
local rail=require "game.ui.track_select.rail"
local L=require "game.ui.track_select.layout"
local M={}
local function right(node) gui.set_pivot(node,gui.PIVOT_E);return node end
-- Left column (built inside the sliding content group).
function M.build(self,m)
    local world,s=m.world,m.summary
    view.header(self,"01 / SELECT WORLD",string.upper(world.config.name))
    view.text(self,L.col,532,world.tagline or "A NEW SOUND. A NEW CIRCUIT.",21,self.accent)
    for i,line in ipairs(widgets.wrap(world.description or "Find your stage. Own the rhythm.",34)) do
        view.text(self,L.col,498-(i-1)*25,line,20,L.bright)
    end
    widgets.panel(self,L.col,307,L.panel_w,222)
    local x=L.col+18
    view.text(self,x,394,"WORLD PROGRESS",16,view.muted)
    local big=view.text(self,x,354,string.format("%d / %d",s.unlocked,s.total),40)
    view.text(self,x+view.text_width(big)+12,348,"TRACKS UNLOCKED",18,view.muted)
    self.bar=widgets.bar(self,x,316,L.panel_w-36,10,{view.accent[1],view.accent[2],view.accent[3],.3},view.accent)
    view.text(self,x,290,string.format("%d / %d COMPLETED",s.completed,s.total),18,view.white)
    right(view.text(self,x+L.panel_w-36,290,"TROPHIES  "..s.trophy_total,18,s.trophy_total>0 and view.white or view.muted))
    self.shines={}
    local tx=x+14
    for _,t in ipairs(campaign.config.trophies) do
        local n=s.trophies[t.id] or 0
        local icon=icons.trophy(self,tx,257,34,n>0 and t.id or nil)
        if icon.shine then self.shines[#self.shines+1]=icon.shine end
        view.text(self,tx+24,257,"×"..n,22,n>0 and view.white or view.muted)
        tx=tx+112
    end
    local marker,kind=model.world_marker(s)
    if marker then
        local c=kind=="perfect" and icons.colors.gold or view.accent
        widgets.chip(self,x,222,marker,{c[1],c[2],c[3],1})
    else
        view.text(self,x,222,"NEXT UP",16,view.muted)
        view.text(self,x+74,222,string.upper(m.rows[m.suggested].track.name),18,self.accent)
    end
    view.button(self,L.col,158,335,"SELECT WORLD","select_world")
    view.button(self,L.col,92,335,"BACK",model.back_command(require("game.app.state")))
end
-- Right column (built inside the card group).
function M.build_card(self,m)
    local c,world,s=L.card,m.world,m.summary
    local card=widgets.card(self,c.x,c.y,c.w,c.h,world.texture,self.accent);self.card=card
    view.box(self,c.x,c.y-c.h/2+34,c.w,68,{.02,.03,.07,.78})
    view.text(self,c.x-c.w/2+26,c.y-c.h/2+34,string.upper(world.config.name),31,view.white)
    right(view.text(self,c.x+c.w/2-26,c.y-c.h/2+34,string.format("WORLD %02d / %02d",m.world_index,m.world_count),18,view.muted))
    local marker,kind=model.world_marker(s)
    if marker then
        local tone=kind=="perfect" and icons.colors.gold or view.accent
        widgets.chip(self,c.x-c.w/2+18,c.y+c.h/2-24,marker,{tone[1],tone[2],tone[3],1})
    end
    self.chevrons=widgets.chevrons(self,c.x,c.y,c.w/2+46,m.world_count>1,self.accent)
    self.rail=rail.build(self,m,c.x,L.rail_y,L.rail_w,nil)
end
function M.update(self,e,T)
    local s=self.m.summary
    local k=motion.seg(e,.15,.75,motion.outcubic)
    widgets.bar_set(self.bar,s.total>0 and s.unlocked/s.total or 0,s.total>0 and s.completed/s.total or 0,k)
    local a=self.accent
    gui.set_color(self.card.glow,vmath.vector4(a[1],a[2],a[3],.1+.07*motion.pulse(T,.35)))
    rail.update(self.rail,e,T)
    widgets.chevrons_update(self.chevrons,T)
    for i,node in ipairs(self.shines) do gui.set_color(node,vmath.vector4(1,1,1,.2+.4*motion.pulse(T,.45,i*1.3))) end
end
return M
