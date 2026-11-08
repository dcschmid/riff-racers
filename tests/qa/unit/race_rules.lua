local difficulty=require "game.core.race.difficulty"
local manager=require "game.core.race.manager"
local query=require "game.core.track.query"
local roster=require "game.core.racers.roster"
local fixtures=require "tests.fixtures"
local function race(laps,count)
    local track=query.prepare(fixtures.loop({laps=laps or 3}))
    local r=manager.new(track,count or 12)
    manager.start(r);manager.step(r,3.1)
    return r
end
local function cross(r,id,gate,reverse,offset)
    local g=r.track.checkpoints[gate];local sign=reverse and -1 or 1;offset=offset or 0
    manager.step(r,1/60)
    manager.progress(r,id,g.x-g.nx*sign+g.nz*offset,g.z-g.nz*sign-g.nx*offset,
        g.x+g.nx*sign+g.nz*offset,g.z+g.nz*sign-g.nx*offset)
end
local function lap(r,id)
    for gate=2,#r.track.checkpoints do cross(r,id,gate) end
    cross(r,id,1)
end
return function()
    describe("Race rules",function()
        for i,d in ipairs(difficulty.data) do
            test(d.id.." has twelve unique drivers and correct laps",function()
                local track=fixtures.loop();local source_laps=track.laps
                assert_equal(d.racer_count,12);assert_equal(d.lap_count,2*i+1)
                assert_equal(difficulty.grid(track,d.id),12)
                assert_equal(difficulty.track(track,d.id).laps,2*i+1);assert_equal(track.laps,source_laps)
                local entries=roster.resolve(12,{{driver_id="mika_blaze"}});local ids={}
                for _,e in ipairs(entries) do assert_nil(ids[e.driver]);ids[e.driver]=true end
                assert_equal(#entries,12);assert_equal(entries[1].driver,"mika_blaze")
            end)
        end
        test("start pause and countdown are guarded",function()
            local r=manager.new(query.prepare(fixtures.loop()),12)
            assert_equal(r.phase,"ready");cross(r,1,2);assert_equal(r.drivers[1].passed,0)
            manager.start(r);manager.start(r);assert_equal(r.phase,"countdown")
            r.paused=true;manager.step(r,10);assert_equal(r.countdown,3)
            r.paused=false;manager.step(r,3.1);assert_equal(r.phase,"racing")
        end)
        test("finish shortcuts reverse and off-width gates grant no lap",function()
            local r=race();cross(r,1,1);cross(r,1,3);cross(r,1,2,true);cross(r,1,2,false,100)
            assert_equal(r.drivers[1].passed,0);assert_equal(r.drivers[1].laps,0)
            assert_false(r.drivers[1].finished)
        end)
        test("valid ordered lap counts once and recovery grants no credit",function()
            local r=race();lap(r,1);cross(r,1,1)
            assert_equal(r.drivers[1].laps,1)
            local passed,next_gate=r.drivers[1].passed,r.drivers[1].next_gate
            manager.recovery_spawn(r,1)
            assert_equal(r.drivers[1].passed,passed);assert_equal(r.drivers[1].next_gate,next_gate)
        end)
        test("finish is immutable and global end waits for the entire field",function()
            local r=race(1,2);lap(r,2)
            local finished_at=r.drivers[2].finish_time
            assert_equal(r.phase,"racing");lap(r,2)
            assert_equal(r.drivers[2].laps,1);assert_equal(r.drivers[2].finish_time,finished_at)
            lap(r,1);assert_equal(r.phase,"finished");assert_equal(r.finish_order[1],2)
            assert_equal(r.drivers[2].position,1);assert_equal(r.drivers[1].position,2)
        end)
    end)
end
