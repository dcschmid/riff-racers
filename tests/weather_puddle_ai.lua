-- How the AI answers standing water: a driver that can step out of a filled puddle on its line cheaply makes ONE decision (a lane just outside the nearer edge of
-- the water, with room for its own swing) and holds it until the puddle is behind it; the cautious go further than the bold; nothing is attempted in a bend, off a
-- lane the kart is not holding, in the middle of a pass, on a route or on a dry road; the road edge and the shift limit are respected; a chain of puddles is one
-- band; and the decision is a pure function of what the driver can see (no kart is written to, no grip is given).
-- Pure Lua, fast: `python3 tools/validation/run_lua.py tests/weather_puddle_ai.lua`. A whole race: tests/weather_puddle_report.lua.
local response=require "game.core.weather.response"
local data=require "game.content.foundation.weather"
local PU=data.ai.puddle
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,why) check(math.abs(a-b)<1e-9,why.." ("..a.." vs "..b..")") end

-- A straight test road: 300 nodes, 5 m apart; the puddle's middle is at 400 m.
local track={id="iron_chorus",length=1500,points={}}
for i=1,300 do track.points[i]={distance=(i-1)*5} end
local function puddle(o)
    o=o or {}
    return {id=o.id or 1,fill=o.fill or 1,radius=o.radius or 2.5,aspect=o.aspect or 1.8,lateral=o.lateral or 0,distance=o.distance or 400,node=81}
end
local function driver(o)
    o=o or {}
    local list=o.puddles or {puddle()}
    return {wx={dry=o.dry or false,puddle_shift=o.shift or 3.4,puddle_sight=o.sight or 2.4,puddle_pace=o.pace or .6,brake_factor=.9},puddles=list,state=o.state or "RACE_LINE",lateral=o.lateral,lane=o.lane or 0,time=0}
end
local function lane_for(ai,lane,o)
    o=o or {}
    return response.puddle_lane(ai,o.track or track,o.node or 70,lane,o.speed or 25,o.edge or 6.5,o.curve or 0)       -- node 70 = 345 m: 55 m before the puddle's middle
end
local W=2.5*PU.core+PU.margin+PU.hold         -- the lane that is held: this far from the water's middle

-- A: a lane in the water's span is moved to just outside the nearer edge of it (with the room for the kart's swing), and only to that.
do
    local ai=driver({lateral=0.4,lane=0.4})
    local out=lane_for(ai,0.4)
    check(ai.puddle_dodging==true,"a lane through a filled puddle in sight is a dodge")
    near(math.abs(out),W,"the lane goes just outside the span, no further")
    local ai2=driver({lateral=-0.4,lane=-0.4})
    local out2=lane_for(ai2,-0.4)
    check(out2==-W and out==W,"it takes the nearer side: right of the middle goes right, left goes left")
    local clear=driver({lateral=W+.3,lane=W+.3})
    check(lane_for(clear,W+.3)==W+.3 and not clear.puddle_dodging,"a lane already beside the water is left alone")
end
-- B: the shift limit belongs to the driver: the bold do not bother with what costs them a few metres.
do
    local cautious=driver({shift=W+.2,lateral=0,lane=0})
    check(lane_for(cautious,0)~=0 and cautious.puddle_dodging,"a cautious driver (a limit above the shift) steps out")
    local bold=driver({shift=W-.5,lateral=0,lane=0})
    check(lane_for(bold,0)==0 and not bold.puddle_dodging,"a bold driver (a limit below the shift) drives through")
    local exact=driver({shift=W,lateral=0,lane=0})
    check(lane_for(exact,0)~=0,"a limit equal to the shift is enough")
