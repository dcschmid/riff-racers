-- One selected value block. No independent hover/focus preview can disagree with Start.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local core=require "game.ui.common.tokens"
local L=require "game.ui.difficulty.layout"
local layout=require "game.ui.common.layout"
local words=require "game.ui.credits.wrap"
local M={}
function M.build(self,track)
    self.measure=self.measure or require("game.ui.credits.measure").new()
    local p=L.detail
    view.box(self,p.x+p.w/2,p.y+p.h/2,p.w,p.h,core.surface.panel)
    local x=p.x+24
    local d={}
    d.name=view.text(self,x,378,"",46,core.text.primary)
    d.stats=view.text(self,x,326,"",30,core.text.primary)
    d.lines={view.text(self,x,277,"",22,core.text.secondary),view.text(self,x,251,"",22,core.text.secondary)}
    d.reward=view.text(self,x,214,"",18,core.action.primary)
    local c=L.preview
    view.image(self,c.x,c.y,c.w,c.h,track.texture)
    controls.fit(view.text(self,c.x-c.w/2,174,string.upper(track.name),18,core.text.secondary),c.w)
    self.d=d
end
function M.show(self,index)
    local row,d=self.m.rows[index],self.d
    gui.set_text(d.name,row.name)
    gui.set_scale(d.name,vmath.vector3(46/56,46/56,1));controls.fit(d.name,L.detail.w-48)
    gui.set_text(d.stats,row.racers.." RACERS  /  "..row.laps.." LAPS")
    gui.set_text(d.reward,"FANS "..row.fans.."   /   "..row.reward_note)
    local lines=layout.paragraph(words.lines,row.description,22,L.detail.w-48,#d.lines,self.measure)
    for i,node in ipairs(d.lines) do gui.set_text(node,lines[i] or "") end
end
return M
