-- Calm version of the main menu's live concert atmosphere; stable across the setup flow.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local hud=require "game.ui.title.hud"
local ambience=require "game.ui.main_menu.ambience"
local T=require "game.ui.common.setup.tokens"
local M={}
function M.build(self,paused)
    local a={};self.atmosphere=a
    a.base=view.box(self,640,360,1,1,{T.ink[1],T.ink[2],T.ink[3],paused and .80 or .42})
    ambience.build(self)
    a.band=view.box(self,640,30,1,60,{.007,.011,.03,.90})
    a.eq={}
    for i=1,18 do
        local c=i%3==0 and T.cyan or T.magenta
        a.eq[i]=view.box(self,895+i*17,661,2,12+20*math.sin(i*.75)^2,{c[1],c[2],c[3],.30})
    end
    M.layout(self,frame.get())
end
function M.layout(self,f)
    local a=self.atmosphere
    gui.set_size(a.base,vmath.vector3(f.vw+4,f.vh+4,0))
    gui.set_size(a.band,vmath.vector3(f.vw+4,60,0));hud.place(a.band,640,f.y0+30)
end
function M.update(self,Tm)
    ambience.update(self,Tm,.60)
    for i,n in ipairs(self.atmosphere.eq) do gui.set_size(n,vmath.vector3(2,10+22*math.sin(i*.75+Tm*.55)^2,0)) end
end
return M
