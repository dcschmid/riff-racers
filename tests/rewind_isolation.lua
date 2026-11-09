-- Paired production simulations: enabling the recorder/detector must never change driving or race state.
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local harness=require 'tests.lap_harness'
local catalog=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
for _,entry in ipairs(catalog.tracks) do
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local function make()
        return runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty='legendary_set',seed=731,weather={seed=731,laps=11}})
    end
    local a,b=make(),make();b.rewind.closed=true
    manager.start(a.race);manager.start(b.race)
    for tick=1,40*60 do
        for _,s in ipairs({a,b}) do
            runtime.step(s,nil,1/60,true)
            for i,k in ipairs(s.karts) do harness.clamp_walls(s.track,k,s,i);harness.clamp_corridor(s,k,i) end
        end
        if tick%30==0 then
            for i,k in ipairs(a.karts) do
                local other=b.karts[i]
                for _,key in ipairs({'x','y','z','vx','vy','vz','yaw','speed','groove','remix_time'}) do assert(k[key]==other[key],entry.id..' recorder changed '..key..' at '..tick) end
                local da,db=a.race.drivers[i],b.race.drivers[i]
                assert(da.laps==db.laps and da.passed==db.passed and da.position==db.position and da.finished==db.finished)
                assert(a.scoring[i].total==b.scoring[i].total)
                for j,rec in pairs(a.rivalry and a.rivalry.rows[i] or {}) do assert(b.rivalry.rows[i][j].v==rec.v) end
            end
        end
    end
    print('REWIND_DRIVING_ISOLATION track='..entry.id..' seconds=40 racers=12 result=bit_identical')
    a=nil;b=nil;collectgarbage('collect')
end
