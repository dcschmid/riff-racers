-- Tyre wear and tyre types (Sprint 5 S5-11): the model of game/core/pit/tyres.lua with the data of foundation/pitstop.json `tyres`. Analytic (no engine), fixed 60 Hz; the numbers are measured by
-- tools/validation/tyre_probe.lua. It pins what the game has today (docs/engineering/gameplay-sprint-5/03-tire-and-pitstop-strategy.md): the three compounds that exist and no others, every source of
-- wear and its order, the loss curve (flat above 0.70, piecewise linear, no step), the pace coupling with its cap (the plateau below 0.15), the fit of a compound to the road, the reset of a change of set,
-- and that the module knows no driver: the same numbers for the player and every AI driver.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local tyres=require "game.core.pit.tyres"
local data=require "game.content.foundation.pitstop"
local weather=require "game.core.weather.gameplay"
local T=data.tyres
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local function road(spec)
    spec=spec or {}
    local w={road_wetness=spec.wet or 0,snow_amount=spec.snow or 0,snow_packed=spec.packed or 0,rain_intensity=0,snow_intensity=0,wet_cap=0,snow_cap=0,cloud_amount=.8,gameplay=weather.new()}
    weather.update(w);return w.gameplay
end
local DRY,WET,SNOW=road(),road({wet=.85}),road({snow=.75})
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end

