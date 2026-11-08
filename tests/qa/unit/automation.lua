local app=require "game.app.automation"
local inspect=require "game.main.automation_inspect"
local build=require "game.core.build_info"
local state=require "game.app.state"
return function()
    describe("Automation guards",function()
        test("shell API stays off in release even with an injected global",function()
            local old_api,old_dev=rawget(_G,"automation_bridge"),build.is_development
            _G.automation_bridge={describe=function() error("must not register") end}
            build.is_development=function() return false end
            local ok,value=pcall(app.new)
            _G.automation_bridge=old_api;build.is_development=old_dev
            assert_true(ok);assert_nil(value)
        end)
        test("registration failure leaves the game running",function()
            local old_api=rawget(_G,"automation_bridge")
            _G.automation_bridge={describe=function() error("test registration rejection") end}
            local ok,value=pcall(app.new)
            _G.automation_bridge=old_api
            assert_true(ok);assert_nil(value)
        end)
        test("shell snapshot reads the actual state and loaded proxy",function()
            local value=app.snapshot({loader={loaded={kind="showcase"}}})
            assert_equal(value.screen,state.current);assert_equal(value.revision,state.revision)
            assert_equal(value.scene,"showcase")
            assert_match("Not available",value.solo_selection)
        end)
        test("vehicle observation returns a detached pose and honest unavailable collision",function()
            local k={x=3,y=.28,z=6,yaw=1,speed=5,throttle=.7}
            local value=inspect.vehicle(k)
            assert_equal(value.throttle,k.throttle);assert_equal(value.rotation.yaw,k.yaw)
            value.position.x=99;assert_equal(k.x,3)
            assert_equal(value.collision,"Not available")
        end)
    end)
end
