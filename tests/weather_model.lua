-- Weather state model: smooth transitions, precipitation versus road wetness, drying, snow, grip, overrides.
-- Pure Lua: run alone with `python3 tools/validation/run_lua.py tests/weather_model.lua`.
local manager=require "game.core.weather.manager"
local profile=require "game.core.weather.profile"
local ladder=require "game.core.weather.ladder"
local gameplay=require "game.core.weather.gameplay"
local data=require "game.content.foundation.weather"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local DT=1/60
local rain_ids={"light_rain","rain","heavy_rain"}

-- Plays a race at a steady pace: race progress = time / (laps * lap_seconds). Returns samples every `every` seconds.
local function play(w,seconds,every,pace,hook)
    local samples,time={},0
    local length=pace*(w.timeline.laps or 5)
    local steps=math.floor(seconds/DT)
    for n=1,steps do
        time=n*DT
        manager.step(w,DT,math.min(1,time/length))
        if hook then hook(w,time) end
        if n%math.floor(every/DT)==0 then
            samples[#samples+1]={t=time,state=w.current_state,target=w.target_state,cloud=w.cloud_amount,precip=w.precipitation,wet=w.road_wetness,
                snow=w.snow_amount,dark=w.ambient_darkness,grip=w.gameplay.grip,rain=w.rain_intensity,level=w.level,progress=w.race_progress}
        end
    end
    return samples
end
local function front(seed,laps,peak,scenario)
    return manager.new("machine_reign",{seed=seed,laps=laps,lap_seconds=100,scenario=scenario or "rain_front",peak=peak})
end

-- A disabled weather is dry, clear and inert (races without weather options keep their old behaviour).
do
    local w=manager.disabled()
    manager.step(w,DT,.5)
    check(not w.enabled and w.road_wetness==0 and w.gameplay.dry and w.gameplay.grip==1,"a race without weather is dry and untouched")
    local k={grip_scale=nil}
    gameplay.apply(k,w.gameplay)
    check(k.grip_scale==nil and k.slide_scale==nil and k.brake_scale==nil,"a dry road leaves the kart alone")
    local zoned={grip_scale=.7}
    gameplay.apply(zoned,w.gameplay)
    check(zoned.grip_scale==.7,"a dry road leaves a grip zone alone")
end

-- Stable weather: nothing moves, nothing gets wet.
do
    local w=manager.new("machine_reign",{seed=3,laps=5,scenario="stable_clear"})
    local s=play(w,120,10,100)
    for _,row in ipairs(s) do check(row.state=="clear" and row.precip==0 and row.wet==0 and row.grip==1,"stable clear stays dry and clear") end
    local c=manager.new("machine_reign",{seed=4,laps=5,scenario="stable_cloudy"})
    for _,row in ipairs(play(c,120,10,100)) do check(row.state=="cloudy" and row.precip==0 and row.wet==0 and row.cloud>.7,"stable cloudy stays cloudy and dry") end
end