-- 1. The types: three compounds exist (SPEED, RAIN, FROST under the ids dry, wet, snow) and no other is claimed anywhere in the data.
check(#tyres.COMPOUNDS==3 and tyres.COMPOUNDS[1]=="dry" and tyres.COMPOUNDS[2]=="wet" and tyres.COMPOUNDS[3]=="snow","exactly three compounds exist: dry, wet, snow")
local named=0
for id in pairs(T.compounds) do named=named+1;check(id=="dry" or id=="wet" or id=="snow","the data names no fourth compound ("..id..")") end
check(named==3 and T.labels.dry=="SPEED" and T.labels.wet=="RAIN" and T.labels.snow=="FROST","with the player's words SPEED, RAIN, FROST")
check(tyres.label("dry")=="SPEED" and tyres.label("nonsense")=="SPEED","an unknown id reads as the default compound")
check(tyres.fit("nonsense",0,0)==tyres.fit("dry",0,0),"an unknown compound is the dry one in the fit")
check(T.compounds.dry.wet_ideal<T.compounds.snow.wet_ideal and T.compounds.snow.wet_ideal<T.compounds.wet.wet_ideal,"the ideals are ordered by water: dry < frost < rain")
check(T.compounds.dry.snow_ideal<T.compounds.wet.snow_ideal and T.compounds.wet.snow_ideal<T.compounds.snow.snow_ideal,"and by snow: dry < rain < frost")

-- 2. The data are sane: the loss curve rises, the numbers are inside the range the code assumes.
local L=T.grip_loss
check(#L==5 and L[1]==0,"the loss curve has five points and starts at no loss")
for i=2,#L do check(L[i]>L[i-1] and L[i]<1,"the loss curve rises and stays under 1 (point "..i..")") end
check(T.pace_loss_cap>0 and T.pace_loss_cap<L[#L],"the pace cap lies under the last grip loss (the plateau below 0.15, see 6)")
check(near(T.pace_loss_cap,L[4],1e-9),"and equals the loss at condition 0.15: from there on the pace does not change")
check(T.base_wear>0 and T.base_wear<.005 and T.fit_loss>0 and T.fit_loss<.5 and T.fit_slack>=0 and T.fit_slack<.5,"base wear, fit loss and fit slack are small positive numbers")
for _,key in ipairs({"steer_load","drift_load","brake_load","wet_load","snow_load","wrong_compound_load"}) do check(T[key]>=0,key.." is not negative") end

-- 3. The sources of wear: a kart that does more costs more, nothing wears in the air or crawling, a wet or snowy road and a wrong compound cost more, a damaged set wears faster; the rate is the data's.
local function rate(k,g,compound,damage)
    local set=tyres.new(compound or "dry");set.damage=damage or 0
    for _=1,600 do tyres.step(set,k,g,DT) end
    return (1-set.condition)/10
end
local function kart(over) local k={speed=20,grounded=true,visual_steer=0,drifting=false,brake=0};for key,v in pairs(over or {}) do k[key]=v end return k end
local straight=rate(kart(),DRY)
check(near(straight,T.base_wear*20/T.speed_reference,1e-7),"a clean straight at 20 m/s wears base_wear x speed / speed_reference per second")
check(near(rate(kart({speed=25}),DRY),T.base_wear,1e-7),"at the reference speed exactly base_wear")
check(rate(kart({visual_steer=.6}),DRY)>straight and rate(kart({brake=1}),DRY)>straight and rate(kart({drifting=true,visual_steer=.7}),DRY)>rate(kart({visual_steer=.7}),DRY),"steering, braking and drifting cost more than a straight")
check(rate(kart({drifting=true,visual_steer=.7}),DRY)>rate(kart({brake=1}),DRY) and rate(kart({brake=1}),DRY)>=rate(kart({visual_steer=.6}),DRY)-1e-9,"in the order drift > brake >= cornering > straight")
check(rate(kart({grounded=false}),DRY)==0 and rate(kart({speed=.5}),DRY)==0,"nothing wears in the air or under 1 m/s")
check(rate(kart(),WET,"dry")>straight and rate(kart(),SNOW,"dry")>rate(kart(),WET,"dry")-1e-9,"a wet road and a snowy road wear a dry set faster")
check(rate(kart(),WET,"wet")<rate(kart(),WET,"dry") and rate(kart(),SNOW,"snow")<rate(kart(),SNOW,"dry"),"the fitting compound wears less than the wrong one on the same road")
check(near(rate(kart(),DRY,"dry",1)/straight,1+data.damage.wear_gain,1e-6),"a fully damaged set wears (1 + wear_gain) times as fast")
check(rate(kart(),DRY,"wet")>straight,"a compound that does not fit a dry road also wears faster")
-- the wear is per second of race time: the step does not depend on the frame (two half steps = one step)
local a,b=tyres.new("dry"),tyres.new("dry")
for _=1,600 do tyres.step(a,kart({visual_steer=.5}),DRY,1/60) end
for _=1,300 do tyres.step(b,kart({visual_steer=.5}),DRY,1/30) end
check(near(a.condition,b.condition,1e-9),"the wear of 10 s is the same at 60 and at 30 steps a second")
local spent=tyres.new("dry")
for _=1,60*3000 do tyres.step(spent,kart({drifting=true,visual_steer=.7}),DRY,DT) end
check(spent.condition==0,"the condition stops at 0, it never goes below")
check(tyres.new("dry").condition==1,"a new set is 1.0")

-- 4. The loss curve: nothing lost above 0.70, then piecewise linear through the data points, rising all the way, no step.
local function lose(c) local s=tyres.new("dry");s.condition=c;return tyres.lose(s) end
check(lose(1)==0 and lose(.85)==0 and lose(.70)==0,"no grip is lost from 1.0 down to 0.70")
for i,c in ipairs({.70,.50,.30,.15,0}) do check(near(lose(c),L[i],1e-9),"the loss at condition "..c.." is the data point "..L[i]) end
local previous,worst=0,0
for i=0,1000 do
    local c=1-i/1000;local v=lose(c)
    check(v>=previous-1e-12,"the loss never falls as the set wears ("..c..")")
    worst=math.max(worst,v-previous);previous=v
end
check(worst<.001,string.format("the loss moves by at most %.5f per 0.001 of condition (the steepest part is 0.08 per 0.1): no step",worst))
check(near(lose(.60),(L[1]+L[2])/2,1e-9) and near(lose(.40),(L[2]+L[3])/2,1e-9),"between the points it is linear")
-- what a set gives the kart (grip_scale, pace) is continuous and never above a new one
local worst_scale,worst_pace,sign_errors=0,0,0
for _,compound in ipairs(tyres.COMPOUNDS) do
    for _,g in ipairs({DRY,WET,SNOW}) do
        local fresh=tyres.scale(tyres.new(compound),g)
        local prev
        for i=0,200 do
            local s=tyres.new(compound);s.condition=1-i/200
            local scale=tyres.scale(s,g);local fast,trac,brk=tyres.pace(s,g)
            if scale>fresh+1e-12 or fast>1+1e-12 or trac>1+1e-12 then sign_errors=sign_errors+1 end
            if prev then worst_scale=math.max(worst_scale,math.abs(scale-prev[1]));worst_pace=math.max(worst_pace,math.abs(fast-prev[2]),math.abs(trac-prev[3]),math.abs(brk-prev[4])) end
            prev={scale,fast,trac,brk}
        end
    end
end
check(sign_errors==0,"a worn set never gives more grip, speed or traction than a new one")
check(worst_scale<.005 and worst_pace<.004,string.format("grip and pace move by at most %.4f / %.4f per 0.005 of condition",worst_scale,worst_pace))

-- 5. The fit: a compound is ideal at its own road and loses at most `fit_loss` elsewhere, continuously; a new fitting set on a road loses nothing from the road.
for _,compound in ipairs(tyres.COMPOUNDS) do
    local own=T.compounds[compound]
    check(near(tyres.fit(compound,own.wet_ideal,own.snow_ideal),1,1e-12),compound..": no loss at its own ideal")
    for _,g in ipairs({DRY,WET,SNOW}) do
        local wet,snow=tyres.road(g)
        local fit=tyres.fit(compound,wet,snow)
        check(fit>=1-T.fit_loss-1e-9 and fit<=1,compound..": the fit is between 1 and 1 - fit_loss")
    end
    for iw=0,99 do check(math.abs(tyres.fit(compound,(iw+1)/100,.3)-tyres.fit(compound,iw/100,.3))<.005,compound..": the fit is continuous in water") end
end
check(tyres.scale(tyres.new("dry"),DRY)==1 and tyres.scale(tyres.new("wet"),WET)==1,"a new dry set on a dry road and a new rain set on a wet road lose nothing")
check(tyres.scale(tyres.new("wet"),DRY)<1 and tyres.scale(tyres.new("dry"),WET)<1 and tyres.scale(tyres.new("dry"),SNOW)<tyres.scale(tyres.new("snow"),SNOW),"the wrong compound loses grip, the frost set is the best on snow")
local none=tyres.road(nil)
check(none==0 and tyres.scale(tyres.new("dry"),nil)==1,"no road table is a dry road")

-- 6. The pace coupling and its cap: the loss of a set turns into a top-speed, a traction and a brake factor, identical for everyone; below condition 0.15 the pace does not change any more (the cap),
--    the grip still does (the slip).
local function pace(c,compound,g) local s=tyres.new(compound or "dry");s.condition=c;return tyres.pace(s,g or DRY) end
local fast1,trac1=pace(1);local fast7,trac7=pace(.7)
check(fast1==1 and trac1==1 and fast7==1 and trac7==1,"a set above 0.70 costs no pace")
local f15,t15,b15=pace(.15);local f0,t0,b0=pace(0)
check(f15==f0 and t15==t0 and b15==b0,"from 0.15 down the pace is the same (the pace cap): a spent set is as slow as a set at 0.15")
check(near(f15,1-T.pace_speed*T.pace_loss_cap,1e-9) and near(t15,1-T.pace_traction*T.pace_loss_cap,1e-9),"and it is the cap's number: speed and traction from the data")
check(lose(0)>lose(.15),"while the grip loss keeps rising below 0.15 (more slip, same pace)")
local previous_fast=2
for i=0,100 do local fast=pace(1-i/100);check(fast<=previous_fast+1e-12,"the top speed never rises as the set wears");previous_fast=fast end
local _,_,brake_fresh=pace(1);local _,_,brake_70=pace(.7)
check(near(brake_fresh,1+T.fresh_brake) and near(brake_70,1),"a new set brakes (1 + fresh_brake) harder, the bonus is gone at 0.70")
local _,_,brake_spent=pace(0)
check(brake_spent<1,"a spent set brakes worse than the plain brake")

-- 7. A change of set (the service calls tyres.reset): back to a new set, the damage and its causes and the scrub gone, the set number up; the compound as asked or the old one.
local set=tyres.new("dry")
set.condition,set.damage,set.damage_cause,set.damage_time,set.damage_incident,set.scrub,set.overload,set.set=.2,.6,"collision",12,.6,.1,.2,3
tyres.reset(set,"wet")
check(set.condition==1 and set.damage==0 and set.damage_cause==nil and set.damage_time==nil and set.damage_incident==nil and set.scrub==0 and set.overload==0 and set.set==4 and set.compound=="wet","a change of set resets condition, damage, scrub and overload, counts the set and fits the chosen compound")
local keep=tyres.new("snow");keep.condition=.4;tyres.reset(keep)
check(keep.compound=="snow" and keep.condition==1,"without a choice the compound stays")
local again=tyres.new("dry")
for _=1,600 do tyres.step(again,kart({visual_steer=.5}),DRY,DT) end
tyres.reset(again)
for _=1,600 do tyres.step(again,kart({visual_steer=.5}),DRY,DT) end
local fresh_run=tyres.new("dry")
for _=1,600 do tyres.step(fresh_run,kart({visual_steer=.5}),DRY,DT) end
check(near(again.condition,fresh_run.condition,1e-12),"after a change the wear starts again exactly like that of a new set")

-- 8. The module knows no driver: the player and every AI driver get the same numbers from the same function (the data is the only input).
local source=read("game/core/pit/tyres.lua")
check(not source:find("human",1,true) and not source:find("participant",1,true) and not source:find("autoplay",1,true) and not source:find("session",1,true),"game/core/pit/tyres.lua mentions no human, participant, autoplay or session")
check(not source:find("random",1,true),"and uses no random numbers")
print(string.format("TYRE MODEL PASS: %d assertions",count))
