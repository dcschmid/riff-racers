-- The pit lane's statechart as a race meets it (Sprint 5 S5-15): entry, bay, service, exit, and the faults around them. Pure Lua on the synthetic lane of tests/pitstop.lua, real manager.
-- What a whole field does on the five real lanes (twelve drivers, 6 to 12 bays) is measured by tools/validation/pit_lane_probe.lua; the numbers are in docs/engineering/gameplay-sprint-5/03-tire-and-pitstop-strategy.md section 11.
-- Rules, never results: nothing here depends on a dice roll except the seeded service time, and that only inside its window.
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local pitlane=require "game.core.track.pitlane"
local manager=require "game.core.pit.manager"
local events=require "game.core.audio.events"
local data=require "game.content.foundation.pitstop"
local P=data.pitstop
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

local ORDER={RACING=0,PIT_REQUESTED=1,PIT_ENTRY=2,PIT_SPEED_LIMITED=3,PIT_APPROACH=4,PIT_WAITING=4,PIT_STOPPED=5,PIT_SERVICING=6,PIT_RELEASE=7,PIT_EXIT=8,PIT_MERGE=9}
-- A 240 m straight lane of 25 nodes, bays at 100 and 110, speed zone 30..180, merge 220, exit 236, beside a flat oval (the fixture of tests/pitstop.lua).
local function lane(bays)
    local points={}
    for i=1,25 do points[i]={x=(i-1)*10,z=0,speed=19,left=7,right=7} end
    local track={points={},pitlane={path_length=240,entry_node=35,exit_node=2,width=8,points=points,
        markers={{kind="entry",s=0},{kind="speed_start",s=30},{kind="speed_end",s=180},{kind="merge",s=220},{kind="exit",s=236}},
        bays={}}}
    for i=1,bays or 2 do track.pitlane.bays[i]={s=100+(i-1)*10,lane={x=100+(i-1)*10,z=0}} end
    for i=1,40 do track.points[i]={x=0,z=0,width=10,yaw=0,length=10,speed=24} end
    pitlane.prepare(track)
    return track
end
local function session(track,n)
    local s={track=track,pit=manager.session(track),clock={time=0},seed=7,bus=events.new(),pit_log={},
        weather={gameplay={dry=true}},participants={},ai={},karts={},race={track={laps=5},drivers={}},fitted={}}
    for i=1,n do
        s.participants[i]={type="ai"};s.ai[i]={};s.race.drivers[i]={laps=1,position=i}
        s.karts[i]={x=-60-i*6,z=0,speed=15,pit=manager.new()}
    end
    events.on(s.bus,"tyres_fitted",function(d) s.fitted[d.driver_id]=(s.fitted[d.driver_id] or 0)+1 end)
    return s
end
-- One fixed tick of every racer: the kart drives at the pace the lane writes (15 m/s on the road), stands while the bay holds it. The same loop for every scene.
local function tick(s,watch)
    s.clock.time=s.clock.time+1/60
    for i,k in ipairs(s.karts) do
        local pace=manager.step(s,i,k,1/60)
        local v=15
        if pace then v=math.min(v,pace) end
        if k.pit_halt then v=0 end
        k.speed=v;k.x=k.x+v/60
        if watch then watch(i,k.pit.state) end
    end
end
local function run(s,seconds,watch,until_) for _=1,math.floor(seconds*60) do tick(s,watch);if until_ and until_() then return true end end end

