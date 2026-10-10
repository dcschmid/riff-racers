local difficulty=require "game.core.race.difficulty"
local roster=require "game.core.race.participants"
local quality=require "game.core.ai.quality"
local random=require "game.core.ai.random"
local path=require "game.core.ai.path"
local query=require "game.core.track.query"
local traffic=require "game.core.ai.traffic"
local controller=require "game.core.kart.controller"
local driver=require "game.core.ai.driver"
local world=require "game.worlds.metal.world"
local fixtures=require "tests.fixtures"
local records=require "game.core.progression.records"
local tuning=require "game.core.kart.tuning"
local runtime=require "game.main.runtime"
local mistakes=require "game.core.ai.mistakes"
local recovery=require "game.core.ai.recovery"
local routes=require "game.core.track.routes"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
for i,d in ipairs(difficulty.data) do
    check(d.racer_count==({5,6,8,10,12})[i] and d.lap_count==i+2,"exact difficulty race format")
    check(d.reward_multiplier==({.75,1,1.25,1.5,2})[i] and d.rubber_band==0,"rewards and no hidden catch-up")
end
local formats=fixtures.loop()
local original_laps=formats.laps
for _,d in ipairs(difficulty.data) do
    local session=runtime.new(world,formats,fixtures.flat(),{difficulty=d.id,seed=731})
    check(#session.karts==d.racer_count and session.race.track.laps==d.lap_count,"runtime uses selected format")
    check(formats.laps==original_laps,"race length does not mutate shared track")
    check(session.telemetry.enabled==false,"telemetry disabled by default")
end
local source_track=fixtures.loop()
for _,point in ipairs(source_track.points) do point.y=8 end
local source_env=require("game.core.track.bullet").environment(source_track)
local source_session=runtime.new(world,source_track,source_env,{difficulty="legendary_set",seed=731})
check(source_env.surface(0,12,0)=="offroad" and source_env.surface(0,12,8.28)=="road",
    "Bullet surface closures prepare the source track before deriving a race-local lap view")
check(source_track.laps~=source_session.track.laps and source_track.elevated,
    "source surface metadata and session lap counts remain independent")
local track=fixtures.loop();query.prepare(track);path.prepare(track)
local recovery_session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="legendary_set",seed=731,telemetry=true})
local failed=recovery_session.karts[1]
failed.x,failed.y,failed.z,failed.speed=150,5,44,18
local passed=recovery_session.race.drivers[1].passed
runtime.respawn(recovery_session,1,"test impact")
local incident=recovery_session.telemetry.rows[1].incidents[1]
check(incident.x==150 and incident.y==5 and incident.z==44 and incident.speed==18 and incident.reason=="test impact",
    "recovery telemetry captures the failed pose and cause before resetting")
check(recovery_session.race.drivers[1].passed==passed and failed.speed==0,"diagnostic recovery grants no checkpoint or speed credit")
local numeric_world={};for key,value in pairs(world) do numeric_world[key]=value end
numeric_world.ai={};for key,value in pairs(world.ai) do numeric_world.ai[key]=value end
numeric_world.ai.personalities={1,1,1,1,1}
local numeric_session=runtime.new(numeric_world,fixtures.loop(),fixtures.flat(),{telemetry=true})
require("game.core.race.telemetry").step(numeric_session,1/60)
check(numeric_session.telemetry.rows[1].personality=="legacy","development telemetry preserves the numeric calibration AI API")
local entries=roster.entries(12,nil,731)
local same=roster.entries(12,nil,731)
local slots={}
for i,e in ipairs(entries) do
    check(e.driver==same[i].driver and e.grid_slot==same[i].grid_slot,"repeatable grid")
    check(e.grid_slot>=1 and e.grid_slot<=12 and not slots[e.grid_slot],"every grid slot has one entrant")
    slots[e.grid_slot]=true
end
local human_slots={}
for seed=1,12 do human_slots[roster.entries(12,nil,seed)[1].grid_slot]=true end
local varied=0;for _ in pairs(human_slots) do varied=varied+1 end
check(varied>1,"human pole position is not permanently fixed")
local coop_grid=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="headliner",seed=731,mode="coop"})
check(coop_grid.participants[1].player_slot==1 and coop_grid.participants[2].player_slot==2,
    "random grid slots preserve both logical human input identities")
