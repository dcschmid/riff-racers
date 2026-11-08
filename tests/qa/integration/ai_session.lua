local runtime=require "game.main.runtime"
local world=require "game.worlds.metal.world"
local fixtures=require "tests.fixtures"
local manager=require "game.core.race.manager"
local random=require "game.core.ai.random"
local rivalry=require "game.core.ai.rivalry"
local recovery=require "game.core.ai.recovery"
local function session() return runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="warm_up",seed=731}) end
return function()
    describe("AI session",function()
        test("twelve grid slots are unique and all AI produce finite progress",function()
            local s=session();local seen={}
            for _,d in ipairs(s.race.drivers) do assert_nil(seen[d.grid_slot]);seen[d.grid_slot]=true end
            assert_equal(#s.karts,12);assert_equal(s.track.laps,3)
            manager.start(s.race)
            for _=1,900 do runtime.step(s,{throttle=0,brake=0,steer=0},1/60,true) end
            assert_equal(s.race.phase,"racing")
            for i,k in ipairs(s.karts) do
                assert_equal(k.x,k.x);assert_greater_than(s.race.drivers[i].passed,0)
            end
        end)
        test("seeded decisions repeat without sharing another driver's stream",function()
            local a,b={random=random.seed(731,"mika_blaze")},{random=random.seed(731,"mika_blaze")}
            local other={random=random.seed(731,"jax_monroe")}
            for _=1,50 do random.next(other);assert_equal(random.next(a),random.next(b)) end
        end)
        test("stuck recovery eventually requests checkpoint-safe reset",function()
            local ai={time=0,stats={}};local k={grounded=true,speed=0,stuck=1,vx=0,vz=0,yaw=0}
            for _=1,1800 do ai.time=ai.time+1/60;recovery.step(ai,k,2,20,1/60,{recovery=1}) end
            assert_true(ai.hard_reset_requested);assert_false(ai.drift);assert_false(ai.boost)
        end)
        test("incident accumulation respects the authored grudge cap",function()
            local s=session();local rv=s.rivalry
            for _=1,30 do
                s.race.elapsed=s.race.elapsed+10
                rivalry.add(s,rv,2,3,100,{class="meaningful",confidence=1,reason="qa"})
            end
            assert_greater_than(rv.rows[2][3].v,0);assert_lte(rv.rows[2][3].v,rv.scale.cap)
        end)
    end)
end
