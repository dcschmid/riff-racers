-- The kinds of snow cover: loose snow (what falls), packed snow (what traffic leaves of it) and slush (snow and water together, in a thaw). The surface evolves
-- slowly and identically for every kart; the grip table is blended between the three by how packed and how wet the snow is, never beyond them; a thaw is planned
-- once per race from its own random stream, after the snow event, so no existing timeline changes.
-- Pure Lua, fast: `python3 tools/validation/run_lua.py tests/weather_snow_kinds.lua`
local data=require "game.content.foundation.weather"
local surface=require "game.core.weather.surface"
local gameplay=require "game.core.weather.gameplay"
local manager=require "game.core.weather.manager"
local profile=require "game.core.weather.profile"
local timeline=require "game.core.weather.timeline"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local S,G=data.surface,data.grip
local function road(o)
    return {road_wetness=o.wet or 0,snow_amount=o.snow or 0,wet_cap=o.wet_cap or 0,snow_cap=o.snow_cap or 0,rain_intensity=0,snow_intensity=o.fall or 0,
        cloud_amount=o.cloud or .8,snow_packed=o.packed or 0,warm=o.warm or 0,spray_intensity=0,gameplay=gameplay.new()}
end
local function run(w,seconds,dt)
    dt=dt or 1/10
    for _=1,math.floor(seconds/dt) do surface.step(w,dt) end
end

-- A: packed snow. Not snowing: the traffic packs the cover, slowly; fresh snow buries it; no snow, nothing to pack.
do
    local w=road({snow=.7,snow_cap=.7})
    run(w,20)
    check(w.snow_packed>.05 and w.snow_packed<.25,"a snow cover is packed a little in 20 seconds ("..w.snow_packed..")")
    local before=w.snow_packed
    run(w,60)
    check(w.snow_packed>before,"and more the longer it is driven on")
    run(w,400)
    check(w.snow_packed==1,"in the end it is packed all the way")
    w.snow_intensity=.6
    local top=w.snow_packed
    run(w,30)
    check(w.snow_packed<top-.2,"a heavy fall buries it ("..w.snow_packed..")")
    local light=road({snow=.7,snow_cap=.7,packed=.5,fall=.05})
    run(light,60)
    check(light.snow_packed<.5,"even a few flakes keep it from packing further")
    local gone=road({snow=0,snow_cap=0,packed=.8})
    run(gone,20)
    check(gone.snow_packed<.8-S.pack_decay*20*.9 and gone.snow_packed>0,"without snow the packed layer thins out ("..gone.snow_packed..")")
    run(gone,60)
    check(gone.snow_packed==0,"and is gone ("..gone.snow_packed..")")
    local thin=road({snow=S.pack_min*.5,snow_cap=S.pack_min*.5})
    run(thin,100)
    check(thin.snow_packed==0,"a dusting is not enough to pack")
    local rain=road({wet=.5,wet_cap=.5})
    run(rain,300)
    check(rain.snow_packed==0,"a wet road without snow is never 'packed'")
    local locked=road({snow=.7,snow_cap=.7});locked.lock={packed=.4}
    run(locked,50)
    check(locked.snow_packed==.4,"a developer lock holds it")
end
-- B: a thaw melts the cover into water; for a while there is both (slush), then the water dries.
do
    local w=road({snow=.8,snow_cap=0,warm=1,cloud=.85})
    local peak_slush,at_peak,peak_wet=0,0,0
    for t=1,1500 do
        surface.step(w,1/5)
        local slush=math.min(w.snow_amount,w.road_wetness)
        if slush>peak_slush then peak_slush=slush;at_peak=t/5 end
        if w.road_wetness>peak_wet then peak_wet=w.road_wetness end
    end
    check(peak_slush>.2,"a thaw makes slush: snow and water together (peak "..string.format("%.2f at %.0f s",peak_slush,at_peak)..")")
    check(w.snow_amount==0,"the snow is gone after the thaw")
    check(peak_wet>.4 and peak_wet<=S.thaw_cap+1e-9,"the melt leaves a properly wet road, not a flooded one ("..string.format("%.2f",peak_wet)..")")
    w.warm=0
    run(w,900)
    check(w.road_wetness<peak_wet*.7,"and the water dries once it is cold again ("..string.format("%.2f -> %.2f",peak_wet,w.road_wetness)..")")
    local cold=road({snow=.8,snow_cap=0,warm=0,cloud=.85})
    run(cold,100)
    check(cold.road_wetness==0,"without a thaw the cover melts without wetting the road")
    local fast,slow=road({snow=.8,snow_cap=0,warm=1}),road({snow=.8,snow_cap=0,warm=.4})
    run(fast,50);run(slow,50)
    check(fast.snow_amount<slow.snow_amount,"a warmer spell melts faster")
    local dry=road({warm=1})
    run(dry,60)
    check(dry.road_wetness==0 and dry.snow_amount==0,"a warm spell on a dry road does nothing")
    local locked=road({snow=.8,snow_cap=0,warm=1,wet=0});locked.lock={snow=.8}
    run(locked,60)
    check(locked.snow_amount==.8,"a developer lock on the snow holds against a thaw")
