-- Bounded broadcast overlay, sampled from the race manager's cinematic clock.
local view=require "game.ui.common.view"
local bridge=require "game.core.session"
local definitions=require "game.core.racers.definitions"
local M={}
function M.enter(self,track,world)
    self.custom_footer,self.no_pop=true,true
    self.opening=view.group(self);self.into=self.opening
    view.box(self,350,148,580,146,{.018,.025,.05,.9})
    view.box(self,62,148,4,146,view.accent)
    view.text(self,86,190,string.upper(world.name),18,view.accent)
    view.text(self,84,149,string.upper(track.name),40)
    self.driver=view.text(self,86,106,"",22,view.white)
    self.into=nil
    self.skip=view.text(self,1185,62,"Skip Intro  /  ENTER / A",20,view.white)
    gui.set_pivot(self.skip,gui.PIVOT_E)
end
function M.update(self)
    local session=bridge.current;local p=session and session.intro
    if not p then return end
    local alpha=math.min(1,p.t/.35)
    gui.set_color(self.opening,vmath.vector4(1,1,1,alpha))
    gui.set_position(self.opening,vmath.vector3(-24*(1-alpha),0,0))
    local id=p.focus
    if id and id~=self.focus_driver then
        self.focus_driver=id
        local entry=session.entries[id]
        local driver,kart=definitions.resolve(entry)
        local prefix=id==1 and "PLAYER  /  " or p.rival==id and "RIVAL  /  " or ""
        gui.set_text(self.driver,prefix..driver.display_name.."   /   P"..entry.grid_slot.."   /   "..(kart.name or kart.display_name or ""))
    elseif not id then
        self.focus_driver=nil;gui.set_text(self.driver,"THE GRID IS SET  /  "..#session.karts.." DRIVERS")
    end
end
return M
