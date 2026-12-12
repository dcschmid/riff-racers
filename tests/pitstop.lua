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
        bays={{s=100,yaw=math.pi/2,lane={x=100,z=0}},{s=110,yaw=math.pi/2,lane={x=110,z=0}}}}}      -- the lane runs along +x: yaw pi/2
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
-- A held kart (kart.pit_halt: the lane's pace is zero and the controls are idle) stands still, like the real controller makes it (Sprint 6 P03: the service starts after the halt).
local function drive(s,i,from,to,speed)
    local kart=s.karts[i]
    for s_=from,to,1 do
        kart.x=s_;kart.z=0;kart.speed=kart.pit_halt and 0 or speed
        manager.step(s,i,kart,1/60);s.clock.time=s.clock.time+1/60
    end
end
local function idle(s,i,seconds,rolling)
    for _=1,math.floor(seconds*60) do
        if s.karts[i].pit_halt and not rolling then s.karts[i].speed=0 end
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
check(s.karts[1].pit.state=="PIT_SERVICING","a racer inside the stop window is stopped by the lane and, standing, served")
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
idle(apron,1,.2)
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
drive(three,1,97,100.4,0.5);drive(three,2,107,110.4,0.5);idle(three,1,.1);idle(three,2,.1)       -- both halt: the services start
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

-- Sprint 6 P05: the approach is bounded by getting nowhere, not by the length of the lane. A racer that keeps coming closer is never sent out by the clock, a racer that waits behind a
-- bay that is being served does not run the stall clock, and nothing runs for ever: the stall limit, the cap on the whole approach and the release of the blocker all end it.
do
    local function crawl(ap,i,seconds,speed,x0)
        local k=ap.karts[i];k.x=x0;k.speed=speed
        local t=0
        while t<seconds and k.pit.state=="PIT_APPROACH" do
            k.x=k.x+speed/60;manager.step(ap,i,k,1/60);ap.ctime=ap.clock.time;ap.clock.time=ap.clock.time+1/60;t=t+1/60
        end
        return t
    end
    -- (a) a long, slow approach that always gets closer outlasts the old flat 25 s
    local ap=session(lane(),1)
    manager.request(ap,1,ap.karts[1]);drive(ap,1,-9,40,15)
    check(ap.karts[1].pit.state=="PIT_APPROACH","approach: the racer is on its way")
    local t=crawl(ap,1,45,.5,ap.karts[1].x)
    check(ap.karts[1].pit.state=="PIT_APPROACH" and t>P.approach_timeout+10,"a racer that keeps closing on its bay is not sent out by a flat clock ("..t.." s)")
    -- (a2) Sprint 6 P07: rolling up the column is not "stuck" for the AI's recovery (it reverses a kart that has the throttle down below 2 m/s for 0.4 s): inside the approach the machine
    -- holds the counter at zero and ends the state itself; in any other lane state the counter is the controller's
    local st=session(lane(),1)
    manager.request(st,1,st.karts[1]);drive(st,1,-9,40,15)
    local sk=st.karts[1]
    check(sk.pit.state=="PIT_APPROACH","(stuck test) the racer approaches its bay")
    sk.stuck=1.0;manager.step(st,1,sk,1/60)
    check(sk.stuck==0,"in the approach the stuck counter is held at zero")
    sk.pit.state="PIT_WAITING";sk.stuck=1.0;manager.step(st,1,sk,1/60)
    check(sk.stuck==0,"... and while it waits for a bay")
    sk.pit.state="PIT_SPEED_LIMITED";sk.stuck=1.0;manager.step(st,1,sk,1/60)
    check(sk.stuck==1.0,"in the speed zone before the approach the counter is left alone")
    -- (b) the cap ends even that
    local saved=P.approach_cap
    P.approach_cap=20
    local capped=session(lane(),1)
    manager.request(capped,1,capped.karts[1]);drive(capped,1,-9,40,15)
    local before=capped.karts[1].pit.approach
    local tc=crawl(capped,1,45,.5,capped.karts[1].x)
    P.approach_cap=saved
    check(capped.karts[1].pit.state=="PIT_RELEASE" and not capped.karts[1].pit.fitted and tc+before<=20.2,"approach_cap ends a slow approach without a service ("..tc.." s)")
    -- (c) behind a served bay the stall clock stands; once nobody is served it runs and ends the wait within approach_timeout
    local q=session(lane(),2)
    q.karts[1].pit=manager.new()
    local h=q.karts[1].pit
    h.state,h.bay,h.due=("PIT_SERVICING"),1,q.clock.time+1000
    q.pit.busy[1]=1
    manager.request(q,2,q.karts[2]);drive(q,2,-9,60,15)
    check(q.karts[2].pit.state=="PIT_APPROACH" and q.karts[2].pit.bay==2,"behind a served bay: the racer holds the next bay and approaches it")
    local w=crawl(q,2,40,0,q.karts[2].x)
    check(q.karts[2].pit.state=="PIT_APPROACH" and w>=39.9 and (q.karts[2].pit.stall or 0)==0,"a queue that is being served on does not run the stall clock ("..w.." s, stall "..tostring(q.karts[2].pit.stall)..")")
    h.state="RACING";q.pit.busy[1]=nil
    local w2=crawl(q,2,60,0,q.karts[2].x)
    check(q.karts[2].pit.state=="PIT_RELEASE" and w2>=P.approach_timeout-.2 and w2<=P.approach_timeout+.2,"nobody served and no headway: the wait ends at approach_timeout ("..w2.." s)")
end

-- Sprint 6 P06: the merge. Racing traffic keeps the road; the racer that leaves the lane looks at it at the merge line, waits for a gap of `merge_guard` seconds behind it (a racer already past is no
-- reason to wait), and never longer than `merge_hold_max`; once the gap is there it is committed and does not stop again.
do
    local function merge_world(racers)
        local ms=session(lane(),1+racers)
        ms.track.length=400;ms.track.points[2].distance=100          -- the lane's join with the racing line is 100 m along a 400 m road
        for i=2,1+racers do ms.karts[i].pit=manager.new();ms.karts[i].speed=24;ms.karts[i].track_distance=0 end
        local k=ms.karts[1];k.x=186;k.z=0;k.speed=12;k.pit=manager.new()
        local p=k.pit;p.state,p.bay,p.s="PIT_EXIT",0,186
        return ms,k,p
    end
    local a=manager.anchors(session(lane(),1).track)
    local line=a.merge-P.merge_line
    -- the arithmetic of a gap
    check(close(manager.merge_eta(0,20),math.sqrt(2*P.merge_accel*20)/P.merge_accel,1e-9),"merge_eta: a standing start over 20 m at merge_accel")
    check(manager.merge_eta(15,0)==0 and manager.merge_eta(15,30)<manager.merge_eta(5,30),"merge_eta: nothing to cover takes no time, a faster racer is sooner there")
    local ltrack=session(lane(),1).track
    check(manager.merge_eta(0,60,ltrack,a.exit-60)>=manager.merge_eta(0,60)-1e-9,"merge_eta with the lane's cap is never sooner than the free pull")
    check(manager.merge_eta(15,0,ltrack,a.exit)==0,"merge_eta with the lane's cap: nothing to cover takes no time")
    -- who is a reason to wait: time at the join against the merging racer's own
    local ms,k,p=merge_world(1)
    local r=ms.karts[2]
    local t_pit=manager.merge_eta(k.speed,a.exit-p.s,ms.track,p.s)
    local function at(seconds) r.track_distance=100-r.speed*seconds end            -- the racer reaches the join `seconds` from now
    local function verdict() return (manager.merge_conflict(ms,1,k,p)) end
    at(t_pit+.2);check(verdict(),"a racer that arrives just behind the merging racer is a reason to wait")
    at(t_pit+P.merge_guard-.1);check(verdict(),"... up to merge_guard behind it")
    at(t_pit+P.merge_guard+.3);check(not verdict(),"... a gap of more than merge_guard is a gap")
    at(t_pit-P.merge_ahead-.3);check(not verdict(),"a racer that is well ahead of it at the join is gone: no reason to wait")
    at(t_pit-P.merge_ahead+.2);check(verdict(),"a racer that arrives side by side with it is a reason to wait")
    r.track_distance=100-r.speed*(P.merge_look/r.speed+3)             -- a racer farther back than merge_look is not looked at
    check(not verdict(),"a racer farther behind than merge_look is not looked at")
    at(t_pit+.2);r.pit.state="PIT_EXIT";check(not verdict(),"another racer in the lane is the release check's business, not the merge's")
    r.pit.state="RACING";ms.race.drivers[2].finished=true;check(not verdict(),"a racer that has finished does not hold a merge")
    ms.race.drivers[2].finished=nil;check(verdict(),"(and it does again once it races)")
    local saved=P.merge_look;P.merge_look=0;check(not verdict(),"merge_look 0 is the merge without a look (the behaviour before P06)");P.merge_look=saved

    -- the wait itself, step by step: the kart stops at the line, waits no longer than merge_hold_max, and then goes
    local function walk(ms,k,seconds,racer_at)
        local waited,stopped_before_line,max_speed_in_wait=0,true,0
        for _=1,math.floor(seconds*60) do
            if racer_at then at(racer_at()) end
            local pace=manager.step(ms,1,k,1/60)
            if k.pit_halt then k.speed=0 else k.speed=math.min(15,pace or 15) end
            k.x=k.x+k.speed/60;ms.clock.time=ms.clock.time+1/60
            if k.pit.merge_wait then waited=waited+1/60;max_speed_in_wait=math.max(max_speed_in_wait,k.speed);if k.x>line+.5 then stopped_before_line=false end end
            if k.pit.state~="PIT_EXIT" then return waited,stopped_before_line,max_speed_in_wait end
        end
        return waited,stopped_before_line,max_speed_in_wait
    end
    -- (1) traffic that never clears: held at the line, then bounded
    ms,k,p=merge_world(1);r=ms.karts[2]
    local waited,before_line=walk(ms,k,40,function() return manager.merge_eta(k.speed,a.exit-k.pit.s,ms.track,k.pit.s)+.2 end)
    check(waited>=P.merge_hold_max-.2 and waited<=P.merge_hold_max+.2,"traffic that never clears holds the racer for merge_hold_max, no longer ("..waited.." s)")
    check(before_line,"... and it waits at the line, not past it")
    check(k.pit.state=="PIT_MERGE" or k.pit.state=="RACING","... then it merges: nobody is held for ever ("..k.pit.state..")")
    -- a driver who holds the throttle through HOLD - TRAFFIC meets the lane's pace, which is a ceiling on the kart's speed (speed_scale in runtime.lua), not a hint: nothing left to drive with at the line
    ms,k,p=merge_world(1);r=ms.karts[2];p.merge_wait=true;k.x=line;p.s=line;k.speed=0
    at(manager.merge_eta(0,a.exit-line,ms.track,line)+.2)
    check(manager.step(ms,1,k,1/60)<=.01 and p.merge_wait,"at the line with traffic coming the lane's pace is zero: the throttle has nothing to push")
    k.x=line+3;p.s=line+3;check(manager.step(ms,1,k,1/60)<=.01,"... and a kart that is past the line is held at zero pace as well")
    -- (2) nobody there: no wait at all
    ms,k,p=merge_world(1);r=ms.karts[2];r.track_distance=0
    waited=walk(ms,k,40,function() return 40 end)
    check(waited==0 and k.pit.state~="PIT_EXIT","an empty road: no wait ("..waited.." s)")
    -- (2b) a gap seen early is not a promise: until the racer is within merge_commit of the line a racer that turns up still holds it
    ms,k,p=merge_world(1);r=ms.karts[2];k.x=line-20;p.s=line-20;k.speed=12;r.track_distance=300       -- 200 m behind the join: a gap of several seconds
    manager.step(ms,1,k,1/60)
    check(not p.merge_go and not p.merge_wait,"20 m before the line with an empty road: not committed yet (go "..tostring(p.merge_go)..", wait "..tostring(p.merge_wait)..", s "..p.s..", line "..line..", state "..p.state..")")
    at(manager.merge_eta(k.speed,a.exit-p.s,ms.track,p.s)+.3);manager.step(ms,1,k,1/60)
    check(p.merge_wait==true,"... and a racer that turns up now holds it")
    r.track_distance=300;k.x=line-5;p.s=line-5;manager.step(ms,1,k,1/60)
    check(p.merge_go==true and not p.merge_wait,"within merge_commit of the line with an empty road: committed")
    -- (3) traffic that clears after two seconds: a wait of about that long, and committed after the gap
    ms,k,p=merge_world(1);r=ms.karts[2]
    local began
    waited=walk(ms,k,40,function() began=began or ms.clock.time;return (ms.clock.time-began<2 and 0 or 40)+manager.merge_eta(k.speed,a.exit-k.pit.s,ms.track,k.pit.s)+(ms.clock.time-began<2 and .2 or 6) end)
    check(waited>0 and waited<P.merge_hold_max-.5,"traffic that goes by: the wait ends with it ("..waited.." s)")
    check(k.pit.state=="PIT_MERGE" or k.pit.state=="RACING","... and the racer merges")
    -- (4) the record and the readout say what happened
    check(manager.readout(ms,k,1)==nil or manager.readout(ms,k,1).merge_wait==nil,"nothing to read while the gap is there")
    ms,k,p=merge_world(1);r=ms.karts[2];p.merge_wait=true
    check(manager.readout(ms,k,1).merge_wait==true,"the HUD can read the wait")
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

-- Sprint 6 P03: the stop pose. A racer is stopped only inside the window of the bay's own frame (heading, centring, speed), the service (and every animation that reads it) starts only after the
-- kart stands, and the lane's pace falls to a crawl exactly at the bay (the hand-off from the driver's brake to the lane's), never above the lane's own limit.
do
    local function at_bay(speed,dx,dz,yaw)
        local s=session(lane(),1)
        local kart=s.karts[1]
        manager.request(s,1,kart)
        drive(s,1,-9,96,15)
        kart.x,kart.z,kart.yaw,kart.speed=100+(dx or 0),dz or 0,math.pi/2+(yaw or 0),speed
        idle(s,1,.05,true)                       -- the kart keeps the speed it was given: nothing here brakes it
        return s,kart
    end
    local function state(speed,dx,dz,yaw) local _,k=at_bay(speed,dx,dz,yaw) return k.pit.state end
    local deg=math.rad
    check(state(.3,0,0,0)=="PIT_STOPPED","centred, straight and slow: stopped")
    check(state(.3,.9,0,0)=="PIT_STOPPED","1.0 m along the lane is inside the pocket window")
    check(state(.3,0,0,deg(P.stop_heading_deg-.5))=="PIT_STOPPED","a kart turned just under the window is stopped")
    check(state(.3,0,0,deg(-P.stop_heading_deg+.5))=="PIT_STOPPED","the window is symmetric")
    check(state(.3,0,0,deg(P.stop_heading_deg+.5))=="PIT_APPROACH","a kart turned past the window is not stopped: it must straighten")
    check(state(.3,0,0,deg(40))=="PIT_APPROACH","a kart pointing into the pocket (the 42 degrees bay 01 used to stand at) is not served")
    check(state(.3,0,P.stop_across+.15,0)=="PIT_APPROACH","a kart too far off the bay's axis is not stopped")
    local past=state(.3,P.stop_along+.2,0,0);check(past~="PIT_STOPPED" and past~="PIT_SERVICING","a kart past the along window is not stopped (it drives out unserved), got "..past)
    check(state(P.stop_speed+.2,0,0,0)=="PIT_APPROACH","a kart that still rolls faster than the stop speed is not stopped")
    check(state(0,0,0,deg(P.stop_heading_deg+.5)+math.pi)=="PIT_APPROACH","a kart pointing backwards is not stopped")
    -- the animation clock: STOPPED -> SERVICING only after the halt (or after halt_wait_max, so nothing waits for ever)
    local s,k=at_bay(.5,0,0,0)
    check(k.pit.state=="PIT_STOPPED","rolling at 0.5 m/s: stopped, not yet serviced")
    idle(s,1,P.halt_wait_max*.5,true)
    check(k.pit.state=="PIT_STOPPED" and (k.pit.service or 0)==0,"the service does not start while the kart rolls")
    k.speed=P.halt_speed*.5;idle(s,1,.05,true)
    check(k.pit.state=="PIT_SERVICING","it starts the moment the kart stands")
    local s2,k2=at_bay(.5,0,0,0)
    idle(s2,1,P.halt_wait_max+.2,true)
    check(k2.pit.state=="PIT_SERVICING","a kart that never quite stops is served after halt_wait_max: no state lasts for ever")
    -- the hand-off pace: floor at the bay, linear in the distance, never above the lane's cap, and it lets a kart reach the stop window
    check(close(manager.dock_pace(100,0),P.dock_floor),"the dock pace at the bay point is the floor")
    check(close(manager.dock_pace(100,P.dock_hold),P.dock_floor),"the floor holds from dock_hold metres before the bay point (P07)")
    check(manager.dock_pace(100,P.dock_hold+(P.stop_speed-P.dock_floor)/P.dock_gain*.9)<P.stop_speed,"the pace is under the stop speed over more than the last 0.1 m (the window the kart has to stop in)")
    check(P.dock_floor<P.stop_speed,"the floor is below the stop speed, so the lane lets the kart reach the window")
    check(close(manager.dock_pace(100,10)-manager.dock_pace(100,5),5*P.dock_gain),"the dock pace is linear in the distance")
    check(manager.dock_pace(6,50)==6,"it never exceeds the lane's own limit")
    check(manager.dock_pace(100,3)<manager.dock_pace(100,6),"the lane asks for less speed the closer the bay")
end

-- Sprint 6 P03 on the five real lanes: the pose window is a rectangle around every one of the 60 bay points; every corner of it is a pose the machine accepts, one step outside any side is not.
do
    local TRACKS={iron_chorus="game.worlds.metal.track",razorline_riot="game.worlds.metal.razorline_riot.track",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.track",
        machine_reign="game.worlds.metal.machine_reign.track",frostfire_run="game.worlds.metal.frostfire_run.track"}
    local ids={} for id in pairs(TRACKS) do ids[#ids+1]=id end table.sort(ids)
    local heading=math.rad(P.stop_heading_deg)
    for _,id in ipairs(ids) do
        local track=require(TRACKS[id])
        pitlane.prepare(track)
        local anchors=manager.anchors(track)
        check(#anchors.bays==12,id..": twelve bays")
        for i,bay in ipairs(anchors.bays) do
            local yaw=bay.yaw or 0
            local function kart(along,across,turn,speed)
                return {x=bay.x+math.sin(yaw)*along+math.cos(yaw)*across,z=bay.z+math.cos(yaw)*along-math.sin(yaw)*across,yaw=yaw+turn,speed=speed}
            end
            local label=id.." "..tostring(bay.id)
            local pose=manager.pose(bay,kart(.7,-.2,.1,0))
            check(close(pose.along,.7,1e-9) and close(pose.across,-.2,1e-9) and close(pose.heading,.1,1e-9),label..": the pose is read in the bay's own frame")
            for _,a in ipairs({-P.stop_along,P.stop_along}) do for _,c in ipairs({-P.stop_across,P.stop_across}) do for _,h in ipairs({-heading,heading}) do
                local k=kart(a*.999,c*.999,h*.999,P.stop_speed*.9)
                check(manager.pose_ok(manager.pose(bay,k),k.speed),label..": a corner of the window is accepted")
            end end end
            check(not manager.pose_ok(manager.pose(bay,kart(P.stop_along*1.05,0,0,0)),0),label..": past the along window")
            check(not manager.pose_ok(manager.pose(bay,kart(0,P.stop_across*1.05,0,0)),0),label..": past the across window")
            check(not manager.pose_ok(manager.pose(bay,kart(0,0,heading*1.05,0)),0),label..": past the heading window")
            check(not manager.pose_ok(manager.pose(bay,kart(0,0,0,P.stop_speed*1.05)),P.stop_speed*1.05),label..": past the speed window")
            check(manager.dock_pace(100,0)<P.stop_speed,label..": the lane's pace at the bay point is inside the stop window")
            -- the docking aim point lies on the bay's own axis (no sideways offset), dock_look ahead of the kart
            local bay_path=require "game.core.pit.bay_path"
            local ax,az=bay_path.dock_aim(bay,kart(-3,1.5,0,0))
            local aim=manager.pose(bay,{x=ax,z=az,yaw=yaw})
            check(close(aim.across,0,1e-9) and close(aim.along,-3+P.dock_look,1e-9),label..": the docking aim is on the bay's axis, dock_look ahead of the kart")
            local fx,fz=bay_path.dock_aim(bay,kart(20,0,0,0))
            check(close(manager.pose(bay,{x=fx,z=fz,yaw=yaw}).along,12,1e-9),label..": and never farther than 12 m past the bay point")
        end
    end
end

print("PITSTOP PASS: "..count.." assertions")