for i,d in ipairs(coop_grid.race.drivers) do check(d.position==coop_grid.entries[i].grid_slot,"initial positions reflect the physical starting grid") end
local state=require "game.app.state"
local old_launch,old_settings,old_socket=state.launch,state.settings,socket
state.launch={seed=731};state.settings={difficulty="legendary_set",assists={auto_recovery=true,track_guidance=false}}
socket={gettime=function() return 1000 end}
local options=require "game.app.race_options"
options.refresh(true)
check(state.launch.seed==731 and state.launch.difficulty=="legendary_set","retry preserves race seed and selected format")
options.refresh()
check(state.launch.seed~=731,"new launch varies the race seed")
state.launch,state.settings,socket=old_launch,old_settings,old_socket
local config=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,track)
local ai=driver.new(2);ai.seed=731;ai.random=random.seed(731,2)
local p=config.personalities[2];p.overtaking=1;p.aggression=1
local k=controller.new{ x=0,z=0,y=.28,yaw=0 };k.speed=22;k.vz=22
local front=controller.new{x=0,z=9,y=.28,yaw=0};front.speed=16;front.vz=16
local player=controller.new{x=200,z=200,y=.28,yaw=0}
local karts={player,k,front}
track.points[1].x,track.points[1].z,track.points[1].dx,track.points[1].dz,track.points[1].yaw=0,0,0,50,0
track.ai_path[1].width=14
for tick=1,200 do traffic.scan(ai,k,karts,track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,0);if ai.state=="OVERTAKE" then break end end
check(ai.state=="OVERTAKE" and ai.target==3,"AI attacks another AI without player bias")
local lane,side=ai.target_lane,ai.pass_side
traffic.think(ai,k,track,1,p,.2,0,0)
check(ai.target_lane==lane and ai.pass_side==side,"committed passing side")
front.z=-6;traffic.scan(ai,k,karts,track,1,0);traffic.think(ai,k,track,1,p,1,0,0)
check(ai.stats.overtakes_completed==1,"pass completes after physical clearance")
front.z=1;front.x=lane;traffic.scan(ai,k,karts,track,1,0)
check(not traffic.clear(ai,lane,4,4,1.95),"side overlap blocks lateral return")
front.x=0;front.z=-7;front.vz=26;p.defending=1
ai.cooldown=0;ai.state="RACE_LINE"
for tick=1,60 do traffic.scan(ai,k,karts,track,1,0);traffic.think(ai,k,track,1,p,2+tick*.1,0,.02);if ai.state=="DEFEND" then break end end
check(ai.state=="DEFEND" and ai.stats.defensive_actions==1,"one inside defensive commitment against AI")
ai.state="OVERTAKE";ai.target=3;ai.target_lane=lane;ai.commit_until=20
front.x=0;front.z=8
local blocker=controller.new{x=lane,z=5,y=.28,yaw=0};karts[4]=blocker
traffic.scan(ai,k,karts,track,1,0);traffic.think(ai,k,track,1,p,5,0,0)
check(ai.state~="OVERTAKE" and ai.stats.passes_aborted==1,"occupied passing lane aborts committed attack")
local error_ai=driver.new(3);error_ai.random=random.seed(731,3);error_ai.pressure=1;error_ai.near_count=5
local error_p={mistake_rate=1000,consistency=.6,recovery=.9}
mistakes.think(error_ai,k,error_p,1,1,.04)
check(error_ai.mistake and error_ai.stats.mistakes==1,"contextual pressure can create an error")
local cooldown=error_ai.mistake_cooldown
mistakes.think(error_ai,k,error_p,error_ai.mistake_until+.1,1,.04)
check(error_ai.stats.mistakes==1 and error_ai.mistake_cooldown==cooldown,"mistake cooldown prevents cascading errors")
local clear_ai=driver.new(4);clear_ai.random=random.seed(731,4)
mistakes.think(clear_ai,k,error_p,1,1,0)
check(not clear_ai.mistake,"clear straight has no arbitrary error hazard")
local stuck=controller.new{x=0,z=0,y=.28,yaw=0};stuck.stuck=2
local recovering=driver.new(2)
for tick=1,900 do recovering.time=tick/60;recovery.step(recovering,stuck,2,8,1/60,error_p) end
check(recovering.hard_reset_requested and recovering.stats.recovery_events>0,"staged recovery eventually requests a genuine stuck reset")
check(stuck.x==0 and stuck.z==0,"recovery decisions cannot teleport a kart")
local mapped=fixtures.loop();query.prepare(mapped)
local alternate={node=5,exit_node=15,points={{x=20,z=0},{x=20,z=100}}}
local previous=-1
local bus=require("game.core.audio.events").new()
local jump_session={bus=bus,entries={{driver="mika_blaze"}},difficulty={id="legendary_set"},
    track={laps=7,ramps={{id="risk_jump",variant="risk"}}},
    ai_config={personalities={{archetype="wild"}}},
    karts={{x=0,z=5,y=5,grounded=true,surface="offroad"}},
    routes={{active={width=4,points={{x=0,z=0,y=5},{x=0,z=10,y=5}}}}}}
