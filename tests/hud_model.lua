-- In-race HUD view-model contract. Pure Lua: synthetic sessions drive every trigger (position debounce, laps,
-- checkpoints, Groove, wrong way, recovery, start, finish, restart/pause safety), then real AI races on every
-- registered track prove the model never errors, never shows stuck callouts and never cries wrong way.
-- This does not prove the GUI renders; the engine probes (hud-shots, menu-smoke, menu-finish-smoke) do.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local model=require "game.ui.hud.model"
local sample=require "game.ui.hud.sample"
local events=require "game.core.audio.events"
local triggers=require "game.ui.hud.triggers"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,e) return math.abs(a-b)<=(e or 1e-6) end
local DT=.05
local function ctx(over)
    local c={dt=DT,track_id="sample_ring"}
    for k,v in pairs(over or {}) do c[k]=v end
    return c
end
-- Step the model for `seconds` of wall time; returns the last view.
local function adv(m,s,seconds,over)
    local v
    for _=1,math.max(1,math.floor(seconds/DT+.5)) do v=model.step(m,s,ctx(over)) end
    return v
end
local function fresh(opts,over)
    -- Explicit three-lap fixture exercises generic HUD triggers independently of race presets.
    local fixture={laps=3,drivers=8}
    for k,v in pairs(opts or {}) do fixture[k]=v end
    local s=sample.session(fixture)
    local m=model.new()
    local v=model.step(m,s,ctx(over))
    return s,m,v
end
local function lane(v,name) return v.callouts[name] end

-- first frame --------------------------------------------------------------------------------------
local s,m,v=fresh()
check(v.position.n==1 and v.position.suffix=="ST" and v.position.total==8 and v.position.p1,"position block")
check(lane(v,"main")==nil and lane(v,"info")==nil,"nothing fires on the first frame")
check(v.lap.n==1 and v.lap.laps==3 and not v.lap.final,"lap 1 / 3")
check(v.times.time.whole=="0:12" and v.times.lap.whole=="0:12" and v.times.best.whole=="-:--","times with no best yet")
check(v.speed.kmh==65 and not v.speed.boosted and not v.speed.off_track,"speed readout")
check(v.fade[1]>0 and v.fade[1]<1 and v.fade[4]==0,"HUD fades in staggered")
v=adv(m,s,1)
check(v.fade[1]==1 and v.fade[4]==1,"fade completes")
check(model.step(m,{},ctx())==nil and model.step(m,{race={},karts={}},ctx())==nil and model.step(m,nil,ctx())==nil,"partial sessions yield nil")
s.karts[1].speed=-5
check(model.step(m,s,ctx()).speed.kmh==0,"reversing never shows a negative speed")

-- position: numeral debounce, callout window, rival name --------------------------------------------
local function shuffle(s,ids) for i,id in ipairs(ids) do s.race.drivers[id].position=i end end
s,m,v=fresh()
s.race.drivers[1].position=2;v=adv(m,s,DT)
s.race.drivers[1].position=1;v=adv(m,s,.5)
check(v.position.n==1 and lane(v,"main")==nil,"a one-frame position flicker changes nothing")
shuffle(s,{2,3,1,4,5,6,7,8})            -- the player drops to P3, driver 3 is now P2
v=adv(m,s,.15)
check(v.position.n==1,"numeral waits for a stable place")
v=adv(m,s,.1)
check(v.position.n==3 and v.position.suffix=="RD" and not v.position.gain and v.position.scale>1,"numeral bumps after .12 s")
check(lane(v,"main")==nil,"callout waits longer than the numeral")
v=adv(m,s,.15)
check(lane(v,"main") and lane(v,"main").kind=="lost" and lane(v,"main").title=="3RD","position lost callout")
check(lane(v,"main").sub=="TEX RIVERS PASSES" and lane(v,"main").tag=="POSITION LOST","names the driver who passed")
v=adv(m,s,6)
check(lane(v,"main")==nil,"callout leaves")
shuffle(s,{2,1,3,4,5,6,7,8})            -- retake one place: P2, passing the driver now behind
v=adv(m,s,.6)
check(lane(v,"main") and lane(v,"main").kind=="gained" and lane(v,"main").title=="2ND","position gained callout")
check(lane(v,"main").sub=="PASSED TEX RIVERS" and v.position.gain,"gain names the driver passed")
s,m,v=fresh({elapsed=1})
shuffle(s,{2,1,3,4,5,6,7,8});v=adv(m,s,1)
check(v.position.n==2 and lane(v,"main")==nil,"no position callouts while the grid is still forming")
s,m,v=fresh({phase="countdown",countdown=2,elapsed=0})
shuffle(s,{2,1,3,4,5,6,7,8});v=adv(m,s,1)
check(lane(v,"main")==nil,"no position callouts before the race starts")

