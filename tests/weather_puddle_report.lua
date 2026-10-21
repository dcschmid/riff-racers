-- Puddle exposure report: one full 12-driver race under a forced wet road in the analytic stand-in, with how long every driver spent in standing water
-- (seconds with depth > 0.05, and the mean depth then). The same road is under every kart; what differs is the line a driver takes.
-- Run: python3 tools/validation/run_lua.py tests/weather_puddle_report.lua <track> <difficulty> <race_seed> <laps> [spec]
--   spec = comma list of  state=heavy_rain  wetness=0..1  puddles=0 (the AI ignores puddles: data ai.puddle.enabled=false)  seed=N
-- e.g.  iron_chorus headliner 731 3 state=heavy_rain       iron_chorus headliner 731 3 state=heavy_rain,puddles=0
local field=require "tests.weather_field"
local data=require "game.content.foundation.weather"
local catalog=require "game.content.catalog"
local args=ARGS or {}
local id,mode,race_seed,laps=args[1] or "iron_chorus",args[2] or "headliner",tonumber(args[3]) or 731,tonumber(args[4]) or 3
local spec={}
for part in string.gmatch(args[5] or "","[^,]+") do
    local key,value=part:match("^([%w_]+)=(.+)$")
    if key then spec[key]=tonumber(value) or value else spec[part]=true end
end
if spec.puddles==0 and data.ai.puddle then data.ai.puddle.enabled=false end
local item=catalog.track(id)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)
local options={race_seed=race_seed,seed=spec.seed,override={state=spec.state or "heavy_rain",wetness=spec.wetness}}
local seconds,depth_sum,dodge={}, {}, {}
for i=1,12 do seconds[i],depth_sum[i],dodge[i]=0,0,0 end
local began=os.clock()
local result=field.run{world=world,track=track,difficulty=mode,seed=race_seed,weather=options,laps=laps,
    on_tick=function(session,tick)
        for i=1,#session.karts do
            local st=session.puddle_state[i]
            if st and st.depth>.05 and not session.race.drivers[i].finished then seconds[i]=seconds[i]+1/60;depth_sum[i]=depth_sum[i]+st.depth/60 end
            if session.ai[i].puddle_dodging then dodge[i]=dodge[i]+1/60 end
        end
    end}
local s=field.summary(result)
local total,total_depth,total_dodge=0,0,0
print(string.format("PUDDLE_FIELD track=%s difficulty=%s laps=%d puddles=%d ai_avoids=%s finished=%d/%d mean=%.2f best=%.2f worst=%.2f walls=%d spins=%d recoveries=%d contacts=%d wall_clock=%.1f",
    id,mode,laps,#result.session.puddles,tostring(not (data.ai.puddle and data.ai.puddle.enabled==false) and data.ai.puddle~=nil),s.finished,s.n,s.mean,s.best,s.worst,s.walls,s.spins,s.recoveries,s.contacts,os.clock()-began))
for _,d in ipairs(result.drivers) do
    total=total+seconds[d.id];total_depth=total_depth+depth_sum[d.id];total_dodge=total_dodge+dodge[d.id]
    print(string.format("PUDDLE_DRIVER id=%d driver=%s time=%.2f in_water_s=%.2f depth_s=%.2f dodging_s=%.1f walls=%d recoveries=%d",d.id,d.driver or "?",d.finish_time,seconds[d.id],depth_sum[d.id],dodge[d.id],d.walls,d.recoveries))
end
print(string.format("PUDDLE_TOTAL in_water_s=%.2f depth_s=%.2f dodging_s=%.1f",total,total_depth,total_dodge))
assert(result.finished,"field failed to finish")
