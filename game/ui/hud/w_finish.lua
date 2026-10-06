-- Finish card in the centre cluster: the one place the finish is announced. FINISH punches in, then the place at hero size,
-- its trophy and the NEW BEST / TROPHY UPGRADED chip, the crowd line, and the time with its record chips. Rows stack under the
-- place and only the rows that apply take space (a 4th place has no trophy or chip), each landing one beat after the previous
-- one, so a podium finish is complete after ~1.4 s and a 4th place after ~1.0 s (the app spends config.coast_seconds = 1.9 in
-- RACE_FINISH before RESULTS). It runs on the model's wall clock (the race time step is already 0 while results are
-- classified) and hands over to the results screen, which hides the HUD and does not repeat the place impact.
-- Local coordinates: origin at the canvas centre, y up. layout.extent.C bounds everything drawn here.
local ui=require "game.ui.hud.ui"
local tokens=require "game.ui.hud.tokens"
local motion=require "game.ui.common.motion"
local M={}
local seg,outback=motion.seg,motion.outback
local FLANK=96
local KICKER_Y,PLACE_Y=150,76
local KICKER,PLACE,TROPHY=.8,2.6,.62
local CENTER=gui.PIVOT_CENTER
function M.build(scene,g)
    local w={last={}}
    w.title=ui.text(scene,g,0,KICKER_Y,{font="display",scale=KICKER,pivot=CENTER,shadow=true})
    w.place=ui.text(scene,g,0,PLACE_Y,{font="display",scale=PLACE,pivot=CENTER,shadow=true,maxw=380})
    w.trophy=ui.text(scene,g,0,0,{font="display",scale=TROPHY,pivot=CENTER,shadow=true})
    w.chip=ui.text(scene,g,0,0,{scale=1.05,pivot=CENTER,shadow=true})
    w.crowd=ui.text(scene,g,0,0,{scale=.95,pivot=CENTER,shadow=true})
    w.time=ui.text(scene,g,0,0,{scale=1.05,pivot=CENTER,shadow=true})
    w.chip_time=ui.text(scene,g,0,0,{scale=.92,pivot=CENTER,shadow=true})
    w.chip_lap=ui.text(scene,g,0,0,{scale=.92,pivot=CENTER,shadow=true})
    w.fl=ui.box(scene,g,0,KICKER_Y,0,3,{pivot=gui.PIVOT_E})
    w.fr=ui.box(scene,g,0,KICKER_Y,0,3,{pivot=gui.PIVOT_W})
    ui.put(w.title,tokens.copy.finish)
    ui.put(w.chip_time,tokens.copy.new_best_time);ui.put(w.chip_lap,tokens.copy.new_best_lap)
    ui.tint(w.chip_time,tokens.gold);ui.tint(w.chip_lap,tokens.gold)
    ui.tint(w.chip,tokens.gold)
    w.always={w.title,w.place,w.crowd,w.time,w.fl,w.fr}   -- shown together; kept as a table so apply() allocates nothing
    w.all={w.title,w.place,w.trophy,w.chip,w.crowd,w.time,w.chip_time,w.chip_lap,w.fl,w.fr}
    for _,item in ipairs(w.all) do ui.show(item,false) end
    return w
end
function M.apply(w,v)
    local f,last=v.finish,w.last
    local on=f.show
    for _,item in ipairs(w.always) do ui.show(item,on) end
    ui.show(w.trophy,on and f.trophy~=nil);ui.show(w.chip,on and f.chip~=nil)
    ui.show(w.chip_time,on and f.new_time);ui.show(w.chip_lap,on and f.new_lap)
    if not on then return end
    local age=f.age
    local tone=f.tier and tokens.trophy[f.tier] or tokens.white
    local accent=f.p1 and tokens.gold or v.accent
    -- FINISH kicker with its flank lines.
    ui.scale(w.title,KICKER*(1+.4*(1-seg(age,0,.3,outback))))
    ui.tint(w.title,tokens.white,seg(age,0,.08))
    local half=ui.width(w.title,KICKER)/2+20
    local len=FLANK*seg(age,.08,.4,motion.outcubic)
    ui.at(w.fl,-half,KICKER_Y);ui.at(w.fr,half,KICKER_Y);ui.size(w.fl,len,3);ui.size(w.fr,len,3)
    ui.tint(w.fl,accent,.9);ui.tint(w.fr,accent,.9)
    -- The place: set before it is scaled so the fit-to-width factor is measured at the resting size.
    if last.place~=f.place then last.place=f.place;ui.put(w.place,f.place) end
    ui.scale(w.place,PLACE*(1.45-.45*seg(age,.12,.5,outback)))
    ui.tint(w.place,tone,seg(age,.12,.3))
    -- Everything below the place stacks in order; each row lands one beat after the one above it.
    local y,t=-20,.55
    if f.trophy then
        if last.trophy~=f.trophy then last.trophy=f.trophy;ui.put(w.trophy,f.trophy) end
        ui.at(w.trophy,0,y);ui.scale(w.trophy,TROPHY*(1+.3*(1-seg(age,t,t+.3,outback))))
        ui.tint(w.trophy,tone,seg(age,t,t+.22))
        y,t=y-26,t+.25
    end
    if f.chip then
        if last.chip~=f.chip then last.chip=f.chip;ui.put(w.chip,f.chip) end
        ui.at(w.chip,0,y);ui.tint(w.chip,tokens.gold,seg(age,t,t+.2))
        y,t=y-24,t+.2
    end
    if last.crowd~=f.crowd then last.crowd=f.crowd;ui.put(w.crowd,f.crowd) end
    ui.at(w.crowd,0,y);ui.tint(w.crowd,tokens.muted,seg(age,t,t+.25))
    y,t=y-30,t+.2
    if last.time~=f.time then last.time=f.time;ui.put(w.time,"TIME  "..f.time) end
    ui.at(w.time,0,y);ui.tint(w.time,tokens.white,seg(age,t,t+.2))
    y,t=y-24,t+.15
    local chips=seg(age,t,t+.2)
    ui.at(w.chip_time,0,y)
    ui.at(w.chip_lap,0,f.new_time and y-19 or y)
    ui.tint(w.chip_time,tokens.gold,chips);ui.tint(w.chip_lap,tokens.gold,chips)
end
return M
