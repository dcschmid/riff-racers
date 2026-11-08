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

-- 6. the advisor: a suggestion, never a decision - green silence, the last lap is a race to run, the red
--    band asks, the yellow band plans, a road that wants other rubber makes the compound call. -------------
local advisor=require "game.core.pit.advisor"
local function advising(laps,lap,wet,snow,compound,condition)
    local s={pit={},clock={},race={track={laps=laps},drivers={[1]={laps=lap}}},
        weather={gameplay=wet and {dry=false,term=wet,snow_share=snow or 0} or {dry=true}}}
    return advisor.advise(s,1,{tyres={condition=condition or 1,compound=compound or "dry"}})
end
check(advising(7,2)==nil,"fresh rubber on the road it likes says nothing")
check(advising(7,6,nil,nil,"dry",.27)==nil,"one lap to run on 27%: the driver runs it out (the brief's example)")
local word=advising(7,2,nil,nil,"dry",.27)
check(word and word.status=="NOW" and word.text=="PIT RECOMMENDED","the red band asks, the fingers decide")
word=advising(7,2,nil,nil,"dry",.40)
check(word and word.status=="PLAN","the yellow band plans the window")
word=advising(7,2,.8)
check(word and word.text=="WET TYRES RECOMMENDED","a wet road on dry rubber calls the compound")
word=advising(7,2,.8,.9)
check(word and word.text=="SNOW TYRES RECOMMENDED","snow calls snow rubber")
check(advising(7,2,.8,nil,"wet")==nil,"rubber fitted to the road stays quiet")
check(advising(7,5,.8)==nil,"one lap from the flag: no compound call to answer")

print("PITSTOP PASS: "..count.." assertions")