end
-- C: the grip table is blended, never beyond the three kinds, and exactly the loose snow's when the snow is neither packed nor wet.
local function grip_of(o)
    local w=road(o)
    gameplay.update(w)
    return w.gameplay
end
do
    local loose=grip_of({snow=.7,snow_cap=.7})
    local expected=1-G.snow.surface_loss*.7^G.snow.surface_curve
    check(math.abs(loose.grip-expected)<1e-12,"loose snow on a dry road: the original table, to the last digit")
    check(math.abs(loose.traction-(1-G.snow.traction_loss*.7^G.snow.surface_curve))<1e-12,"and traction")
    local packed=grip_of({snow=.7,snow_cap=.7,packed=1})
    check(packed.grip<loose.grip and packed.slide<loose.slide and packed.brake<loose.brake,"packed snow grips less, slides more and brakes worse than loose snow")
    check(packed.traction>loose.traction,"but it does not dig in: better traction than deep loose snow")
    check(loose.speed==1 and packed.speed==1,"neither drags on the top speed")
    local half=grip_of({snow=.7,snow_cap=.7,packed=.5})
    check(half.grip<loose.grip and half.grip>packed.grip,"half packed is in between ("..half.grip..")")
    local slush=grip_of({snow=.7,snow_cap=.7,wet=.7})
    check(slush.traction<loose.traction-.05,"slush digs in: the worst traction of the three ("..slush.traction..")")
    check(slush.grip>packed.grip,"but it is not as slippery as packed snow")
    check(slush.speed<.97 and slush.speed>.85,"slush drags on the top speed ("..slush.speed..") and only slush does")
    local naive=1-(G.snow.surface_loss*.7^G.snow.surface_curve+G.rain.surface_loss*.7^G.rain.surface_curve)
    check(slush.grip>naive,"the water of slush is not counted twice ("..slush.grip.." > "..naive..")")
    local wetsnow=grip_of({snow=.7,snow_cap=.7,wet=.3,packed=1})
    local wetter=grip_of({snow=.7,snow_cap=.7,wet=.6,packed=1})
    check(wetter.grip>packed.grip or wetter.traction<packed.traction,"a packed cover that gets wet turns into slush, not into wet packed snow")
    check(wetsnow.traction<packed.traction,"and starts to on the way")
    local thin=grip_of({snow=.1,snow_cap=.1,wet=.7})
    local wet_only=grip_of({wet=.7,wet_cap=.7})
    check(thin.grip<=wet_only.grip+1e-12 and thin.traction<=wet_only.traction+1e-12,"a little snow on a wet road is never better than the wet road alone")
    check(thin.grip>slush.grip-.2,"and not worse than a full slush")
    for _,o in ipairs({{snow=.2},{snow=.5,wet=.4},{snow=1,wet=1},{snow=1,packed=1},{snow=.8,wet=.9,packed=.7}}) do
        local g=grip_of({snow=o.snow,snow_cap=o.snow,wet=o.wet,packed=o.packed})
        check(g.grip>.4 and g.grip<=1 and g.traction>.5 and g.brake>.5 and g.steer>.8 and g.severity>=0 and g.severity<=1,"no combination takes more than the table's worst: grip "..string.format("%.3f",g.grip))
    end
    local dry=grip_of({})
    check(dry.dry and dry.grip==1,"a dry road stays exactly dry")