-- laps ------------------------------------------------------------------------------------------------
s,m,v=fresh()
local d=s.race.drivers[1]
d.laps,d.lap_start,d.best_lap,d.passed,d.last_gate,d.next_gate=1,40,40,8,1,2
v=adv(m,s,DT)
check(lane(v,"main").kind=="lap" and lane(v,"main").title=="LAP 2 / 3" and lane(v,"main").sub=="0:40.00","lap callout without a baseline")
check(lane(v,"main").tag==nil,"first ever lap has nothing to beat")
check(v.times.lap.whole=="0:40" and v.times.best.whole=="0:40","LAP row holds the completed lap; BEST updates")
v=adv(m,s,3)
check(lane(v,"main")==nil and v.times.lap.whole=="0:00" and v.times.lap.tone==nil,"LAP row returns to the running lap")
d.laps,d.lap_start,d.best_lap,d.passed=2,78,38,16
v=adv(m,s,DT)
check(lane(v,"main").kind=="final_lap" and lane(v,"main").title=="FINAL LAP" and lane(v,"main").tag=="NEW BEST LAP","final lap beats the race best")
check(lane(v,"main").sub=="0:38.00   -2.00" and v.times.lap.tone=="good","final lap shows the delta in the LAP row tone")
check(v.lap.final and v.lap.n==3,"lap row says FINAL")
local records={sample_ring={overall={best_lap=41,best_total=130}}}
s,m,v=fresh(nil,{records=records})
d=s.race.drivers[1]
check(v.times.best.whole=="0:41" and not v.times.best.new,"BEST starts from the stored record")
d.laps,d.lap_start,d.best_lap,d.passed=1,40,40,8
v=adv(m,s,DT)
check(lane(v,"main").tag=="NEW BEST LAP" and lane(v,"main").sub=="0:40.00   -1.00","beating the stored best")
check(v.times.best.new and v.times.best.whole=="0:40","BEST row marks NEW")
s,m,v=fresh(nil,{records=records})
d=s.race.drivers[1]
d.laps,d.lap_start,d.best_lap,d.passed=1,45,45,8
v=adv(m,s,DT)
check(lane(v,"main").tag==nil and lane(v,"main").sub=="0:45.00   +4.00" and not v.times.best.new,"slower than the record is a plain lap")

-- checkpoints -------------------------------------------------------------------------------------------
s,m,v=fresh()
d=s.race.drivers[1]
d.passed,d.last_gate,d.next_gate=1,2,3
v=adv(m,s,DT)
check(lane(v,"info") and lane(v,"info").kind=="checkpoint" and lane(v,"info").title=="CHECKPOINT 1 / 7","checkpoint callout in the info lane")
check(lane(v,"main")==nil,"checkpoint never takes the main lane")
d.passed,d.last_gate,d.next_gate=2,3,4
v=adv(m,s,DT)
check(lane(v,"info").title=="CHECKPOINT 1 / 7","checkpoint cooldown rate-limits the lane")
v=adv(m,s,3)
d.passed,d.last_gate,d.next_gate=8,1,2
v=adv(m,s,DT)
check(lane(v,"info")==nil,"the finish gate is not announced as a checkpoint")
s,m,v=fresh()
s.assists.track_guidance=false
s.race.drivers[1].passed,s.race.drivers[1].last_gate=1,2
v=adv(m,s,DT)
check(lane(v,"info")==nil,"checkpoints respect the guidance assist")

