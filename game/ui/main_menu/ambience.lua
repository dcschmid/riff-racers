-- Controlled light over the live stage, with upper skyline accents and graphic racing curves.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local hud=require "game.ui.title.hud"
local M={}
local COLORS={hud.cyan,hud.pink,hud.orange}
local BEAMS={{1,-22},{2,21},{1,-9},{3,27},{2,-26}}
function M.build(self)
    self.amb={haze={},beams={},dust={},arcs={}}
    local a=self.amb
    for i=1,3 do a.haze[i]=glow.node(self,"glow",0,0,1,1,{1,1,1,0},true) end
    for i=1,#BEAMS do
        local n=glow.node(self,"beam",0,0,105,580,{1,1,1,0},true)
        gui.set_pivot(n,gui.PIVOT_S);a.beams[i]=n
    end
    for i=1,16 do
        local n=view.box(self,0,0,1.4,1.4,{1,1,1,0});gui.set_blend_mode(n,gui.BLEND_ADD);a.dust[i]=n
    end
    for i=1,3 do a.arcs[i]=glow.node(self,"arc",0,0,1,1,{1,1,1,0},true) end
end
function M.update(self,T,fade)
    if require("game.ui.common.calm")() then T=0 end   -- REDUCED MOTION / STAGE FLASHES: still lights, no drifting haze
    local f,a=self.f,self.amb
    local colors=self.ui_theme and self.ui_theme.colors or COLORS
    fade=fade*(self.ui_theme and self.ui_theme.ambience or 1)
    if require("game.core.preferences.runtime").get("accessibility.reduced_brightness") then fade=fade*.5 end      -- REDUCED BRIGHT EFFECTS: half the haze, beams and dust (Credits alone had this)
    local cx=f.x0+f.vw*.73
    local haze={{cx-130,492,610,450,colors[2],.18},{cx+150,405,530,420,colors[1],.15},
        {cx,220,760,165,self.ui_theme and colors[3] or {.3,.14,.65},.20}}
    for i,d in ipairs(haze) do
        hud.place(a.haze[i],d[1]+math.sin(T*.1+i)*10,d[2]);gui.set_size(a.haze[i],vmath.vector3(d[3],d[4],0))
        hud.tint(a.haze[i],d[5],d[6]*(.94+.06*math.sin(T*.5))*fade)
    end
    for i,d in ipairs(BEAMS) do
        hud.place(a.beams[i],cx+(i-3)*83,496+(i%2)*12)
        gui.set_rotation(a.beams[i],vmath.vector3(0,0,d[2]+math.sin(T*.13+i*2.1)*8))
        hud.tint(a.beams[i],colors[d[1]],(.23+.025*math.sin(T*.4+i))*fade)
    end
    for i,n in ipairs(a.dust) do
        local span=f.vh+30;local rise=(motion.hash(i,2)*span+T*3)%span
        hud.place(n,f.x0+f.vw*(.43+.57*motion.hash(i,1))+math.sin(T*.17+i)*6,f.y0-15+rise)
        hud.tint(n,colors[i%3+1],math.sin(rise/span*math.pi)*.3*fade)
    end
    for i,n in ipairs(a.arcs) do
        hud.place(n,640+(i-2)*150,f.y0+62+(i-1)*48)
        gui.set_size(n,vmath.vector3(f.vw*1.25,190+(i-1)*30,0))
        if i==2 then gui.set_rotation(n,vmath.vector3(0,0,180)) end
        hud.tint(n,colors[i],(.42+.04*math.sin(T*.28+i))*fade)
    end
end
return M