local jump_rows=require("game.core.race.telemetry").new(jump_session,true).rows
local emit=require("game.core.audio.events").emit
emit(bus,"land",{driver_id=1,ramp_id="risk_jump"})
check(jump_rows[1].risky_jump_successes==1,"landing on a validated alternate deck counts as a successful jump")
jump_session.karts[1].y=0;emit(bus,"land",{driver_id=1,ramp_id="risk_jump"})
check(jump_rows[1].risky_jump_successes==1,"landing below an elevated route cannot count as success")
jump_session.routes[1].active.points[1].air=true;emit(bus,"land",{driver_id=1,ramp_id="risk_jump"})
check(jump_rows[1].risky_jump_successes==1,"touching terrain during an air-gap leg cannot count as success")
jump_session.track=fixtures.loop()
for _,point in ipairs(jump_session.track.points) do point.y=5 end
query.prepare(jump_session.track)
jump_session.karts[1].surface="road"
emit(bus,"land",{driver_id=1,ramp_id="risk_jump"})
check(jump_rows[1].risky_jump_successes==1,"a stale road classification cannot credit a landing below the physical deck")
jump_session.karts[1].y=5.28
emit(bus,"land",{driver_id=1,ramp_id="risk_jump"})
check(jump_rows[1].risky_jump_successes==2,"a real main-road landing remains a successful risky jump")
local special=require "game.core.ai.special"
local gap_track=fixtures.loop{shortcuts={{id="gap",node=5,exit_node=15,width=6,kind="drop",entry_gate=1,timeout=8,
    points={{x=0,z=24,y=8,speed=23},{x=0,z=40,y=12,speed=26,air=true},{x=0,z=100,y=3,speed=24},{x=0,z=120,y=0,speed=22}}}},
    ramps={{id="gap_lip",route="gap",point=1,offset=0,length=9,width=5,height=3,impulse=10}}}
query.prepare(gap_track);special.prepare(gap_track)
local gap=gap_track.shortcuts[1]
check(gap.ai_info.min_speed>tuning.maximum_speed and gap.ai_info.min_speed<tuning.maximum_boost_speed,"air-gap flight distance can require an earned boost")
local whole_gap=gap.ai_info.jump_speed
table.insert(gap.points,3,{x=0,z=55,y=13,speed=26,air=true})
query.prepare(gap_track);special.prepare(gap_track)
check(math.abs(gap.ai_info.jump_speed-whole_gap)<.001,"consecutive air markers preserve the speed needed to reach the final landing")
local cathedral=require "game.worlds.metal.cathedral_of_ash.track"
query.prepare(cathedral);routes.prepare(cathedral);special.prepare(cathedral)
local crypt=cathedral.shortcuts[1]
local saving=driver.new(6);saving.plan["crypt_drop:0"]=true
local before=cathedral.points[50];local saving_k=controller.new{x=before.x,z=before.z,y=before.y+.28,yaw=before.yaw};saving_k.speed=25
special.think(saving,saving_k,cathedral,50,{routes={},risk=1,jump_skill=1,shortcut_skill=1},0,{next_gate=1,position=4},1)
check(saving.plan["crypt_drop:0"] and saving.boost_reserve and not saving.route_candidate,
    "a chosen earned-speed jump reserves future Remix before straight-line spending exhausts it")
