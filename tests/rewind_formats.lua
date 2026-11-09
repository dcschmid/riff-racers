-- Lifecycle/format matrix, not twenty-five fully driven races (full races live in rewind_matrix.lua).
local catalog=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local runtime=require 'game.main.runtime'
local harness=require 'tests.lap_harness'
local difficulty=require 'game.core.race.difficulty'
local weather=require 'game.core.weather.manager'
local recorder=require 'game.core.rewind.recorder'
local playback=require 'game.core.rewind.playback'
local events=require 'game.core.audio.events'
local count=0
for _,entry in ipairs(catalog.tracks) do
    for _,d in ipairs(difficulty.data) do
        local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
        local s=runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty=d.id,seed=731,weather={seed=731,laps=d.lap_count}})
        assert(#s.karts==12 and s.track.laps==d.lap_count)
        s.race.phase='racing'
        for tick=1,24*20 do
            s.race.elapsed=tick/20;s.clock.time=s.race.elapsed
            weather.step(s.weather,.05,tick/(24*20))
            recorder.step(s.rewind,s)
            if tick==160 then events.emit(s.bus,'jump_landing',{driver_id=1,quality='perfect',ramp_id='fixture',zone_id='fixture'}) end
            if tick==320 then events.emit(s.bus,'special_route_complete',{driver_id=1,route_id='fixture'}) end
        end
        local clips=recorder.finish(s.rewind,s);assert(#clips==2)
        local p=playback.new(s,clips);local frames=0
        while playback.step(p,1/60) do frames=frames+1;assert(frames<3000) end
        assert(s.race.elapsed==24 and s.race.drivers[1].laps==0 and not s.race.drivers[1].finished)
        assert(s.rewind.bytes<16*1024*1024)
        p.clip.kind="finish";p.anchor=nil
        require("game.core.rewind.director").pose(p)
        local line=s.track.points[s.track.checkpoints[1].node]
        assert(math.abs((p.anchor[1]-line.x)^2+(p.anchor[3]-line.z)^2-121)<1e-5,"finish camera belongs to the actual finish plane")
        recorder.discard(s.rewind);count=count+1
        p=nil;s=nil;collectgarbage('collect')
    end
end
assert(count==25)
print('Rewind formats: all five tracks x all five difficulties; twelve racers, weather channels, bounded clips, playback and isolation passed')
