-- Synthetic recorder saturation using the production twelve-kart/weather schema, not a race or hardware benchmark.
local runtime=require 'game.main.runtime'
local harness=require 'tests.lap_harness'
local catalog=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local recorder=require 'game.core.rewind.recorder'
local C=require 'game.core.rewind.config'
local entry=catalog.track('frostfire_run')
local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
local s=runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty='legendary_set',seed=731,weather={seed=731,laps=11}})
for _,k in ipairs(s.karts) do
    k.pit={state="PIT_SERVICING",bay=1,stop=100,s=100,service=.5,duration=3,due=3,fitted=false}
    k.road_local={road_wetness=.5,snow_amount=.6,snow_packed=.4}
    k.rewind_clip="steer_left";k.rewind_cursor=.5;k.rewind_gesture="react_nod";k.rewind_gesture_cursor=.5
end
collectgarbage('collect');local baseline=collectgarbage('count');local start=os.clock()
local kinds={'jump','shortcut','collision','rivalry','drift','pass'}
for tick=1,1200*60 do
    s.race.elapsed=tick/60;s.clock.time=s.race.elapsed
    recorder.step(s.rewind,s)
    if tick%600==0 then
        recorder.event(s.rewind,{kind=kinds[tick/600%6+1],driver=1,score=70+tick/72000,time=s.race.elapsed,lap=1})
    end
end
collectgarbage('collect');local retained=collectgarbage('count')-baseline
assert(retained<16384,'Actual production snapshot heap exceeds 16 MiB')
print(string.format('REWIND_SATURATION seconds=1200 racers=12 clips=%d retained_KiB=%.2f cpu_ms=%.3f accounted_peak_KiB=%.2f',#s.rewind.clips,retained,(os.clock()-start)*1000,s.rewind.peak/1024))
recorder.discard(s.rewind);collectgarbage('collect')
print(string.format('REWIND_SATURATION discarded_delta_KiB=%.2f',collectgarbage('count')-baseline))