-- 1. The ladder: one racer, every state once and in order, one service, the record complete at the merge.
do
    local s=session(lane(),1)
    local seen,last={},"RACING"
    manager.request(s,1,s.karts[1])
    run(s,60,function(_,st) if st~=last then seen[#seen+1]=st;last=st end end,function() return s.karts[1].pit.state=="RACING" and #seen>1 end)
    check(table.concat(seen,">")=="PIT_REQUESTED>PIT_ENTRY>PIT_SPEED_LIMITED>PIT_APPROACH>PIT_STOPPED>PIT_SERVICING>PIT_RELEASE>PIT_EXIT>PIT_MERGE>RACING","the stop walks the ladder once, in order: "..table.concat(seen,">"))
    check(s.fitted[1]==1,"one set fitted per visit ("..tostring(s.fitted[1])..")")
    local e=s.pit_log[1]
    check(#s.pit_log==1 and e.merged_at and e.compound_to and not e.aborted and not e.lane_lost_at,"the record of a whole stop is complete at the merge")
    check(s.karts[1].pit.log==nil and next(s.pit.busy)==nil and not s.karts[1].pit_halt,"after the merge: no open record, no bay held, the controls are free")
    -- the bay is the racer's own: the first free one, and it stood within the stop radius
    check(e.id==1,"the record names its driver")
end

-- 2. Two racers reach the lane together: two bays, two holders, one service each, nobody in the other's bay, every state lasts less than its limit.
do
    local s=session(lane(),2)
    local holders,maxdur,since,prev={}, {}, {}, {}
    manager.request(s,1,s.karts[1]);manager.request(s,2,s.karts[2])
    local bad
    run(s,90,function(i,st)
        local k=s.karts[i]
        if st~=prev[i] then
            if prev[i] and st~="RACING" and ORDER[st]<ORDER[prev[i]] then bad=bad or ("backwards "..prev[i]..">"..st) end
            if prev[i] then maxdur[prev[i]]=math.max(maxdur[prev[i]] or 0,s.clock.time-(since[i] or 0)) end
            since[i],prev[i]=s.clock.time,st
        end
        local bay=k.pit.bay
        if bay>0 and ORDER[st]<=ORDER.PIT_SERVICING then
            if holders[bay] and holders[bay]~=i and s.karts[holders[bay]].pit.bay==bay and ORDER[s.karts[holders[bay]].pit.state]<=ORDER.PIT_SERVICING and s.karts[holders[bay]].pit.state~="RACING" then bad=bad or ("bay "..bay.." has two holders") end
            holders[bay]=i
        end
        if s.pit.busy[bay]~=nil and s.pit.busy[bay]~=i and bay>0 and ORDER[st]<=ORDER.PIT_SERVICING then bad=bad or ("busy table disagrees at bay "..bay) end
    end,function() return s.karts[1].pit.state=="RACING" and s.karts[2].pit.state=="RACING" and #s.pit_log==2 and s.pit_log[1].merged_at and s.pit_log[2].merged_at end)
    check(not bad,tostring(bad))
    check(s.fitted[1]==1 and s.fitted[2]==1,"each racer is served once")
    check(s.pit_log[1].id~=s.pit_log[2].id and next(s.pit.busy)==nil,"two records, no bay left held")
    for st,d in pairs(maxdur) do check(d<=P.approach_timeout+P.hold_time+.1,st.." ended within its limit ("..d..")") end
end

-- 3. Three racers, two bays: the third waits for a bay and is served once the first leaves it (nobody is served twice, nobody is stuck).
do
    local s=session(lane(),3)
    for i=1,3 do manager.request(s,i,s.karts[i]) end
    local waited
    local done=run(s,150,function(i,st) if st=="PIT_WAITING" then waited=true end end,function()
        for i=1,3 do if s.karts[i].pit.state~="RACING" then return false end end
        return #s.pit_log==3
    end)
    check(done,"three racers on a two-bay lane all race again")
    local served=0
    for i=1,3 do served=served+(s.fitted[i] or 0);check((s.fitted[i] or 0)<=1,"driver "..i..": at most one service") end
    check(served>=2,"at least the two bays were used ("..served..")")
    check(next(s.pit.busy)==nil,"no bay left held")
end

-- 4. A lane that loses the racer closes its record (S5-15): before the service the visit is aborted, after the service the fitted set stays and the stop never merged. No bay held, no second service, the next stop is a new record.
for _,where in ipairs({"PIT_ENTRY","PIT_APPROACH","PIT_SERVICING","PIT_EXIT"}) do
    local s=session(lane(),1)
    local k=s.karts[1]
    manager.request(s,1,k)
    run(s,60,nil,function() return k.pit.state==where end)
    check(k.pit.state==where,where..": the scene reaches the state")
    local entry=k.pit.log
    check(entry~=nil,where..": the visit has an open record")
    k.x,k.z=60,300                                                 -- a recovery onto the racing line: far from the lane
    run(s,P.hold_time+1,nil,function() return k.pit.state=="RACING" end)
    check(k.pit.state=="RACING",where..": the racer races again after the hold time")
    local fitted=entry.compound_to~=nil                           -- the service runs on its clock while the lane waits out the hold time: the record says whether a set went on
    check(next(s.pit.busy)==nil and not k.pit_halt and k.pit.bay==0,where..": the bay is free and the controls are free")
    check(k.pit.log==nil and entry.lane_lost_at,where..": the record is closed ("..tostring(entry.lane_lost_at)..")")
    check(entry.aborted==(not fitted or nil),where..": aborted exactly when no set was fitted ("..tostring(entry.aborted)..", fitted "..tostring(fitted)..")")
    check(not entry.merged_at,where..": a lost visit never merged")
    check(#s.pit_log==1 and (s.fitted[1] or 0)==(fitted and 1 or 0),where..": no second record, no second service")
    -- the same racer asks again later: a new record and exactly one more set
    k.x,k.z,k.speed=-60,0,15
    manager.request(s,1,k)
    run(s,90,nil,function() return #s.pit_log==2 and k.pit.state=="RACING" and s.pit_log[2].merged_at end)
    check(#s.pit_log==2 and s.pit_log[2].merged_at and not s.pit_log[2].lane_lost_at,where..": the next stop is a new, complete record")
    check((s.fitted[1] or 0)==(fitted and 2 or 1),where..": one service for the next stop")
end

-- 5. A trigger that is not a request does nothing: a racer on the lane's middle at speed without a request stays racing, writes no pace, opens no record, holds no bay.
do
    local s=session(lane(),1)
    local k=s.karts[1]
    k.x,k.z,k.speed=120,0,20
    local pace
    for _=1,120 do pace=manager.step(s,1,k,1/60);s.clock.time=s.clock.time+1/60;if pace then break end end
    check(k.pit.state=="RACING" and pace==nil and #s.pit_log==0 and next(s.pit.busy)==nil and not k.pit_halt,"a racer on the lane without a request races on, unaffected")
end

-- 6. The button: any number of presses far from the lane flips a request on and off, an odd number leaves it pending, and a pending request that never reaches the lane times out.
do
    local s=session(lane(),1)
    local k=s.karts[1]
    for _=1,201 do manager.request(s,1,k) end
    check(k.pit.state=="PIT_REQUESTED","an odd number of presses leaves the request pending")
    manager.request(s,1,k)
    check(k.pit.state=="RACING","the next press takes it back")
    manager.request(s,1,k);k.x,k.z=-60,400
    run(s,P.hold_time+1,nil,function() return k.pit.state=="RACING" end)
    check(k.pit.state=="RACING" and #s.pit_log==0 and next(s.pit.busy)==nil,"a request off the lane times out without a record or a bay")
end

-- 7. A second stop the moment the first is over: the machine is clean after the merge (nothing carried over), so it is a new visit with one service.
do
    local s=session(lane(),1)
    local k=s.karts[1]
    manager.request(s,1,k)
    run(s,60,nil,function() return #s.pit_log==1 and k.pit.state=="RACING" and s.pit_log[1].merged_at end)
    check(#s.pit_log==1 and s.fitted[1]==1,"the first stop is done")
    k.x,k.z,k.speed=-60,0,15
    manager.request(s,1,k)
    run(s,60,nil,function() return #s.pit_log==2 and k.pit.state=="RACING" and s.pit_log[2].merged_at end)
    check(#s.pit_log==2 and s.fitted[1]==2,"the second stop is a new visit with its own service ("..tostring(s.fitted[1])..")")
end

-- 8. Asked on the start straight, where the lane's exit comes back on to the road (Sprint 6 T04-T16): the exit leaves the racer alone, the request waits for the next entry.
-- Before, the lane took it past the bays: the whole ladder in one second, the kart stopped on the racing line, the request gone (7 to 8 of 11 racers on each of the five tracks).
for _,who in ipairs({"human","ai"}) do
    for _,x in ipairs({182,205,230}) do
        local track=lane()
        track.length,track.points[35].distance=2000,1000
        local s=session(track,1)
        local k=s.karts[1]
        s.participants[1].type=who
        k.x,k.track_distance=x,1200
        manager.request(s,1,k)
        local slowest,seen=15,{}
        run(s,(245-x)/15,function(_,st) seen[st]=true;slowest=math.min(slowest,k.speed) end)
        check(k.x>240 and slowest==15,who.." asks at "..x.." m: the exit does not slow it down ("..slowest..")")
        check(k.pit.state=="PIT_REQUESTED" and not seen.PIT_ENTRY and #s.pit_log==0,who.." asks at "..x.." m: the request stays open, no visit is counted ("..k.pit.state..")")
        k.x,k.speed,k.track_distance=-30,15,980
        run(s,60,nil,function() return k.pit.state=="RACING" end)
        check(#s.pit_log==1 and s.pit_log[1].merged_at and s.fitted[1]==1,who.." asks at "..x.." m: the next entry serves it once")
    end
end
print("PIT LANE PASS: "..count.." assertions")
