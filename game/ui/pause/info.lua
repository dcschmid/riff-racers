-- "Race on hold" card beside the Pause menu: mode, track, world and laps, difficulty and the assists the race
-- started with. Static text (the model is built once); builds into the current group.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local core=require "game.ui.common.tokens"
local M={x=816,w=420,top=515,bottom=300}
function M.build(self,m)
    local x0,right=M.x+26,M.x+M.w-26
    local cy=(M.top+M.bottom)/2
    view.box(self,M.x+M.w/2,cy,M.w,M.top-M.bottom,core.surface.panel)
    view.box(self,M.x+2,cy,4,M.top-M.bottom,self.accent)
    view.text(self,x0,M.top-27,"RACE ON HOLD",18,self.accent)
    controls.text_right(self,right,M.top-27,m.tour and (m.mode.."  -  "..m.tour) or m.mode,18,view.muted)
    local track=view.text(self,x0,M.top-72,m.track,40)
    controls.fit(track,M.w-52)
    local world=view.text(self,x0,M.top-103,m.world.."  -  "..m.laps.." LAPS",18,view.muted)
    controls.fit(world,M.w-52)
    view.box(self,M.x+M.w/2,M.top-126,M.w-52,2,{self.accent[1],self.accent[2],self.accent[3],.45})
    view.text(self,x0,M.top-157,"DIFFICULTY",18,view.muted)
    local d=controls.text_right(self,right,M.top-157,m.difficulty,22,view.white)
    controls.fit(d,230)
    view.text(self,x0,M.top-191,"ASSISTS",18,view.muted)
    local a=controls.text_right(self,right,M.top-191,m.assists,18,view.muted)
    controls.fit(a,290)
end
return M