-- Groove, boost ----------------------------------------------------------------------------------------
s,m,v=fresh()
local k=s.karts[1]
k.groove=30;v=adv(m,s,DT)
check(v.groove.state=="build" and near(v.groove.fill,.3) and near(v.groove.marker,.6) and v.groove.gain_k>0 and v.groove.pulse>1,"Groove gain reaction")
k.groove=61;v=adv(m,s,DT)
check(v.groove.state=="ready" and lane(v,"main").kind=="amplify_ready" and lane(v,"main").title=="AMPLIFY READY","Amplify ready callout")
check(v.groove.ready_k>0 and v.groove.label=="AMPLIFY READY","ready flash and label")
v=adv(m,s,4)
k.groove,k.remix_time,k.boost_time=1,4.5,1
v=adv(m,s,DT)
check(v.groove.state=="amplify" and v.groove.use_k>0 and near(v.groove.amp_frac,1) and v.groove.label=="AMPLIFY  4.5","Amplify activation")
check(v.speed.boosted,"boost tints the speed")
k.remix_time,k.boost_time=2.25,.5;v=adv(m,s,DT)
check(near(v.groove.amp_frac,.5) and near(v.groove.boost_frac,.5),"boost and Amplify fractions")
k.remix_time,k.boost_time=0,0;v=adv(m,s,DT)
check(v.groove.state=="build" and v.groove.boost_frac==0 and not v.speed.boosted,"state returns to build")
k.groove=100;v=adv(m,s,DT)
check(v.groove.full,"full Groove")
s,m,v=fresh()
s.world.remix.enabled=false
s.karts[1].groove=70;v=adv(m,s,DT)
check(v.groove.state=="build" and v.groove.marker==nil and lane(v,"main")==nil,"disabled remix shows no ready state")
s,m,v=fresh()
s.karts[1].drifting,s.karts[1].drift_tier,s.karts[1].charge=true,2,1.6;v=adv(m,s,DT)
check(v.drift.active and v.drift.label=="RIFF 2  RELEASE" and v.drift.pips[1] and v.drift.pips[2] and not v.drift.pips[3],"drift pips follow the charge")
s.karts[1].drifting,s.karts[1].boost_time=false,.4;v=adv(m,s,DT)
check(not v.drift.active and v.drift.label=="BOOST","boost label after a drift")

-- wrong way -----------------------------------------------------------------------------------------------
s,m,v=fresh()
k=s.karts[1]
k.vx,k.vz=-18,0
v=adv(m,s,.5)
check(lane(v,"main")==nil,"half a second backwards is not wrong way")
v=adv(m,s,.4)
check(lane(v,"main") and lane(v,"main").kind=="wrong_way" and lane(v,"main").sub=="TURN AROUND","sustained wrong way fires")
k.vx=18;v=adv(m,s,.2)
check(lane(v,"main") and lane(v,"main").kind=="wrong_way","a brief correction keeps the callout")
k.vx=-18;v=adv(m,s,1)
check(lane(v,"main") and lane(v,"main").kind=="wrong_way" and lane(v,"main").alpha>0,"going back keeps it showing")
k.vx=18;v=adv(m,s,2)
check(lane(v,"main")==nil,"correct direction clears it")
s,m,v=fresh()
s.karts[1].vx=-18;s.race.paused=true;v=adv(m,s,2)
check(lane(v,"main")==nil,"paused sessions never flag wrong way")
s.race.paused=false;s.karts[1].grounded=false;v=adv(m,s,2)
check(lane(v,"main")==nil,"airborne never flags")

