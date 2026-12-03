-- The tyre choice before the race and the pit advice during it (Sprint 5 S5-17): what the panel recommends is what the person can pick and what the rubber really is at GO,
-- the advisor's message has a cause and a valid compound, the compound it names is the one the stop would fit, and nothing it says outlives the state it was made for.
-- Real runtime sessions (twelve drivers, real weather timeline) for the grid and for the believed weather; the advisor's own arithmetic on the fixture of tests/pitstop.lua for the boundaries.
-- What a whole race does is measured by tools/validation/pit_advice_probe.lua; the numbers are in docs/engineering/gameplay-sprint-5/03-tire-and-pitstop-strategy.md section 13.
-- Rules, never results: nothing here asserts a race outcome.
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"
local race_manager=require "game.core.race.manager"
local choice=require "game.core.pit.choice"
local advisor=require "game.core.pit.advisor"
local manager=require "game.core.pit.manager"
local tyres=require "game.core.pit.tyres"
local events=require "game.core.audio.events"
local data=require "game.content.foundation.pitstop"
local A,D=data.assistant,data.damage
local TICK=1/60
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function world_of(track_id)
    local entry=catalog.track(track_id)
    return entry,overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
end
local function new_session(track_id,seed,scenario,options)
    local entry,world=world_of(track_id)
    local o={difficulty="headliner",seed=seed,humans={{player_slot=1}},weather={seed=seed,scenario=scenario}}
    for k,v in pairs(options or {}) do o[k]=v end
    return runtime.new(world,entry.runtime,harness.environment(entry.runtime),o)
end
local function to_go(s)
    race_manager.start(s.race)
    for _=1,1500 do runtime.step(s,nil,TICK,true);if s.race.phase=="racing" then break end end
    runtime.step(s,nil,TICK,true)
end
local function offered(s) local set={};for _,c in ipairs(choice.options(s)) do set[c]=true end return set end

-- 1. Before the race: the recommendation is the default, every pick is a compound on offer, and the compound at GO is the pick (the human's and the eleven others').
for _,case in ipairs({{"iron_chorus","rain_front",1},{"iron_chorus","storm",2},{"razorline_riot","rain_front",3},{"frostfire_run","snow_front",4},{"frostfire_run","light_snow",5}}) do
    local track,scenario,seed=case[1],case[2],case[3]
    local s=new_session(track,seed,scenario)
    local panel=s.tyre_panel and s.tyre_panel[1]
    local label=track.." "..scenario.." seed "..seed
    check(panel and s.grid_tyres[1]==panel.pick and s.tyre_pick[1]==panel.pick,label..": the recommendation is already the selection")
    local on=offered(s)
    check(on[panel.pick],label..": the recommended compound is on offer on this track")
    local view=choice.view(s,1)
    check(view and view.selected==s.grid_tyres[1] and view.pick==panel.pick,label..": the panel shows the selection the race will use")
    -- an offered compound is picked, one that is not on offer is refused and changes nothing
    for _,compound in ipairs(tyres.COMPOUNDS) do
        local before=s.grid_tyres[1]
        local took=choice.select(s,1,compound)
        check(took==(on[compound] or false),label..": "..compound.." is "..(on[compound] and "taken" or "refused").." on this track")
        check(s.grid_tyres[1]==(on[compound] and compound or before) and s.tyre_pick[1]==s.grid_tyres[1],label..": the grid compound follows the pick, "..compound)
    end
    local want
    for _,c in ipairs(choice.options(s)) do if c~=panel.pick then want=c end end
    check(want and choice.select(s,1,want),label..": the other compound can be picked")
    to_go(s)
    check(s.race.phase=="racing" and s.karts[1].tyres and s.karts[1].tyres.compound==want,label..": the rubber at GO is the pick ("..tostring(s.karts[1].tyres and s.karts[1].tyres.compound)..")")
    for i=2,#s.karts do check(s.karts[i].tyres.compound==s.grid_tyres[i],label..": driver "..i.." starts on its own pick") end
    -- the choice is locked at GO: a late pick changes neither the selection nor the rubber
    check(choice.select(s,1,panel.pick)==false and choice.cycle(s,1,1)==false and s.grid_tyres[1]==want,label..": after GO the choice is locked")