end
-- C: when not to decide.
do
    local function untouched(ai,label,o) check(lane_for(ai,.2,o)==.2 and not ai.puddle_dodging and ai.puddle_hold==nil,label) end
    untouched(driver({dry=true,lateral=.2,lane=.2}),"a dry road: nothing")
    untouched(driver({state="OVERTAKE",lateral=.2,lane=.2}),"in a pass the lane belongs to the pass")
    untouched(driver({state="DEFEND",lateral=.2,lane=.2}),"in a defence the lane belongs to the defence")
    untouched(driver({state="YIELD",lateral=.2,lane=.2}),"waiting for a ramp bypass: nothing")
    local routed=driver({lateral=.2,lane=.2});routed.route={}
    untouched(routed,"on a route: nothing")
    local approach=driver({lateral=.2,lane=.2});approach.jump_approach=true
    untouched(approach,"on a jump approach: nothing")
    untouched(driver({lateral=.2,lane=.2,puddles={puddle({fill=.1})}}),"a puddle that is barely there is not seen")
    untouched(driver({lateral=.2,lane=.2,puddles={puddle({distance=300})}}),"a puddle behind the driver is not chased")
    untouched(driver({lateral=.2,lane=.2,puddles={puddle({distance=900})}}),"a puddle beyond sight is not seen yet")
    untouched(driver({lateral=.2,lane=.2,sight=.4}),"a driver that reads the road a shorter way ahead sees it later")
    untouched(driver({lateral=.2,lane=.2,shift=0}),"a driver with no limit never leaves the line")
    untouched(driver({lateral=.2,lane=.2}),"a bend: no bend is given up for a puddle",{curve=PU.corner_curve+.01})
    untouched(driver({lateral=.2+PU.max_bias+.2,lane=.2}),"a kart far off its lane cannot be predicted: no decision")
    local plain=driver({lateral=.2,lane=.2});plain.puddles={}
    untouched(plain,"no puddles on this road")
    local blind=driver({lateral=.2,lane=.2});blind.puddles=nil
    untouched(blind,"a driver without the puddle list (an old session) is unaffected")
    local mid=driver({lateral=.2,lane=.2,puddles={puddle({distance=345+2.5*1.8*.5})}})
    check(lane_for(mid,.2)~=.2,"while it is still in the water the driver steps out of it")
end
-- D: the road edge is respected, and a puddle that blocks the whole road is driven through.
do
    local near_edge=driver({lateral=.3,lane=.3,puddles={puddle({lateral=-2})}})
    local out=lane_for(near_edge,.3,{edge=W-2+.5})
    check(near_edge.puddle_dodging,"a puddle near one edge is dodged")
    near(out,-2+W,"the free side is taken")
    local lopsided=driver({lateral=-2.1,lane=-2.1,puddles={puddle({lateral=-2})}})
    near(lane_for(lopsided,-2.1,{edge=-2+W+.2}),-2+W,"the nearer side is out of the road: the other one is taken")
    local blocked=driver({lateral=0,lane=0,puddles={puddle({lateral=0,radius=6})}})
    check(lane_for(blocked,0,{edge=3})==0 and not blocked.puddle_dodging,"a puddle across the whole road is driven through")
end
-- E: the kart's lag behind its lane is made up for, but only away from the water.
do
    local toward=driver({lateral=.5,lane=1.5})                      -- expected over the water: 0.5, the right side is nearer; the kart lags to the left, toward the water
    local out=lane_for(toward,1.5)
    check(toward.puddle_dodging and out>W,"a kart that lags toward the water is commanded further from it ("..out..")")
    near(out,W+PU.lead*1.0,"by the lead share of the lag")
    local away=driver({lateral=2.5,lane=1.5})                       -- expected 2.5: the right side again; the kart runs further right than its lane, away from the water
    near(lane_for(away,1.5),W,"a kart that runs further out than its lane is not helped into the water")
    local left=driver({lateral=-.2,lane=-1.2})                      -- expected -0.2 (the left side is nearer); the kart lags to the right (+1.0), toward the water
    near(lane_for(left,-1.2),-W-PU.lead*1.0,"the same on the left side")
end
-- F: ONE decision, held until the puddle is behind: the racing line may swing, the lane does not; the lag is smoothed and never pulls toward the water.
do
    local ai=driver({lateral=.4,lane=.4})
    local first=lane_for(ai,.4)
    check(ai.puddle_hold~=nil and ai.puddle_hold.side==(first>0 and "hi" or "lo"),"the decision is stored with its side")
    ai.lateral,ai.lane,ai.time=first>0 and 3 or -3,first,.1
    local again=lane_for(ai,first>0 and -2 or 2,{node=72})          -- the racing line swung to the other side: the held lane stays
    check(first>0 and again>=first-1e-9 or first<0 and again<=first+1e-9,"the lane stays on its side while the racing line swings ("..first.." > "..again..")")
    for i=1,50 do
        ai.lateral=(first>0 and 1 or -1)*(1.5+3*math.sin(i))        -- a kart that weaves wildly across the lane
        ai.time=.1+i*.1
        local out=lane_for(ai,0,{node=72})
        check(first>0 and out>=first-1e-9 or first<0 and out<=first+1e-9,"the commanded lane never moves toward the water ("..out..")")
        check(ai.puddle_dodging,"and the dodge flag holds")
    end
    local passed=lane_for(ai,.7,{node=100})                         -- node 100 = 495 m: the puddle's tail (400 + 4.5) is far behind
    check(passed==.7 and ai.puddle_hold==nil and not ai.puddle_dodging,"the hold ends when the puddle is behind the kart")
    local dried=driver({lateral=.4,lane=.4})
    lane_for(dried,.4)
    dried.puddles[1].fill=.05
    check(lane_for(dried,.4,{node=71})==.4 and dried.puddle_hold==nil,"and when the water dries away")
    local a,b=driver({lateral=.3,lane=.3}),driver({lateral=.3,lane=.3})
    check(lane_for(a,.3)==lane_for(b,.3),"the same view gives the same decision")
    local ahead=driver({lateral=.4,lane=.4,puddles={puddle({distance=345+1400})}})   -- a puddle almost one lap away along the road is not 'ahead'
    check(lane_for(ahead,.4)==.4 and not ahead.puddle_dodging,"a puddle just behind the kart is never mistaken for one a lap ahead")