-- rivalry: only what another racer holds against the player is news ---------------------------------------
s,m,v=fresh()
v=adv(m,s,.5)
events.emit(s.bus,"rivalry_change",{holder=2,target=1,from=2,to=2})
v=adv(m,s,DT)
check(lane(v,"main")==nil,"an irritated racer (level 2) is not announced")
events.emit(s.bus,"rivalry_change",{holder=3,target=2,from=2,to=4})
events.emit(s.bus,"rivalry_change",{holder=1,target=2,from=2,to=4})
v=adv(m,s,DT)
check(lane(v,"main")==nil,"grudges between other racers, or held by the player, are ignored")
events.emit(s.bus,"rivalry_change",{holder=2,target=1,from=2,to=4})
v=adv(m,s,DT)
check(lane(v,"main") and lane(v,"main").kind=="rivalry" and lane(v,"main").tag=="RIVALRY" and lane(v,"main").sub=="HOLDS A GRUDGE" and lane(v,"main").title==triggers.name_of(s,2),"a grudge against the player names the racer")
v=adv(m,s,4)
events.emit(s.bus,"rivalry_change",{holder=2,target=1,from=4,to=5})
v=adv(m,s,DT)
check(lane(v,"main") and lane(v,"main").sub=="WANTS PAYBACK","a heated rivalry escalates the line")
v=adv(m,s,4)
events.emit(s.bus,"rivalry_resolved",{holder=2,target=1,value=0})
v=adv(m,s,DT)
check(lane(v,"info") and lane(v,"info").kind=="rivalry_calm" and lane(v,"info").title:find("CALMS DOWN",1,true),"a resolved quarrel shows a quiet info line")
check(#m.rivalry_events==0,"events are consumed")
s,m,v=fresh();v=adv(m,s,.5)
s.race.paused=true
for _=1,6 do events.emit(s.bus,"rivalry_change",{holder=2,target=1,from=2,to=4}) end
check(#m.rivalry_events<=4,"the rivalry queue is bounded")
v=adv(m,s,DT)
check(lane(v,"main")==nil and #m.rivalry_events==0,"nothing is announced while paused, and the queue is still drained")

-- recovery and stuck ------------------------------------------------------------------------------------
s,m,v=fresh()
s.karts[1].vx=-18;v=adv(m,s,1.2)
check(lane(v,"main").kind=="wrong_way","wrong way showing before recovery")
events.emit(s.bus,"recovery",{driver_id=2})
v=adv(m,s,DT)
check(lane(v,"main").kind=="wrong_way","another driver's recovery is ignored")
s.karts[1].vx,s.karts[1].vz=18,0
events.emit(s.bus,"recovery",{driver_id=1})
v=adv(m,s,DT)
check(lane(v,"main").kind=="recovered" and lane(v,"main").title=="BACK ON TRACK","own recovery shows BACK ON TRACK")
check(not m.ww and m.ww_since==nil,"recovery resets wrong-way state")
s,m,v=fresh()
s.karts[1].stuck=2.1;v=adv(m,s,DT)
check(lane(v,"main") and lane(v,"main").kind=="stuck" and near(lane(v,"main").progress,.5),"auto-recovery countdown shows progress")
s.karts[1].stuck=2.7;v=adv(m,s,DT)
check(near(lane(v,"main").progress,(2.7-1.2)/1.8),"progress follows kart.stuck")
s.karts[1].stuck=0;v=adv(m,s,2)
check(lane(v,"main")==nil,"stuck callout clears when moving again")
s,m,v=fresh()
s.assists.auto_recovery=false;s.karts[1].stuck=2.5;v=adv(m,s,.5)
check(lane(v,"main")==nil,"no countdown without the auto-recovery assist")

-- rivals ---------------------------------------------------------------------------------------------------
s,m,v=fresh()
check(not v.rivals.ahead.show and v.rivals.behind.show and v.rivals.behind.name=="KIRA PULSE","P1 shows only the rival behind")
s.race.drivers[1].passed,s.race.drivers[1].last_gate,s.race.drivers[1].next_gate,s.race.drivers[1].progress=1,2,3,1.5
v=adv(m,s,DT)
check(v.rivals.behind.text:sub(1,1)=="~" and v.rivals.behind.gap>0,"approximate gap text")
s.race.drivers[2].finished=true;v=adv(m,s,DT)
check(v.rivals.behind.text=="FIN","finished rival")
s.race.phase="countdown";v=adv(m,s,DT)
check(not v.rivals.behind.show,"rivals hidden before the race")
s,m,v=fresh()
s.race.drivers[1].position,s.race.drivers[8].position=8,1
shuffle(s,{8,2,3,4,5,6,7,1})
v=adv(m,s,.5)
check(v.rivals.ahead.show and not v.rivals.behind.show,"last place shows only the rival ahead")
local before=v.rivals.ahead.id
shuffle(s,{1,2,3,4,5,6,8,7})
v=adv(m,s,DT)
check(v.rivals.ahead.id~=before,"gap smoothing snaps when the neighbour changes")

-- guidance --------------------------------------------------------------------------------------------------
s,m,v=fresh()
check(v.guidance.on and v.guidance.meters%5==0 and v.guidance.meters>0,"guidance distance is rounded")
s.karts[1].yaw=0;v=adv(m,s,DT)
local first=v.guidance.angle
check(first>.5,"target to +x while facing +z is positive (left)")
check(v.guidance.bright,"far off-axis arrow is emphasised")
s.karts[1].yaw=math.pi;v=adv(m,s,DT)
check(v.guidance.angle<first and v.guidance.angle>-first-3.2,"arrow eases instead of jumping")
check(model.step(m,s,ctx({dt=0})).guidance.angle==v.guidance.angle,"no motion while the clock stands still")
s.assists.track_guidance=false;v=adv(m,s,DT)
check(not v.guidance.on and v.guidance.route==nil,"guidance respects the assist")
s.assists.track_guidance=true;s.routes[1].active={name="SOLO BRIDGE",label="SOLO"};v=adv(m,s,DT)
check(v.guidance.route=="SOLO BRIDGE / FOLLOW THE ROUTE" and v.guidance.hold=="SOLO  /  HOLD THE LINE","active route captions")
s.assists.track_guidance=false;v=adv(m,s,DT)
check(v.guidance.hold~=nil and v.guidance.route==nil,"the hold hint is not gated by the assist")
s.assists.track_guidance=true;s.routes[1].active=nil
s.race.drivers[1].finished=true;v=adv(m,s,DT)
check(not v.guidance.on,"no guidance after finishing")

-- start sequence ------------------------------------------------------------------------------------------
s,m,v=fresh({phase="countdown",countdown=3,elapsed=0})
check(v.start.counting and v.start.digit==3 and v.start.digit_scale>2 and not v.start.go,"countdown opens with a punched 3")
s.race.countdown=2.5;v=adv(m,s,DT)
check(v.start.digit==3 and near(v.start.digit_scale,1.15) and v.start.lit[1] and not v.start.lit[2],"digit settles and the first light is lit")
s.race.countdown=.4;v=adv(m,s,DT)
check(v.start.digit==1 and v.start.lit[1] and v.start.lit[2] and v.start.lit[3],"all lights for the last second")
s.race.phase,s.race.elapsed=("racing"),.1;v=adv(m,s,DT)
check(v.start.go and v.start.lights and v.start.go_scale>1.2 and not v.start.counting,"GO window")
s.race.elapsed=.9;v=adv(m,s,DT)
check(not v.start.go and not v.start.lights,"GO ends")
check(v.start.card>0 and v.start.grid=="STARTING 1ST / 8   3 LAPS" and v.start.track=="SAMPLE RING" and v.start.world=="HEAVY METAL","start card content")
s.race.elapsed=2;v=adv(m,s,DT)
check(v.start.card==0,"start card is gone after the race is under way")
s,m,v=fresh({phase="ready",elapsed=0})
check(v.start.prompt=="SAMPLE RING" and v.start.prompt_sub=="PRESS ENTER / START TO RACE","direct-boot ready prompt")
s,m,v=fresh();s.race.paused=true;v=adv(m,s,DT,{screen="RACE"})
check(v.start.prompt=="PAUSED","paused prompt")
v=adv(m,s,DT,{screen="RACE_FINISH"})
check(v.start.prompt==nil,"PAUSED never shows over the finish")

-- finish -----------------------------------------------------------------------------------------------------
s,m,v=fresh(nil,{records=records})
d=s.race.drivers[1]
d.laps,d.lap_start,d.best_lap,d.passed=2,78,38,16
v=adv(m,s,DT)
check(lane(v,"main").kind=="final_lap","final lap announced")
d.laps,d.finished,d.finish_time,d.lap_start,d.best_lap,d.position=3,true,125,125,36.5,1
s.race.finish_order[1]=1
v=adv(m,s,DT)
check(v.finish.show and v.finish.place=="1ST" and v.finish.time=="2:05.00" and v.finish.p1,"finish card")
check(v.finish.trophy=="GOLD TROPHY" and v.finish.tier=="gold" and v.finish.chip=="NEW BEST" and v.finish.crowd=="THE CROWD GOES WILD","a first 1st place is a NEW BEST Gold Trophy")
check(v.finish.new_time and v.finish.new_lap and v.finish.best_lap=="0:36.50","NEW BEST chips versus the snapshot")
check(lane(v,"main")==nil and lane(v,"info")==nil,"finish clears the callout lanes")
check(v.times.time.whole=="2:05" and v.times.lap.whole=="0:47","TIME and LAP freeze at the finish")
s.race.elapsed=140;v=adv(m,s,.5)
check(v.times.time.whole=="2:05" and v.times.lap.whole=="0:47","they stay frozen while the sim keeps running")
check(v.dim<.5,"other widgets dim")
check(near(model.step(m,s,ctx({dt=0})).finish.age,v.finish.age),"finish card holds still when the clock stops")
events.emit(s.bus,"recovery",{driver_id=1})
check(lane(adv(m,s,.5),"main")==nil,"nothing can pop up over the finish")
s.karts[1].surface="offroad";v=adv(m,s,DT)
check(not v.speed.off_track,"no off-track warning after the finish")
s,m,v=fresh();s.karts[1].surface="offroad";v=adv(m,s,DT)
check(v.speed.off_track,"off-track warning while racing")
s.race.phase="countdown";v=adv(m,s,DT)
check(not v.speed.off_track,"no off-track warning before the start")
s,m,v=fresh(nil,{records=records})
d=s.race.drivers[1]
d.laps,d.finished,d.finish_time,d.lap_start,d.best_lap,d.position=3,true,150,150,45,4
v=adv(m,s,DT)
check(v.finish.place=="4TH" and not v.finish.new_time and not v.finish.new_lap and not v.finish.p1,"no chips for a slower race")
check(v.finish.trophy==nil and v.finish.tier==nil and v.finish.chip==nil and v.finish.crowd=="KEEP THE RIFF GOING","4th place has no trophy, no chip and a plain crowd line")
s,m,v=fresh()
d=s.race.drivers[1]
d.laps,d.finished,d.finish_time,d.lap_start,d.best_lap=3,true,100,100,33
v=adv(m,s,DT)
check(not v.finish.new_time and not v.finish.new_lap,"first run on a track has no NEW BEST chip")

-- Finish card trophy and chip: judged against the stored best finish (campaign.judge), so it matches the commit.
local function finish_at(position,best)
    local profile=best and {campaign={tracks={sample_ring={best_position=best}}}} or nil
    local fs,fm=fresh(nil,{profile=profile})
    local fd=fs.race.drivers[1]
    fd.laps,fd.finished,fd.finish_time,fd.lap_start,fd.best_lap,fd.position=3,true,125,125,36.5,position
    fs.race.finish_order[1]=1
    return adv(fm,fs,DT).finish
end
local f=finish_at(2)
check(f.place=="2ND" and f.trophy=="SILVER TROPHY" and f.tier=="silver" and f.chip=="NEW BEST" and f.crowd=="THE CROWD IS ROARING","a first 2nd place: 2ND, SILVER TROPHY, NEW BEST")
f=finish_at(2,3);check(f.trophy=="SILVER TROPHY" and f.chip=="TROPHY UPGRADED","Bronze to Silver is a TROPHY UPGRADED")
f=finish_at(2,4);check(f.trophy=="SILVER TROPHY" and f.chip=="NEW BEST","a first trophy over a trophy-less best is NEW BEST, not an upgrade")
f=finish_at(2,2);check(f.trophy=="SILVER TROPHY" and f.chip==nil,"matching the stored best shows no chip")
f=finish_at(2,1);check(f.trophy=="SILVER TROPHY" and f.chip==nil,"a worse podium than the stored Gold never shows a chip (no downgrade)")
f=finish_at(3,2);check(f.place=="3RD" and f.trophy=="BRONZE TROPHY" and f.chip==nil and f.crowd=="THE CROWD IS WITH YOU","3rd after a Silver: BRONZE TROPHY, no chip")
f=finish_at(1,2);check(f.trophy=="GOLD TROPHY" and f.chip=="TROPHY UPGRADED" and f.p1,"Silver to Gold is a TROPHY UPGRADED")
f=finish_at(5);check(f.place=="5TH" and f.trophy==nil and f.chip==nil and f.tier==nil,"a first 5th place is a best finish but earns no trophy and shows no chip")
f=finish_at(12,2);check(f.place=="12TH" and f.trophy==nil,"12th place has no trophy")

-- restart, pause, reset safety ----------------------------------------------------------------------------------
s,m,v=fresh(nil,{records=records})
d=s.race.drivers[1]
d.laps,d.finished,d.finish_time,d.lap_start,d.best_lap=3,true,100,100,33
v=adv(m,s,.5)
check(v.finish.show,"finished session shows the card")
local restarted=sample.session()
v=model.step(m,restarted,ctx({records={sample_ring={overall={best_lap=20}}}}))
check(not v.finish.show and v.dim==1 and lane(v,"main")==nil and v.times.best.whole=="0:20","a new session starts clean and re-snapshots the record")
check(v.fade[1]<1,"the intro plays again after a retry")
restarted.race.drivers[1].laps=1;restarted.race.drivers[1].lap_start=30
restarted.race.drivers[1].best_lap=30
v=adv(m,restarted,DT)
check(lane(v,"main").kind=="lap" and lane(v,"main").sub=="0:30.00   +10.00" and lane(v,"main").tag==nil,"the new session compares against the re-snapshotted record")
-- old session events must not leak into the new one
events.emit(s.bus,"recovery",{driver_id=1})
check(m.recoveries==0,"events from the discarded session are ignored")
-- same session, clock ran backwards (defensive reset)
s,m,v=fresh()
s.karts[1].vx=-18;v=adv(m,s,1.2)
check(lane(v,"main").kind=="wrong_way","precondition")
s.race.elapsed=2;s.karts[1].vx=18
v=adv(m,s,DT)
check(lane(v,"main")==nil,"a backwards clock resets stale callouts")
-- pause/resume of the same session only re-fades quickly
s,m,v=fresh();v=adv(m,s,1)
v=model.step(m,s,ctx({dt=DT,resumed=true}))
check(v.fade[1]<1 and v.fade[1]==v.fade[4],"resume restarts a uniform fade")
v=adv(m,s,.3)
check(v.fade[1]==1 and v.fade[4]==1,"resume fade is quick and uniform")
-- callouts stand still with the clock
s,m,v=fresh()
s.karts[1].stuck=2;v=adv(m,s,.5)
local age=lane(v,"main").age
v=model.step(m,s,ctx({dt=0}))
check(lane(v,"main").age==age,"callout age holds while no wall time passes")

-- other entrants (co-op hook) and debug --------------------------------------------------------------------
s,m,v=fresh(nil,{entrant=2})
check(v.position.n==2 and v.position.suffix=="ND","entrant 2 reads driver 2")
s.karts[2].groove=61;s.karts[1].groove=0
v=adv(m,s,DT,{entrant=2})
check(v.groove.state=="ready","groove comes from the chosen entrant's kart")
s,m,v=fresh()
check(not v.debug.on and v.debug.line=="","debug text is off by default")
s.debug=true;s.section="verse";v=adv(m,s,DT)
check(v.debug.on and v.debug.line:find("VERSE")~=nil,"F1 debug line")
s.banners[1]={text="Smelter Gate",time=2.4};s.banner=s.banners[1]
v=adv(m,s,DT)
check(lane(v,"info") and lane(v,"info").title=="SMELTER GATE" and lane(v,"info").kind=="section","section banner in the info lane")
s.feedback.text,s.feedback.time="+12 GROOVE / DRIFT",1.2;v=adv(m,s,DT)
check(v.feed.text=="+12 GROOVE / DRIFT" and v.feed.alpha==1,"feedback toast passes through")

-- preview scenarios (racing.hud_preview) ------------------------------------------------------------------------
local preview=require "game.ui.hud.preview"
for _,row in ipairs(require("game.core.race.difficulty").data) do
    local p=preview.new("finish",row.id)
    preview.step(p,2)
    check(p.s.track.laps==row.lap_count and #p.s.race.drivers==row.racer_count and p.s.race.drivers[1].laps==row.lap_count,
        "HUD preview uses the selected race format: "..row.id)
end
local function play(name,seconds)
    local p=preview.new(name)
    local m=model.new()
    local kinds,flags={},{}
    local last_session=nil
    local resets=0
    for _=1,math.floor(seconds/DT) do
        local s=preview.step(p,DT)
        if s~=last_session then last_session=s;resets=resets+1 end
        local v=model.step(m,s,ctx({records=preview.records,screen="RACE"}))
        for _,lane_name in ipairs({"main","info"}) do
            local slot=v.callouts[lane_name]
            if slot then kinds[slot.kind]=true end
        end
        if v.finish.show then flags.finish=v.finish end
        if v.start.digit then flags.digit=true end
        if v.start.go then flags.go=true end
        if v.groove.state=="amplify" then flags.amplify=true end
        if v.rivals.ahead.show and v.rivals.behind.show then flags.rivals=true end
        if v.guidance.on then flags.guidance=true end
    end
    return kinds,flags,resets
end
local kinds,flags,resets=play("race",20)
check(flags.rivals and flags.guidance and resets==1,"race scenario: rivals and guidance, no restarts")
kinds,flags=play("callouts",.8+3.2*8)
for _,kind in ipairs({"lap","final_lap","checkpoint","gained","lost","amplify_ready","section"}) do check(kinds[kind],"callouts scenario shows "..kind) end
kinds,flags=play("wrongway",5)
check(kinds.wrong_way,"wrongway scenario flags wrong way")
kinds,flags=play("stuck",8)
check(kinds.stuck and kinds.recovered,"stuck scenario shows the countdown and then BACK ON TRACK")
kinds,flags=play("groove",16)
check(kinds.amplify_ready and flags.amplify,"groove scenario reaches Amplify")
kinds,flags=play("finish",6)
check(flags.finish and flags.finish.new_time and flags.finish.new_lap and flags.finish.p1,"finish scenario shows the card with both NEW BEST chips")
kinds,flags,resets=play("start",24)
check(flags.digit and flags.go and resets>=2,"start scenario counts down, says GO and loops to a fresh session")
kinds=play("nonsense",1)
check(preview.new("nonsense").name=="race","unknown scenario falls back to the race scenario")

-- the core values at their widest (UI sprint 2, package 09: racing.hud_preview=core_long | core_final | core_first, hud/preview.lua CORE) ------------------------------
local function core(name)
    local p=preview.new(name)
    local m=model.new()
    local v
    for _=1,40 do v=model.step(m,preview.step(p,DT),ctx({records=preview.records,screen="RACE"})) end       -- two seconds: past the intro and the position debounce
    return v,p.s
end
local vl,sl=core("core_long")
check(#sl.race.drivers==12 and sl.track.laps==11,"core_long: twelve racers on an eleven-lap race")
check(vl.position.n==12 and vl.position.suffix=="TH" and vl.position.total==12 and not vl.position.p1,"core_long: last of twelve reads 12TH / 12")
check(vl.lap.n==10 and vl.lap.laps==11 and not vl.lap.final,"core_long: lap 10 / 11")
check(vl.times.time.whole:match("^10:%d%d$") and vl.times.time.frac:match("^%.%d%d$"),"core_long: the race clock is past ten minutes ("..vl.times.time.whole..vl.times.time.frac..")")
check(vl.speed.kmh==137 and vl.speed.boosted and not vl.speed.off_track,"core_long: 137 km/h, boosting, on the road")
check(vl.rivals.ahead.show and not vl.rivals.behind.show,"core_long: the last of the field has a rival ahead and none behind")
local vf,sf=core("core_final")
check(vf.position.n==10 and vf.position.suffix=="TH" and vf.lap.n==11 and vf.lap.laps==11 and vf.lap.final,"core_final: 10th on the final lap of eleven")
check(vf.times.time.whole:match("^11:%d%d$"),"core_final: the race clock reads "..vf.times.time.whole)
check(vf.speed.kmh==118 and vf.speed.off_track and not vf.speed.boosted,"core_final: 118 km/h off the road (three digits and the OFF TRACK hint)")
check(vf.rivals.ahead.show and vf.rivals.behind.show,"core_final: rivals ahead and behind")
local v1=core("core_first")
check(v1.position.n==1 and v1.position.p1 and v1.position.suffix=="ST" and v1.lap.n==1 and v1.lap.laps==3 and v1.times.time.whole=="1:06","core_first: first of twelve, lap 1 / 3, 1:06")
check(not v1.rivals.ahead.show and v1.rivals.behind.show,"core_first: the leader has a rival behind and none ahead")

-- real races ---------------------------------------------------------------------------------------------------
local content=require "game.content.catalog"
local overlay=require "game.core.overlay"
local harness=require "tests.lap_harness"
local started=os.clock()
local function real(entry,laps)
    local world=overlay.apply(content.world(entry.world_id).config,entry.overlay)
    local mm,seen={ },{}
    mm=model.new()
    local kinds,ticks,last={},0,nil
    local result=harness.run{world=world,track=entry.runtime,laps=laps,max_time=260,
        on_tick=function(session)
            local view=model.step(mm,session,{dt=1/60,track_id=entry.id})
            ticks=ticks+1
            for _,name in ipairs({"main","info"}) do
                local slot=view.callouts[name]
                if slot and slot.kind~=last then kinds[slot.kind]=(kinds[slot.kind] or 0)+1 end
            end
            local main=view.callouts.main
            last=main and main.kind or nil
            if view.finish.show then seen.finish=true end
        end}
    assert(result.finished,entry.runtime.id..": bot did not finish")
    return kinds,seen,mm
end
for index,entry in ipairs(content.tracks) do
    local laps=index==1 and 2 or 1   -- a second lap on one track proves FINAL LAP; every track gets a wrong-way lap
    local kinds,seen,mm=real(entry,laps)
    local id=entry.runtime.id or entry.id
    check(seen.finish,id..": finish card appears")
    check((kinds.wrong_way or 0)==0,id..": an AI lap never triggers WRONG WAY")
    check((kinds.final_lap or 0)==(laps==2 and 1 or 0),id..": FINAL LAP exactly once on a two-lap race, never on one lap ("..tostring(kinds.final_lap)..")")
    check((kinds.stuck or 0)==0,id..": no stuck countdown on a clean lap")
    check(mm.q.locked and mm.q.lanes.main.cur==nil,id..": no callout survives the finish")
end
print("HUD MODEL PASS: "..count.." trigger, debounce, restart-safety and real-race assertions ("..string.format("%.1f",os.clock()-started).."s of real races)")
