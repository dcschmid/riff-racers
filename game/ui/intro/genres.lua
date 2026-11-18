-- Genre "hits" for the intro: accent colour, waveform character and label motion per genre.
-- Pure functions of time (no gui), so each genre can be tested and tuned independently.
local motion=require "game.ui.common.motion"
local M={cyan={.49,.85,1}}
local hash,floor,sin,abs=motion.hash,math.floor,math.sin,math.abs
-- bar(p,i,T): normalised height 0..1 and vertical offset (fraction of height) for bar i at
-- position p (-1..1) and absolute time T. shake(T,hit): horizontal jolt while the hit rings.
M.list={
    {name="METAL",color={1,.55,.2},decay=8,
        enter={dx=-150,dy=0,scale=1.25,dur=.16,ease=motion.outcubic},leave={dx=90,dy=0},
        bar=function(_,i,T) return abs(sin(i*.9+T*14))^.55*(.5+.5*hash(i,floor(T*16))),0 end,
        shake=function(T,hit) return (hash(floor(T*30),7)-.5)*14*hit end},
    {name="SYNTH",color={.5,.45,1},decay=3,
        enter={dx=0,dy=-28,scale=.88,dur=.3,ease=motion.outcubic},leave={dx=0,dy=26},
        bar=function(p,i,T) return (.5+.5*sin(p*7-T*3.2))*(.62+.38*sin(i*.35+T*1.3)),0 end,
        shake=function(T) return sin(T*.9)*16 end},
    {name="PUNK",color={1,.3,.55},decay=11,
        enter={dx=0,dy=0,scale=1.6,dur=.14,ease=motion.outcubic},leave={dx=-120,dy=0},
        bar=function(_,i,T) return .2+.8*hash(i,floor(T*12)),0 end,
        shake=function(T,hit) return (hash(floor(T*20),3)-.5)*8*hit end},
    {name="FUNK",color={.45,1,.6},decay=4.5,
        enter={dx=0,dy=-46,scale=1,dur=.34,ease=motion.outback},leave={dx=0,dy=-30},
        bar=function(_,i,T) return .3+.7*abs(sin(i*.45+T*5.2)),sin(T*7+i*.3)*.12 end,
        shake=function() return 0 end},
}
-- Calm waveform used for the opening pulse and behind the logo.
function M.idle(_,i,T) return .5+.5*sin(i*.7-T*6),0 end
-- Centre-weighted amplitude so the waveform reads as a shape, not a wall.
function M.envelope(p) return 1-.55*p*p end
-- Label motion for local time lt (seconds into the genre): dx,dy,scale,alpha.
function M.label(def,lt)
    local e=def.enter
    local a=motion.seg(lt,0,e.dur,e.ease)
    local out=motion.seg(lt,.73,.93,motion.inquad)
    return motion.travel((1-a)*e.dx+out*def.leave.dx),motion.travel((1-a)*e.dy+out*def.leave.dy),motion.lerp(1+motion.travel(e.scale-1),1,a),motion.seg(lt,0,.08)*(1-out)
end
return M
