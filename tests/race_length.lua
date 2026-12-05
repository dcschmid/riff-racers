-- Race lengths and pit rules (Sprint 5 S5-14): the five approved profiles are kept exactly, and a stop is nobody's duty. Real runtime, real pit modules, real AI strategy (game/core/pit/strategy.lua) on a real
-- session of every track; the strategy is asked, at constructed race states, what each of the twelve drivers would do. A whole field race per profile (stop laps, wear, finish times, restart) is measured by
-- tools/validation/race_length_probe.lua; the numbers are in docs/engineering/gameplay-sprint-5/03-tire-and-pitstop-strategy.md section 10. Rules, never results: no assertion depends on a dice roll.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"
local race_manager=require "game.core.race.manager"
local difficulty=require "game.core.race.difficulty"
local pit_manager=require "game.core.pit.manager"
local strategy=require "game.core.pit.strategy"
local tyres=require "game.core.pit.tyres"
local ai_pit=require "game.core.ai.pit"
local data=require "game.content.foundation.pitstop"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local BRIEF={warm_up=3,opening_act=5,headliner=7,encore=9,legendary_set=11}
local ORDER={"warm_up","opening_act","headliner","encore","legendary_set"}

-- 1. The profile matrix straight from the project state: the data, and a session of every track at every profile.
local rows=0
for _,id in ipairs(ORDER) do
    local d=difficulty.get(id)
    check(d.id==id and d.lap_count==BRIEF[id] and d.racer_count==12,id..": "..BRIEF[id].." laps, 12 racers in the data")
    rows=rows+1
