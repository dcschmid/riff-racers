local benchmark=require "game.main.render_benchmark"
local session=require "game.core.session"
local function sample(racing)
    local now=socket.gettime()
    local state={started=now-5,last=now-.01,samples={},warmup=0,seconds=100000,racing=racing,racing_started=racing}
    local previous=session.current;session.current=nil
    local ok=pcall(benchmark.step,state)
    session.current=previous
    return ok,state
end
return function()
    describe("Native benchmark state boundaries",function()
        test("legacy menu sampling works without a current race",function()
            local ok,state=sample(false)
            assert_true(ok);assert_equal(#state.samples,1);assert_nil(state.race_start)
        end)
        test("unloading a timed race invalidates its measurement",function()
            local ok,state=sample(true)
            assert_true(ok);assert_equal(#state.samples,1);assert_true(state.invalid_racing)
        end)
    end)
end
