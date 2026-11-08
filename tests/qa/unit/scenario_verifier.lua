local observe=require "game.main.qa_observe"
local events=require "game.core.audio.events"
local function setup()
    local s={bus=events.new(),track={length=1000},karts={},ai={},race={elapsed=0,drivers={}}}
    for i=1,12 do
        s.karts[i]={x=i*10,y=.28,z=0,speed=10,track_distance=i==1 and 10 or 20}
        s.ai[i]={state="RACE_LINE",stats={}}
        s.race.drivers[i]={finished=false,passed=0,laps=0}
    end
    return s,observe.new(s,"overtake",2)
end
return function()
    describe("Scenario verifier",function()
        test("an unobserved or wrong-target completion never passes",function()
            local s,q=setup();local a=s.ai[2]
            a.stats.overtakes_completed=1;observe.check(q,s);assert_equal(q.status,"RUNNING")
            a.state="OVERTAKE";a.target=3;observe.check(q,s)
            a.state="RACE_LINE";a.target=nil;a.stats.overtakes_completed=2;observe.check(q,s)
            assert_equal(q.status,"RUNNING")
        end)
        test("observed target clearance and real counter transition complete a pass",function()
            local s,q=setup();local a=s.ai[2]
            a.state="OVERTAKE";a.target=1;observe.check(q,s)
            a.state="RACE_LINE";a.target=nil;a.stats.overtakes_completed=1;observe.check(q,s)
            assert_equal(q.status,"PASSED");assert_greater_than(q.clearance,4)
        end)
        test("a recovery cannot be overwritten by a completion in the same tick",function()
            local s,q=setup();local a=s.ai[2]
            a.state="OVERTAKE";a.target=1;observe.check(q,s)
            events.emit(s.bus,"recovery",{driver_id=2})
            a.state="RACE_LINE";a.stats.overtakes_completed=1;observe.check(q,s)
            assert_equal(q.status,"FAILED")
        end)
        test("a deadline without a completed maneuver is a failure",function()
            local s,q=setup();s.race.elapsed=61;observe.check(q,s)
            assert_equal(q.status,"FAILED")
        end)
    end)
end
