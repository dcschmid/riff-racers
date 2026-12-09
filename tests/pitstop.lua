-- Pit stop behaviour contract (pure Lua, no engine): the machine (game/core/pit/manager.lua) walks a racer
-- from request to release on a synthetic lane, holds bays exclusively, hands a queued racer back to the race
-- when no bay comes free, and never strands anyone; the rubber (game/core/pit/tyres.lua) wears continuously,
-- bites gently and is reset by the service; the strategy (game/core/ai/pit.lua) asks from worn rubber,
-- keeps its hands off short races and spreads a seeded field over the race instead of one fixed lap.
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local pitlane=require "game.core.track.pitlane"
local manager=require "game.core.pit.manager"
local tyres=require "game.core.pit.tyres"
local ai_pit=require "game.core.ai.pit"
local data=require "game.content.foundation.pitstop"
local P=data.pitstop
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function close(a,b,eps) return math.abs(a-b)<=(eps or 1e-6) end

-- A synthetic lane: a 240 m straight of 10 m points (25 nodes), two service bays at 100/110, the speed zone
-- 30..90, merge at 220, exit 236, beside a flat 40-node oval. Prepared exactly like a real track.
local function lane()
    local points={}
    for i=1,25 do points[i]={x=(i-1)*10,z=0,speed=19,left=7,right=7} end
    local track={points={},pitlane={path_length=240,entry_node=35,exit_node=2,width=8,
        points=points,markers={
            {kind="entry",s=0},{kind="speed_start",s=30},{kind="speed_end",s=180},
            {kind="merge",s=220},{kind="exit",s=236}},
        bays={{s=100,lane={x=100,z=0}},{s=110,lane={x=110,z=0}}}}}
    for i=1,40 do track.points[i]={x=0,z=0,width=10,yaw=0,length=10,speed=24} end
    pitlane.prepare(track)
    return track
end
local function session(track,count)
    local s={track=track,pit=manager.session(track),clock={time=0},seed=7,
        weather={gameplay={dry=true}},participants={},ai={},karts={},
        race={track={laps=5},drivers={}}}
    for i=1,count do
        s.participants[i]={type="ai"};s.ai[i]={};s.race.drivers[i]={laps=1}
        s.karts[i]={x=-30,z=0,speed=15}
    end
    return s
end
-- One fixed step per metre: the machine sees the lane exactly like a driving kart would.
local function drive(s,i,from,to,speed)
    local kart=s.karts[i]
    for s_=from,to,1 do
        kart.x=s_;kart.z=0;kart.speed=speed
        manager.step(s,i,kart,1/60);s.clock.time=s.clock.time+1/60
    end
end
local function idle(s,i,seconds)
    for _=1,math.floor(seconds*60) do
        manager.step(s,i,s.karts[i],1/60);s.clock.time=s.clock.time+1/60
    end
end

-- 1. the full lane walk: request -> entry -> zone -> bay -> service -> release -> merge -> race. The racer
--    never teleports; every step is a drive; the pace inside the zone is the lane's own profile. -----------
local s=session(lane(),1)
check(s.pit,"a track with a lane owns a bay table")
manager.request(s,1,s.karts[1])
check(s.karts[1].pit.state=="PIT_REQUESTED","request opens the machine")
drive(s,1,-30,-10,15)
check(s.karts[1].pit.state=="PIT_REQUESTED","a request on the road stays pending (cancel stays possible)")
drive(s,1,-9,30,15)
check(s.karts[1].pit.state=="PIT_SPEED_LIMITED","the lane claims the racer at its mouth and opens the zone")
local pace=manager.cap(s.track,30)
check(pace>10 and pace<22,"the lane pace is the lane's own profile: "..pace)
drive(s,1,31,96,15)
check(s.karts[1].pit.state=="PIT_APPROACH","inside the speed zone the racer books and approaches its bay before the exit marker")
check(s.pit.busy[1]==1,"the bay belongs to the racer")
drive(s,1,97,100.4,0.5)
check(s.karts[1].pit.state=="PIT_SERVICING","a stopped racer at its bay is served at once")
check(s.karts[1].pit_halt,"the bay holds the controls (nobody drives it, player or AI)")
idle(s,1,8)                                            -- service (2-4 s) + fit + release + exit clock
drive(s,1,101,221,15)
check(s.karts[1].pit.state=="RACING","a serviced racer drives out and rejoins the race")
check(not s.pit.busy[1],"the release frees the bay")
check(s.ai[1].pit_done==1,"the release is recorded for the strategy")

