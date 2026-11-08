local query=require "game.core.track.query"
local pitlane=require "game.core.track.pitlane"
local tyres=require "game.core.pit.tyres"
local content=require "game.content.catalog"
return function()
    describe("Pitlane and tyres",function()
        for _,row in ipairs(content.for_world("metal")) do
            test(row.id.." authored lane remains drivable at entry and exit",function()
                local track=query.prepare(row.runtime)
                assert_not_nil(track.pitlane)
                local pit=track.pitlane
                for _,p in ipairs({pit.points[1],pit.points[#pit.points]}) do
                    assert_true(pitlane.contains(track,p.x,p.z))
                end
                assert_greater_than(#pit.segments,0)
                assert_greater_than(pit.path_length,0)
            end)
        end
        test("wear respects time step partitions and the defined bounds",function()
            local a,b=tyres.new("dry"),tyres.new("dry")
            local k={grounded=true,speed=25,visual_steer=.2,brake=0,drifting=false}
            for _=1,600 do tyres.step(a,k,{dry=true},1/60) end
            for _=1,300 do tyres.step(b,k,{dry=true},1/30) end
            assert_less_than(math.abs(a.condition-b.condition),1e-9)
            assert_gte(a.condition,0);assert_lte(a.condition,1)
            assert_lte(tyres.scale(a,{dry=true}),1)
        end)
    end)
end