check(crypt.ai_info.min_speed>tuning.maximum_speed and crypt.ai_info.min_speed<tuning.maximum_boost_speed,
    "Crypt launch uses its physical landing strip instead of requiring impossible speed to the later route exit")
local launch_ai=driver.new(1);launch_ai.route=crypt;launch_ai.route_state={active=crypt,next=2};launch_ai.route_entered=true;launch_ai.route_validated=true
local launch_k=controller.new{x=285.8,z=-16,y=15.5,yaw=math.pi};launch_k.speed=33;launch_k.vz=-33;launch_k.boost_time=2;launch_k.boost_strength=8
local launch_config=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,cathedral)
driver.step(launch_ai,launch_k,cathedral,{launch_k},launch_config,0,1,{next_gate=crypt.entry_gate,position=4},1/60)
check(launch_ai.speed_target>=crypt.ai_info.min_speed,"the actual ramp approach does not brake for a slower authored air marker")
check(launch_ai.target_z<crypt.points[2].z-5,"grounded jump steering aligns with the flight leg before the launch lip")
local jumper=driver.new(2);jumper.plan["gap:0"]=true
local jump_p={routes={gap=1},risk=1,jump_skill=1,shortcut_skill=1}
local jump_k=controller.new{x=0,z=18,y=8.28,yaw=0};jump_k.speed=25
special.think(jumper,jump_k,gap_track,4,jump_p,0,{next_gate=1,position=4},1)
check(not jumper.route and jumper.plan["gap:0"]==false,"a slow approach aborts before committing to the risky gap")
jumper=driver.new(2);jumper.plan["gap:0"]=true;jump_k.speed=35
special.think(jumper,jump_k,gap_track,3,jump_p,0,{next_gate=1,position=4},1)
check(jumper.route==gap,"a sufficiently fast aligned approach can commit to the same gap")
local early=driver.new(6);early.plan["gap:0"]=true
local early_k=controller.new{x=0,z=0,y=8.28,yaw=0};early_k.speed=33
special.think(early,early_k,gap_track,1,jump_p,0,{next_gate=1,position=4},1)
check(early.route==gap,"a safe fast shortcut approach begins early enough to align before the fork")
local reserve=driver.new(3);reserve.plan["gap:0"]=true
special.think(reserve,jump_k,gap_track,1,jump_p,0,{next_gate=2,position=4},1)
check(reserve.boost_reserve and not reserve.route_candidate,"a planned long gap reserves earned boost before its checkpoint approach")
local bend_track=fixtures.loop{shortcuts={{id="bend",node=5,exit_node=15,width=6,
    points={{x=0,z=0,y=0,speed=22},{x=0,z=5,y=0,speed=22},{x=5,z=5,y=0,speed=22},{x=5,z=15,y=0,speed=22}}}}}
query.prepare(bend_track);special.prepare(bend_track)
local planned=require("game.core.ai.speed").route(jump_k,bend_track.shortcuts[1],1,0,
    {precision=1,cornering=1,braking=1,reaction=.1},nil,25)
check(planned<16,"a tight shortcut bend gets a physically achievable speed below its entry requirement")
local valued=fixtures.loop{shortcuts={{id="value",node=5,exit_node=15,width=6,
    points={{x=20,z=24,speed=22},{x=20,z=84,speed=22}}}}}
