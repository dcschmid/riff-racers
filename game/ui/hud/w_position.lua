-- Top-left cluster: the position numeral (bumps and pulses on a place change), ordinal and field size,
-- a world-accent underline with a small equalizer stub, and the lap row. Local coordinates: origin at the
-- top-left safe corner, y negative downward.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local motion=require "game.ui.common.motion"
local M={}
local BASE=1.5
local LAP_X=46
local tmp={0,0,0,1}
function M.build(scene,g)
    local w={last={}}
    w.num=ui.text(scene,g,0,-40,{font="display",scale=BASE,shadow=true})
    w.suffix=ui.text(scene,g,60,-24,{font="display",scale=.56,shadow=true})
    w.total=ui.text(scene,g,60,-54,{scale=18/22})
    w.under=ui.box(scene,g,2,-84,104,3)
    w.tail=ui.box(scene,g,108,-84,18,3)
    w.eq={}
    for i=1,6 do w.eq[i]=ui.box(scene,g,134+(i-1)*6,-84,3,6,{pivot=gui.PIVOT_S}) end
    w.lap_label=ui.text(scene,g,0,-110,{scale=18/22})
    w.lap_value=ui.text(scene,g,LAP_X,-110,{font="display",scale=.62,shadow=true})
    w.lap_of=ui.text(scene,g,LAP_X+30,-110,{scale=18/22})
    ui.put(w.lap_label,tokens.copy.lap)
    ui.tint(w.lap_label,tokens.muted);ui.tint(w.total,tokens.muted);ui.tint(w.lap_of,tokens.muted)
    ui.tint(w.suffix,tokens.white)
    return w
end
function M.apply(w,v,t)
    local p,lap,accent,last=v.position,v.lap,v.accent,w.last
    if last.n~=p.n then
        last.n=p.n
        ui.put(w.num,tostring(p.n))
        local x=ui.width(w.num,BASE)+8        -- measured at rest scale so the bump never shoves the suffix
        ui.at(w.suffix,x,-24);ui.at(w.total,x,-54)
    end
    if last.suffix~=p.suffix then last.suffix=p.suffix;ui.put(w.suffix,p.suffix) end
    if last.total~=p.total then last.total=p.total;ui.put(w.total,"/ "..p.total) end
    -- Place numeral: scale spring plus a short colour pulse (cyan gained, warn lost) toward the resting colour.
    ui.scale(w.num,BASE*p.scale)
    local rest=p.p1 and tokens.gold or tokens.white
    if p.pulse>0 then ui.tint(w.num,ui.mix(tmp,rest,p.gain and tokens.cyan or tokens.warn,p.pulse*.85)) else ui.tint(w.num,rest) end
    ui.tint(w.under,accent);ui.tint(w.tail,accent,.35)
    for i,bar in ipairs(w.eq) do
        ui.size(bar,3,4+8*motion.pulse(t,.7+i*.19,i*1.37))
        ui.tint(bar,accent,.55)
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
            ui.at(w.lap_of,LAP_X+ui.width(w.lap_value)+8,-110)
        end
    end
end
return M