end

-- 1b. A retry of the same race keeps the pick, another race does not take it over.
do
    local first=new_session("iron_chorus",3,"storm")
    local default=first.grid_tyres[1]
    local other
    for _,c in ipairs(choice.options(first)) do if c~=default then other=c end end
    local again=new_session("iron_chorus",3,"storm",{tyre_picks={seed=3,picks={[1]=other}}})
    check(again.grid_tyres[1]==other and again.tyre_pick[1]==other,"a retry (same seed) starts on the compound the person had picked")
    local different=new_session("iron_chorus",4,"storm",{tyre_picks={seed=3,picks={[1]=other}}})
    check(different.grid_tyres[1]==different.tyre_panel[1].pick,"another race (another seed) starts on its own recommendation")
    local bogus=new_session("iron_chorus",3,"storm",{tyre_picks={seed=3,picks={[1]="snow"}}})
    check(bogus.grid_tyres[1]==bogus.tyre_panel[1].pick,"a carried pick that is not on offer here is not taken")
end

-- 2. The advice has a cause, an urgency and, when it is about a stop, a valid compound. The fixture of tests/pitstop.lua: the advisor's own arithmetic, no weather timeline.
local function advising(laps,lap,wet,snow,compound,condition,damage)
    local s={pit={},clock={},race={track={laps=laps},drivers={[1]={laps=lap}}},
        weather={gameplay=wet and {dry=false,term=wet,snow_share=snow or 0} or {dry=true}}}
    return advisor.advise(s,1,{tyres={condition=condition or 1,compound=compound or "dry",damage=damage or 0}})