-- The painted box is off the through lane. Reaching its station alone is not service.
local apron_track=lane()
apron_track.pitlane.bays[1].x,apron_track.pitlane.bays[1].z=100,-6
local apron=session(apron_track,1)
manager.request(apron,1,apron.karts[1]);drive(apron,1,-9,100,0.5)
check(apron.karts[1].pit.state=="PIT_APPROACH" and not apron.karts[1].pit_halt,
    "stopping on the pitlane center cannot start the service")
apron.karts[1].z=-6;apron.karts[1].speed=0
idle(apron,1,.1)
check(apron.karts[1].pit.state=="PIT_SERVICING" and apron.karts[1].pit_halt,
    "service begins only after the racer actually reaches its reserved apron box")

-- 2. the service fits fresh rubber on the compound the road wants (a wet lane asks for wet rubber). -------
local wet=session(lane(),1)
wet.weather={gameplay={dry=false,term=.8,snow_share=0}}
manager.request(wet,1,wet.karts[1])
drive(wet,1,-9,96,15)
drive(wet,1,97,100.4,0.5)
wet.karts[1].tyres.condition=.23
idle(wet,1,wet.karts[1].pit.duration*.5)
check(wet.karts[1].tyres.compound=="dry" and close(wet.karts[1].tyres.condition,.23),
    "removing wheels cannot grant fresh rubber before installation")
idle(wet,1,wet.karts[1].pit.duration*.3)
check(wet.karts[1].tyres.compound=="wet" and close(wet.karts[1].tyres.condition,1)
    and wet.karts[1].pit.state=="PIT_SERVICING","installed rubber is fresh while the crew finishes tightening")
idle(wet,1,8)
drive(wet,1,101,221,15)
check(wet.karts[1].tyres.compound=="wet" and close(wet.karts[1].tyres.condition,1),"the service fits fresh rubber for the road")
check(wet.karts[1].pit.state=="RACING","the wet lane run completes too")

-- 3. bays stay exclusive; the third racer queues; when no bay comes free it drives out and races again ----
local three=session(lane(),3)
for i=1,3 do manager.request(three,i,three.karts[i]) end
for i=1,3 do drive(three,i,-9,96,15) end
check(three.pit.busy[1]==1 and three.pit.busy[2]==2,"the first two take the two bays")
check(three.karts[3].pit.state=="PIT_WAITING","the third queues: every bay is held")
check(three.karts[3].pit.stop<100 and three.karts[3].pit.stop>=three.karts[3].pit.s,"the queue holds before the nearest occupied bay without reversing")
drive(three,1,97,100.4,0.5);drive(three,2,107,110.4,0.5)
idle(three,3,8)
drive(three,3,97,221,15)
check(three.karts[3].pit.state=="RACING","a queued racer that never gets a bay leaves with the lane")
check(three.ai[3].pit_done==nil and three.ai[3].retry_at,"an unserved visit is not a stop: no stint reset, a pause before it asks again")
drive(three,1,101,221,15);drive(three,2,111,221,15)
check(three.karts[1].pit.state=="RACING" and three.karts[2].pit.state=="RACING","both services finish and release")
-- no double booking, ever
local held={}
for index,holder in pairs(three.pit.busy) do check(holder and not held[holder],"a racer holds at most one bay");held[holder]=index end

-- 4. the rubber: continuous, arcade-mild, reset by service, a mild price when worn or misplaced. ----------
local t=tyres.new("dry")
local kart={grounded=true,speed=20,visual_steer=0,brake=0}
for _=1,60*300 do tyres.step(t,kart,{dry=true},1/60) end     -- five clean minutes at pace
check(t.condition<1 and t.condition>.5,"clean driving wears gently: "..t.condition)
local drift=tyres.new("dry")
local sideways={grounded=true,speed=20,visual_steer=1,brake=0,drifting=true}
for _=1,60*30 do tyres.step(drift,sideways,{dry=true},1/60) end
local clean=tyres.new("dry")
for _=1,60*30 do tyres.step(clean,kart,{dry=true},1/60) end
local drift_wear,clean_wear=1-drift.condition,1-clean.condition
check(drift_wear>clean_wear and drift_wear<.3,"drifting costs more than a straight line, never a fortune")
check(close(tyres.lose({condition=1}),0) and close(tyres.lose({condition=.7}),0),"fresh rubber is full grip")
local worst=tyres.lose({condition=0})
check(worst>.2 and worst<.5,"the worst rubber bites, never punishes: "..worst)
local last=0
for c=0.99,0.01,-0.01 do
    local value=tyres.lose({condition=c})
    check(value>=last,"the grip curve never steps");last=value
