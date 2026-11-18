-- World progress is live campaign data; the rail describes tracks in this registered world.
local view=require "game.ui.common.view"
local widgets=require "game.ui.common.widgets"
local icons=require "game.ui.common.icons"
local motion=require "game.ui.common.motion"
local campaign=require "game.core.progression.campaign"
local model=require "game.ui.track_select.model"
local rail=require "game.ui.track_select.rail"
local skin=require "game.ui.common.setup.skin"
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local T=require("game.ui.common.setup.tokens").neutral
local L=require "game.ui.track_select.layout"
local M={}
local function right(node) gui.set_pivot(node,gui.PIVOT_E);return node end
function M.build(self,m)
    local world,s=m.world,m.summary
    self.measure=self.measure or require("game.ui.credits.measure").new()
    skin.header(self,"SELECT WORLD",string.upper(world.config.name))
    skin.display(self,L.col,541,world.tagline or "A NEW SOUND. A NEW CIRCUIT.",23,self.ui_theme.accent_text,430)
    -- measured wrap on the panel width, three lines fit above the progress panel
    for i,line in ipairs(layout.paragraph(words.lines,world.description or "Find your stage. Own the rhythm.",18,L.panel_w,3,self.measure)) do
        skin.text(self,L.col,506-(i-1)*23,line,18,T.pale)
    end
    skin.panel(self,L.col,323,L.panel_w,230)
    local x=L.col+22
    skin.display(self,x,412,"WORLD PROGRESS",19,T.cyan)
    local big=skin.display(self,x,367,string.format("%d / %d",s.unlocked,s.total),42)
    skin.text(self,x+view.text_width(big)+14,362,"TRACKS UNLOCKED",18,T.pale)
    self.bar=widgets.bar(self,x,333,L.panel_w-44,10,{.06,.35,.54,1},T.cyan)
    skin.text(self,x,303,string.format("%d / %d COMPLETED",s.completed,s.total),17)
    right(skin.text(self,L.col+L.panel_w-22,303,"TROPHIES  "..s.trophy_total,18,T.pale))
    local tx=x+12
    for _,t in ipairs(campaign.config.trophies) do
        local n=s.trophies[t.id] or 0
        icons.trophy(self,tx,269,31,n>0 and t.id or nil)
        skin.text(self,tx+24,269,"×"..n,20,n>0 and T.white or T.muted)
        tx=tx+112
    end
    view.box(self,L.col+L.panel_w/2,245,L.panel_w-44,1,{.14,.24,.45,.65})
    local marker,kind=model.world_marker(s)
    if marker then
        skin.display(self,x,227,marker,17,kind=="perfect" and T.gold or T.cyan,L.panel_w-44)
    else
        -- The value starts after the measured label width: a fixed offset made "NEXT UP" and the track name touch (UI sprint 2, A-03).
        local label=skin.text(self,x,227,"NEXT UP",18,T.muted)
        local gap=view.text_width(label)+14
        skin.display(self,x+gap,227,string.upper(m.rows[m.suggested].track.name),19,T.orange,L.panel_w-44-gap)
    end
    skin.button(self,L.col,167,L.panel_w,"SELECT WORLD","select_world",{primary=true})
    skin.button(self,L.col,105,L.panel_w,"BACK",model.back_command(require("game.app.state")))
end
function M.build_card(self,m)
    local c,world,s=L.card,m.world,m.summary
    self.card=skin.card(self,c,world.texture)
    view.box(self,c.x,c.y-c.h/2+30,c.w-8,56,{.012,.017,.045,.92})
    skin.display(self,c.x-c.w/2+22,c.y-c.h/2+30,string.upper(world.config.name),32,T.white,400)
    right(skin.text(self,c.x+c.w/2-22,c.y-c.h/2+30,string.format("WORLD %02d / %02d",m.world_index,m.world_count),18,T.pale))
    local marker,kind=model.world_marker(s)
    local cup=require("game.core.championship.worlds").get(world.id)
    -- Top row of the preview (UI sprint 2, A-01/A-02): a dark strip, like the bottom one, keeps the gold caption readable over the bright
    -- billboard; the marker chip sits at the right end so it can never cover the caption.
    local room=c.w-44
    if marker or cup then view.box(self,c.x,c.y+c.h/2-24,c.w-8,40,{.012,.017,.045,.88}) end
    if marker then
        local left=c.x-c.w/2+18
        local chip=widgets.chip(self,left,c.y+c.h/2-24,marker,kind=="perfect" and T.gold or T.cyan)
        local dx=(c.x+c.w/2-18-chip.w)-left
        for _,node in ipairs({chip.box,chip.text}) do
            local p=gui.get_position(node);p.x=p.x+dx;gui.set_position(node,p)
        end
        room=room-chip.w-14
    end
    self.chevrons=skin.chevrons(self,c,m.world_count>1)
    if cup then
        local profile=require("game.app.state").settings
        local run=profile.championships.active[world.id]
        local record=require("game.core.progression.career").record(profile,world.id)
        local label=next(record.won) and "WORLD CHAMPION TROPHY EARNED" or run and not run.completed and "CHAMPIONSHIP / "..#run.results.." OF 5 COMPLETE" or "WORLD CHAMPIONSHIP / FIVE RACES. ONE TITLE."
        if marker and label:find("FIVE RACES",1,true) then label="WORLD CHAMPIONSHIP" end   -- the long line does not fit next to the chip
        skin.text(self,c.x-c.w/2+22,c.y+c.h/2-24,label,18,T.gold,room)
    end
    self.rail=rail.build(self,m,nil)       -- the five named tiles say what they are; the old caption "TRACKS IN THIS WORLD" has no room under the card any more
end
function M.update(self,e,Tm)
    local s=self.m.summary
    local k=motion.seg(e,.08,.08+T.motion.stats,motion.outcubic)
    widgets.bar_set(self.bar,s.total>0 and s.unlocked/s.total or 0,s.total>0 and s.completed/s.total or 0,k)
    rail.update(self.rail,e,Tm)
end
return M