end
local CASES={
    {name="serious damage",args={7,2,nil,nil,"dry",.9,D.serious+.05},key="damage",status="NOW",reason="damage"},
    {name="road wants RAIN",args={7,2,.8,nil,"dry",1,0},key="compound:wet",status="PLAN",reason="road"},
    {name="road wants FROST",args={7,2,.8,.9,"dry",1,0},key="compound:snow",status="PLAN",reason="road"},
    {name="minor damage",args={7,2,nil,nil,"dry",.9,D.warn+.02},key="damage_minor",status="PLAN",reason="damage"},
    {name="worn rubber, red band",args={7,2,nil,nil,"dry",A.recommend_condition-.02,0},key="pit",status="NOW",reason="wear"},
    {name="worn rubber, yellow band",args={7,2,nil,nil,"dry",A.plan_condition-.05,0},key="worn",status="PLAN",reason="wear"},
    {name="final lap on worn rubber",args={7,6,nil,nil,"dry",A.tyres_worn-.03,0},key="final",status="PLAN",reason="wear"},
}
local valid={dry=true,wet=true,snow=true}
for _,case in ipairs(CASES) do
    local word=advising(table.unpack(case.args,1,7))
    check(word~=nil,case.name..": a message is made")
    check(word.key==case.key and word.status==case.status and word.reason==case.reason,case.name..": key "..tostring(word.key)..", urgency "..tostring(word.status)..", cause "..tostring(word.reason))
    check(type(word.text)=="string" and #word.text>=8 and word.text==word.text:upper(),case.name..": the message is words ("..word.text..")")
    if word.pit then check(valid[word.compound],case.name..": a message about a stop names the set it would put on ("..tostring(word.compound)..")")
    else check(word.compound==nil,case.name..": a message that is not about a stop names no set") end
end
check(advising(7,2)==nil,"fresh rubber on the road it likes says nothing")

-- 2b. The boundaries are the data's, and the order of causes is fixed: serious damage before the road, the road before wear.
check(advising(7,2,nil,nil,"dry",A.plan_condition+.01,0)==nil and advising(7,2,nil,nil,"dry",A.plan_condition,0).key=="worn","the yellow band starts at plan_condition")
check(advising(7,2,nil,nil,"dry",A.recommend_condition+.01,0).key=="worn" and advising(7,2,nil,nil,"dry",A.recommend_condition,0).key=="pit","the red band starts at recommend_condition")
check(advising(7,2,nil,nil,"dry",1,D.warn-.01)==nil and advising(7,2,nil,nil,"dry",1,D.warn).key=="damage_minor","minor damage starts at damage.warn")
check(advising(7,2,nil,nil,"dry",1,D.serious-.01).key=="damage_minor" and advising(7,2,nil,nil,"dry",1,D.serious).key=="damage","serious damage starts at damage.serious")
check(advising(7,2,.8,nil,"dry",A.recommend_condition-.05,D.serious+.1).key=="damage","serious damage outranks the road and the wear")
check(advising(7,2,.8,nil,"dry",A.recommend_condition-.05,0).key=="compound:wet","the road's call outranks wear")
check(advising(7,5,.8,nil,"dry",1,0)==nil and advising(7,4,.8,nil,"dry",1,0).key=="compound:wet","a compound call needs two laps to run (one lap from the flag: none)")
check(advising(7,6,nil,nil,"dry",1,D.serious+.1)==nil,"the last lap never calls a stop, whatever the damage")
check(advising(7,6,nil,nil,"dry",A.tyres_worn+.05,0)==nil and advising(7,6,nil,nil,"dry",A.tyres_worn,0).key=="final","the last lap says STAY OUT only on rubber at the data's limit")
-- the same state asked twice is the same message (the advisor holds no memory)
for _,case in ipairs(CASES) do
    local a,b=advising(table.unpack(case.args,1,7)),advising(table.unpack(case.args,1,7))
    check(a.key==b.key and a.text==b.text and a.compound==b.compound,case.name..": the same state, the same message")
end

-- 3. The compound a message names is the one the lane starts from, on a real timeline: sweep seeds, scenarios, roads, race progress and rubber.
-- (the stop's own call is made on the believed weather: forecast.lua, the panel's skill 0.5; a human who is told about the road gets that compound as the default)
local contradicted,sweeps,named=0,0,0
for _,case in ipairs({{"iron_chorus","storm"},{"iron_chorus","rain_front"},{"iron_chorus","wet_day"},{"frostfire_run","snow_front"},{"frostfire_run","heavy_snow"}}) do
    for seed=1,6 do
        local s=new_session(case[1],seed,case[2])
        to_go(s)
        local k=s.karts[1]
        local on=offered(s)
        local snowy=case[1]=="frostfire_run"
        for _,p in ipairs({.05,.25,.5,.75}) do
            s.weather.race_progress=p
            s.race.drivers[1].progress=math.floor(p*s.race.track.laps*#s.race.track.checkpoints)
            s.race.drivers[1].laps=math.floor(p*s.race.track.laps)
            for _,level in ipairs({0,.3,.55,.9}) do
                s.weather.gameplay=level==0 and {dry=true} or {dry=false,term=level,snow_share=snowy and 1 or 0}
                k.road_gameplay=nil
                for _,rubber in ipairs(choice.options(s)) do
                    k.tyres=tyres.new(rubber)
                    k.assist_cache=nil
                    sweeps=sweeps+1
                    local word=advisor.advise(s,1,k)
                    local call=manager.pick_compound(s,1,k)
                    local default=manager.default_pick(s,1,k)
                    check(on[call] and on[default],"the stop's call and the lane's default are compounds on offer ("..tostring(call).."/"..tostring(default)..")")
                    if word and word.pit then check(on[word.compound],"a stop message names a compound on offer: "..word.key.." "..tostring(word.compound)) end
                    if word and word.reason=="road" then
                        named=named+1
                        check(word.compound~=rubber and word.key=="compound:"..word.compound,"a road message names another compound than the one on ("..tostring(word.compound)..")")
                        check(default==word.compound,"the lane's default is the compound the message names ("..tostring(default).." vs "..tostring(word.compound)..")")
                        if call~=word.compound then contradicted=contradicted+1 end
                    else
                        check(default==call,"without a road message the default is the racer's own call")
                        if word and word.pit then check(word.compound==call,"a message about the rubber names the set the stop would put on") end
                    end
                end
            end
        end
    end
end
check(sweeps>=900,"the sweep is wide ("..sweeps..")")
check(named>0,"the road message does appear in the sweep ("..named..")")
check(contradicted>0,"the sweep contains states in which the message and the believed weather's call differ - the case this package closes ("..contradicted..")")

-- 4. Nothing outlives the state it was made for: the assistant's cache is a rate limit, not a memory.
do
    local s={pit={busy={}},clock={time=10},race={track={laps=7,checkpoints=nil},drivers={[1]={laps=2}}},weather={gameplay={dry=true}}}
    local k={tyres=tyres.new("dry"),pit={state="RACING"}}
    k.tyres.condition=A.recommend_condition-.05
    local word=advisor.assist(s,1,k)
    check(word and word.key=="pit" and word.status=="NOW" and word.compound=="dry" and word.reason=="wear" and word.time==10,"the assistant's message carries urgency, cause, set and the time it was made")
    -- fresh rubber the same instant: the old message must not be handed out
    tyres.reset(k.tyres,"dry")
    check(advisor.assist(s,1,k)==nil,"a set fitted this instant: the recommendation is gone at once, not after the cache runs out")
    -- damage the same instant
    k.tyres.damage=D.serious+.1
    local damaged=advisor.assist(s,1,k)
    check(damaged and damaged.key=="damage" and damaged.reason=="damage","damage this instant: the urgent message is there at once")
    -- a stop asked for or cancelled changes the state, so it changes the message
    k.tyres.damage=0
    k.pit.state="PIT_REQUESTED"
    check(advisor.assist(s,1,k)==nil or advisor.assist(s,1,k).key~="damage","a requested stop: the old damage message is not repeated")
    -- a lap later: the message is made again, not read from the cache
    k.pit.state="RACING";k.tyres.condition=A.plan_condition-.05
    local a=advisor.assist(s,1,k)
    s.race.drivers[1].laps=3
    k.tyres.condition=1
    check(advisor.assist(s,1,k)==nil and a and a.key=="worn","another lap: no old message")
    -- without any change the rate limit holds (the HUD asks every frame): the same table, no second computation inside 0.4 s
    k.tyres.condition=A.plan_condition-.05
    local first=advisor.assist(s,1,k)
    k.tyres.condition=A.plan_condition-.06
    check(advisor.assist(s,1,k)==first,"within 0.4 s and with the same state the answer is the same one")
    s.clock.time=s.clock.time+.41
    check(advisor.assist(s,1,k)~=first,"after 0.4 s the answer is made again")
    -- the clock running backwards (a restart) never serves an old answer
    s.clock.time=0
    check(advisor.assist(s,1,k)~=first,"a clock that went back does not serve an answer from the future")
end

-- 5. A forecast that changes after the lane showed it: what was shown is what is fitted, and a new request starts fresh.
do
    local s=new_session("iron_chorus",2,"storm")
    to_go(s)
    local k=s.karts[1]
    k.tyres=tyres.new("dry");k.road_gameplay=nil;s.weather.gameplay={dry=true}          -- a dry road and dry rubber: no road message, the default is the racer's own call
    -- find two points of the race at which the stop's own call differs (the believed weather moves)
    local early,late,first,second
    local previous
    for step=0,40 do
        local p=step/40
        s.weather.race_progress=p;s.race.drivers[1].progress=math.floor(p*s.race.track.laps*#s.race.track.checkpoints)
        local call=manager.pick_compound(s,1,k)
        if previous and call~=previous.call then early,late,first,second=previous.p,p,previous.call,call;break end
        previous={p=p,call=call}
    end
    check(early,"the believed weather changes the stop's call somewhere in the race (a forecast that moves)")
    local p=manager.new()
    k.pit=p
    s.weather.race_progress=early;s.race.drivers[1].progress=math.floor(early*s.race.track.laps*#s.race.track.checkpoints)
    p.state="PIT_APPROACH"
    local shown=manager.next_set(s,1,k,p)
    check(shown==first,"the lane shows the call of that moment ("..tostring(shown)..")")
    s.weather.race_progress=late;s.race.drivers[1].progress=math.floor(late*s.race.track.laps*#s.race.track.checkpoints)
    s.clock.time=s.clock.time+30
    check(manager.pick_compound(s,1,k)==second,"... and the believed weather has moved since")
    check(manager.next_set(s,1,k,p)==shown,"the lane still shows what it showed: no flicker within a visit")
    -- the service puts on what was shown
    local bay=s.pit.anchors.bays[1]
    p.state,p.bay,p.s,p.stop="PIT_SERVICING",1,bay.s,bay.s
    p.duration,p.due,p.service=3,s.clock.time+3*.3,.7;s.pit.busy[1]=1
    k.x,k.z,k.speed=bay.x,bay.z,0
    local fitted
    events.on(s.bus,"tyres_fitted",function(d) if d.driver_id==1 then fitted=d.compound end end)
    for _=1,60 do s.clock.time=s.clock.time+TICK;manager.step(s,1,k,TICK) end
    check(fitted==shown and k.tyres.compound==shown,"the set that goes on is the one that was shown ("..tostring(fitted).." / "..tostring(shown)..")")
    -- a pick of the person beats the default; the next request starts without the old default
    local q=manager.new();k.pit=q
    q.pick_cache={time=0,value=first};q.pick="wet"
    check(manager.next_set(s,1,k,q)=="wet","the person's pick is what is shown and fitted")
    q.state="RACING"
    manager.request(s,1,k)
    check(k.pit.pick==nil and k.pit.pick_cache==nil,"a new request forgets the old default and the old pick")
end

-- 6. The advisor and the choice read, they do not decide: no write to rubber, state, order or clock; a message sends no event (it is words on the screen, not a sound).
for _,path in ipairs({"game/core/pit/advisor.lua","game/core/pit/choice.lua","game/core/pit/forecast.lua","game/core/pit/road_call.lua"}) do
    local f=assert(io.open(path,"rb"));local source=f:read("a");f:close()
    local code=source:gsub("%-%-[^\n]*","")
    check(not code:find("tyres%.reset",1) and not code:find("pit%.state%s*=[^=]") and not code:find("[^%w_]p%.state%s*=[^=]") and not code:find("clock%.time%s*=[^=]")
        and not code:find("finish_time") and not code:find("events%.emit"),path.." writes no rubber, no state, no clock, no result and sends no event")
end
do
    local f=assert(io.open("game/core/pit/advisor.lua","rb"));local source=f:read("a"):gsub("%-%-[^\n]*","");f:close()
    for target in source:gmatch("kart%.([%w_]+)%s*=[^=]") do check(target=="assist_cache","the advisor writes only its own cache, not kart."..target) end
end
do
    local bus=events.new()
    local emitted=0
    for _,name in ipairs({"tyres_fitted","pit_request","pit_release","weather_change"}) do events.on(bus,name,function() emitted=emitted+1 end) end
    local s={pit={},clock={time=3},bus=bus,race={track={laps=7},drivers={[1]={laps=2}}},weather={gameplay={dry=false,term=.8,snow_share=0}}}
    local k={tyres=tyres.new("dry"),pit={state="RACING"}}
    k.tyres.condition=.2;k.tyres.damage=.5
    check(advisor.assist(s,1,k)~=nil and emitted==0,"a message sends no event: it is a line on the screen, never a sound")
end

print(string.format("PIT ADVICE PASS: %d assertions (%d sweeps, %d road messages, %d states in which the message and the call differ)",count,sweeps,named,contradicted))