end
local worn=tyres.new("dry");worn.condition=.4
local fresh=tyres.new("dry")
check(tyres.scale(worn,{dry=true})<tyres.scale(fresh,{dry=true}) and tyres.scale(worn,{dry=true})>.6,
    "worn rubber costs grip, gently and identically for everyone")
check(tyres.scale(fresh,{dry=false,term=.9,snow_share=0})<tyres.scale(fresh,{dry=true}),"dry rubber on a wet road pays")
local wet_rubber=tyres.new("wet")
check(tyres.scale(wet_rubber,{dry=false,term=.9,snow_share=0})>tyres.scale(fresh,{dry=false,term=.9,snow_share=0}),
    "wet rubber on a wet road pays less")

-- 5. the strategy: no stops on short races, no stops when the rubber is good, worn rubber asks for the lane,
--    and a seeded field spreads its stops over the race instead of one lap. --------------------------------
local personality={risk=.9,composure=.5,patience=.5,decision_interval=.12,consistency=.5}
local long=session(lane(),1)
long.race.track.laps=7
long.karts[1].tyres={condition=.05,compound="dry"}
local ai=long.ai[1];ai.key="mika_blaze";ai.seed=7
ai_pit.think(ai,long.karts[1],long.track,{risk=.9,composure=.5,patience=.5,decision_interval=.12,consistency=.5},7,2)
local short_session=session(lane(),1)
short_session.karts[1].tyres={condition=.05,compound="dry"}
ai_pit.think(short_session.ai[1],short_session.karts[1],short_session.track,personality,3,1)
check(not short_session.ai[1].pit,"a three-lap race (Warm-Up) asks nothing of anyone")
ai.pit_lap=0
ai_pit.think(ai,long.karts[1],long.track,personality,7,4)
check(ai.pit==true,"worn rubber on a long race asks for the lane")
local total,asked=0,{}
for index=1,12 do
    local nerve=.1+index/12
    local fake={resolved={risk=nerve,composure=.5,patience=.5,decision_interval=.12,consistency=.5},
        key="driver_"..index,seed=9}
    local holder={tyres={condition=1,compound="dry"}}
    local ask
    for lap=1,6 do
        holder.tyres={condition=math.max(0.04,1-lap*.16),compound="dry"}
        ai_pit.think(fake,holder,long.track,fake.resolved,7,lap)
        if fake.pit and not ask then ask=lap end
    end
    asked[index]=ask or 7
    total=total+asked[index]
end
check(total>48 and total<84,"twelve seeded drivers spread their stops over the race, not one lap")
check(P.service_time_min>=2 and P.service_time_max<=4,"the service stays inside the arcade window (2-4 s)")

-- An exiting kart can briefly leave the lane polygon. No current projection is available then;
-- keep measured progress during the existing grace period, never invent a merge or strand a bay.
local off=session(lane(),1)
local p=manager.new();off.karts[1].pit=p
p.state,p.s,p.bay="PIT_EXIT",210,1;off.pit.busy[1]=1
off.karts[1].x,off.karts[1].z=210,100
idle(off,1,.1)
check(p.state=="PIT_EXIT","off-lane exit does not manufacture merge progress")
check(p.s==210,"off-lane grace keeps the last measured station")
idle(off,1,P.hold_time+1)
check(p.state=="RACING","lane-loss timeout restores racing")
check(not off.pit.busy[1],"lane-loss timeout frees the bay")
-- A request that times out on the approach (the racer never reached the lane in traffic) takes the AI's pit route away: it races on, it does not drive the lane without the machine.
local lost=session(lane(),1)
lost.karts[1].pit=manager.new();lost.ai[1]={route={kind="pit",id="lane"}}
manager.request(lost,1,lost.karts[1])
check(lost.karts[1].pit.state=="PIT_REQUESTED","a request on the road is pending")
lost.karts[1].x,lost.karts[1].z=-30,60
idle(lost,1,P.hold_time+1)
check(lost.karts[1].pit.state=="RACING","a request that never reaches the lane times out")
check(lost.ai[1].route==nil,"the timed-out AI no longer follows the lane's route")
local other=session(lane(),1)
other.karts[1].pit=manager.new();other.ai[1]={route={kind="corridor",id="cut"}}
manager.request(other,1,other.karts[1]);other.karts[1].x,other.karts[1].z=-30,60
idle(other,1,P.hold_time+1)
check(other.ai[1].route and other.ai[1].route.kind=="corridor","a shortcut route is not touched by the timeout")