end
check(#difficulty.data==5,"five profiles, not more or fewer ("..#difficulty.data..")")
local shared={}
for _,t in ipairs(catalog.tracks) do shared[t.id]=t.runtime.laps end
local first_session
for _,t in ipairs(catalog.tracks) do
    local world=overlay.apply(catalog.world(t.world_id).config,t.overlay)
    for _,id in ipairs(ORDER) do
        local s=runtime.new(world,t.runtime,harness.environment(t.runtime),{difficulty=id,seed=731})
        check(s.track.laps==BRIEF[id] and s.race.track.laps==BRIEF[id] and s.difficulty.id==id,t.id.." "..id..": a session plays "..BRIEF[id].." laps")
        check(#s.karts==12,t.id.." "..id..": twelve drivers on the grid ("..#s.karts..")")
        check(s.pit_log and #s.pit_log==0,t.id.." "..id..": a new session has no stop logged")
        if not first_session then first_session=s end
    end
end
for _,t in ipairs(catalog.tracks) do check(t.runtime.laps==shared[t.id],t.id..": a race never changes the shared track data") end

-- 2. No mandatory stop anywhere in the data or the code (comments removed): not a word, not a datum.
local words={"mandatory","compulsory","must_stop","required_stop","min_stops","forced_stop","obligat"}
for _,path in ipairs({"game/content/foundation/pitstop.json","game/content/foundation/difficulties.json","game/core/pit/manager.lua","game/core/pit/strategy.lua","game/core/pit/advisor.lua",
        "game/core/pit/choice.lua","game/core/pit/tyres.lua","game/core/pit/damage.lua","game/core/ai/pit.lua","game/core/race/manager.lua","game/core/race/difficulty.lua"}) do
    local text=read(path):lower():gsub("%-%-[^\n]*","")
    for _,w in ipairs(words) do check(not text:find(w,1,true),path.." has no '"..w.."'") end
end
-- Nothing in a session ever finishes a race by a stop, or fails it without one: the race counts gates, nothing else.
local manager_text=read("game/core/race/manager.lua"):gsub("%-%-[^\n]*","")
for _,word in ipairs({"tyres","pit_log","service","stop_count","stops"}) do
    check(not manager_text:find(word,1,true),"the race manager counts gates and laps only, it never reads '"..word.."': a result never depends on a stop")
end

-- 3. What the strategy does at constructed states. A session of the real profile, its personalities resolved by a few seconds of racing.
local function states(profile)
    local entry=catalog.track("iron_chorus")
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local s=runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty=profile,seed=731,weather={seed=11,scenario="stable_clear"}})
    race_manager.start(s.race)
    for _=1,300 do runtime.step(s,nil,1/60,true) end
    return s
end
-- How many of the twelve would ask for the lane, with a set of this condition, after `done` laps (and with this much damage).
local function stoppers(s,condition,done,damage)
    local pits,asked,reasons=0,0,{}
    local per=#s.race.track.checkpoints
    for id=1,#s.karts do
        local ai=s.ai[id]
        local personality=ai and ai.resolved
        if personality and s.participants[id].type=="ai" then
            local k=s.karts[id]
            k.tyres=tyres.new("dry");k.tyres.condition=condition;k.tyres.damage=damage or 0
            local d=s.race.drivers[id]
            d.laps=math.floor(done);d.progress=done*per;d.position=id
            ai.stint,ai.pit_lap,ai.pit_plan=nil,nil,nil
            local plan=strategy.evaluate(s,id,k,ai,personality)
            asked=asked+1
            if plan and plan.pit then pits=pits+1;reasons[plan.reason]=(reasons[plan.reason] or 0)+1 end
        end
    end
    return pits,asked,reasons
end
local WORN,VERY=.3,.1
local at_worn,at_very={},{}
for _,id in ipairs(ORDER) do
    local s=states(id)
    local laps=BRIEF[id]
    local last=laps-.5                                       -- the last lap is half run: the stop would never pay back
    -- a fresh set asks for nothing, at any moment of any race length; no mandatory stop
    for _,done in ipairs({1,2,laps-2,last}) do
        local pits,asked=stoppers(s,1,done,0)
        check(asked>=11,id..": drivers asked ("..asked..")")
        check(pits==0,id..": fresh rubber after "..done.." laps: nobody stops ("..pits..")")
    end
    -- the closing laps belong to the track: not even a spent set asks there
    for _,c in ipairs({.3,.1,0}) do
        local pits=stoppers(s,c,last,0)
        check(pits==0,id..": in the closing lap a set of "..c.." asks for nothing ("..pits..")")
    end
    at_worn[#at_worn+1],at_very[#at_very+1]=stoppers(s,WORN,1,0),stoppers(s,VERY,1,0)
    if id=="warm_up" then
        -- Warm-Up asks nothing of its drivers: a short race is run on one set, however worn
        -- (the exemption in strategy.lua is a second bar: the cost of the lane over at most three laps never pays an undamaged set either, measured with and without it)
        for _,c in ipairs({1,.5,.2,.1,0}) do
            for _,dm in ipairs({0,.15}) do
                for _,done in ipairs({.1,.3,.5,.8,1,1.2,1.5}) do check(stoppers(s,c,done,dm)==0,"Warm-Up: a set of "..c.." (damage "..dm..") after "..done.." laps does not ask") end
            end
        end
    end
    -- damage is the one thing that asks at once, and the stop is then the driver's own cost decision (reason DAMAGE), never a rule: with laps to spare (five laps and more) a ruined set after one lap
    -- asks; in Warm-Up the evaluation is allowed while 1.5 laps remain, and two laps to go do not pay the lane (14-15 s measured in S5-18, 24 s authored before), so it stays out
    local damaged,_,reasons=stoppers(s,1,1,data.damage.max)
    if laps>=5 then check(damaged>=10 and reasons.DAMAGE==damaged,id..": a ruined set (damage "..data.damage.max..") after one lap asks, for DAMAGE ("..damaged.." of 12)")
    else check(damaged==0 or reasons.DAMAGE==damaged,id..": a ruined set asks only for DAMAGE, if at all ("..damaged..")") end
    check(stoppers(s,1,laps-.5,data.damage.max)==0,id..": but not in the closing lap")
end
-- The longer the race, the more a worn set asks (a stop pays back over the laps that remain): never fewer, from nothing in Warm-Up to everybody in a nine or eleven lap race.
for i=2,#ORDER do
    check(at_worn[i]>=at_worn[i-1],ORDER[i]..": a set of "..WORN.." after one lap asks no fewer drivers than in the shorter race ("..at_worn[i].." against "..at_worn[i-1]..")")
    check(at_very[i]>=at_very[i-1],ORDER[i]..": a set of "..VERY.." after one lap asks no fewer drivers than in the shorter race ("..at_very[i].." against "..at_very[i-1]..")")
end
check(at_worn[1]==0 and at_very[1]==0,"Warm-Up: nobody asks, however worn")
-- the lane costs 13-16 s (S5-18, measured; 24-30 s were authored before): a set of 0.3 after one lap, a state no real race reaches, asks 7 of 12 here (6 before), never the whole field
check(at_worn[2]<=8,"five laps: a set of "..WORN.." after one lap does not ask the whole field ("..at_worn[2].." of 12)")
check(at_worn[4]>=10 and at_worn[5]>=10,"nine and eleven laps: a set of "..WORN.." after one lap asks nearly everybody ("..at_worn[4]..", "..at_worn[5]..")")
check(at_very[3]>=10,"seven laps: a very worn set asks nearly everybody ("..at_very[3]..")")

-- 4. The decision is the strategy model's, never the old fixed stint plan (ai/pit.lua think): a session with its stop log asks the strategy.
do
    local s=states("headliner")
    local calls=0
    local original=ai_pit.think
    ai_pit.think=function(...) calls=calls+1;return original(...) end
    for id=1,#s.karts do
        local ai=s.ai[id]
        if ai and ai.resolved then
            local k=s.karts[id];k.tyres=tyres.new("dry");k.tyres.condition=.2
            s.race.drivers[id].laps=1;s.race.drivers[id].progress=#s.race.track.checkpoints*1.2
            ai.pit_plan=nil;ai.pit=nil
            ai_pit.decide(s,id,k,ai,ai.resolved)
        end
    end
    ai_pit.think=original
    check(calls==0,"a session with a stop log decides with the strategy model, the fixed stint plan is not called ("..calls..")")
end

-- 5. A stop by hand is allowed in any race, also the shortest, and a second press takes it back; nothing presses it for a human, and an AI never asks in an undamaged Warm-Up (above).
do
    local s=states("warm_up")
    for _,k in ipairs(s.karts) do check(not k.pit or k.pit.state=="RACING","before any press every kart races on")  end
    local k=s.karts[4]
    pit_manager.request(s,4,k)
    check(k.pit and k.pit.state=="PIT_REQUESTED","a request in a three lap race is taken")
    pit_manager.request(s,4,k)
    check(k.pit.state=="RACING","a second press takes it back")
end
print(string.format("RACE LENGTH PASS: %d assertions (5 profiles x %d tracks, pit rules, strategy at constructed states)",count,#catalog.tracks))
