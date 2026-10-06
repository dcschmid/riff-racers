-- Title ambience: stage haze, slow light shafts, dust and a small equalizer. Every value is a pure
-- function of time and sits over the 3D stage, so nothing needs timers and the GPU cost is a few
-- dozen alpha/additive quads. `fade` (1 -> 0) lets the title fold the ambience away when leaving.
local view=require "game.ui.common.view"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local M={}
local EQ_N,DUST_N,STAGE_X=16,26,.66
local sin,exp,floor=math.sin,math.exp,math.floor
local function place(node,x,y) gui.set_position(node,vmath.vector3(x-640,y-360,0)) end
local function tint(node,c,a) gui.set_color(node,vmath.vector4(c[1],c[2],c[3],a)) end
local WARM,VIOLET,CYAN={1,.5,.2},{.5,.4,1},{.49,.85,1}
local BEAMS={{VIOLET,-20},{CYAN,0},{WARM,20}}
-- Canvas x of the 3D stage centre (the showcase pose puts it at 66 % of the window width).
function M.stage_x(f) return f.x0+f.vw*STAGE_X end
function M.build(self)
    local a={lines={},haze={},beams={},dust={},eq={}}
    for i=1,6 do
        local line=view.box(self,0,390,2,850,{.22,.32,.5,.08});gui.set_rotation(line,vmath.vector3(0,0,-23));a.lines[i]=line
    end
    a.haze[1]=glow.node(self,"glow",0,0,760,440,{1,1,1,0},true)
    a.haze[2]=glow.node(self,"glow",0,0,640,420,{1,1,1,0},true)
    a.haze[3]=glow.node(self,"glow",0,0,1000,230,{1,1,1,0},true)
    for i=1,#BEAMS do
        local beam=glow.node(self,"beam",0,0,170,560,{1,1,1,0},true);gui.set_pivot(beam,gui.PIVOT_S);a.beams[i]=beam
    end
    for i=1,DUST_N do
        local mote=view.box(self,0,0,i%3==0 and 3 or 2,i%3==0 and 3 or 2,{1,1,1,0});gui.set_blend_mode(mote,gui.BLEND_ADD);a.dust[i]=mote
    end
    for i=1,EQ_N do
        local bar=view.box(self,0,0,6,4,CYAN);gui.set_pivot(bar,gui.PIVOT_S);a.eq[i]=bar
    end
    self.amb=a
end
function M.update(self,T,fade)
    local f,a=self.f,self.amb
    local cx=M.stage_x(f)
    local breath=.85+.15*sin(T*.7)
    place(a.haze[1],cx-230+sin(T*.11)*24,350);tint(a.haze[1],WARM,.14*breath*fade)
    place(a.haze[2],cx+240+sin(T*.09+1)*24,400);tint(a.haze[2],VIOLET,.12*(1.1-breath+.85)*.5*fade)
    place(a.haze[3],cx,214);tint(a.haze[3],CYAN,.13*breath*fade)
    for i,def in ipairs(BEAMS) do
        local beam=a.beams[i]
        place(beam,cx+(i-2)*150,462)
        gui.set_rotation(beam,vmath.vector3(0,0,def[2]+sin(T*.19+i*2.1)*8))
        tint(beam,def[1],(.14+.06*sin(T*.5+i))*fade)
    end
    for i,line in ipairs(a.lines) do
        place(line,f.x1-30-(i-1)*70+sin(T*.2+i*1.3)*12,390);tint(line,{.22,.32,.5},(.07+.03*sin(T*.4+i))*fade)
    end
    -- Dust: two parallax layers rising and swaying; alpha rides a sine of the rise so wrapping is invisible.
    local span=f.vh+40
    for i,mote in ipairs(a.dust) do
        local layer=i%3==0 and 11 or 6
        local rise=(motion.hash(i,2)*span+T*layer)%span
        local x=f.x0+motion.hash(i,1)*f.vw+sin(T*.3+i)*12
        place(mote,x,f.y0-20+rise)
        tint(mote,i%4==0 and CYAN or {1,.85,.65},sin(rise/span*math.pi)*(.22+.2*motion.pulse(T,.25+.03*i,i))*fade)
    end
    -- Equalizer: idle shimmer plus an occasional pulse wave sweeping left to right.
    local period=3.4
    local phase=(T%period)/period
    local wave=phase<.5 and phase/.5*1.4-.2 or nil
    local seed=floor(T/period)
    local base_x,right=f.x1-44,f.y0+40
    for i,bar in ipairs(a.eq) do
        local p=(i-1)/(EQ_N-1)
        local h=4+3*sin(T*2+i*.8)^2
        if wave then h=h+38*exp(-((p-wave)*6)^2)*(.6+.4*motion.hash(i,seed)) end
        gui.set_size(bar,vmath.vector3(6,h,0));place(bar,base_x-(EQ_N-i)*14,right)
        tint(bar,CYAN,.36*fade)
    end
end
return M
