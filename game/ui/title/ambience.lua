-- A few soft additive quads over the live 3D scene: shafts, dust, distant venue lights and floor curves.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local hud=require "game.ui.title.hud"
local pose=require "game.ui.showcase.pose"
local M={}
local COLORS={hud.cyan,hud.pink,hud.orange}
local BEAMS={{hud.cyan,-22},{hud.pink,18},{hud.cyan,-10},{hud.orange,25},{hud.pink,-28}}
function M.build(self)
    local a={haze={},beams={},dust={},venue={},eq={},arcs={}}
    for i=1,4 do a.haze[i]=glow.node(self,"glow",0,0,1,1,{1,1,1,0},true) end
    for i=1,#BEAMS do
        local n=glow.node(self,"beam",0,0,120,820,{1,1,1,0},true)
        gui.set_pivot(n,gui.PIVOT_S);a.beams[i]=n
    end
    -- Low, distant venue lamps are on the environmental side, away from the hero lettering.
    for i=1,28 do a.venue[i]=glow.node(self,"glow",0,0,10,10,{1,1,1,0},true) end
    for i=1,22 do
        local n=view.box(self,0,0,i%3==0 and 2 or 1.4,i%3==0 and 2 or 1.4,{1,1,1,0})
        gui.set_blend_mode(n,gui.BLEND_ADD);a.dust[i]=n
    end
    for i=1,3 do a.arcs[i]=glow.node(self,"arc",0,0,1,1,{1,1,1,0},true) end
    for i=1,6 do
        local n=view.box(self,0,0,3,4,hud.cyan);gui.set_pivot(n,gui.PIVOT_S);a.eq[i]=n
    end
    self.amb=a
end
function M.update(self,T,fade)
    if require("game.ui.common.calm")() then T=0 end   -- REDUCED MOTION / STAGE FLASHES: still lights, no drifting haze
    if require("game.core.preferences.runtime").get("accessibility.reduced_brightness") then fade=fade*.5 end      -- REDUCED BRIGHT EFFECTS: half the haze, beams and dust
    local f,a=self.f,self.amb
    local cx=f.x0+f.vw*(1+pose.K)/2
    local breath=.9+.1*math.sin(T*.6)
    local haze={{cx-150,460,670,500,hud.pink,.23},{cx+180,440,560,520,hud.cyan,.18},
        {cx,214,860,200,hud.cyan,.2},{640,f.y0+106,f.vw+200,260,{.2,.13,.5},.15}}
    for i,def in ipairs(haze) do
        hud.place(a.haze[i],def[1]+math.sin(T*.1+i)*14,def[2])
        gui.set_size(a.haze[i],vmath.vector3(def[3],def[4],0));hud.tint(a.haze[i],def[5],def[6]*breath*fade)
    end
    for i,def in ipairs(BEAMS) do
        hud.place(a.beams[i],cx+(i-3)*94,468+(i%2)*18)
        gui.set_rotation(a.beams[i],vmath.vector3(0,0,def[2]+math.sin(T*.13+i*2.1)*9))
        hud.tint(a.beams[i],def[1],(.18+.035*math.sin(T*.45+i))*fade)
    end
    for i,n in ipairs(a.venue) do
        hud.place(n,f.x0+f.vw*(.45+motion.hash(i,4)*.55),258+motion.hash(i,5)*65)
        hud.tint(n,COLORS[i%3+1],(.35+.1*math.sin(T*.4+i))*fade)
    end
    local span=f.vh+40
    for i,n in ipairs(a.dust) do
        local rise=(motion.hash(i,2)*span+T*(i%3==0 and 6 or 3))%span
        hud.place(n,f.x0+motion.hash(i,1)*f.vw+math.sin(T*.2+i)*8,f.y0-20+rise)
        hud.tint(n,COLORS[i%3+1],math.sin(rise/span*math.pi)*.4*fade)
    end
    for i,n in ipairs(a.arcs) do
        hud.place(n,640+(i-2)*220,f.y0+76+(i-1)*18)
        gui.set_size(n,vmath.vector3(f.vw*1.25,230+(i-1)*40,0))
        if i==2 then gui.set_rotation(n,vmath.vector3(0,0,180)) end
        hud.tint(n,COLORS[i],(.65+.06*math.sin(T*.3+i))*fade)
    end
    -- Compact meter beside the build label, inside the same right safe margin.
    local label_w=view.text_width(self.build_label)
    for i,n in ipairs(a.eq) do
        local h=8+math.sin(T*1.5+i*.8)^2*(i==3 and 22 or 15)
        gui.set_size(n,vmath.vector3(3,h,0));hud.place(n,self.layout.right-label_w-60+i*7,self.layout.bottom-6)
        hud.tint(n,hud.cyan,.65*fade)
    end
end
return M
