-- The service of a pit stop and the crew that plays it (Sprint 5 S5-16): start, tyre change, timer end, release, on the synthetic lane of tests/pit_lane.lua with the real manager, plus one real session for the end of a race.
-- Whole fields on the five real lanes are measured by tools/validation/pit_service_probe.lua; the numbers are in docs/engineering/gameplay-sprint-5/03-tire-and-pitstop-strategy.md section 12.
-- Rules, never results: the only dice is the seeded duration, and only its window and its repeatability are asserted.
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local pitlane=require "game.core.track.pitlane"
local manager=require "game.core.pit.manager"
local events=require "game.core.audio.events"
local motion=require "game.core.racers.service_motion"
local data=require "game.content.foundation.pitstop"
local P=data.pitstop
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local TICK=1/60

local function lane()
    local points={}
    for i=1,25 do points[i]={x=(i-1)*10,z=0,speed=19,left=7,right=7} end
    local track={points={},pitlane={path_length=240,entry_node=35,exit_node=2,width=8,points=points,
        markers={{kind="entry",s=0},{kind="speed_start",s=30},{kind="speed_end",s=180},{kind="merge",s=220},{kind="exit",s=236}},
        bays={{id="pit_bay_01",s=100,lane={x=100,z=0}},{id="pit_bay_02",s=110,lane={x=110,z=0}}}}}
    for i=1,40 do track.points[i]={x=0,z=0,width=10,yaw=0,length=10,speed=24} end
    pitlane.prepare(track)
    return track
end
local function session(n)
    local s={track=lane(),clock={time=0},seed=7,bus=events.new(),pit_log={},weather={gameplay={dry=true}},participants={},ai={},karts={},race={track={laps=5},drivers={}},fit={},rel={}}
    s.pit=manager.session(s.track)
    for i=1,n do
        s.participants[i]={type="ai"};s.ai[i]={};s.race.drivers[i]={laps=1,position=i}
        s.karts[i]={x=-60-i*6,z=0,speed=15,pit=manager.new()}
    end
    s.slots,s.done={},{}
    events.on(s.bus,"tyres_fitted",function(d) s.fit[d.driver_id]=s.fit[d.driver_id] or {};table.insert(s.fit[d.driver_id],s.clock.time);s.slots.fit=d.slot_id end)
    events.on(s.bus,"pit_release",function(d) s.rel[d.driver_id]=s.rel[d.driver_id] or {};table.insert(s.rel[d.driver_id],s.clock.time);s.slots.rel=d.slot_id end)
    events.on(s.bus,"pit_stop_done",function(d) s.done[d.driver_id]=s.done[d.driver_id] or {};table.insert(s.done[d.driver_id],d.entry) end)
    return s
