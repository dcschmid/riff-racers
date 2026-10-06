local view=require "game.ui.common.view"
local M={}
function M.enter(self,state)
    view.background(self,.7)
    view.header(self,"ON THE GRID",sys.get_config_string("project.title",""),"Every world has a rhythm. Find your racing line.")
    for i,item in ipairs({{"SOLO","play"},{"CO-OP","coop_lobby"},{"GARAGE","garage"},{"SETTINGS","settings"},{"CREDITS","credits"},{"QUIT","quit"}}) do
        view.button(self,70,460-(i-1)*65,390,item[1],item[2])
    end
    view.text(self,740,180,"RACE THE RHYTHM",38)
    view.text(self,742,135,"DRIFT  /  GROOVE  /  AMPLIFY",20,view.muted)
    view.text(self,790,110,state.settings.fans.." FANS",24,view.accent)
    view.text(self,790,76,require("game.ui.garage.model").profile_line(state.settings),18,view.muted)
    -- Rewards earned but not yet seen in the Garage: a NEW chip beside the GARAGE entry (shape and word, not colour alone).
    local unseen=#require("game.core.progression.rewards").unseen(state.settings)
    if unseen>0 then
        local x,y=70+390-90,460-2*65
        gui.set_pivot(view.box(self,x,y,54,22,view.accent),gui.PIVOT_W)
        local text=view.text(self,x+27,y,"NEW",15,view.ink,true);gui.set_outline(text,vmath.vector4(0,0,0,0))
    end
    view.finish(self,self.device)
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    if name=="confirm" then
        view.send(action.x and view.hit(self,action.x,action.y) or view.command(self))
    elseif name=="back" then view.send("title") end
end
return M