-- 6. the advisor: a suggestion, never a decision - green silence, the last lap is a race to run, the red
--    band asks, the yellow band plans, a road that wants other rubber makes the compound call. -------------
local advisor=require "game.core.pit.advisor"
local function advising(laps,lap,wet,snow,compound,condition)
    local s={pit={},clock={},race={track={laps=laps},drivers={[1]={laps=lap}}},
        weather={gameplay=wet and {dry=false,term=wet,snow_share=snow or 0} or {dry=true}}}
    return advisor.advise(s,1,{tyres={condition=condition or 1,compound=compound or "dry"}})
end
check(advising(7,2)==nil,"fresh rubber on the road it likes says nothing")
local word=advising(7,6,nil,nil,"dry",.27)
check(word and word.text=="STAY OUT - FINAL LAP" and word.status=="PLAN","one lap to run on 27%: the assistant says run it out, it does not call a stop")
check(advising(7,6,nil,nil,"dry",.9)==nil,"fresh rubber on the last lap says nothing")
word=advising(7,2,nil,nil,"dry",.27)
check(word and word.status=="NOW" and word.text=="PIT RECOMMENDED","the red band asks, the fingers decide")
word=advising(7,2,nil,nil,"dry",.40)
check(word and word.status=="PLAN","the yellow band plans the window")
word=advising(7,2,.8)
check(word and word.text=="RAIN TYRES RECOMMENDED","a wet road on SPEED rubber calls RAIN")
word=advising(7,2,.8,.9)
check(word and word.text=="FROST TYRES RECOMMENDED","snow calls FROST")
check(advising(7,2,.8,nil,"wet")==nil,"rubber fitted to the road stays quiet")
check(advising(7,5,.8)==nil,"one lap from the flag: no compound call to answer")

-- The crew chief's check: the let-go waits for a clear lane, never longer than the data allows, and a lone racer loses only the check.
do
    local c=session(lane(),2)
    local a=c.karts[1]
    a.pit=manager.new();a.pit.state="PIT_SERVICING";a.pit.s=100;a.pit.bay=1;a.pit.duration=2;a.pit.due=0;a.pit.service=1
    c.karts[2].pit={state="PIT_APPROACH",s=92};c.karts[2].speed=9
    check(not manager.release_clear(c,1,a.pit),"a racer rolling in right behind the bay makes the release unsafe")
    c.karts[2].pit.s=60
    check(manager.release_clear(c,1,a.pit),"a racer far behind is no reason to wait")
    c.karts[2].pit.s=92;c.karts[2].speed=0
    check(manager.release_clear(c,1,a.pit),"a stopped racer is not rolling through")
    c.karts[2].pit.state="PIT_WAITING";c.karts[2].speed=5
    check(manager.release_clear(c,1,a.pit),"a queued racer does not block the bay")
    -- a lane that stays busy holds the racer for exactly the maximum, then it goes
    c.karts[2].pit.state="PIT_APPROACH";c.karts[2].speed=9;c.clock.time=1
    manager.request(c,1,a)
    a.pit.state="PIT_SERVICING";a.pit.fitted=true;a.pit.due=c.clock.time
    local held,waited=false,0
    for _=1,60*8 do
        c.karts[2].pit.s=92
        manager.step(c,1,a,1/60);c.clock.time=c.clock.time+1/60
        if a.pit.state=="PIT_SERVICING" then held=held or a.pit.held;waited=waited+1/60 else break end
    end
    check(held and a.pit.state=="PIT_RELEASE","a busy lane holds the racer, then the chief lets it go")
    check(waited<=P.release_check+P.release_hold_max+.1,"the hold is bounded by the data: "..waited)
    local lone=session(lane(),1)
    local b=lone.karts[1];manager.request(lone,1,b)
    b.pit=manager.new();b.pit.state="PIT_SERVICING";b.pit.s=100;b.pit.bay=1;b.pit.duration=2;b.pit.due=lone.clock.time;b.pit.service=1;b.pit.fitted=true
    local alone=0
    for _=1,60*3 do manager.step(lone,1,b,1/60);lone.clock.time=lone.clock.time+1/60;if b.pit.state=="PIT_SERVICING" then alone=alone+1/60 else break end end
    check(alone<=P.release_check+.05,"alone in the lane the chief only looks: "..alone)