-- Test D: the ladder is always walked rung by rung, even when the target is far away; no channel jumps.
do
    local w=manager.new("machine_reign",{seed=1,laps=5,scenario="stable_clear"})
    local order,last={}, w.current_state
    local previous={cloud=w.cloud_amount,precip=w.precipitation,dark=w.ambient_darkness}
    local worst={cloud=0,precip=0,dark=0}
    for _=1,60*180 do
        ladder.advance(w,DT,#w.rungs,1)         -- a hostile target: heavy rain at once
        ladder.channels(w)
        if w.current_state~=last then order[#order+1]=w.current_state;last=w.current_state end
        worst.cloud=math.max(worst.cloud,math.abs(w.cloud_amount-previous.cloud))
        worst.precip=math.max(worst.precip,math.abs(w.precipitation-previous.precip))
        worst.dark=math.max(worst.dark,math.abs(w.ambient_darkness-previous.dark))
        previous={cloud=w.cloud_amount,precip=w.precipitation,dark=w.ambient_darkness}
    end
    check(table.concat(order,">")=="partly_cloudy>cloudy>drizzle>light_rain>rain>heavy_rain","D: clear never jumps to heavy rain: "..table.concat(order,">"))
    check(worst.cloud<.003 and worst.precip<.003 and worst.dark<.002,"D: no channel steps by more than a fraction per frame")
    check(w.level>#w.rungs-.1,"the position reaches the target in the end")
    for seed=1,8 do
        for _,laps in ipairs({3,11}) do
            local f=front(seed,laps)
            local seen={}
            local lastrung=f.level
            play(f,laps*100,20,100,function(x)
                check(math.abs(x.level-lastrung)<.01,"the ladder position moves only a little per frame")
                lastrung=x.level
            end)
        end
    end
end

-- The sky leads, the road follows (spec 13/30/31): rain starts quickly, the road soaks slowly, grip follows the road.
do
    local checked,late=0,0
    for seed=1,40 do
        local w=front(seed,9,"rain")
        local onset
        local samples=play(w,9*100,1,100)
        for _,row in ipairs(samples) do
            if row.precip>.10 and not onset then       -- the first drops (the drizzle rung): the road is still dry
                onset=row
                check(row.wet<.15,"just after the rain sets in the road is still dry ("..row.wet..")")
                check(row.grip>.95,"... and still grippy ("..row.grip..")")
                check(row.cloud>.74 and row.dark>.1,"clouds and darkness came first")
                check(row.wet<row.precip*.5,"precipitation leads, the road lags")
                checked=checked+1
            elseif onset and row.t>onset.t+60 and row.precip>.25 then
                late=late+1
                check(row.wet>onset.wet+.15,"a minute of rain soaks the road")
                break
            end
        end
    end
    check(checked>=20 and late>=15,"most fronts reach rain and soak the road ("..checked.."/"..late..")")
end

-- Test E / F / G: wetness persists after the rain, dries in a controlled way, and grip follows it.
do
    local seed=21
    while front(seed,11,"rain").timeline.events[1].finish~="cloudy" do seed=seed+1 end        -- a front that clears again before the flag
    local w=front(seed,11,"rain")
    local samples=play(w,11*100,1,100)
    local peak_wet,stop_index=0
    for i,row in ipairs(samples) do
        peak_wet=math.max(peak_wet,row.wet)
        if row.precip==0 and row.progress>.2 and peak_wet>.5 and not stop_index then stop_index=i end
    end
    check(stop_index~=nil and peak_wet>.8,"the front rained hard enough to soak the road ("..peak_wet..")")
    local at_stop=samples[stop_index]
    check(at_stop.wet>.3,"E: wetness remains after the rain stopped ("..at_stop.wet..")")
    check(samples[math.min(#samples,stop_index+20)].wet>at_stop.wet*.85,"E: the road stays wet for a while")
    check(at_stop.grip<.98,"E: the road is still slippery with no rain ("..at_stop.grip..")")
    local previous,steady=at_stop.wet,true
    local slowest=0
    for i=stop_index+1,#samples do
        local row=samples[i]
        if row.precip==0 then
            check(row.wet<=previous+1e-9,"F: dry-out never reverses")
            check(previous-row.wet<=data.surface.wet_dry_rate+1e-6,"F: dry-out is never faster than its rate (per second)")
            previous=row.wet
        end
        check(row.wet>=0,"wetness stays non-negative")
    end
    for i=2,#samples do
        local a,b=samples[i-1],samples[i]
        if a.wet<b.wet then check(true,"") end
        check((b.grip-a.grip)*(b.wet-a.wet)<=1e-9 or math.abs(b.wet-a.wet)<1e-6,"G: grip falls when the road gets wetter and rises when it dries")
    end
    -- rain 1.0 / wetness 0.2 is more grippy than rain 0.4 / wetness 0.9
    local early={road_wetness=.2,snow_amount=0,rain_intensity=1,snow_intensity=0,gameplay=gameplay.new()}
    local late={road_wetness=.9,snow_amount=0,rain_intensity=.4,snow_intensity=0,gameplay=gameplay.new()}
    gameplay.update(early);gameplay.update(late)
    check(early.gameplay.grip>late.gameplay.grip,"G: grip depends more on the road than on the rain falling now")
    local dry_probe={road_wetness=0,snow_amount=0,rain_intensity=0,snow_intensity=0,gameplay=gameplay.new()}
    local last=1
    for step=0,20 do
        dry_probe.road_wetness=step/20
        gameplay.update(dry_probe)
        check(dry_probe.gameplay.grip<=last+1e-12,"G: grip never rises with wetness")
        last=dry_probe.gameplay.grip
    end
    -- drying takes its time in a real race: a hundred seconds of clear sky dries a soaked road only partly or fully, never at once
    local dry=manager.new("machine_reign",{seed=5,laps=9,scenario="clearing_rain",lap_seconds=100})
    dry.road_wetness=1
    local before=dry.road_wetness
    for _=1,60*30 do manager.step(dry,DT,0) end
    check(dry.road_wetness>before*.4,"thirty seconds do not dry a soaked road ("..dry.road_wetness..")")
end

-- Grip at each state's own saturation lands in the starting ranges of the brief (tuning values are data).
do
    local ranges={clear={1,1},partly_cloudy={1,1},cloudy={1,1},drizzle={.96,.99},flurries={.94,.97},light_rain={.92,.96},rain={.86,.92},heavy_rain={.80,.88},
        clear_cold={1,1},light_snow={.82,.89},snow={.76,.84},heavy_snow={.70,.80}}
    for id,state in pairs(data.states) do
        local w={road_wetness=state.wet_cap,snow_amount=state.snow_cap,rain_intensity=state.kind=="rain" and state.precip or 0,
            snow_intensity=state.kind=="snow" and state.precip or 0,gameplay=gameplay.new()}
        gameplay.update(w)
        local range=ranges[id]
        check(w.gameplay.grip>=range[1]-1e-9 and w.gameplay.grip<=range[2]+1e-9,id.." grip "..w.gameplay.grip.." is inside its starting range")
        check(w.gameplay.severity>=0 and w.gameplay.severity<=1,"severity is normalised")
        if id=="clear" or id=="cloudy" then check(w.gameplay.dry,"dry states have no response") end
    end
end

-- Snow: the surface outlives the snowfall.
do
    local seed=8
    local function winter(n) return manager.new("frostfire_run",{seed=n,laps=9,lap_seconds=100,scenario="snow_front",peak="heavy_snow"}) end
    while winter(seed).timeline.events[1].finish~="cloudy" do seed=seed+1 end
    local w=winter(seed)
    local samples=play(w,9*100,2,100)
    local peak,stop
    for i,row in ipairs(samples) do
        peak=math.max(peak or 0,row.snow)
        if peak>.6 and row.precip==0 and not stop then stop=i end
    end
    check(peak>.6 and stop,"the snow front covers the road ("..tostring(peak)..")")
    check(samples[stop].snow>.5 and samples[stop].grip<.9,"snow stays on the road after the snowfall stops")
    check(samples[#samples].snow<samples[stop].snow+1e-9,"snow melts, it does not grow, once the snowfall has ended")
    check(w.road_wetness==0,"snow never makes the road wet")
    local rained=manager.new("machine_reign",{seed=8,laps=9,lap_seconds=100,scenario="rain_front",peak="heavy_rain"})
    play(rained,9*100,50,100)
    check(rained.snow_amount==0,"rain never lays snow")
end

-- Same seed and same race -> the same weather, frame for frame.
do
    local a,b=front(77,7),front(77,7)
    local sa,sb=play(a,7*100,5,100),play(b,7*100,5,100)
    for i,row in ipairs(sa) do
        local o=sb[i]
        check(row.wet==o.wet and row.precip==o.precip and row.cloud==o.cloud and row.state==o.state,"identical seeds give identical weather")
    end
    local c=front(78,7)
    local sc=play(c,7*100,5,100)
    local differ=false
    for i,row in ipairs(sa) do if row.wet~=sc[i].wet or row.cloud~=sc[i].cloud then differ=true end end
    check(differ,"another seed gives other weather")
end

-- Weather follows the leader's distance: it never runs backwards, and it does not start before the race does.
do
    local w=front(9,5)
    manager.step(w,DT,.4);local at=w.race_progress
    manager.step(w,DT,.1)
    check(w.race_progress==at,"race progress never decreases")
    local race={phase="ready",drivers={{progress=3},{progress=1}},track={checkpoints={1,2,3,4},laps=5}}
    check(manager.race_progress(race)==0,"no weather progress before the start")
    race.phase="racing"
    check(math.abs(manager.race_progress(race)-3/20)<1e-9,"progress is the leader's share of all gates")
    race.drivers[1].progress=99
    check(manager.race_progress(race)==1,"progress is capped at one")
end

-- Developer overrides: only states the track allows; wetness can be locked on a rain-free road.
do
    local forced=manager.new("machine_reign",{seed=1,laps=5,override={state="heavy_rain"}})
    check(forced.scenario=="forced" and forced.current_state=="heavy_rain" and forced.road_wetness==1 and forced.rain_intensity>.9,"a forced state starts fully in that weather")
    local wrong=manager.new("machine_reign",{seed=1,laps=5,override={state="heavy_snow"}})
    check(wrong.scenario~="forced" and wrong.override.rejected=="heavy_snow","a state the track does not offer is refused")
    local winter=manager.new("frostfire_run",{seed=1,laps=5,override={state="snow"}})
    check(winter.current_state=="snow" and winter.snow_amount==.75,"a snow track accepts snow")
    local wet=manager.new("machine_reign",{seed=1,laps=5,scenario="stable_clear",override={wetness=1}})
    play(wet,60,10,100)
    check(wet.road_wetness==1 and wet.rain_intensity==0 and wet.gameplay.grip<.9,"wetness override: a wet road under a dry sky")
    local logged={}
    local noisy=manager.new("machine_reign",{seed=4,laps=5,scenario="rain_front",lap_seconds=100,log=function(text) logged[#logged+1]=text end})
    play(noisy,5*100,50,100)
    check(logged[1]=="[WEATHER] seed=4" and logged[2]:find("^%[WEATHER%] scenario=RAIN_FRONT") and #logged>=4,"weather logs its seed, scenario and changes (only when asked)")
    local changes=0
    local counted=manager.new("machine_reign",{seed=4,laps=5,scenario="rain_front",lap_seconds=100,on_change=function() changes=changes+1 end})
    play(counted,5*100,50,100)
    check(changes>=3,"state changes are reported once each")
end

-- Performance: one cheap update, no allocation per step.
do
    local w=front(31,7)
    collectgarbage("collect");collectgarbage("stop")
    local before=collectgarbage("count")
    for n=1,60*600 do manager.step(w,DT,(n*DT)/700) end
    local grown=collectgarbage("count")-before
    collectgarbage("restart")
    check(grown<32,"stepping the weather allocates nothing ("..grown.." KB over ten minutes)")
    local started=os.clock()
    for n=1,60*600 do manager.step(w,DT,(n*DT)/700) end
    check(os.clock()-started<2.5,"ten minutes of weather steps cost a few milliseconds per second")
end
-- What the player is told: a heavier fall names itself, the end of it names the road; steady weather says nothing.
do
    local w=manager.new("machine_reign",{seed=5,laps=5,lap_seconds=90,override={state="rain"}})
    check(manager.announcement(w,"clear","partly_cloudy")==nil and manager.announcement(w,"partly_cloudy","cloudy")==nil,"clouds alone are not announced")
    check(manager.announcement(w,"cloudy","drizzle")=="RAIN STARTING" and manager.announcement(w,"drizzle","light_rain")=="LIGHT RAIN" and manager.announcement(w,"cloudy","flurries")=="SNOW STARTING" and manager.announcement(w,"light_rain","heavy_rain")=="HEAVY RAIN","rain names itself when it starts and when it grows")
    check(manager.announcement(w,"heavy_rain","rain")==nil,"easing rain is not announced")
    w.road_wetness=.6
    check(manager.announcement(w,"light_rain","cloudy")=="WET ROAD","the end of rain names the wet road")
    w.road_wetness=.1
    check(manager.announcement(w,"light_rain","cloudy")=="CLEARING","a nearly dry road is just clearing")
    local snow=manager.new("frostfire_run",{seed=5,laps=5,lap_seconds=90,override={state="snow"}})
    snow.snow_amount=.5
    check(manager.announcement(snow,"cloudy","flurries")=="SNOW STARTING" and manager.announcement(snow,"flurries","light_snow")=="LIGHT SNOW" and manager.announcement(snow,"light_snow","cloudy")=="SNOW ON ROAD","snow is announced the same way")
    local told=manager.new("machine_reign",{seed=3,laps=5,lap_seconds=100,override={state="light_rain",wetness=.1}})
    told.road_wetness=.1;told.rain_intensity=.3
    check(manager.surface_announcement(told)==nil,"a damp road is not news")
    told.road_wetness=.34
    check(manager.surface_announcement(told)=="TRACK GETTING WET" and manager.surface_announcement(told)==nil,"the road getting wet is said once")
    local white=manager.new("frostfire_run",{seed=3,laps=5,lap_seconds=100})
    white.snow_intensity=.4;white.snow_amount=.3
    check(manager.surface_announcement(white)=="SNOW ON THE TRACK" and manager.surface_announcement(white)==nil,"snow settling on the track is said once")
    check(manager.surface_announcement(manager.disabled())==nil,"a race without weather says nothing")
    check(manager.announcement(w,"nonsense","rain")==nil,"an unknown state is ignored")
end
-- The override takes either name of the clear sky: "clear" on a snow track is "clear cold" and the other way round.
do
    local cold=manager.new("frostfire_run",{seed=3,laps=5,lap_seconds=90,override={state="clear"}})
    check(cold.current_state=="clear_cold" and cold.override.state=="clear_cold" and not cold.override.rejected,"clear on a snow track is clear cold")
    local mild=manager.new("machine_reign",{seed=3,laps=5,lap_seconds=90,override={state="clear_cold"}})
    check(mild.current_state=="clear" and not mild.override.rejected,"clear cold on a rain track is clear")
    local rejected=manager.new("machine_reign",{seed=3,laps=5,lap_seconds=90,override={state="heavy_snow"}})
    check(rejected.override.rejected=="heavy_snow" and rejected.scenario~="forced","a state the track cannot show stays AUTO")
end
print('WEATHER MODEL PASS: '..checks..' transition, wetness, drying, snow, grip, override and performance assertions')
