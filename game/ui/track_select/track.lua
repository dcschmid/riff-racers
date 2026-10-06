-- Track stage: the selected track's identity, intensity meter, status panel (locked / unlocked /
-- completed with best finish and trophy), a framed preview and the rail of all tracks in the world.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local rail=require "game.ui.track_select.rail"
local L=require "game.ui.track_select.layout"
local soundtrack=require "game.content.audio.music"
local M={}
local INK={.035,.045,.09,1}
local function tone(self,row)
    if row.locked then return L.slate end
    return row.status=="completed" and view.accent or self.accent
end
-- Left column (built inside the sliding content group).
function M.build(self,m)
    local row=m.row;local track=row.track
    view.header(self,string.format("02 / SELECT TRACK    -    TRACK %02d OF %02d",m.index,#m.tracks),string.upper(track.name))
    local master=soundtrack.masters[track.music_id]
    view.text(self,L.col,534,string.upper(master and master.subgenre or m.world.config.name),22,self.accent)
    view.text(self,L.col,508,track.laps.." LAPS",22,row.locked and L.dim or view.white)
    view.text(self,L.col,474,"TRACK INTENSITY",16,view.muted)
    self.meter=widgets.meter(self,L.col,428,track.difficulty,5,row.locked and L.slate or self.accent)
    view.text(self,L.col+5*34+8,447,track.difficulty.." / 5",20,row.locked and L.dim or view.white)
    for i,line in ipairs(widgets.wrap(track.description,34)) do
        view.text(self,L.col,400-(i-1)*24,line,20,row.locked and L.dim or L.bright)
    end
    -- Status panel: one glance answers "can I race it, what did I earn, what do I do next".
    local c=tone(self,row)
    widgets.panel(self,L.col,256,L.panel_w,100)
    view.box(self,L.col+3,256,6,100,c)
    self.shines={}
    local icon
    if row.locked then icon=icons.lock(self,L.col+48,256,50,L.slate)
    else icon=icons.trophy(self,L.col+48,256,56,row.trophy) end
    if icon.shine then self.shines[1]=icon.shine end
    view.text(self,L.col+90,286,row.label,22,c)
    local lines=row.locked and widgets.wrap(row.detail,32) or {row.detail}
    for _,l in ipairs(row.locked and {} or widgets.wrap(row.next_step,32)) do lines[#lines+1]=l end
    for i,l in ipairs(lines) do
        view.text(self,L.col+90,262-(i-1)*21,l,16,(row.locked or i>1) and (row.locked and L.bright or L.dim) or view.white)
    end
    self.panel_icon=icon
    if row.locked then view.button(self,L.col,158,335,"LOCKED","start_race",{disabled=true})
    else view.button(self,L.col,158,335,"RACE SETUP","start_race") end
    view.button(self,L.col,92,335,"CHANGE WORLD","change_world")
end
-- Right column (built inside the card group).
function M.build_card(self,m)
    local c,row=L.card,m.row
    local card=widgets.card(self,c.x,c.y,c.w,c.h,row.track.texture,self.accent);self.card=card
    if row.locked then
        widgets.dim_card(self,card,{.4,.45,.58},.6)
        icons.lock(self,c.x,c.y+16,110,L.slate)
        view.text(self,c.x,c.y-62,"LOCKED",30,view.white,true)
        view.text(self,c.x,c.y-92,row.detail,18,L.bright,true)
    end
    local t=tone(self,row)
    widgets.chip(self,c.x-c.w/2+18,c.y+c.h/2-24,row.label,row.locked and {.16,.2,.3,1} or {t[1],t[2],t[3],1},row.locked and view.white or INK)
    if row.trophy then
        view.box(self,c.x+c.w/2-62,c.y-c.h/2+62,92,92,{.02,.03,.07,.68})
        local icon=icons.trophy(self,c.x+c.w/2-62,c.y-c.h/2+62,70,row.trophy)
        if icon.shine then self.shines[#self.shines+1]=icon.shine end
    end
    if self.carry.new_id==row.track.id then widgets.chip(self,c.x+c.w/2-76,c.y+c.h/2-24,"NEW",{self.accent[1],self.accent[2],self.accent[3],1}) end
    self.chevrons=widgets.chevrons(self,c.x,c.y,c.w/2+46,#m.tracks>1,self.accent)
    self.rail=rail.build(self,m,c.x,L.rail_y,L.rail_w,m.index,self.carry.new_id)
end
function M.update(self,e,T)
    widgets.meter_set(self.meter,e)
    local a=self.accent
    gui.set_color(self.card.glow,vmath.vector4(a[1],a[2],a[3],.1+.07*motion.pulse(T,.35)))
    rail.update(self.rail,e,T,self.prev_index)
    widgets.chevrons_update(self.chevrons,T)
    for i,node in ipairs(self.shines) do gui.set_color(node,vmath.vector4(1,1,1,.2+.4*motion.pulse(T,.45,i*1.3))) end
end
return M