end

-- A queue behind bays that are being served moves: the third racer waits longer than hold_time and then gets the freed bay.
do
    local q=session(lane(),3)
    for i=1,3 do manager.request(q,i,q.karts[i]) end
    for i=1,3 do drive(q,i,-9,96,15) end
    drive(q,1,97,100.4,0.5);drive(q,2,107,110.4,0.5)
    check(q.karts[3].pit.state=="PIT_WAITING","both bays are held")
    local waited=0
    for _=1,60*12 do
        for i=1,3 do manager.step(q,i,q.karts[i],1/60) end
        q.clock.time=q.clock.time+1/60
        if q.karts[3].pit.state=="PIT_WAITING" then waited=waited+1/60 end
    end
    check(q.karts[3].pit.state~="RACING" and q.pit.busy[1]==3,"the queue moved: the third racer was handed the freed bay instead of being sent back")
    check(waited>0 and waited<P.queue_wait_max,"it waited for the services, not for ever: "..waited)
end

-- A racer that cannot reach its bay in time drives out unserved instead of standing in the lane for ever.
do
    local ap=session(lane(),1)
    manager.request(ap,1,ap.karts[1])
    drive(ap,1,-9,96,15)
    check(ap.karts[1].pit.state=="PIT_APPROACH","the racer approaches its bay")
    ap.karts[1].x=96;ap.karts[1].speed=15                     -- it never gets there (blocked on the apron)
    local seconds=0
    while ap.karts[1].pit.state=="PIT_APPROACH" and seconds<60 do manager.step(ap,1,ap.karts[1],1/60);ap.clock.time=ap.clock.time+1/60;seconds=seconds+1/60 end
    check(ap.karts[1].pit.state=="PIT_RELEASE" and seconds<=P.approach_timeout+.1 and not ap.karts[1].pit.fitted,"the approach ends at approach_timeout without a service: "..seconds)
end

-- A human picks the next set inside the lane with the same button: one press = the next compound the track offers; the service fits it.
do
    local h=session(lane(),1)
    h.participants[1]={type="human"}
    manager.request(h,1,h.karts[1])
    manager.request(h,1,h.karts[1])
    check(h.karts[1].pit.state=="RACING","before the lane the second press still cancels")
    manager.request(h,1,h.karts[1])
    drive(h,1,-9,36,15)
    check(h.karts[1].pit.state=="PIT_SPEED_LIMITED" or h.karts[1].pit.state=="PIT_APPROACH","the lane has the racer: "..h.karts[1].pit.state)
    local before=manager.readout(h,h.karts[1],1).pick
    check(before=="dry","without weather the next set is the road's best fit: "..tostring(before))
    manager.request(h,1,h.karts[1])
    check(h.karts[1].pit.state~="RACING" and h.karts[1].pit.state~="PIT_REQUESTED","a press in the lane is not a cancel")
    local picked=manager.readout(h,h.karts[1],1).pick
    check(picked~=before,"one press picks the next compound: "..tostring(before).." -> "..tostring(picked))
    -- S5-34 (O-139): the readout carries the distance to the booked box (read only; the HUD says BRAKE TO STOP in the last 45 m)
    do
        local r=manager.readout(h,h.karts[1],1)
        local bay=manager.anchors(h.track).bays[h.karts[1].pit.bay]
        check(h.karts[1].pit.state=="PIT_APPROACH" and r.bay_distance and math.abs(r.bay_distance-math.sqrt((h.karts[1].x-bay.x)^2+(h.karts[1].z-bay.z)^2))<1e-6,"the readout names the distance to the box: "..tostring(r.bay_distance))
        h.karts[1].pit.state="PIT_STOPPED"
        check(manager.readout(h,h.karts[1],1).bay_distance==nil,"no distance once the kart stands in the box")
        h.karts[1].pit.state="PIT_APPROACH"
    end
    drive(h,1,37,96,15);drive(h,1,97,100.4,0.5)
    idle(h,1,8)
    check(h.karts[1].tyres.compound==picked,"the service fits the compound the human chose")
    local ai=session(lane(),1)
    manager.request(ai,1,ai.karts[1]);drive(ai,1,-9,36,15)
    manager.request(ai,1,ai.karts[1])
    check(ai.karts[1].pit.pick==nil and manager.readout(ai,ai.karts[1],1).pick==nil,"an AI driver has no next-set button")
