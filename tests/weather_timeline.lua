-- Weather profile and timeline generation: reproducible, varied, never an unallowed state, never a jump.
-- Pure Lua (no engine): run alone with `python3 tools/validation/run_lua.py tests/weather_timeline.lua`.
local rng=require "game.core.weather.rng"
local profile=require "game.core.weather.profile"
local timeline=require "game.core.weather.timeline"
local data=require "game.content.foundation.weather"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local LAPS={3,5,7,9,11}
local rain=profile.for_track("machine_reign")
local snow=profile.for_track("frostfire_run")

-- Seeded streams: reproducible, and neighbouring seeds do not give neighbouring numbers.
do
    local a,b=rng.new(483927,1),rng.new(483927,1)
    for _=1,50 do check(rng.next(a)==rng.next(b),"the same seed gives the same stream") end
    local first={}
    for seed=1,64 do first[#first+1]=rng.next(rng.new(seed,1)) end
    local sorted=true
    for i=2,#first do if first[i]<first[i-1] then sorted=false end end
    check(not sorted,"neighbouring seeds are not ordered (no weak first draw)")
    local buckets={0,0,0,0}
    for seed=1,2000 do local v=rng.next(rng.new(seed,1));local i=math.floor(v*4)+1;buckets[i]=buckets[i]+1 end
    for _,n in ipairs(buckets) do check(n>420 and n<580,"the stream is evenly spread ("..n..")") end
    local same_first=0
    for seed=1,200 do if rng.next(rng.new(seed,1))==rng.next(rng.new(seed,2)) then same_first=same_first+1 end end
    check(same_first==0,"streams of one seed are independent")
    -- SplitMix64 (Vigna): the first four 64-bit outputs of published seeds, and the 53-bit float the extension's random() returns.
    -- Computed independently with Python big integers; a port that differs on any platform fails here.
    local vectors={
        [0]={"e220a8397b1dcdaf","6e789e6aa1b965f4","06c45d188009454f","f88bb8a8724c81ec"},
        [1]={"910a2dec89025cc1","beeb8da1658eec67","f893a2eefb32555e","71c18690ee42c90b"},
        [1234567]={"599ed017fb08fc85","2c73f08458540fa5","883ebce5a3f27c77","3fbef740e9177b3f"},
        [483927]={"eefa448e13b36d3d","e97b4fbfe5f1d728","f3ddbe1926d802c5","2e95b97490292168"},
        [9007199254740991]={"24b94facefb6559f","30c3f2f9b73ff198","8784e19b83f9875c","41703b1e34340ac6"}}
    for seed,list in pairs(vectors) do
        local r=rng.raw(seed)
        for i,hex in ipairs(list) do
            local a,b,c,d=rng.next64(r)
            check(string.format("%04x%04x%04x%04x",d,c,b,a)==hex,"SplitMix64 output "..i.." of seed "..seed.." matches the reference")
        end
    end
    local floats={[0]={0.8833108082136426,0.43152799704850997,0.026433771592597743},[1]={0.5665615751722809,0.7457817572627011,0.9710027535867962},
        [1234567]={0.3500795420214081,0.17364409667091263,0.5322073040624192}}
    for seed,list in pairs(floats) do
        local r=rng.raw(seed)
        for i,value in ipairs(list) do check(rng.next(r)==value,"SplitMix64 float "..i.." of seed "..seed.." is the extension's random()") end
    end
    for i=1,100 do local s=rng.weather_seed(i,"machine_reign");check(s>=100000 and s<=999999 and s==math.floor(s),"readable weather seed") end
    check(rng.weather_seed(5,"machine_reign")==rng.weather_seed(5,"machine_reign"),"the weather seed of a race seed is stable")
    check(rng.weather_seed(5,"machine_reign")~=rng.weather_seed(5,"frostfire_run"),"another track gets another weather seed")
    local weights={a=1,b=1,c=2}
    local counts={a=0,b=0,c=0}
    local r=rng.new(11,3)
    for _=1,4000 do local pick=rng.pick(r,weights);counts[pick]=counts[pick]+1 end
    check(counts.c>1800 and counts.c<2200 and counts.a>800 and counts.b>800,"weighted picks follow their weights")
    check(rng.pick(rng.new(1,1),{a=1},{b=true})==nil,"nothing allowed gives nil")
end

-- Profiles: data driven, with a safe default.
do
    check(#rain.rungs==7 and rain.rungs[1].id=="clear" and rain.rungs[4].id=="drizzle" and rain.rungs[7].id=="heavy_rain","the rain ladder runs clear to heavy rain through the first drops")
    check(#snow.rungs==6 and snow.rungs[1].id=="clear_cold" and snow.rungs[3].id=="flurries" and snow.rungs[6].id=="heavy_snow","the snow ladder runs clear-cold to heavy snow through the first flakes")
    local total=0
    for _,entry in ipairs(rain.scenarios) do total=total+entry.weight;check(profile.data.scenarios[entry.id].family~="snow","a rain track has no snow scenario") end
    check(math.abs(total-1)<1e-9 and #rain.scenarios==9,"rain track weights are normalised")
    for _,entry in ipairs(snow.scenarios) do check(profile.data.scenarios[entry.id].family~="rain","a snow track has no rain scenario") end
    local default=profile.for_track("a_track_without_a_profile")
    check(#default.scenarios==1 and default.scenarios[1].id=="stable_clear" and not default.declared,"a track without a profile is a dry clear race")
    local only=profile.resolve({ladder="rain",allowed_weather={"clear","cloudy"},scenarios={rain_front=1,stable_clear=1,light_snow=1}},"test")
    check(#only.scenarios==1 and only.scenarios[1].id=="stable_clear","scenarios that need unallowed states are dropped")
    local odd=profile.resolve({ladder="snow",allowed_weather={"clear_cold","cloudy","light_snow"},scenarios={heavy_snow=1,snow_front=1,light_snow=1}},"odd")
    local ids={};for _,e in ipairs(odd.scenarios) do ids[e.id]=true end
    check(ids.light_snow and not ids.heavy_snow,"a scenario whose peak is not allowed cannot run")
    check(profile.allows(rain,"heavy_rain") and not profile.allows(rain,"heavy_snow") and not profile.allows(snow,"rain"),"override menu respects the track")
end

-- Test A / B: identical seed -> identical timeline; other seeds -> other timelines.
local function same(a,b)
    if a.scenario~=b.scenario or #a.keyframes~=#b.keyframes then return false end
    for i,key in ipairs(a.keyframes) do
        local o=b.keyframes[i]
        if key.progress~=o.progress or key.state~=o.state or key.speed~=o.speed or key.intensity~=o.intensity then return false end
    end
    return a.initial.wetness==b.initial.wetness and a.initial.snow==b.initial.snow and a.cloud_bias==b.cloud_bias
end
for _,track in ipairs({rain,snow}) do
    for _,laps in ipairs(LAPS) do
        for seed=100,140 do
            check(same(timeline.generate(track,seed,laps),timeline.generate(track,seed,laps)),"A: the same seed gives the same timeline")
        end
    end
    local distinct,scenarios={},{}
    for seed=1,300 do
        local t=timeline.generate(track,seed,7)
        distinct[timeline.describe(t):gsub("^seed=%d+ ","")]=true
        scenarios[t.scenario]=true
    end
    local n=0;for _ in pairs(distinct) do n=n+1 end
    check(n>=60,"B: different seeds give many different timelines ("..n..")")
    local s=0;for _ in pairs(scenarios) do s=s+1 end
    check(s==#track.scenarios,"B: every scenario of the profile shows up over 300 seeds")
end

-- Test C / D: only allowed states, only neighbouring steps, ordered and inside the race, at every length.
local seen_state={}
for _,track in ipairs({rain,snow}) do
    for _,laps in ipairs(LAPS) do
        for seed=1,400 do
            local t=timeline.generate(track,seed*7919,laps,{lap_seconds=100})
            local problems=timeline.problems(t,track)
            check(#problems==0,"C/D: "..track.id.." laps "..laps.." seed "..(seed*7919)..": "..table.concat(problems,"; "))
            for _,key in ipairs(t.keyframes) do
                check(track.allowed[key.state],"C: an allowed state only")
                local kind=data.states[key.state].kind
                check(kind=="dry" or (track.ladder=="rain" and kind=="rain") or (track.ladder=="snow" and kind=="snow"),"C: no rain on a snow track and no snow on a rain track")
                check(key.progress<=data.timing.end_margin+1e-9,"keyframes end before the finish line")
                seen_state[track.id..":"..key.state]=true
            end
            local floor=data.timing.min_step_seconds/t.race_seconds
            for i=2,#t.keyframes do
                local gap=t.keyframes[i].progress-t.keyframes[i-1].progress
                check(gap>=floor*.5 or t.keyframes[i].progress>=data.timing.end_margin-1e-9,"steps are never faster than half the minimum step ("..gap..")")
            end
        end
    end
end
for _,state in ipairs({"clear","partly_cloudy","cloudy","drizzle","light_rain","rain","heavy_rain"}) do check(seen_state["machine_reign:"..state],"the rain ladder reaches "..state) end
for _,state in ipairs({"clear_cold","cloudy","flurries","light_snow","snow","heavy_snow"}) do check(seen_state["frostfire_run:"..state],"the snow ladder reaches "..state) end

-- Frequencies follow the track profile, a dry race is a full scenario, and a bigger event is the exception.
do
    local counts,total={},3000
    for seed=1,total do
        local t=timeline.generate(rain,seed*31+5,7)
        counts[t.scenario]=(counts[t.scenario] or 0)+1
    end
    for _,entry in ipairs(rain.scenarios) do
        local share=(counts[entry.id] or 0)/total
        check(math.abs(share-entry.weight)<.035,entry.id.." follows its weight ("..share.." vs "..entry.weight..")")
    end
    local calm=(counts.stable_clear+counts.stable_cloudy+counts.changing_clouds)/total
    local big=(counts.rain_front+counts.storm)/total
    check(calm>.25 and calm<.36,"Thunderforge: a dry or cloud-only race is still a third of the races ("..calm..")")
    check(big>.22 and big<.35,"a front or a storm is a quarter of the races ("..big..")")
end

-- Every track of the game: its profile is honoured (1000+ seeds each), nothing outside it ever appears, all five race lengths hold up,
-- and weather is never mandatory: a fully clear race and a fully cloudy one are always among the outcomes.
do
    local ids={}
    for id in pairs(data.profiles) do ids[#ids+1]=id end
    table.sort(ids)
    check(#ids==5,"every track of the game has a weather profile")
    for _,id in ipairs(ids) do
        local p=profile.for_track(id)
        local counts,total={},2000
        for seed=1,total do
            local t=timeline.generate(p,seed*37+11,LAPS[seed%#LAPS+1],{lap_seconds=95})
            counts[t.scenario]=(counts[t.scenario] or 0)+1
            check(#timeline.problems(t,p)==0,id..": every timeline is legal ("..t.scenario..")")
            for _,key in ipairs(t.keyframes) do check(p.allowed[key.state],id..": only the track's own weather ("..key.state..")") end
        end
        for _,entry in ipairs(p.scenarios) do
            local share=(counts[entry.id] or 0)/total
            check(math.abs(share-entry.weight)<.04,id..": "..entry.id.." follows its weight ("..string.format("%.3f",share).." vs "..entry.weight..")")
        end
        local dry=0
        for name,n in pairs(counts) do if data.scenarios[name].family=="dry" then dry=dry+n end end
        -- the brief's starting distribution: rain tracks 35 / 30 / 25 / 10 % (dry / light / front / intense), snow tracks 25 / 35 / 30 / 10 %; each track tunes its own climate
        local groups={dry=0,light=0,front=0,intense=0}
        for name,n in pairs(counts) do local g=data.scenarios[name].group;groups[g]=groups[g]+n/total end
        for group,target in pairs(data.profiles[id].targets) do
            check(math.abs(groups[group]-target)<.04,id..": group "..group.." follows its target ("..string.format("%.3f",groups[group]).." vs "..target..")")
        end
        check(dry/total>=.22 and dry/total<=.45,id..": a quarter to 45% of the races bring no precipitation ("..string.format("%.2f",dry/total)..")")
        check((counts.stable_clear or 0)/total>=.06 and (counts.stable_cloudy or 0)/total>=.08,id..": a fully clear race and a fully cloudy race both stay possible")
        for _,laps in ipairs(LAPS) do
            for seed=1,60 do
                check(#timeline.problems(timeline.generate(p,seed*131,laps,{lap_seconds=95}),p)==0,id..": legal at "..laps.." laps")
            end
        end
    end
end

-- The difficulty does not choose the weather: only the lap count shapes the timeline, never its scenario or its chance of rain.
do
    for seed=1,200 do
        local base=timeline.generate(rain,seed,3).scenario
        for _,laps in ipairs(LAPS) do check(timeline.generate(rain,seed,laps).scenario==base,"the scenario does not depend on the race length") end
    end
    local rainy={}
    for _,laps in ipairs(LAPS) do
        local n=0
        for seed=1,600 do
            local t=timeline.generate(rain,seed,laps)
            for _,key in ipairs(t.keyframes) do if data.states[key.state].kind=="rain" then n=n+1;break end end
        end
        rainy[laps]=n
    end
    check(math.abs(rainy[3]-rainy[11])<=45,"a short race rains as often as a long one ("..rainy[3].." / "..rainy[11]..")")
end

-- Race length: a three-lap race has at most one event; the same scenario compresses instead of disappearing.
do
    for seed=1,300 do
        local short=timeline.generate(rain,seed,3,{scenario="unstable"})
        check(#short.events<=1,"a three-lap race has no repeated showers")
        local long=timeline.generate(rain,seed,11,{scenario="unstable"})
        check(#long.events<=3,"at most three showers")
    end
    local multi=0
    for seed=1,300 do if #timeline.generate(rain,seed,11,{scenario="unstable"}).events>=2 then multi=multi+1 end end
    check(multi>60,"a long race can have several showers")
    local wander_short,wander_long=0,0
    for seed=1,300 do
        wander_short=math.max(wander_short,#timeline.generate(rain,seed,3,{scenario="changing_clouds"}).keyframes)
        wander_long=math.max(wander_long,#timeline.generate(rain,seed,11,{scenario="changing_clouds"}).keyframes)
    end
    check(wander_short<=3 and wander_long>=4,"cloud changes follow the race length ("..wander_short.." / "..wander_long..")")
end

-- Internal variation inside one scenario (event start, length, peak, speed) and the forced heavy-rain case.
do
    local starts,peaks,speeds={},{},{}
    for seed=1,300 do
        local t=timeline.generate(rain,seed,9,{scenario="rain_front"})
        local e=t.events[1]
        starts[#starts+1]=e.start;peaks[e.peak]=true
        speeds[#speeds+1]=t.keyframes[#t.keyframes].speed
    end
    local lo,hi=1,0
    for _,v in ipairs(starts) do lo,hi=math.min(lo,v),math.max(hi,v) end
    check(hi-lo>.25,"the same scenario starts at very different moments")
    check(peaks.light_rain and peaks.rain and peaks.heavy_rain,"the same scenario peaks at different strengths")
    local forced=timeline.generate(rain,12,9,{scenario="rain_front",peak="heavy_rain"})
    local path={}
    for _,key in ipairs(forced.keyframes) do path[#path+1]=key.state end
    local text=table.concat(path,">")
    check(text:find("cloudy>drizzle>light_rain>rain>heavy_rain",1,true),"heavy rain is reached through every rung, first drops included: "..text)
    local clearing=timeline.generate(rain,3,5,{scenario="clearing_rain"})
    check(clearing.initial.wetness>.4 and clearing.keyframes[1].progress==0,"a race that starts in rain starts on a wet road")
    check(timeline.generate(rain,3,5,{scenario="stable_clear"}).initial.wetness==0,"a dry race starts dry")
    check(not pcall(timeline.generate,snow,3,5,{scenario="rain_front"}),"a rain scenario cannot be forced on a snow track")
    local winter=timeline.generate(snow,9,7,{scenario="snow_front",peak="heavy_snow"})
    local last=winter.events[1]
    check(last.peak=="heavy_snow","the snow front can peak in heavy snow")
    local forced_state=timeline.forced(rain,"heavy_rain",1,5)
    check(forced_state.initial.wetness==1 and #forced_state.keyframes==1 and #timeline.problems(forced_state,rain)==0,"a forced state is a sound one-key timeline")
end
print('WEATHER TIMELINE PASS: '..checks..' seed, profile, variation, fairness and transition assertions')
