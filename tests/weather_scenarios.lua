-- The weather test matrix: every scenario a track can run, at all five race lengths (3, 5, 7, 9, 11 laps), several seeds each, played through the
-- real weather manager to the finish line. Pure Lua: `python3 tools/validation/run_lua.py tests/weather_scenarios.lua`.
local manager=require "game.core.weather.manager"
local timeline=require "game.core.weather.timeline"
local profile=require "game.core.weather.profile"
local data=require "game.content.foundation.weather"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local LAPS={3,5,7,9,11}
local LAP_SECONDS=95
local DT=.25

-- Plays a whole race at a steady pace; returns the extremes of what the road and the sky went through.
local function play(track,seed,laps,scenario,peak)
    local w=manager.new(track,{seed=seed,laps=laps,lap_seconds=LAP_SECONDS,scenario=scenario,peak=peak})
    local race_seconds=laps*LAP_SECONDS
    local out={w=w,max_precip=0,max_wet=0,max_snow=0,min_grip=1,changes=0,states={},first=w.current_state,start_wet=w.road_wetness,start_snow=w.snow_amount}
    local last=w.current_state
    for t=0,race_seconds,DT do
        manager.step(w,DT,math.min(1,t/race_seconds))
        out.max_precip=math.max(out.max_precip,w.precipitation)
        out.max_wet=math.max(out.max_wet,w.road_wetness);out.max_snow=math.max(out.max_snow,w.snow_amount)
        out.min_grip=math.min(out.min_grip,w.gameplay.grip)
        check(w.road_wetness>=0 and w.road_wetness<=1 and w.snow_amount>=0 and w.snow_amount<=1 and w.precipitation>=0 and w.precipitation<=1,"every channel stays in 0..1")
        if w.current_state~=last then out.changes=out.changes+1;out.states[#out.states+1]=w.current_state;last=w.current_state end
    end
    out.final=w.current_state
    return out
end

local ids={}
for id in pairs(data.profiles) do ids[#ids+1]=id end
table.sort(ids)
for _,track in ipairs(ids) do
    local p=profile.for_track(track)
    local names={}
    for name in pairs(data.scenarios) do if profile.can_run(p,name) then names[#names+1]=name end end
    table.sort(names)
    for _,name in ipairs(names) do
        local def=data.scenarios[name]
        for _,laps in ipairs(LAPS) do
            local class=timeline.length_class(laps)
            for seed=1,6 do
                local t=timeline.generate(p,seed*911+laps,laps,{scenario=name,lap_seconds=LAP_SECONDS})
                local what=track.." "..name.." "..laps.." laps seed "..seed
                check(#timeline.problems(t,p)==0,what..": a legal timeline ("..table.concat(timeline.problems(t,p),"; ")..")")
                check(t.keyframes[#t.keyframes].progress<=data.timing.end_margin+1e-9,what..": ends before the finish line")
                check(#t.events<=class.max_events,what..": at most "..class.max_events.." events in a "..class.id.." race")
                local top,bottom=0,math.huge
                for _,k in ipairs(t.keyframes) do top=math.max(top,k.rung);bottom=math.min(bottom,k.rung) end
                check(top-t.start_rung<=class.max_climb,what..": the front climbs at most "..class.max_climb.." steps in a "..class.id.." race ("..(top-t.start_rung)..")")
                local r=play(track,seed*911+laps,laps,name)
                if def.family=="dry" then
                    check(r.max_precip==0 and r.max_wet==0 and r.max_snow==0,what..": a dry scenario never rains or snows")
                    check(r.min_grip==1,what..": and the grip never changes")
                else
                    check(r.max_precip>0 or def.pattern=="event" and name:find("^clearing"),what..": a precipitation scenario brings precipitation")
                    check(r.min_grip>=(def.family=="snow" and .70 or .84)-1e-9,what..": the grip stays inside the brief's range ("..string.format("%.3f",r.min_grip)..")")
                end
                if name=="stable_clear" then check(#t.keyframes==1 and r.changes==0 and (r.final=="clear" or r.final=="clear_cold"),what..": clear all race") end
                if name=="stable_cloudy" then check(#t.keyframes==1 and r.changes==0 and r.final=="cloudy",what..": cloudy all race") end
                if name:find("^clearing") then
                    check(r.start_wet+r.start_snow>.3,what..": starts on a wet or white road")
                    check(r.final~=p.rungs[#p.rungs].id,what..": the weather clears")
                end
                if def.pattern=="event" and not name:find("^clearing") then
                    check(#t.events>=1 and t.events[1].start>=0 and t.events[1].finish_at<=1,what..": has an event inside the race")
                end
            end
        end
    end
end

-- Heavy rain / heavy snow as a forced peak: reachable at every length, always through every rung in between.
for _,case in ipairs({{"machine_reign","rain_front","heavy_rain"},{"frostfire_run","snow_front","heavy_snow"}}) do
    local track,scenario,peak=case[1],case[2],case[3]
    local p=profile.for_track(track)
    for _,laps in ipairs(LAPS) do
        for seed=1,6 do
            local t=timeline.generate(p,seed*1319,laps,{scenario=scenario,peak=peak,lap_seconds=LAP_SECONDS})
            check(#timeline.problems(t,p)==0,track.." forced "..peak.." at "..laps.." laps is legal")
            local reached=false
            for _,k in ipairs(t.keyframes) do if k.state==peak then reached=true end end
            check(reached,track.." forced "..peak.." is reached at "..laps.." laps")
            local r=play(track,seed*1319+1,laps,scenario,peak)
            check(r.max_precip>.9,track.." "..peak.." really pours at "..laps.." laps ("..string.format("%.2f",r.max_precip)..")")
        end
    end
end

-- Natural races: a short race rarely climbs to the top, a long one does; and the climb is bounded by the length class.
for _,track in ipairs({"machine_reign","frostfire_run"}) do
    local p=profile.for_track(track)
    local scenario=track=="machine_reign" and "rain_front" or "snow_front"
    local top_short,top_long=0,0
    for seed=1,200 do
        local a=timeline.generate(p,seed*61,3,{scenario=scenario,lap_seconds=LAP_SECONDS})
        local b=timeline.generate(p,seed*61,11,{scenario=scenario,lap_seconds=LAP_SECONDS})
        for _,k in ipairs(a.keyframes) do if k.rung==#p.rungs then top_short=top_short+1;break end end
        for _,k in ipairs(b.keyframes) do if k.rung==#p.rungs then top_long=top_long+1;break end end
    end
    check(top_long>=top_short*1.5 and top_short<top_long,track..": a three-lap front reaches its top "..top_short.." of 200 times, an eleven-lap one "..top_long)
end
print("WEATHER SCENARIOS PASS: "..checks.." scenario x race-length assertions")