end
-- F2: a chain of puddles is one band of road.
do
    local pair=driver({lateral=0,lane=0,puddles={puddle({id=1,lateral=0,distance=400}),puddle({id=2,lateral=3.2,distance=430})}})
    local out=lane_for(pair,0)
    check(pair.puddle_dodging and #pair.puddle_hold.chain==2,"two puddles one after the other are planned together")
    near(math.abs(out),W,"the lane goes round the whole band of the first puddle ("..out..")")
    local far=driver({lateral=0,lane=0,puddles={puddle({id=1,lateral=0,distance=400}),puddle({id=2,lateral=3.2,distance=400+PU.chain+30})}})
    lane_for(far,0)
    check(#far.puddle_hold.chain==1,"a puddle further along than the chain length is a decision of its own")
    -- the second puddle sits where the first puddle's nearer side would lead: the band is widened and the lane goes round the other side of the whole thing
    local trap=driver({lateral=.4,lane=.4,puddles={puddle({id=1,lateral=0,distance=400}),puddle({id=2,lateral=W+.5,distance=430})}})
    local out2=lane_for(trap,.4)
    check(trap.puddle_dodging and out2<0,"the way round one puddle never leads into the next: the free side is taken ("..out2..")")
end
-- F4: water that cannot be avoided: lift before it, by temperament, never below the aquaplaning threshold, never for a clear lane.
do
    local H=data.puddle.hydro
    local function cap_for(ai,lane,target,o)
        o=o or {}
        return response.puddle_speed(ai,o.track or track,o.node or 78,o.speed or 30,lane,target)      -- node 78 = 385 m: 15 m before the puddle's middle, 8.5 m before its edge
    end
    local bold,cautious=driver({lateral=0,lane=0,pace=.8}),driver({lateral=0,lane=0,pace=.2})
    local cb,cc=cap_for(bold,0,34),cap_for(cautious,0,34)
    check(cb<34 and cc<34,"a driver heading into water it cannot avoid lifts before it ("..cb.." / "..cc..")")
    check(cb>cc,"the bold carry more speed into the water than the cautious ("..cb.." > "..cc..")")
    local allowed_bold=H.speed_from+(H.speed_to-H.speed_from)*.8
    local allowed_cautious=H.speed_from+(H.speed_to-H.speed_from)*.2
    check(cc>=allowed_cautious-1e-9 and cb>=allowed_bold-1e-9,"never below the speed they are willing to carry")
    near(cap_for(cautious,0,34,{node=80}),allowed_cautious,"at the edge of the water the cap is exactly the speed they are willing to carry")
    check(cap_for(cautious,0,34,{node=20})==34 and cap_for(cautious,0,34,{node=70})==34,"far from it (55 m: a car brakes from 34 to 19 m/s in 20 m) there is nothing to do yet")
    check(cap_for(driver({lateral=0,lane=0,puddles={puddle({lateral=0})}}),W+1,34)==34,"a lane clear of the water needs no lift (a dodge works)")
    check(cap_for(driver({lateral=0,lane=0,puddles={puddle({fill=.3})}}),0,34)==34,"a puddle that is barely there is not worth it")
    check(cap_for(driver({lateral=0,lane=0,puddles={puddle({distance=300})}}),0,34)==34,"water behind the kart is behind")
    check(cap_for(cautious,0,H.speed_from-1)==H.speed_from-1,"a driver already slower than the threshold is not asked for more")
    local slow=driver({lateral=0,lane=0,pace=.2})
    check(cap_for(slow,0,16,{speed=14})==16,"slow and not planning fast: nothing")
    check(cap_for(driver({dry=true,lateral=0,lane=0}),0,34)==34,"a dry road: nothing")
    local routed=driver({lateral=0,lane=0});routed.wx.puddle_pace=0
    check(cap_for(routed,0,34)==34,"a driver without the response is unaffected")
    PU.tracks.iron_chorus=false
    check(cap_for(driver({lateral=0,lane=0,pace=.2}),0,34)==34,"a track switched off is driven as before")
    PU.tracks.iron_chorus=true
    local a1,a2=cap_for(driver({lateral=0,lane=0,pace=.5}),0,34),cap_for(driver({lateral=0,lane=0,pace=.5}),0,34)
    check(a1==a2,"the same view gives the same cap")
    -- a skilled driver carries less into the water than a driver without the touch, other things equal (the pace follows the weather skill)
    local response_mod=require "game.core.weather.response"
    local gameplay=require "game.core.weather.gameplay"
    local personalities=require "game.content.foundation.personalities"
    local w={road_wetness=1,snow_amount=0,rain_intensity=.5,snow_intensity=0,snow_packed=0,wet_cap=1,snow_cap=0,cloud_amount=.9,gameplay=gameplay.new()}
    gameplay.update(w)
    local function pace_of(rain_skill)
        local p=setmetatable({rain_skill=rain_skill,snow_skill=.5},{__index=personalities.daniel_stormforge})
        local ai={weather=w.gameplay}
        response_mod.update(ai,response_mod.resolve(p,nil))
        return ai.wx.puddle_pace
    end
    check(pace_of(.95)<pace_of(.5) and pace_of(.5)<pace_of(.05),"a master carries less speed into water than a neutral driver, a driver without the touch more")
end
-- F3: only on the tracks where it is switched on.
do
    local other={id="some_new_track",length=track.length,points=track.points}
    local ai=driver({lateral=.2,lane=.2})
    check(response.puddle_lane(ai,other,70,.2,25,6,0)==.2 and not ai.puddle_dodging,"a track nobody switched on is not switched on by itself")
    for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign"}) do check(PU.tracks[id]==true,id..": measured to help, switched on") end
    PU.tracks.iron_chorus=false
    local off=driver({lateral=.2,lane=.2})
    check(lane_for(off,.2)==.2 and not off.puddle_dodging,"and a track switched off is driven as before")
    PU.tracks.iron_chorus=true
end
-- G: the data switch.
do
    PU.enabled=false
    local ai=driver({lateral=.2,lane=.2})
    check(lane_for(ai,.2)==.2 and not ai.puddle_dodging,"the data switch turns the decision off")
    PU.enabled=true
    check(lane_for(driver({lateral=.2,lane=.2}),.2)~=.2,"and on again")
end
-- H: the limit comes from the temperament the driver already has: the cautious step out further than the bold, nobody beyond the data's limit.
do
    local fixtures=require "tests.fixtures"
    local runtime=require "game.main.runtime"
    local world=require "game.worlds.metal.world"
    local fixture=fixtures.loop();fixture.laps=1
    local session=runtime.new(world,fixture,fixtures.flat(),{difficulty="headliner",seed=731,weather={seed=424242,override={state="heavy_rain"},
        profile={ladder="rain",allowed_weather={"clear","partly_cloudy","cloudy","light_rain","rain","heavy_rain"},scenarios={stable_clear=1}}},telemetry=true})
    local by={}
    for _,p in ipairs(session.ai_config.personalities) do by[p.identity]=p.weather end
    check(by.jax_monroe and by.sage_chen,"the roster identities resolved their weather response")
    check(by.sage_chen.puddle_shift>by.jax_monroe.puddle_shift+.8,"the cautious analyst steps out further than the aggressive risk-taker ("..by.sage_chen.puddle_shift.." > "..by.jax_monroe.puddle_shift..")")
    local shifts,count={},0
    for id,r in pairs(by) do
        check(r.puddle_shift>0 and r.puddle_shift<=PU.max_shift,id..": the limit stays inside the data's bound")
        check(r.puddle_sight>PU.horizon*.7 and r.puddle_sight<PU.horizon*1.3,id..": the sight is the data's horizon, scaled a little by skill")
        local key=string.format("%.3f",r.puddle_shift)
        if not shifts[key] then shifts[key]=true;count=count+1 end
    end
    check(count>=10,"the field answers standing water with at least ten different limits ("..count..")")
    local ai=session.ai[2]
    check(ai.puddles==session.puddles,"every driver reads the shared puddle list, not a copy")
    local dry=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=731,telemetry=true})
    check(dry.ai[2].puddles~=nil and #dry.ai[2].puddles==0,"a dry race has no puddles to see")
end
print("WEATHER PUDDLE AI PASS: "..checks.." decision, hold, chain, limit, neutrality and fairness assertions")