end
-- One fixed tick of every racer (the kart drives at the lane's pace, stands while the bay holds it); `watch(i,state)` after each racer's step.
local function tick(s,watch)
    s.clock.time=s.clock.time+TICK
    for i,k in ipairs(s.karts) do
        local pace=manager.step(s,i,k,TICK)
        local v=15
        if pace then v=math.min(v,pace) end
        if k.pit_halt then v=0 end
        k.speed=v;k.x=k.x+v*TICK
        if watch then watch(i,k) end
    end
end

-- 1. One stop, tick by tick: the timeline of the service as the machine keeps it and the crew's picture plays it.
do
    local s=session(1)
    local k=s.karts[1]
    local set0,cond0=1,.4
    k.tyres={condition=cond0,compound="dry",damage=.3,set=set0,scrub=.2,overload=.1,damage_cause="kerb",damage_time=3}
    manager.request(s,1,k)
    local t_serv,duration,motion_fit,chief_release_at,halt_all,halt_release=nil,nil,nil,nil,true,nil
    local last_clip
    for _=1,60*60 do
        tick(s,function(_,kk)
            local p=kk.pit
            if p.state=="PIT_SERVICING" then
                if not t_serv then t_serv,duration=s.clock.time,p.duration end
                if not kk.pit_halt then halt_all=false end
                if not motion_fit and motion.sample(p.service).fitted then motion_fit=s.clock.time end
                local clip=motion.chief_clip(p.state,p.service,p.held)
                if clip~=last_clip then last_clip=clip end
            elseif p.state=="PIT_RELEASE" then
                halt_release=halt_release or kk.pit_halt
                chief_release_at=chief_release_at or (motion.chief_clip(p.state,1,false)=="chief_release" and s.clock.time)
            end
        end)
        if #s.pit_log==1 and s.pit_log[1].merged_at then break end
    end
    check(t_serv and duration>=P.service_time_min and duration<=P.service_time_max,"the service lasts a seeded time inside the data's window ("..tostring(duration)..")")
    check(#(s.fit[1] or {})==1,"one tyres_fitted for the stop")
    local fit_at=s.fit[1][1]-t_serv
    check(math.abs(fit_at-.74*duration)<=2*TICK,"the set goes on at 0.74 of the service ("..fit_at.." of "..duration..")")
    check(motion_fit and math.abs(motion_fit-s.fit[1][1])<=TICK+1e-9,"the picture shows the wheels seated in the tick of the event ("..tostring(motion_fit).." and "..s.fit[1][1]..")")
    check(k.tyres.set==set0+1 and k.tyres.condition==1 and k.tyres.damage==0 and k.tyres.scrub==0 and k.tyres.overload==0 and k.tyres.damage_cause==nil and k.tyres.damage_time==nil,"the set is new: number +1, condition 1, damage, scrub and overload gone")
    check(s.pit_log[1].compound_to==k.tyres.compound and s.pit_log[1].fitted_at==s.fit[1][1],"the record names the fitted compound and the time of the event")
    check(halt_all,"the controls are held on every tick of the service")
    local rel_at=s.rel[1] and s.rel[1][1]
    check(#(s.rel[1] or {})==1,"one pit_release for the stop")
    check(rel_at-(t_serv+duration)>=P.release_check-2*TICK,"the release is not before the service timer plus the chief's check ("..(rel_at-(t_serv+duration))..")")
    check(rel_at-(t_serv+duration)<=P.release_check+P.release_hold_max+2*TICK,"and not later than the hold the data allows")
    check(chief_release_at and math.abs(chief_release_at-rel_at)<=TICK+1e-9,"the chief's release clip starts in the tick of the release event")
    check(not halt_release,"the controls are free in the release")
    -- (Sprint 6 P04) the events alone tell the whole visit: slot id on the two events, the record the stop leaves carries the times of the stop, the service and the let-go
    local e=s.pit_log[1]
    check(s.slots.fit=="pit_bay_01" and s.slots.rel=="pit_bay_01" and e.slot_id=="pit_bay_01" and e.bay==1,"tyres_fitted, pit_release and the record name the same slot id")
    check(#(s.done[1] or {})==1 and s.done[1][1]==e,"one pit_stop_done carries the stop's record")
    check(e.stopped_at and e.stopped_at<=e.service_at and e.service_at-e.stopped_at<=P.halt_wait_max+2*TICK,"the record: stopped, then (after at most halt_wait_max) the service began")
    check(math.abs(e.service_at-t_serv)<=1e-9 and e.service_duration==duration,"the record's service start and duration are the machine's")
    check(math.abs((e.fitted_at-e.service_at)-.74*duration)<=2*TICK,"fitted_at lies at 0.74 of the recorded service")
    check(e.released_at==rel_at and e.released_at>=e.service_at+e.service_duration+P.release_check-2*TICK and e.merged_at>e.released_at,"released_at is the event's tick, after the service and its check; the merge is later")
    check(motion.chief_clip("PIT_SERVICING",.5,false)=="chief_ready" and motion.chief_clip("PIT_SERVICING",.9,false)=="chief_check" and motion.chief_clip("PIT_SERVICING",.3,true)=="chief_check","the chief readies, checks at 0.88 or while a busy lane holds the release")
end

-- 2. A lane that holds the release for seconds with the service long past 0.74: the set goes on once and the release is one event, never repeated.
do
    local s=session(2)
    local a,b=s.karts[1],s.karts[2]
    -- racer 2 stays 'moving' in the lane right behind the first bay (release_clear sees it): a busy lane holds racer 1's release up to release_hold_max
    manager.request(s,1,a)
    local ticks_over=0
    for _=1,60*40 do
        tick(s,function(i,k)
            if i==1 and k.pit.state=="PIT_SERVICING" and k.pit.fitted then ticks_over=ticks_over+1 end
        end)
        if s.pit_log[1] and s.pit_log[1].merged_at then break end
        if a.pit.state=="PIT_SERVICING" and not b.pit.fitted and b.pit.state=="RACING" then
            b.pit.state,b.pit.bay,b.pit.s="PIT_APPROACH",2,a.pit.s-6;b.x,b.z,b.speed=a.x-6,0,8;s.pit.busy[2]=2;b.pit.stop=110
        end
        if b.pit.state=="PIT_APPROACH" then b.x=a.x-6;b.pit.s=a.pit.s-6;b.speed=8 end      -- held in sight, moving
    end
    check(#(s.fit[1] or {})==1,"a long wait after 0.74 fits the set once ("..#(s.fit[1] or {})..")")
    check(#(s.rel[1] or {})==1,"and releases once")
    check(ticks_over>1,"the service stood past the fit moment for more than one tick ("..ticks_over..")")
    -- an event delivered twice changes nothing: no consumer of tyres_fitted sets the rubber
    local before={set=a.tyres.set,cond=a.tyres.condition,compound=a.tyres.compound}
    events.emit(s.bus,"tyres_fitted",{driver_id=1,compound="wet",from="dry",damage=0})
    events.emit(s.bus,"tyres_fitted",{driver_id=1,compound="wet",from="dry",damage=0})
    check(a.tyres.set==before.set and a.tyres.condition==before.cond and a.tyres.compound==before.compound,"a tyres_fitted delivered again changes no tyre")
end

-- 3. The duration is the stop's own and repeatable: the same driver, lap and race seed give the same time; different laps differ; every time is in the window.
do
    local function duration_of(seed,id,lap)
        local s=session(1);s.seed=seed;s.race.drivers[1].laps=lap
        local k=s.karts[1];manager.request(s,1,k)
        for _=1,60*30 do tick(s);if k.pit.duration then return k.pit.duration end end
    end
    local seen,low,high={},9,0
    for lap=0,30 do
        local d=duration_of(7,1,lap)
        check(d and d>=P.service_time_min and d<=P.service_time_max,"lap "..lap..": inside the window")
        check(d==duration_of(7,1,lap),"lap "..lap..": the same time again")
        seen[string.format("%.4f",d)]=true;low,high=math.min(low,d),math.max(high,d)
    end
    local n=0 for _ in pairs(seen) do n=n+1 end
    check(n>=20 and low<P.service_time_min+.5 and high>P.service_time_max-.5,"the times spread over the window ("..n.." values from "..low.." to "..high..")")
end

-- 4. Two racers nearly together: two services, one set and one release each, neither racer sees the other's timer.
do
    local s=session(2)
    manager.request(s,1,s.karts[1]);manager.request(s,2,s.karts[2])
    local dur,serv_at={},{}
    for _=1,60*60 do
        tick(s,function(i,k) if k.pit.state=="PIT_SERVICING" and not serv_at[i] then serv_at[i]=s.clock.time;dur[i]=k.pit.duration end end)
        if #s.pit_log==2 and s.pit_log[1].merged_at and s.pit_log[2].merged_at then break end
    end
    for i=1,2 do
        check(#(s.fit[i] or {})==1 and #(s.rel[i] or {})==1,"racer "..i..": one set, one release")
        check(math.abs(s.fit[i][1]-serv_at[i]-.74*dur[i])<=2*TICK,"racer "..i..": the set goes on at 0.74 of its own service")
        check(s.rel[i][1]-serv_at[i]-dur[i]>=P.release_check-2*TICK,"racer "..i..": released only after its own timer")
    end
end

-- 5. The crew is a picture of the machine and never its source: the modules that play the service (the crew, the motion, the sound) neither write a state, rubber, a clock nor a result.
for _,path in ipairs({"game/core/racers/pit_service.lua","game/core/racers/service_motion.lua","game/core/audio/pit.lua"}) do
    local text=read(path):gsub("%-%-[^\n]*","")
    for _,w in ipairs({"tyres%.reset","pit%.state%s*=[^=]","[^%w_]p%.state%s*=[^=]","%.fitted%s*=[^=]","condition%s*=[^=]","clock%.time%s*=[^=]","finish_time","%.elapsed%s*=[^=]","pit_log"}) do
        check(not text:find(w),path.." does not write or read '"..w.."'")
    end
end
-- the only place that gives a set back its condition is the machine's service
for _,path in ipairs({"game/core/pit/damage.lua","game/core/pit/strategy.lua","game/core/pit/advisor.lua","game/core/pit/choice.lua","game/core/ai/pit.lua","game/core/race/manager.lua"}) do
    check(not read(path):gsub("%-%-[^\n]*",""):find("tyres%.reset"),path.." never resets a set")
end

-- 6. The end of a race and a restart, with a real session of Iron Chorus: the host's step returns before the pit machine once the race is no longer racing, so a service under way neither fits nor releases; a new session is clean.
do
    local catalog=require "game.content.catalog"
    local overlay=require "game.core.overlay"
    local runtime=require "game.main.runtime"
    local harness=require "tests.lap_harness"
    local race_manager=require "game.core.race.manager"
    local entry=catalog.track("iron_chorus")
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local function fresh() return runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty="warm_up",seed=731,weather={seed=11,scenario="stable_clear"}}) end
    local function in_service(s)
        local k=s.karts[2];local bay=s.pit.anchors.bays[1]
        local p=manager.new()
        p.state,p.bay,p.s,p.stop="PIT_SERVICING",1,bay.s,bay.s
        p.duration,p.due,p.service=3,s.clock.time+3*.7,.3;s.pit.busy[1]=2
        k.pit,k.x,k.z,k.y,k.speed=p,bay.x,bay.z,k.y,0
        k.tyres=k.tyres or require("game.core.pit.tyres").new("dry");k.tyres.condition=.5
        return k,p
    end
    local racing=fresh();race_manager.start(racing.race)
    for _=1,900 do runtime.step(racing,nil,TICK,true);if racing.race.phase=="racing" then break end end
    check(racing.race.phase=="racing","the scene's race is racing")
    local k,p=in_service(racing)
    local fits=0;events.on(racing.bus,"tyres_fitted",function() fits=fits+1 end)
    for _=1,100 do runtime.step(racing,nil,TICK,true) end
    check(p.fitted and fits==1 and k.tyres.condition==1,"control: a service of a racing race fits its set once (state "..tostring(p.state).." fitted "..tostring(p.fitted).." fits "..fits.." condition "..tostring(k.tyres.condition).." service "..tostring(p.service).." phase "..tostring(racing.race.phase)..")")
    local ended=fresh();race_manager.start(ended.race)
    for _=1,900 do runtime.step(ended,nil,TICK,true);if ended.race.phase=="racing" then break end end
    check(ended.race.phase=="racing","the scene's race is racing before it ends")
    local k2,p2=in_service(ended)
    local fits2,rels2=0,0
    events.on(ended.bus,"tyres_fitted",function() fits2=fits2+1 end);events.on(ended.bus,"pit_release",function() rels2=rels2+1 end)
    ended.race.phase="finished"
    for _=1,600 do runtime.step(ended,nil,TICK,true) end
    check(p2.state=="PIT_SERVICING" and p2.service==.3 and not p2.fitted and fits2==0 and rels2==0 and k2.tyres.condition==.5,"a race that is over holds a service where it was: no set, no release, no event")
    local clean=fresh()
    local dirty={}
    for i,kk in ipairs(clean.karts) do
        if kk.pit and kk.pit.state~="RACING" then dirty[#dirty+1]=i end
        if kk.tyres and (kk.tyres.condition~=1 or (kk.tyres.set or 1)~=1) then dirty[#dirty+1]=i end
    end
    check(#dirty==0 and next(clean.pit.busy)==nil and #clean.pit_log==0,"a new session after a race left mid-service is clean (all racing, set 1, no bay held, empty record)")
    check(clean.pit~=ended.pit and clean.pit.busy~=ended.pit.busy,"and shares no bay table with the old one")
end
print("PIT SERVICE PASS: "..count.." assertions")
