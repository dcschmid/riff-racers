-- Paired production simulations (as tests/rewind_isolation.lua): binding the character reaction controller, with real clip states behind its sink,
-- must never change driving, race, scoring or grudge state. Both sessions run the same seeded race tick by tick; every kart value is compared.
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local harness=require 'tests.lap_harness'
local catalog=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local controller=require 'game.core.reactions.controller'
local motion=require 'game.core.racers.driver_motion'
local data=require 'game.content.foundation.reactions'
local fired_total=0
local SECONDS=tonumber(os.getenv('RIFF_ISOLATION_SECONDS') or '') or 40          -- 40 s in validate; a full race length for the long check
local ONLY=os.getenv('RIFF_ISOLATION_TRACK')
for _,entry in ipairs(catalog.tracks) do if not ONLY or entry.id==ONLY then
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local function make()
        return runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty='legendary_set',seed=731,weather={seed=731,laps=11}})
    end
    local a,b=make(),make()
    -- real clip states behind the sink, exactly what racers/view.lua does
    local extra={};for key,clip in pairs(data.clips.seated) do extra['react_'..key]=clip end
    local states={};for i=1,#a.karts do states[i]=motion.new(extra) end
    local rc=controller.bind(a,3,731)
    rc.sink=function(i,req) return motion.react(states[i],req) end
    manager.start(a.race);manager.start(b.race)
    for tick=1,SECONDS*60 do
        for _,s in ipairs({a,b}) do
            runtime.step(s,nil,1/60,true)
            for i,k in ipairs(s.karts) do harness.clamp_walls(s.track,k,s,i);harness.clamp_corridor(s,k,i) end
        end
        controller.step(a,1/60)
        for i,k in ipairs(a.karts) do motion.step(states[i],1/60,k.speed,k.visual_steer or 0,{phase=a.race.phase,grounded=k.grounded,drifting=k.drifting}) end
        if tick%30==0 then
            for i,k in ipairs(a.karts) do
                local other=b.karts[i]
                for _,key in ipairs({'x','y','z','vx','vy','vz','yaw','speed','groove','remix_time','steer','visual_steer','boost_time','roll','pitch'}) do
                    assert(k[key]==other[key],entry.id..' reactions changed '..key..' at '..tick..' kart '..i)
                end
                local da,db=a.race.drivers[i],b.race.drivers[i]
                assert(da.laps==db.laps and da.passed==db.passed and da.position==db.position and da.finished==db.finished and da.progress==db.progress)
                assert(a.scoring[i].total==b.scoring[i].total)
                assert(a.ai[i].state==b.ai[i].state)
                for j,rec in pairs(a.rivalry and a.rivalry.rows[i] or {}) do assert(b.rivalry.rows[i][j].v==rec.v,'a grudge value changed') end
            end
        end
    end
    fired_total=fired_total+rc.stats.fired
    print('REACTIONS_ISOLATION track='..entry.id..' seconds='..SECONDS..' racers=12 result=bit_identical reactions_played='..rc.stats.fired..' evaluated='..(function() local n=0;for _,v in pairs(rc.stats.attempts) do n=n+v end;return n end)())
    a=nil;b=nil;collectgarbage('collect')
end end
assert(fired_total>0,'the isolation test must actually play reactions')
print('REACTIONS ISOLATION PASS: five tracks, twelve racers, kart/race/score/AI/grudge state bit-identical with the controller bound ('..fired_total..' reactions played)')
