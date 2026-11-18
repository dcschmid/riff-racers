-- Top-left cluster: the position numeral - big, white (gold in the lead), with a stack of accent coloured layers behind it
-- like an arcade scoreboard - that bumps and pulses on a place change, the ordinal and field size, three leaning accent
-- stripes with a small equalizer stub, and the lap row (a leaning LAP tag, the lap in big numerals). Local coordinates:
-- origin at the top-left safe corner, y negative downward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local motion=require "game.ui.common.motion"
local calm=require "game.ui.common.calm"
local layout=require "game.ui.hud.layout"
local M={}
local BASE=2.0
local NUM_X,NUM_Y=6,-50
local LAP_Y=-123
local LAP_X=64
local tmp={0,0,0,1}
function M.build(scene,g)
    local w={last={}}
    w.num=ui.text(scene,g,NUM_X,NUM_Y,{font="display",scale=BASE,shadow=true,depth=3})
    w.suffix=ui.text(scene,g,70,-26,{font="display",scale=.62,shadow=true,depth=2})
    w.total=ui.text(scene,g,70,-68,{scale=layout.scale("value")})
    w.stripes={
        ui.shape(scene,g,"bar",2,-100,100,10),
        ui.shape(scene,g,"bar",108,-100,44,10),
        ui.shape(scene,g,"bar",158,-100,22,10),
    }
    w.eq={}
    for i=1,6 do w.eq[i]=ui.box(scene,g,190+(i-1)*6,-95,3,6,{pivot=gui.PIVOT_S}) end
    w.lap_tag=ui.shape(scene,g,"tag",0,LAP_Y,54,26)
    w.lap_label=ui.text(scene,g,27,LAP_Y,{scale=18/22,pivot=gui.PIVOT_CENTER})
    w.lap_value=ui.text(scene,g,LAP_X,LAP_Y,{font="display",scale=.8,shadow=true,depth=1})
    w.lap_of=ui.text(scene,g,LAP_X+34,LAP_Y,{scale=layout.scale("value")})
    ui.put(w.lap_label,tokens.copy.lap)
    ui.tint(w.lap_label,tokens.ink);ui.tint(w.total,tokens.muted);ui.tint(w.lap_of,tokens.muted)
    ui.tint(w.suffix,tokens.white)
    return w
end
function M.apply(w,v,t)
    local p,lap,accent,last=v.position,v.lap,v.accent,w.last
    if last.n~=p.n then
        last.n=p.n
        ui.put(w.num,tostring(p.n))
        local x=NUM_X+ui.width(w.num,BASE)+12        -- measured at rest scale so the bump never shoves the suffix
        ui.at(w.suffix,x,-26);ui.at(w.total,x,-68)
    end
    if last.suffix~=p.suffix then last.suffix=p.suffix;ui.put(w.suffix,p.suffix) end
    if last.total~=p.total then last.total=p.total;ui.put(w.total,"/ "..p.total) end
    -- Place numeral: scale spring plus a short colour pulse (cyan gained, warn lost) toward the resting colour.
    ui.scale(w.num,BASE*p.scale)
    local rest=p.p1 and tokens.gold or tokens.white
    if p.pulse>0 then ui.tint(w.num,ui.mix(tmp,rest,p.gain and tokens.cyan or tokens.warn,p.pulse*.85)) else ui.tint(w.num,rest) end
    ui.extrude(w.num,accent);ui.extrude(w.suffix,accent);ui.extrude(w.lap_value,accent)
    ui.tint(w.stripes[1],accent);ui.tint(w.stripes[2],accent,.6);ui.tint(w.stripes[3],accent,.32)
    local still=calm()      -- REDUCED STAGE FLASHES / MOTION: the ticks beside the place hold one height
    for i,bar in ipairs(w.eq) do
        ui.size(bar,3,4+10*(still and .5 or motion.pulse(t,.7+i*.19,i*1.37)))
        ui.tint(bar,accent,.7)
    end
    -- Lap row: "LAP 2 / 3", or FINAL in warn on the last lap.
    local key=lap.final and -1 or lap.n*100+lap.laps
    if last.lap~=key then
        last.lap=key
        ui.put(w.lap_value,lap.final and tokens.copy.final or tostring(lap.n))
        ui.tint(w.lap_value,lap.final and tokens.warn or tokens.white)
        ui.show(w.lap_of,not lap.final)
        if not lap.final then
            ui.put(w.lap_of,"/ "..lap.laps)
            ui.at(w.lap_of,LAP_X+ui.width(w.lap_value)+10,LAP_Y)
        end
    end
    ui.tint(w.lap_tag,lap.final and tokens.warn or accent)
end
return M