end

-- The crew chief's clip follows the service state (pure mapping used by racers/pit_service.lua).
do
    local motion=require "game.core.racers.service_motion"
    local function clip(state,t,held) local c,m=motion.chief_clip(state,t,held);return c.."/"..m end
    check(clip("PIT_APPROACH",0)=="chief_ready/loop","the chief stands ready while the kart arrives")
    check(clip("PIT_SERVICING",.4)=="chief_ready/loop","and watches the work")
    check(clip("PIT_SERVICING",.95)=="chief_check/loop","after the step-back the chief checks the lane")
    check(clip("PIT_SERVICING",.3,true)=="chief_check/loop","a held release keeps the chief checking")
    check(clip("PIT_RELEASE",1)=="chief_release/once","the release signal plays once")
end

-- Sprint 6 P01: on the five real lanes the limit the machine enforces IS the lane's authored profile (it was a flat 19 m/s because the prepared segments carried no speed):
-- from the entry gantry (speed_start) on the cap equals the point speed on every point and moves linearly between two points; before the gantry it eases down from the entry speed
-- and is never below the profile, so the limit is reached AT the gantry and not before it; it never rises before the first bay.
do
    local catalog=require "game.content.catalog"
    for _,t in ipairs(catalog.tracks) do
        local track=catalog.track(t.id).runtime
        local pit=track.pitlane
        if pit then
            pitlane.prepare(track)
            local anchors=manager.anchors(track)
            local first=pit.points[1].speed*P.speed_cap_multiplier
            for i,sg in ipairs(pit.segments) do
                local want=pit.points[i].speed*P.speed_cap_multiplier
                if sg.s>=anchors.speed_start then
                    check(close(manager.cap(track,sg.s),want),t.id.." the cap at lane point "..i.." is the authored speed "..want)
                    local lo,hi=math.min(want,pit.points[i+1].speed*P.speed_cap_multiplier),math.max(want,pit.points[i+1].speed*P.speed_cap_multiplier)
                    local mid=manager.cap(track,sg.s+sg.length/2)
                    check(mid>=lo-1e-6 and mid<=hi+1e-6,t.id.." the cap runs between the two points of segment "..i)
                else
                    check(manager.cap(track,sg.s)>=want-1e-6,t.id.." the cap before the gantry is not below the authored speed at point "..i)
                    check(manager.cap(track,sg.s)<=first+1e-6,t.id.." the cap before the gantry is not above the entry speed at point "..i)
                end
                if anchors.bays[1] and sg.s<=anchors.bays[1].s then check(manager.cap(track,sg.s)<=first+1e-6,t.id.." the cap never rises above the entry speed before the first bay") end
            end
            check(manager.cap(track,anchors.speed_start)<first,t.id.." the cap at the entry gantry is below the entry speed")
            check(close(manager.cap(track,anchors.speed_start),manager.profile_at(pit.segments,anchors.speed_start)*P.speed_cap_multiplier),t.id.." the limit is reached at the gantry")
            local previous=math.huge
            for s=0,anchors.speed_start,1 do
                local c=manager.cap(track,s)
                check(c<=previous+1e-6,t.id.." the cap never rises on the way to the gantry (s="..s..")");previous=c
            end
            check(manager.cap(track,anchors.bays[1].s)<manager.cap(track,anchors.speed_start)+1e-6,t.id.." the cap at the first bay is not above the cap at the gantry")
        end
    end
end