query.prepare(valued);special.prepare(valued)
local value_route=valued.shortcuts[1]
local cost=require "game.core.ai.route_cost"
local base=cost.estimate(valued,value_route)
valued.boost_pads={{id="route_pad",x=20,z=54,yaw=0,length=8,width=4,strength=12,duration=1.4}}
local padded,bonus=cost.estimate(valued,value_route)
check(padded>base and bonus>0,"a route's real exclusive boost pad contributes expected time gain")
valued.boost_pads[2]={id="overlap_pad",x=20,z=54,yaw=0,length=8,width=4,strength=12,duration=1.4}
check(math.abs(cost.estimate(valued,value_route)-padded)<.001,"overlapping boost pads do not double their estimated benefit")
value_route.points[1].x,value_route.points[2].x=0,0
valued.boost_pads[1].x,valued.boost_pads[2].x=0,0
local shared,shared_bonus=cost.estimate(valued,value_route)
check(math.abs(shared-base)<.001 and shared_bonus==0,"a pad accessible on both routes is not credited as a shortcut advantage")
valued.boost_pads={};value_route.points[2].z=74
value_route.points[1].speed,value_route.points[2].speed=8,8
special.prepare(valued)
check(value_route.ai_info.gain<0,"a shorter but slower route can have negative expected time gain")
value_route.ai_hint={time_gain=0};special.prepare(valued)
check(value_route.ai_info.gain==0,"explicit authored route time hints remain authoritative")
value_route.ai_hint=nil;value_route.exit_strength,value_route.exit_duration=8,.8
special.prepare(valued)
check(value_route.ai_info.resource_gain>0,"the shared earned exit boost contributes to route value")
local nav=require "game.core.ai.navigation"
local mouth={bus=require("game.core.audio.events").new(),ai_config={quality=true},ai={driver.new(1)},
    routes={{active=bend_track.shortcuts[1]}},clock={time=1}}
driver.bind(mouth);emit(mouth.bus,"special_route_enter",{driver_id=1})
check(not mouth.ai[1].route,"an incidental flared-mouth crossing does not force an unplanned corridor")
mouth.ai[1].route_candidate=bend_track.shortcuts[1];emit(mouth.bus,"special_route_enter",{driver_id=1})
check(mouth.ai[1].route_validated and mouth.ai[1].route==mouth.routes[1].active,"a planned route still binds its validated physical traversal")
mouth.ai[1]=driver.new(1);mouth.routes[1].active=crypt
emit(mouth.bus,"special_route_enter",{driver_id=1})
check(not mouth.ai[1].route,"crossing a drop's overlapping mouth cannot override an unsafe jump veto")
local safe_k=controller.new{x=288.3331,z=15,y=13.48,yaw=math.pi}
local upstream=driver.new(6);upstream.plan["crypt_drop:0"]=true
local upstream_k=controller.new{x=288.3331,z=95,y=11.4,yaw=math.pi};upstream_k.speed=33;upstream_k.boost_time=1
special.think(upstream,upstream_k,cathedral,122,jump_p,0,{next_gate=crypt.entry_gate,position=4},1)
check(upstream.plan["crypt_drop:0"]==false and upstream.jump_lane and upstream.jump_lane<0,
    "a boost that expires before an earned-speed gap selects the safe line before the upstream ramp")
local safe_lane=nav.safe_entry_lane(crypt,safe_k,cathedral,40,tuning.radius+.45)
check(safe_lane and safe_lane<-1,"declining Crypt keeps the kart clear of both its overlapping mouth and launch lip")
safe_k.speed=25
local declined=driver.new(1);declined.plan["crypt_drop:0"]=false
special.think(declined,safe_k,cathedral,137,jump_p,0,{next_gate=crypt.entry_gate,position=1},1)
check(not declined.route and declined.jump_approach and declined.jump_lane<-2 and not declined.safe_entry_blocked,
    "an actual declined-gap decision reserves a full safe corridor before its physical entrance")
declined.near_count=1;declined.near[1]={id=2,forward=3,lateral=declined.jump_lane}
special.think(declined,safe_k,cathedral,137,jump_p,0,{next_gate=crypt.entry_gate,position=1},1.1)
check(not declined.safe_entry_blocked and declined.jump_lane<declined.near[1].lateral-1.8,
    "an occupied preferred bypass uses another free lane inside the safe main-road corridor")
local overlap=driver.new(6);overlap.lateral=4;overlap.near_count=1;overlap.near[1]={id=2,forward=0,lateral=-2.1}
check(traffic.merge_lane(overlap,-2.1,-1,10,1.95)==nil,
    "a free far-side lane never permits steering across a kart already alongside")
