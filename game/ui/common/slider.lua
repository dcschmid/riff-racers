-- Stepped equalizer-bar slider (ten ascending bars) with "<" ">" end markers and a percentage. It is the Riff Racers
-- take on a volume slider: the bars are the waveform motif, and every change is visible and legible:
--   up / down   the bar that changed flashes white and pops, the percentage pops, the pressed-side chevron nudges;
--   at a limit  the chevron on that side dims, a MIN / MAX tag appears and a blocked press shakes the meter.
-- Pure presentation: the screen owns the value and calls set / blocked; update derives every frame from the clock.
local view=require "game.ui.common.view"
local motion=require "game.ui.common.motion"
local transition=require "game.ui.common.transition"
local model=require "game.ui.settings.model"
local M={N=model.STEPS}
local UNLIT,WHITE={.16,.2,.32,1},{1,1,1,1}
local function vec(x,y) return vmath.vector3(x-640,y-360,0) end
local function mix(a,b,k) return vmath.vector4(a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k,a[3]+(b[3]-a[3])*k,(a[4] or 1)+((b[4] or 1)-(a[4] or 1))*k) end
-- o: y (row centre), lx / rx (chevron centres), bx (first bar centre), pitch (bar spacing), px (percentage right edge)
function M.new(self,o)
    local s={o=o,value=0,level=0,pop_at=-10,nudge_at=-10,nudge_dir=0,shake_at=-10,bars={},base=26/22}
    s.left=view.text(self,o.lx,o.y,"<",26,view.muted,true)
    s.right=view.text(self,o.rx,o.y,">",26,view.muted,true)
    for i=1,M.N do
        local h=10+(i-1)*3.2
        s.bars[i]={h=h,node=view.box(self,o.bx+(i-1)*o.pitch,o.y-19+h/2,11,h,UNLIT)}
    end
    s.pct=view.text(self,o.px,o.y+4,"",26,view.white);gui.set_pivot(s.pct,gui.PIVOT_E)
    s.tag=view.text(self,o.px,o.y-19,"",18,self.accent);gui.set_pivot(s.tag,gui.PIVOT_E)
    return s
end
-- dir (+1 / -1) marks a change worth animating; nil just shows the value.
function M.set(s,value,T,dir)
    local previous=s.level
    s.value,s.level=value,model.level(value)
    gui.set_text(s.pct,string.format("%d%%",model.percent(value)))
    gui.set_text(s.tag,value>=1 and "MAX" or value<=0 and "MIN" or "")
    if dir then s.flash={index=dir>0 and s.level or previous,at=T};s.pop_at,s.nudge_at,s.nudge_dir=T,T,dir end
end
-- A press that a limit refused.
function M.blocked(s,T) s.shake_at=T;s.nudge_dir=0 end
-- focus: the row's focus easing 0..1.
function M.update(s,T,focus,accent)
    local o=s.o
    local shake=transition.shake(T-s.shake_at,6)
    local still=require("game.ui.common.calm").flashes()       -- REDUCED STAGE FLASHES: no breathing, no white flash on a changed bar
    for i,b in ipairs(s.bars) do
        local c=UNLIT
        if i<=s.level then
            local k=(.7+.3*focus)*(focus>.5 and not still and 1+.06*math.sin(T*5+i) or 1)
            c={accent[1]*k,accent[2]*k,accent[3]*k,1}
        end
        local h,f=b.h,s.flash
        local color
        if f and f.index==i then
            local k=motion.seg(T-f.at,0,.28,motion.outcubic)
            color=still and mix(c,c,1) or mix(WHITE,c,k);h=h*(1+motion.travel(.18)*(1-k))
        else color=vmath.vector4(c[1],c[2],c[3],c[4] or 1) end
        gui.set_color(b.node,color)
        gui.set_size(b.node,vmath.vector3(11,h,0))
        gui.set_position(b.node,vec(o.bx+(i-1)*o.pitch+shake,o.y-19+h/2))
    end
    local nudge=6*(1-motion.seg(T-s.nudge_at,0,.18,motion.outcubic))
    gui.set_position(s.left,vec(o.lx-(s.nudge_dir<0 and nudge or 0)+shake,o.y))
    gui.set_position(s.right,vec(o.rx+(s.nudge_dir>0 and nudge or 0)+shake,o.y))
    local muted=view.muted
    for _,side in ipairs({{s.left,s.value<=0},{s.right,s.value>=1}}) do
        local c=mix(muted,accent,focus)
        gui.set_color(side[1],vmath.vector4(c.x,c.y,c.z,side[2] and .25 or .5+.5*focus))
    end
    local pop=1+.18*(1-motion.seg(T-s.pop_at,0,.25,motion.outcubic))
    gui.set_scale(s.pct,vmath.vector3(s.base*pop,s.base*pop,1))
end
return M