end
-- D: the thaw is planned from its own stream: nothing else in a timeline changes, forced thaws are certain, and the chance is the data's.
do
    local frost=profile.for_track("frostfire_run")
    local function planned(id,seed,opts)
        opts=opts or {};opts.scenario=id
        return timeline.generate(frost,seed,5,opts)
    end
    local with,without=0,0
    local count=0
    for seed=1,300 do
        local a=planned("clearing_snow",seed)
        local saved=data.scenarios.clearing_snow.thaw
        data.scenarios.clearing_snow.thaw=nil
        local b=planned("clearing_snow",seed)
        data.scenarios.clearing_snow.thaw=saved
        check(#a.keyframes==#b.keyframes,"a thaw never adds or removes a keyframe")
        for i,k in ipairs(a.keyframes) do
            local o=b.keyframes[i]
            check(k.progress==o.progress and k.rung==o.rung and k.speed==o.speed and k.intensity==o.intensity,"seed "..seed..": keyframe "..i.." is what it was without the thaw")
        end
        check(a.cloud_bias==b.cloud_bias and a.initial.snow==b.initial.snow,"nor the cloud or the first surface")
        check(b.warm==nil,"without the scenario's thaw data there is none")
        if a.warm then
            count=count+1
            local w1,w2=a.warm[1],a.warm[2]
            check(w1.progress>=a.events[#a.events].peak_at-1e-9 and w1.progress<=a.events[#a.events].finish_at+1e-9 and w1.progress<=.92,"the thaw starts while the snow event is clearing, in time")
            check(w2.progress>w1.progress and w2.progress<=.985 and w2.value==0,"and ends before the race does")
            check(w1.value>=.75 and w1.value<=1,"warm "..w1.value.." is in the data's range")
        end
    end
    local share=count/300
    check(share>.35 and share<.75,"clearing_snow thaws in about the data's "..data.scenarios.clearing_snow.thaw.chance*100 .." % of the races ("..string.format("%.0f %%",share*100)..")")
    local front=0
    for seed=1,400 do if planned("snow_front",seed).warm then front=front+1 end end
    check(front>40 and front<250,"a snow front only sometimes ends in a thaw ("..front.." of 400)")
    for seed=1,50 do check(planned("stable_clear",seed).warm==nil and planned("light_snow",seed).warm==nil,"scenarios without thaw data never thaw") end
    local forced=0
    for seed=1,100 do
        local t=planned("snow_front",seed,{thaw=true})
        local last=t.events[#t.events]
        local no_event_end=last and (last.persists or frost.rungs[frost.rung_of[last.finish]].state.kind~="dry")
        local too_late=last and last.finish_at>.92                       -- the warm spell must start before the race is nearly over
        if t.warm then forced=forced+1 elseif not no_event_end and not too_late then check(false,"a forced thaw after a snow event that ended in time must happen (seed "..seed..")") end
    end
    check(forced>=25,"a forced thaw (racing.weather_thaw=1) is certain whenever the snow event ends dry and in time ("..forced.." of 100)")
    local a,b=planned("clearing_snow",77,{thaw=true}),planned("clearing_snow",77,{thaw=true})
    check(a.warm and a.warm[1].progress==b.warm[1].progress and a.warm[1].value==b.warm[1].value,"the same seed gives the same thaw")
    check(timeline.describe(a):find("thaw",1,true)~=nil,"the description names the thaw")
    local rain=profile.for_track("iron_chorus")
    for seed=1,100 do check(timeline.generate(rain,seed,5,{thaw=true}).warm==nil,"a rain track never thaws: there is no snow") end
end
-- E: the manager follows the plan smoothly, announces the road once and keeps the records guard honest.
do
    -- a front with a heavy peak that clears again, with a thaw (the first seed that has one: it is a property of the plan, not of this test)
    local w
    for seed=1,200 do
        w=manager.new("frostfire_run",{seed=seed,scenario="snow_front",peak="heavy_snow",laps=5,thaw=true})
        if w.timeline.warm then break end
    end
    check(w.timeline.warm~=nil,"the weather has its thaw")
    local start=w.timeline.warm[1].progress
    local last=0
    local biggest=0
    local told_slush,told_packed,wet_seen,slush_seen=0,0,false,false
    local says={}
    w.on_surface=function(text) says[#says+1]=text end
    local progress=0
    for step=1,60*60*12 do
        progress=math.min(1,step/(60*60*12))
        manager.step(w,1/60,progress)
        biggest=math.max(biggest,math.abs(w.warm-last))
        last=w.warm
        if w.warm>.5 then wet_seen=true end
        if math.min(w.snow_amount,w.road_wetness)>.15 then slush_seen=true end
    end
    check(w.warm>=0 and biggest<.01,"the warm spell comes and goes smoothly (biggest step "..biggest..")")
    check(wet_seen,"the world warms up while the thaw is on")
    check(slush_seen,"and there is slush on the road for a while")
    local slush_said,packed_said=0,0
    for _,s in ipairs(says) do
        if s=="SLUSH ON THE TRACK" then slush_said=slush_said+1 elseif s=="PACKED SNOW" then packed_said=packed_said+1 end
    end
    check(slush_said<=1 and packed_said<=1,"each road hint is said once at most")
    check(manager.line(w):find("packed",1,true)~=nil and manager.line(w):find("warm",1,true)~=nil,"the overlay line carries the new surface values")
    local none=manager.disabled()
    check(none.warm==0 and none.snow_packed==0,"a race without weather has neither")
    local lock=manager.new("frostfire_run",{seed=3,override={state="clear_cold",snow=.8,packed=.9}})
    manager.step(lock,1/60,.1)
    check(lock.snow_packed==.9 and lock.snow_amount==.8,"the developer lock sets the packed value (racing.snow_packed)")
    local again=manager.set_override(lock,"clear_cold",nil,.8,.2)
    check(again.snow_packed==.2,"set_override carries it")
end
print("WEATHER SNOW KINDS PASS: "..checks.." packed snow, slush, thaw, grip-blend and planning assertions")