local corridor=nav.safe_entry_lane(crypt,safe_k,cathedral,120,require("game.content.foundation.ai").kart_clearance)
declined.near_count=0
for lane=corridor,-(cathedral.points[137].width or cathedral.width)/2+tuning.radius+.45,-1.95 do
    declined.near_count=declined.near_count+1;declined.near[declined.near_count]={id=declined.near_count+1,forward=3,lateral=lane}
end
special.think(declined,safe_k,cathedral,137,jump_p,0,{next_gate=crypt.entry_gate,position=1},1.15)
check(declined.safe_entry_blocked and not declined.route,"occupied safe approach space makes the AI wait rather than commit to the gap")
local waiting_config=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,cathedral)
declined.random=random.seed(731,1);declined.next_decision=math.huge;declined.planned_speed=25;declined.cruise_speed=25
declined.target_lane=declined.jump_lane;declined.state="YIELD";safe_k.vz=-25
driver.step(declined,safe_k,cathedral,{safe_k},waiting_config,0,1.2,{position=1},1/60)
check(declined.speed_target==0 and declined.brake>.9 and declined.throttle==0,
    "an occupied gap bypass applies the real brakes instead of creeping onto its launch ramp")
declined.lateral=declined.jump_lane
special.think(declined,safe_k,cathedral,137,jump_p,0,{next_gate=crypt.entry_gate,position=1},1.3)
check(not declined.safe_entry_blocked,"a kart already in the safe corridor can follow traffic without waiting for a redundant lane change")
declined.lateral=4;for i=1,declined.near_count do declined.near[i].forward=12 end
special.think(declined,safe_k,cathedral,137,jump_p,0,{next_gate=crypt.entry_gate,position=1},1.4)
check(not declined.safe_entry_blocked,"a free merge gap behind a distant kart cannot deadlock the bypass queue")
safe_k.x,safe_k.z=cathedral.points[145].x,cathedral.points[145].z
check(nav.safe_entry_lane(crypt,safe_k,cathedral,40,tuning.radius+.45)==nil,
    "safe-route alignment ends after the launch lip instead of following the shortcut to its exit")
local folded={points={{x=0,z=0},{x=0,z=10},{x=2,z=10},{x=2,z=0}}}
check(nav.nearest_on_route(folded,2,5)==3 and nav.nearest_on_route(folded,2,5,2)==1,
    "nearby shortcut legs cannot skip the next ordered route marker")
local slope_track=fixtures.loop{speed=13};query.prepare(slope_track);path.prepare(slope_track)
local speed=require "game.core.ai.speed"
local skill={precision=1,cornering=1,braking=1,raw_skill=1,reaction=.1}
local straight_track=fixtures.loop{shortcuts={{id="straight",node=5,exit_node=15,width=6,
    points={{x=0,z=0,y=0,speed=20},{x=0,z=40,y=0,speed=20},{x=0,z=90,y=0,speed=20}}}}}
query.prepare(straight_track);special.prepare(straight_track)
local straight=straight_track.shortcuts[1]
check(speed.route(k,straight,1,0,skill,nil,25)>24,"skilled route execution uses safe straight-road pace")
check(speed.route(k,straight,1,0,skill,nil,25)<=25,"route planning cannot invent an unearned boost")
check(speed.route(k,straight,1,0,skill,nil,32)>25,"earned boosts can be used on a safe straight route")
local timing_track=fixtures.loop{speed=20,shortcuts={{id="timing",node=5,exit_node=15,width=6,
    points={{x=0,z=0,y=0,speed=20},{x=0,z=40,y=0,speed=20},{x=0,z=90,y=0,speed=20}}}}}
query.prepare(timing_track);path.prepare(timing_track);special.prepare(timing_track)
local timing_config=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,timing_track)
local timing_k=controller.new{x=0,z=10,y=.28,yaw=0};timing_k.speed=24;timing_k.vz=24
local function timing_control(error_kind,other)
    local a=driver.new(1);a.route=timing_track.shortcuts[1];a.random=random.seed(731,1)
    a.next_decision=math.huge;a.planned_speed=25;a.cruise_speed=25;a.following_distance=3
    a.mistake=error_kind;a.mistake_strength=.1;a.mistake_until=100
    a.front=other and 2 or nil
    return driver.step(a,timing_k,timing_track,{timing_k,other},timing_config,0,1,{position=1},1/60)
