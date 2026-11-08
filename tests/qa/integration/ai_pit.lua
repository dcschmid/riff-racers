local runtime=require "game.main.runtime"
local manager=require "game.core.pit.manager"
local controller=require "game.core.kart.controller"
local query=require "game.core.track.query"
local function session()
    return runtime.new(require("game.worlds.metal.world"),require("game.worlds.metal.track"),
        require("tests.fixtures").flat(),{difficulty="headliner",seed=731})
end
local function pose(s,id,station)
    local k=s.karts[id];k.pit=manager.new();k.speed=0
    for _,seg in ipairs(s.track.pitlane.segments) do
        if station>=seg.s and station<=seg.s+seg.length then
            k.x,k.z=seg.x+seg.dx*(station-seg.s),seg.z+seg.dz*(station-seg.s)
        end
    end
    return k,k.pit
end
local function waiting(s)
    local last=#s.pit.anchors.bays;local station=s.pit.anchors.bays[last].s
    local k,p=pose(s,2,station-8);p.state="PIT_WAITING";s.pit.busy[last]=3
    return k,p,last,station
end
return function()
    describe("AI pit approach and queue ownership",function()
        test("requested AI receives its authored approach before reaching the lane",function()
            local s=session();local route=s.track.pitlane.ai_route
            local node=(route.node-3)%#s.track.points+1;local k=s.karts[2]
            controller.reset(k,query.spawn(s.track,node,0));s.ai[2].node=node
            s.ai[2].route_state={active=nil} -- a completed earlier shortcut must not cancel the pit route
            manager.request(s,2,k);manager.step(s,2,k,1/60)
            assert_equal(k.pit.state,"PIT_REQUESTED");assert_equal(s.ai[2].route,route)
            assert_nil(s.ai[2].route_state)
        end)
        test("a distant request and a human do not take the AI approach",function()
            local s=session();local route=s.track.pitlane.ai_route
            local node=(route.node+math.floor(#s.track.points/2)-1)%#s.track.points+1
            controller.reset(s.karts[2],query.spawn(s.track,node,0));s.ai[2].node=node
            manager.request(s,2,s.karts[2]);manager.step(s,2,s.karts[2],1/60)
            assert_nil(s.ai[2].route)
            node=(route.node-3)%#s.track.points+1
            controller.reset(s.karts[1],query.spawn(s.track,node,0));s.ai[1].node=node
            manager.request(s,1,s.karts[1]);manager.step(s,1,s.karts[1],1/60)
            assert_nil(s.ai[1].route)
        end)
        test("a waiting racer holds before the occupied viable bay",function()
            local s=session();local k,p,last,station=waiting(s)
            manager.step(s,2,k,1/60)
            assert_equal(p.state,"PIT_WAITING");assert_equal(s.pit.busy[last],3)
            assert_less_than(p.stop,station);assert_gte(p.stop,p.s)
        end)
        test("a released bay is acquired and the old owner cannot revoke it",function()
            local s=session();local k,p,last,station=waiting(s)
            local lead,lp=pose(s,3,station);lp.state,lp.bay,lp.due="PIT_RELEASE",last,2
            manager.step(s,3,lead,1/60);manager.step(s,2,k,1/60)
            assert_equal(p.state,"PIT_APPROACH");assert_equal(p.bay,last);assert_equal(s.pit.busy[last],2)
            manager.step(s,3,lead,1/60)
            assert_equal(s.pit.busy[last],2)
        end)
        test("queue timeout does not claim service or release somebody else's bay",function()
            local s=session();local k,p,last=waiting(s)
            local seconds=require("game.content.foundation.pitstop").pitstop.hold_time
            for _=1,math.ceil((seconds+.2)*60) do
                s.clock.time=s.clock.time+1/60;manager.step(s,2,k,1/60)
            end
            assert_not_equal(p.state,"PIT_WAITING");assert_nil(p.fitted)
            assert_equal(s.pit.busy[last],3)
        end)
    end)
end
