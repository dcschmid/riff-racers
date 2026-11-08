local manager=require "game.core.pit.manager"
local runtime=require "game.main.runtime"
local world=require "game.worlds.metal.world"
local fixtures=require "tests.fixtures"
local build=require "game.core.build_info"
return function()
    describe("Native QA pit service regression",function()
        test("authored exit marker cannot defer booking until after every bay",function()
            local s=runtime.new(world,require("game.worlds.metal.track"),fixtures.flat(),{difficulty="headliner",seed=731})
            local k=s.karts[1];local anchors=s.pit.anchors
            assert_greater_than(anchors.speed_end,anchors.bays[#anchors.bays].s)
            local station=anchors.speed_start+1
            for _,seg in ipairs(s.track.pitlane.segments) do
                if station>=seg.s and station<=seg.s+seg.length then
                    k.x,k.z=seg.x+seg.dx*(station-seg.s),seg.z+seg.dz*(station-seg.s)
                end
            end
            manager.request(s,1,k)
            manager.step(s,1,k,1/60);manager.step(s,1,k,1/60)
            assert_equal(k.pit.state,"PIT_APPROACH");assert_equal(k.pit.bay,1)
            manager.step(s,1,k,1/60)
            assert_greater_than(k.pit.stop,k.pit.s)
            assert_lte(manager.step(s,1,k,1/60),manager.cap(s.track,k.pit.s))
        end)
        test("startup scenario ignores configuration in a release engine",function()
            local old=build.is_development
            build.is_development=function() return false end
            local ok,value=pcall(require("game.main.qa_fixture").new,{})
            build.is_development=old
            assert_true(ok);assert_nil(value)
        end)
        test("leaving the lane before merge holds measured progress then releases on timeout",function()
            local s=runtime.new(world,require("game.worlds.metal.track"),fixtures.flat(),{difficulty="headliner",seed=731})
            local k=s.karts[1];k.pit=manager.new()
            local p=k.pit;local station=s.pit.anchors.merge-10
            p.state,p.s,p.bay="PIT_EXIT",station,1;s.pit.busy[1]=1
            k.x,k.z=1e6,1e6
            manager.step(s,1,k,1/60)
            assert_equal(p.state,"PIT_EXIT");assert_equal(p.s,station)
            local seconds=require("game.content.foundation.pitstop").pitstop.hold_time
            for _=1,math.ceil((seconds+1)*60) do manager.step(s,1,k,1/60) end
            assert_equal(p.state,"RACING");assert_nil(s.pit.busy[1])
        end)
    end)
end