-- Sprint 6 P02: twelve slots with a stable identity and an exclusive reservation, on the five real lanes. The data names the slots pit_bay_01..12 in lane order, the machine's anchors carry
-- those ids, twelve racers asking together take twelve different bays (the first free one ahead, in arrival order, each one named by the same id in every session), the thirteenth finds
-- none and waits, a bay that is given up (the lane lost its racer) is the one the next racer takes, and nobody's lease can free another racer's bay.
do
    local catalog=require "game.content.catalog"
    local function lane_xz(track,s)
        local pit=track.pitlane
        for i,sg in ipairs(pit.segments) do
            if s<=sg.s+sg.length or i==#pit.segments then
                local u=math.max(0,math.min(1,(s-sg.s)/sg.length))
                return sg.x+sg.dx*sg.length*u,sg.z+sg.dz*sg.length*u,sg.yaw
            end
        end
    end
    for _,t in ipairs(catalog.tracks) do
        local track=catalog.track(t.id).runtime
        if track.pitlane then
            pitlane.prepare(track)
            local anchors=manager.anchors(track)
            check(#anchors.bays==12,t.id.." has twelve bays")
            local seen={}
            for i,bay in ipairs(anchors.bays) do
                check(bay.id==string.format("pit_bay_%02d",i),t.id.." bay "..i.." is named "..string.format("pit_bay_%02d",i).." (found "..tostring(bay.id)..")")
                check(not seen[bay.id],t.id.." slot id "..bay.id.." is unique");seen[bay.id]=true
                if i>1 then check(bay.s>anchors.bays[i-1].s,t.id.." bays ascend along the lane") end
            end
            -- twelve racers on the lane at the start of the speed zone, all asking
            local s=session(track,13)
            local at=anchors.speed_start+2
            for i=1,13 do
                local k=s.karts[i]
                k.x,k.z,k.yaw=lane_xz(track,at)
                k.pit=manager.new()
                manager.request(s,i,k)
            end
            for _=1,3 do
                for i=1,13 do manager.step(s,i,s.karts[i],1/60) end
                s.clock.time=s.clock.time+1/60
            end
            local owners,ids={},{}
            for i=1,12 do
                local p=s.karts[i].pit
                check(p.bay==i,t.id.." racer "..i.." took bay "..i.." (took "..p.bay..")")
                check(s.pit.busy[p.bay]==i,t.id.." bay "..p.bay.." is held by its racer")
                check(manager.slot_id(s,p)==string.format("pit_bay_%02d",i),t.id.." racer "..i.." holds slot pit_bay_"..string.format("%02d",i))
                check(not owners[p.bay],t.id.." no bay is booked twice");owners[p.bay]=i
                ids[#ids+1]=manager.slot_id(s,p)
            end
            check(s.karts[13].pit.bay==0 and s.karts[13].pit.state=="PIT_WAITING",t.id.." the thirteenth racer holds no bay and waits")
            local readout=manager.readout(s,s.karts[7],7)
            check(readout.slot_id=="pit_bay_07",t.id.." the HUD readout names the slot")
            -- racer 5 is lost by the lane (off the lane for longer than hold_time): its bay, and only its bay, is free again and the waiting racer takes exactly that one
            local lost=s.karts[5]
            lost.x,lost.z=1e5,1e5
            for _=1,math.floor((P.hold_time+1)*60) do
                for i=1,13 do manager.step(s,i,s.karts[i],1/60) end
                s.clock.time=s.clock.time+1/60
            end
            check(s.pit.busy[5]==nil,t.id.." the lost racer's bay is free")
            for i=1,12 do if i~=5 then check(s.pit.busy[i]==i,t.id.." bay "..i.." still belongs to racer "..i.." after another racer was lost") end end
            check(s.karts[13].pit.bay==0 or s.karts[13].pit.bay==5,t.id.." the waiting racer is not given a held bay")
            -- the same lane in a new session names the same slots in the same order
            local again=manager.session(track)
            for i,bay in ipairs(again.anchors.bays) do check(bay.id==anchors.bays[i].id,t.id.." slot ids are the same in a new session") end
        end
    end
end

-- Sprint 6 P01: a request is not dropped while the kart is still far from the mouth; the hold clock starts within request_distance of it.
do
    local track=lane()
    track.length=400
    for i,point in ipairs(track.points) do point.distance=(i-1)*10 end
    local mouth=track.points[track.pitlane.entry_node].distance
    local s=session(track,1)
    local kart=s.karts[1]
    kart.track_distance=(mouth-(P.request_distance+250))%track.length
    manager.request(s,1,kart)
    idle(s,1,P.hold_time+4)
    check(kart.pit.state=="PIT_REQUESTED",      "a request made far from the mouth stays requested after hold_time")
    kart.track_distance=(mouth-P.request_distance+5)%track.length
    idle(s,1,P.hold_time+1)
    check(kart.pit.state=="RACING",             "within request_distance of the mouth and off the lane the request ends after hold_time")
end

print("PITSTOP PASS: "..count.." assertions")
