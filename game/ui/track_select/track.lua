-- Track identity, intensity and campaign status share the same setup surfaces.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local rail=require "game.ui.track_select.rail"
local skin=require "game.ui.common.setup.skin"
local T=require("game.ui.common.setup.tokens").neutral
local L=require "game.ui.track_select.layout"
local soundtrack=require "game.content.audio.music"
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local M={}
function M.build(self,m)
    local row,track=m.row,m.row.track
    self.measure=self.measure or require("game.ui.credits.measure").new()
    skin.header(self,string.format("SELECT TRACK   /   %02d OF %02d",m.index,#m.tracks),string.upper(track.name))
    local master=soundtrack.masters[track.music_id]
    skin.display(self,L.col,541,string.upper(master and master.subgenre or m.world.config.name),23,self.ui_theme.accent_text,445)
    -- the saved difficulty by name: the lap count alone did not say which of the five formats it belongs to (UI sprint 2, package 06)
    local tier=require("game.core.race.difficulty").get(require("game.app.state").settings.difficulty)
    self.laps_line=skin.text(self,L.col,513,string.upper(tier.name).."  /  "..tier.lap_count.." LAPS",20,T.white,445)
    skin.panel(self,L.col,382,L.panel_w,212)
    local x=L.col+22
    skin.display(self,x,469,"COURSE INTENSITY",18,T.cyan)
    skin.text(self,x,446,"Corners, jumps and hazards",18,T.pale)
    self.meter=widgets.meter(self,x,395,track.difficulty,5,row.locked and T.muted or T.orange)
    skin.display(self,x+184,415,track.difficulty.." / 5",29,T.white)
    view.box(self,L.col+L.panel_w/2,384,L.panel_w-44,1,{.14,.24,.45,.65})
    -- measured wrap on the 370 unit column, four lines fit above the status panel
    for i,line in ipairs(layout.paragraph(words.lines,track.description,18,L.panel_w-44,4,self.measure)) do
        skin.text(self,x,361-(i-1)*22,line,18,T.pale)
    end
    skin.panel(self,L.col,238,L.panel_w,82)
    if row.locked then icons.lock(self,L.col+44,238,42,T.muted)
    else icons.trophy(self,L.col+44,238,50,row.trophy) end
    local c=row.locked and T.muted or row.status=="completed" and T.cyan or T.orange
    skin.display(self,L.col+84,259,row.label,23,c)
    local lines=row.locked and layout.paragraph(words.lines,row.detail,18,L.panel_w-103,2,self.measure) or {row.detail,row.next_step}
    for i,line in ipairs(lines) do if i<=2 then
        skin.text(self,L.col+84,236-(i-1)*20,line,18,i==1 and T.white or T.muted,L.panel_w-103)
    end end
    skin.button(self,L.col,167,L.panel_w,row.locked and "LOCKED" or "RACE SETUP","start_race",{primary=not row.locked,disabled=row.locked})
    skin.button(self,L.col,105,L.panel_w,"CHANGE WORLD","change_world")
end
function M.build_card(self,m)
    local c,row=L.card,m.row
    self.card=skin.card(self,c,row.track.texture)
    -- Broadcast caption keeps course identity on the photograph while the left column owns controls.
    local P=require "game.ui.championship.presentation"
    P.shade(self,c.x,c.y-c.h/2+53,c.w,108,true)
    skin.text(self,c.x-c.w/2+22,c.y-c.h/2+68,"QUICK RACE / TRACK "..string.format("%02d",m.index),18,T.cyan)
    skin.display(self,c.x-c.w/2+20,c.y-c.h/2+33,string.upper(row.track.name),32,T.white,c.w-155)
    if row.locked then
        widgets.dim_card(self,self.card,{.55,.60,.72},.58)
        icons.lock(self,c.x,c.y+25,85,T.pale)
        skin.display(self,c.x-60,c.y-44,"LOCKED",30,T.white)
        local label=skin.text(self,c.x,c.y-77,row.detail,18,T.pale,c.w-52)
        gui.set_pivot(label,gui.PIVOT_CENTER)
    end
    widgets.chip(self,c.x-c.w/2+20,c.y+c.h/2-27,row.label,row.locked and {.15,.20,.30,1} or row.status=="completed" and T.cyan or T.orange,row.locked and T.pale or T.ink)
    if row.trophy then
        skin.panel(self,c.x+c.w/2-100,c.y-c.h/2+55,84,84)
        icons.trophy(self,c.x+c.w/2-58,c.y-c.h/2+55,66,row.trophy)
    end
    if self.carry.new_id==row.track.id then widgets.chip(self,c.x+c.w/2-75,c.y+c.h/2-27,"NEW",T.orange) end
    self.chevrons=skin.chevrons(self,c,#m.tracks>1)
    self.rail=rail.build(self,m,m.index,self.carry.new_id)
end
function M.update(self,e,Tm)
    widgets.meter_set(self.meter,e)
    rail.update(self.rail,e,Tm,self.prev_index)
end
return M
