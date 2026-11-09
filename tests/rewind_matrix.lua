-- Real full-field race logic on analytic ground; native Bullet/render evidence is separate.
local field=require "tests.weather_field"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local recorder=require "game.core.rewind.recorder"
local playback=require "game.core.rewind.playback"
local C=require "game.core.rewind.config"
local tracks={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
if arg and #arg>0 then tracks=arg end
for _,id in ipairs(tracks) do
    for _,laps in ipairs({3,11}) do
        local entry=catalog.track(id)
        local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
        local begin=os.clock()
        local result=field.run{world=world,track=entry.runtime,difficulty=laps==3 and "warm_up" or "legendary_set",seed=731,laps=laps,max_seconds=laps*180,
            weather={seed=731,laps=laps,scenario=id=="frostfire_run" and "heavy_snow" or id=="cathedral_of_ash" and "rain_front" or "storm"},telemetry=true,
            on_tick=function(s)
                assert(s.rewind.count<=s.rewind.capacity and #s.rewind.clips<=C.max_clips and s.rewind.bytes<=C.budget)
            end}
        local s=result.session
        assert(result.finished,id.." race did not finish")
        local clips=recorder.finish(s.rewind)
        local before={};for i,k in ipairs(s.karts) do before[i]={k.x,k.y,k.z,s.race.drivers[i].finish_time,s.scoring[i].total} end
        local p=playback.new(s,clips);local frames=0
        if p then while playback.step(p,1/60) do frames=frames+1;assert(frames<4000) end end
        for i,k in ipairs(s.karts) do assert(k.x==before[i][1] and k.y==before[i][2] and k.z==before[i][3] and s.race.drivers[i].finish_time==before[i][4] and s.scoring[i].total==before[i][5]) end
        print(string.format("REWIND_MATRIX track=%s laps=%d racers=%d finished=true clips=%d frames=%d race_seconds=%.2f cpu_seconds=%.3f peak_KiB=%.2f weather=%s",id,laps,#s.karts,#clips,frames,result.elapsed,os.clock()-begin,s.rewind.peak/1024,s.weather.current_state))
        p=nil;clips=nil
        collectgarbage("collect");local retained=collectgarbage("count")
        recorder.discard(s.rewind);collectgarbage("collect")
        local buffers=retained-collectgarbage("count")
        assert(buffers<16*1024,"Replay buffers exceeded 16 MiB")
        print(string.format("REWIND_MATRIX_HEAP track=%s laps=%d buffer_KiB=%.2f",id,laps,buffers))
    end
end