end
local clean_route=timing_control(nil)
local imperfect_route=timing_control("early_brake")
check(imperfect_route.speed_target<clean_route.speed_target-.5 and imperfect_route.brake>clean_route.brake,
    "a committed shortcut preserves a contextual timing error in actual controls")
local blocked=controller.new{x=0,z=11,y=.28,yaw=0};blocked.speed=8;blocked.vz=8
local late_route=timing_control("late_brake",blocked)
check(late_route.speed_target<=4.001,"late braking never overrides immediate occupied-space safety")
local chicane_track=fixtures.loop{shortcuts={{id="chicane",node=5,exit_node=15,width=6,
    points={{x=0,z=0,y=0,speed=19},{x=.6,z=7,y=0,speed=19},{x=0,z=14,y=0,speed=19},{x=.6,z=21,y=0,speed=19}}}}}
query.prepare(chicane_track);special.prepare(chicane_track)
check(speed.route(k,chicane_track.shortcuts[1],1,0,skill,nil,32)<=19.001,
    "dense alternating route bends keep authored safety pace even on level ground")
straight.points[2].y,straight.points[3].y=4,9
check(speed.route(k,straight,1,0,skill,nil,32)<=20.001,"steep route legs retain authored safety pace")
straight.points[2].y,straight.points[3].y=0,0;straight.points[2].air=true
check(speed.route(k,straight,1,0,skill,nil,32)<=20.001,"air-gap entry does not get generic route speed headroom")
local curve=.08
local turning=speed.limit(curve,{tuning=tuning,handling={grip_multiplier=1}},skill,k)
local margin=require("game.content.foundation.ai").corner_yaw_margin
check(turning>tuning.steering_strength*tuning.steering_high_speed*margin/curve,
    "corner planning uses the shared controller's stronger steering at lower speed")
local actual_yaw=tuning.steering_strength*(tuning.steering_low_speed+(tuning.steering_high_speed-tuning.steering_low_speed)*turning/tuning.maximum_speed)
check(turning*curve<=actual_yaw*margin+.001,"the improved corner target remains inside actual steering capability")
local function slope_target(slope)
    for i,point in ipairs(slope_track.points) do point.y=60-(i-1)*6*slope end
    return speed.plan({state="RACE_LINE"},k,slope_track,1,0,skill)
end
check(slope_target(.05)>17,"skilled execution carries speed through a moderate technical descent")
check(slope_target(.077)<=13.001,"a steeper technical descent retains its conservative authored speed")
for z=0,100,10 do
    local progress=routes.distance(mapped,{x=20,z=z},{active=alternate})
    check(progress>=previous,"alternate route maps monotonically into common track progress");previous=progress
end
local r={records={}}
records.apply(r,{track_id="machine_reign",difficulty="warm_up",lap_count=3,total_time=180,best_lap=58,riff_score=0,rating="solid"})
records.apply(r,{track_id="machine_reign",difficulty="legendary_set",lap_count=7,total_time=350,best_lap=49,riff_score=0,rating="solid"})
check(records.times(r.records.machine_reign.overall,"machine_reign",3)==180,"three-lap record retained")
check(records.times(r.records.machine_reign.overall,"machine_reign",7)==350,"seven-lap record compared only with seven laps")
check(records.times(r.records.machine_reign.overall,"machine_reign",5)==nil,"different lengths cannot award fake personal best")
local boosted=controller.new{x=0,z=0,y=.28,yaw=0};controller.boost(boosted,30,12)
for tick=1,600 do controller.step(boosted,{throttle=1,brake=0,steer=0},tuning,world.handling,fixtures.flat(0),1/60,function() end) end
check(boosted.speed<=tuning.maximum_boost_speed+.001,"earned boost obeys the shared speed ceiling")
local before=boosted.speed
for tick=1,60 do controller.step(boosted,{throttle=0,brake=1,steer=0},tuning,world.handling,fixtures.flat(0),1/60,function() end) end
check(boosted.speed<before-20,"braking overrides boost acceleration for every racer")
print("COMPETITIVE AI PASS: "..count.." format, deterministic grid, traffic, pass, defense and record assertions")
