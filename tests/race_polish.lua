-- Second race-polish regressions: kart pairing and pace, launch reaction, shortcut appetite, solid scenery (crates, ramp cheeks),
-- severe errors, final-lap urgency and the pack-pace rules. Native races remain authoritative.
local difficulty=require "game.core.race.difficulty"
local participants=require "game.core.race.participants"
local definitions=require "game.core.racers.definitions"
local quality=require "game.core.ai.quality"
local traffic=require "game.core.ai.traffic"
local random=require "game.core.ai.random"
local driver=require "game.core.ai.driver"
local special=require "game.core.ai.special"
local speed=require "game.core.ai.speed"
local nav=require "game.core.ai.navigation"
local mistakes=require "game.core.ai.mistakes"
local path=require "game.core.ai.path"
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local query=require "game.core.track.query"
local routes=require "game.core.track.routes"
local runtime=require "game.main.runtime"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local circuit=require "game.worlds.metal.track"
local cathedral=require "game.worlds.metal.cathedral_of_ash.track"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local entries=participants.entries(12,nil,731)

-- The AI roster is paired so that kart top speed does not decide the field: no entrant uses the slowest kart and no kart is overused.
local used,seen={},{}
for _,e in ipairs(definitions.data.race_entries) do
    used[e.kart]=(used[e.kart] or 0)+1
    check(not seen[e.driver],"each roster entry is a distinct driver profile");seen[e.driver]=true
    check(definitions.data.karts[e.kart].handling.speed==1,"no AI entrant is handicapped by a slower kart")
end
local distinct=0;for _,n in pairs(used) do distinct=distinct+1;check(n<=4,"no kart carries more than a third of the field") end
check(distinct>=4,"the AI field still shows several kart bodies")

-- Every kart performs like the starter kart (data: tests/racers.lua), for the human and for the AI field; the AI never gets more than the starter kart whatever it is shown on.
do
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="legendary_set",seed=731,humans={{player_slot=1,driver_id="rhythm_kaur",kart_id="iron_valkyrie"}}})
    local starter=definitions.profile({driver="mika_blaze",kart="hard_rock_kart"},tuning,world.handling)
    check(session.profiles[1].handling.speed_multiplier==starter.handling.speed_multiplier and session.profiles[1].handling.grip_multiplier==starter.handling.grip_multiplier,"a human on any kart performs like the starter kart")
    check(session.profiles[1].tuning.acceleration==starter.tuning.acceleration and session.profiles[1].tuning.steering_strength==starter.tuning.steering_strength and session.profiles[1].weight==starter.weight,"and so do its acceleration, steering and weight")
    local shown={}
    for i=2,#session.profiles do
        local p=session.profiles[i]
        shown[session.entries[i].kart]=true
        check(p.handling.speed_multiplier==starter.handling.speed_multiplier and p.handling.grip_multiplier==starter.handling.grip_multiplier,"AI top speed and grip are the starter kart's")
        check(p.tuning.acceleration==starter.tuning.acceleration and p.tuning.steering_strength==starter.tuning.steering_strength,"AI acceleration and steering are the starter kart's")
        check(p.tuning.drift_charge_rate==starter.tuning.drift_charge_rate and p.tuning.drift_boost_duration==starter.tuning.drift_boost_duration,"AI drift and boost retention are the starter kart's")
        check(p.weight==starter.weight,"contacts use the same weight for every kart")
    end
    local bodies=0;for _ in pairs(shown) do bodies=bodies+1 end
    check(bodies>=3,"the AI field still shows several kart bodies")
end

-- A forgiving difficulty has the slower, more varied reaction to the green light; nobody launches before it.
local function launch_times(mode)
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty=mode,seed=731})
    session.race.phase="racing"
    runtime.step(session,nil,1/60,true)
    local list,first={}
    for i,ai in ipairs(session.ai) do
        list[i]=ai.launch_at-session.clock.time
        first=first or list[i]
        check(ai.throttle==0 and ai.brake==0,"an AI driver is still waiting for its launch reaction")
        local c=session.ai_config.personalities[i]
        check(list[i]>=0 and list[i]<=c.reaction*1.4+1/60,"launch reaction stays within the driver's reaction time")
    end
    return list
end
local mean=function(list) local s=0;for _,v in ipairs(list) do s=s+v end return s/#list end
local warm,legend=launch_times("warm_up"),launch_times("legendary_set")
local distinct_launch={};for _,v in ipairs(warm) do distinct_launch[string.format("%.3f",v)]=true end
local count=0;for _ in pairs(distinct_launch) do count=count+1 end
check(count>=8,"launch reactions differ between entrants")
check(mean(warm)>mean(legend)*1.8,"Warm-Up reacts later to the light than Legendary")

-- Shortcut decisions are rational first and tasteful second: a clear safe gain is taken by every competent driver, competence decides how
-- often a driver acts on it, and the bold line over a gap stays a matter of taste and nerve.
local cut;for _,r in ipairs(circuit.shortcuts) do if r.id=="backstage_cut" then cut=r end end
query.prepare(circuit);routes.prepare(circuit);special.prepare(circuit)
local function route_rate(mode,identity)
    local c=quality.config(world.ai,difficulty.get(mode),entries,731,circuit)
    local p;for _,candidate in ipairs(c.personalities) do if candidate.identity==identity then p=candidate end end
    local node=cut.node-12
    local taken=0
    for trial=0,199 do
        -- 200 independent draws (the seed varies) on the first lap of the race, behind P3 as the middle of a full grid is.
        local ai=driver.new(1);ai.seed=731+trial*7919
        local k=controller.new{x=circuit.points[node].x,z=circuit.points[node].z,y=circuit.points[node].y+.28,yaw=circuit.points[node].yaw};k.speed=22
        special.think(ai,k,circuit,node,p,0,{next_gate=cut.entry_gate,position=6},1)
        if ai.plan[cut.id..":0"] then taken=taken+1 end
    end
    return taken/200
end
for _,identity in ipairs({"mika_blaze","daniel_stormforge","tex_rivers","nia_solara","rhythm_kaur","zoe_volt","jax_monroe","luca_moretti","leo_cruz","sage_chen","valen_koa","imani_reed"}) do
    check(route_rate("headliner",identity)>=.7,identity.." takes a clear, safe shortcut on Headliner")
    check(route_rate("legendary_set",identity)>=.85,identity.." takes a clear, safe shortcut on Legendary")
end
-- 20 October 2026 (owner): the AI should use shortcuts and jumps more on every difficulty, Warm-Up included. The decision is now taken nearly always on a clear road
-- at every difficulty; what still sets the rows apart is how the attempt goes (entry speed, traffic at the entry, the misjudged launch of section 3.5 of the pressure doc).
for _,identity in ipairs({"mika_blaze","jax_monroe","sage_chen","tex_rivers"}) do
    check(route_rate("warm_up",identity)>=.8,identity.." takes a clear, safe shortcut on Warm-Up too")
end
check(route_rate("headliner","jax_monroe")>=route_rate("warm_up","jax_monroe"),"competence never lowers how often the same driver acts on a shortcut")
do
    local last_shortcut,last_jump
    for _,d in ipairs(difficulty.data) do
        check(not last_shortcut or d.ai.shortcut_competence>last_shortcut,"shortcut competence rises with the difficulty")
        check(not last_jump or d.ai.jump_competence>last_jump,"jump competence rises with the difficulty")
        last_shortcut,last_jump=d.ai.shortcut_competence,d.ai.jump_competence
    end
    check(difficulty.data[1].ai.shortcut_competence>=.5 and difficulty.data[1].ai.jump_competence>=.5,"Warm-Up drivers are competent enough to use a shortcut and a jump")
end
check(route_rate("legendary_set","jax_monroe")>=route_rate("legendary_set","sage_chen"),"taste still orders the odds of a shortcut")
-- The same decision for a bold line over a gap (a route the data marks as risky) is an expected-value call: skill raises the odds for every
-- driver, nerve decides the marginal ones. Where the odds are poor (Headliner) the bold take it far more often than the careful; where every
-- driver clears the gap nearly every time (Legendary) everybody takes it.
do
    local saved=cut.ai_info.risk;cut.ai_info.risk=.85
    local bold,careful=route_rate("headliner","jax_monroe"),route_rate("headliner","sage_chen")
    check(bold>=careful,"a risk-taker takes the bold line at least as often as a careful driver on Headliner")
    check(route_rate("warm_up","jax_monroe")>route_rate("warm_up","sage_chen"),"and more often on Warm-Up, where the odds are poorest")
    check(route_rate("legendary_set","sage_chen")>=.8 and route_rate("legendary_set","jax_monroe")>=.85,"at Legendary every driver takes a gap it clears nearly every time")
    check(route_rate("legendary_set","jax_monroe")>=route_rate("legendary_set","sage_chen"),"taste still orders the odds of the bold line")
    check(route_rate("warm_up","jax_monroe")>=.8,"Warm-Up attempts the bold line too")
    cut.ai_info.risk=saved
end

-- Sprint 6 I01-T06: the Backstage Cut became the BACKSTAGE BRIDGE and its four stage crates left the lane, so no route of the five tracks carries a solid
-- obstacle now. The detour logic (route_obstacles, obstacle_offset) stays covered on a ground-level copy of the old corridor: the chord of the route, 6 m wide,
-- with the four crates where they stood (2 m wide boxes hugging alternate walls).
check(#cut.ai_obstacles==0 and cut.kind=="bridge","nothing solid stands on the Backstage Bridge")
local crated
do
    local a,b=cut.points[1],cut.points[#cut.points]
    local copy={id="crated_corridor",kind="corridor",width=6.0,node=cut.node,exit_node=cut.exit_node,entry_gate=cut.entry_gate,points={}}
    for i,p in ipairs(cut.points) do
        local u=((p.x-a.x)*(b.x-a.x)+(p.z-a.z)*(b.z-a.z))/((b.x-a.x)^2+(b.z-a.z)^2)
        copy.points[i]={x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u,y=0,speed=p.speed}
    end
    local ch=math.atan(b.x-a.x,b.z-a.z)
    local crates={}
    for i,row in ipairs({{.32,-1},{.46,1},{.60,-1},{.74,1}}) do
        local cx,cz=a.x+(b.x-a.x)*row[1],a.z+(b.z-a.z)*row[1]
        crates[i]={id="cut_crate_"..i,yaw=ch+math.pi/2,position={x=cx+math.cos(ch)*row[2]*2.0,y=0,z=cz-math.sin(ch)*row[2]*2.0},
                   collision_boxes={{id="body",position={x=0,y=1.2,z=0},size={3.4,2.4,2.0}}}}
    end
    special.prepare(setmetatable({shortcuts={copy},landmarks=crates},{__index=circuit}))
    crated=copy
end
check(crated.ai_obstacles and #crated.ai_obstacles==4,"the four stage crates are known route obstacles")
for i,o in ipairs(crated.ai_obstacles) do
    check(math.abs(o.offset)<crated.width/2-tuning.radius,"a detour stays inside the corridor")
    if i>1 then check(o.offset*crated.ai_obstacles[i-1].offset<0,"the crates alternate sides, so the detours alternate too") end
end
-- Sprint 6 I01-T05 follow-up (FOUNDRY LANE): the corridor is an S between its walls; its rack towers stand behind them, so the route has no detours.
local amp;for _,r in ipairs(circuit.shortcuts) do if r.id=="amp_cut" then amp=r end end
check(#amp.ai_obstacles==0,"nothing solid stands inside the Foundry Lane")
do
    local crate=crated.ai_obstacles[3]
    local here=crate.station-14;local index=1
    while crated.ai_station[index+1] and crated.ai_station[index+1]<here do index=index+1 end
    local a,b=crated.points[index],crated.points[index+1]
    local u=(here-crated.ai_station[index])/crated.ai_path[index].length
    local yaw=math.atan(b.x-a.x,b.z-a.z)
    local k=controller.new{x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u,y=.28,yaw=yaw};k.speed=19.5
    local ai=driver.new(1);ai.route=crated;ai.time=1;ai.route_entered=true
    local resolved=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,circuit).personalities[1]
    local x,z=special.route(ai,k,circuit,crated.node,resolved,25,{tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}})
    local lateral=(x-k.x)*math.cos(yaw)-(z-k.z)*math.sin(yaw)
    check(lateral*crate.offset>0 and math.abs(lateral)>.3,"the route target leans away from a crate that is about to be reached")
end

-- Sprint 6 I01-T05 follow-up: the Foundry Lane opts in to line mistakes. A severe overdrive on its S runs wide toward the outside of the bend ahead,
-- a route without the flag (the ground copy of the old Backstage corridor) keeps the exact line for the same mistake. Sprint 6 I01-T06: the BACKSTAGE BRIDGE opts
-- in too; there a slip can carry the kart off the open deck.
do
    check((tonumber(amp.ai_line_mistakes) or 0)>=1 and (tonumber(cut.ai_line_mistakes) or 0)>=1 and not crated.ai_line_mistakes,"the Foundry Lane and the Backstage Bridge let a line mistake reach the route")
    local bend;for i,leg in ipairs(amp.ai_path) do if not bend and i>1 and math.abs(leg.turn or 0)>.2 then bend=i end end
    check(bend~=nil,"the Foundry Lane S has a real bend")
    local resolved=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,circuit).personalities[1]
    local function aim(r,i,mistake)
        local a,b=r.points[i],r.points[i+1]
        local yaw=math.atan(b.x-a.x,b.z-a.z)
        local k=controller.new{x=a.x+(b.x-a.x)*.5,z=a.z+(b.z-a.z)*.5,y=.28,yaw=yaw};k.speed=19
        local ai=driver.new(1);ai.route=r;ai.time=1;ai.route_entered=true
        if mistake then ai.mistake="overdrive";ai.mistake_lane=1.9;ai.mistake_strength=.1 end
        local x,z=special.route(ai,k,circuit,r.node,resolved,25,{tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}})
        return (x-k.x)*math.cos(yaw)-(z-k.z)*math.sin(yaw)
    end
    local outside=(amp.ai_path[bend].turn>0) and -1 or 1
    check((aim(amp,bend,true)-aim(amp,bend,false))*outside>1.5,"an overdrive in the Foundry Lane aims toward the outside wall")
    check(math.abs(aim(crated,2,true)-aim(crated,2,false))<1e-6,"a route without the flag ignores the line mistake")
    local deck;for i,p in ipairs(cut.points) do if not deck and p.open then deck=i end end
    check(deck~=nil and math.abs(aim(cut,deck,true)-aim(cut,deck,false))>1.5,"an overdrive on the open deck of the Backstage Bridge shifts the line by more than 1.5 m")
end

-- Sharp kinks in a narrow corridor (Thunderforge's Anvil Passage; Frostfire's Glacier Cut runs in arcs since Sprint 6 F05-T05): the target leans to the inside, because a kart that holds the centre line swings wide.
do
    local forge=require "game.worlds.metal.machine_reign.track"
    local C=require "game.content.foundation.ai"
    query.prepare(forge);routes.prepare(forge);special.prepare(forge)
    local cut;for _,r in ipairs(forge.shortcuts) do if r.id=="furnace_cut" then cut=r end end
    local sharp;for i,leg in ipairs(cut.ai_path) do if not sharp and math.abs(leg.turn or 0)>=C.corridor_kink_angle then sharp=i end end
    check(sharp~=nil,"the Anvil Passage has sharp kinks")
    local a,b=cut.points[sharp],cut.points[sharp+1]
    local yaw=math.atan(b.x-a.x,b.z-a.z)
    local k=controller.new{x=a.x+(b.x-a.x)*.7,z=a.z+(b.z-a.z)*.7,y=a.y+.28,yaw=yaw};k.speed=18
    local resolved=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,forge).personalities[1]
    local function target()
        local ai=driver.new(1);ai.route=cut;ai.time=1;ai.route_entered=true
        return special.route(ai,k,forge,cut.node,resolved,25,{tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}})
    end
    local aim=C.corridor_kink_aim
    C.corridor_kink_aim=0;local x0,z0=target()
    C.corridor_kink_aim=aim;local x1,z1=target()
    local shift=(x1-x0)*math.cos(yaw)-(z1-z0)*math.sin(yaw)
    local turn=cut.ai_path[sharp].turn
    check(shift*turn>0 and math.abs(shift)>.3 and math.abs(shift)<=aim+1e-6,"the aim point leans to the inside of a sharp corridor kink")
end

-- Stone ramp cheeks: a kart that cannot line up declines the ramp, and a kart over the flanks leaves them on the nearer side, braking if it is close.
query.prepare(cathedral);routes.prepare(cathedral);special.prepare(cathedral)
local cloister;for _,r in ipairs(cathedral.shortcuts) do if r.id=="cloister_cut" then cloister=r end end
check(#cloister.ai_obstacles==0,"a corridor without solid scenery has no detours")
local normal;for _,r in ipairs(cathedral.ramps) do if r.id=="gap_normal" then normal=r end end
local frame=cathedral.points[normal.node]
local function at(node,lateral,speed_value)
    local p=cathedral.points[node]
    local k=controller.new{x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,y=p.y+.28,yaw=p.yaw};k.speed=speed_value
    k.vx,k.vz=math.sin(p.yaw)*speed_value,math.cos(p.yaw)*speed_value
    return k
end
do
    local jump={routes={},risk=.2,jump_skill=.2,shortcut_skill=.2}
    local late=driver.new(3);late.seed=731;late.lateral=0
    special.think(late,at(normal.node-4,0,24),cathedral,normal.node-4,jump,0,{next_gate=1,position=3},1)
    check(late.ramp_declined and late.ramp_declined["gap_normal:0"] and not late.jump_ramp,"a kart 20 m from a ramp it cannot reach declines it")
    local over=driver.new(3);over.seed=731
    local offset,half=normal.offset,normal.width/2
    over.lateral=offset+half+.3
    local k=at(normal.node-5,over.lateral,24)
    special.think(over,k,cathedral,normal.node-5,jump,0,{next_gate=1,position=3},1)
    check(over.jump_approach and not over.jump_ramp and math.abs(over.jump_lane-offset)>=half+1.5,"a kart over the flanks of a declined ramp aims for the free lane")
    check(over.ramp_speed and over.ramp_speed<24,"a kart that cannot clear the flanks in time eases off")
    local free=nav.ramp_lane(cathedral,normal.node-4,offset,false,24)
    check(not nav.ramp_free(cathedral,normal.node-4,offset,24) and nav.ramp_free(cathedral,normal.node-4,free,24),"pass lanes are tested against ramp bodies")
end

-- A busy plank does not end the commitment: it used to drop the lane to the open-road line (across the cheek), and declining the ramp for the lap sent the kart
-- across the cheek instead. A committed kart keeps aiming for the plank (the driver holds its lane while the target is occupied); only the time budget declines it.
do
    local offset,half=normal.offset,normal.width/2
    local a=driver.new(3);a.seed=731;a.lateral=offset+half+1.0
    local k=at(normal.node-14,a.lateral,20)
    local blocker=at(normal.node-12,offset,20)
    blocker.track_distance=nil
    local karts={k,blocker}
    traffic.scan(a,k,karts,cathedral,normal.node-14,0)
    special.think(a,k,cathedral,normal.node-14,{routes={},risk=.9,jump_skill=.95,shortcut_skill=.9,clearance=2},0,{next_gate=1,position=3},1)
    check(not (a.ramp_declined and a.ramp_declined["gap_normal:0"]),"a committed kart that finds the plank busy keeps its commitment")
    check(a.jump_approach and a.jump_ramp==normal and math.abs(a.jump_lane-offset)<1e-6,"it keeps aiming for the plank instead of the open-road line")
    local free=driver.new(4);free.seed=731;free.lateral=offset+half+1.0
    special.think(free,at(normal.node-14,free.lateral,20),cathedral,normal.node-14,{routes={},risk=.9,jump_skill=.95,shortcut_skill=.9},0,{next_gate=1,position=3},1)
    check(not (free.ramp_declined and free.ramp_declined["gap_normal:0"]),"with a clear plank the same kart commits")
end

-- A kart on the plank has no lane to change, so it never runs out of time for one: lined up it keeps the plank to the ramp (the steering lag used to decline it inside 35 m).
do
    local offset=normal.offset
    for back=2,8 do
        local a=driver.new(3);a.seed=731;a.lateral=offset+.3
        special.think(a,at(normal.node-back,a.lateral,24),cathedral,normal.node-back,{routes={},risk=.2,jump_skill=.2,shortcut_skill=.2},0,{next_gate=1,position=3},1)
        check(not (a.ramp_declined and a.ramp_declined["gap_normal:0"]) and a.jump_approach and a.jump_ramp==normal,"a kart lined up with the plank keeps it "..back.." nodes from the ramp")
    end
end

-- A kart lined up with the plank keeps its lane when the plank gets busy: dropping to the open-road line crosses the cheek.
do
    local offset=normal.offset
    local a=driver.new(3);a.seed=731;a.lateral=offset+.4
    local k=at(normal.node-12,a.lateral,22)
    local blocker=at(normal.node-10,offset+1.0,22)
    traffic.scan(a,k,{k,blocker},cathedral,normal.node-12,0)
    special.think(a,k,cathedral,normal.node-12,{routes={},risk=.9,jump_skill=.95,shortcut_skill=.9},0,{next_gate=1,position=3},1)
    check(a.jump_approach and a.jump_ramp==normal and math.abs(a.jump_lane-offset)<1e-6,"a kart lined up with a busy plank holds the plank lane")
end

-- Between the cheeks of a declined ramp a kart can only go up it; beside the ramp it leaves on its own side, never across the ramp.
do
    local offset,half=normal.offset,normal.width/2
    local function plan(lateral)
        local a=driver.new(3);a.seed=731;a.lateral=lateral
        a.ramp_declined={["gap_normal:0"]=true}
        special.think(a,at(normal.node-5,lateral,24),cathedral,normal.node-5,{routes={},risk=.2,jump_skill=.2,shortcut_skill=.2},0,{next_gate=1,position=3},1)
        return a
    end
    local inside=plan(offset+half-1.0)
    check(inside.jump_approach and math.abs(inside.jump_lane-offset)<1e-6,"a kart between the cheeks of a declined ramp aims up the plank, not through the wall")
    local inner=plan(offset+half+.5)
    check(inner.jump_approach and inner.jump_lane>offset+half,"a kart beside the ramp's inner flank leaves on its own side")
    local outer=plan(offset-half-.5)
    check(outer.jump_approach and outer.jump_lane<offset,"a kart beside the ramp's outer flank never aims across the ramp")
end

-- Fast karts do not turn their top-speed margin into pace; slow karts stay slow (and nothing can exceed the kart).
do
    local c=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,circuit)
    local base=path.prepare and fixtures.loop();query.prepare(base);path.prepare(base)
    local function cruise(multiplier)
        local ai=driver.new(1);local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=10
        speed.plan(ai,k,base,1,0,c.personalities[1],{tuning=tuning,handling={speed_multiplier=multiplier,grip_multiplier=1}})
        return ai.cruise_speed
    end
    check(cruise(1.04)<=tuning.maximum_speed*1.04 and cruise(1.04)<=tuning.maximum_speed*(1+require("game.content.foundation.ai").kart_speed_share*.04)+1e-6,"a fast kart's top-speed margin is not fully used")
    check(math.abs(cruise(.97)-tuning.maximum_speed*.97)<1e-6,"a slow kart is not driven beyond its own top speed")
end

-- Severe errors are rare, risk-driven and only ever run wide; difficulty scales them down.
do
    local function overdrive(p,curve)
        local ai=driver.new(2);ai.random=random.seed(731,2);ai.pressure=1;ai.near_count=5
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=24
        mistakes.think(ai,k,p,1,1,curve)
        return ai
    end
    local p={mistake_rate=1000,consistency=.6,severe=1}
    local right,left=overdrive(p,.04),overdrive(p,-.04)
    check(right.mistake=="overdrive" and right.mistake_lane<0 and left.mistake_lane>0,"an overdrive runs wide, to the outside of the corner")
    local speed_up=mistakes.speed(right,20)
    check(speed_up>20 and math.abs(mistakes.line(right,0))>1.2,"an overdrive carries speed and leaves the line")
    p.severe=0
    local none=0
    for id=1,200 do
        local ai=driver.new(id);ai.random=random.seed(731,id);ai.pressure=1;ai.near_count=5
        mistakes.think(ai,controller.new{x=0,z=0,y=.28,yaw=0},p,1,1,.04)
        if ai.mistake=="overdrive" then none=none+1 end
    end
    check(none==0,"a driver with no severe tendency never overdrives")
    local function severity(mode,identity)
        local c=quality.config(world.ai,difficulty.get(mode),entries,731)
        for _,candidate in ipairs(c.personalities) do if candidate.identity==identity then return candidate.severe end end
    end
    check(severity("headliner","jax_monroe")>severity("headliner","sage_chen"),"risk-takers carry the larger severe-error share")
    check(severity("warm_up","jax_monroe")<severity("headliner","jax_monroe"),"Warm-Up softens the severe errors")
end

-- The final lap raises the appetite to attack; it never removes the occupied-space rules.
do
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    track.points[1].x,track.points[1].z,track.points[1].dx,track.points[1].dz,track.points[1].yaw=0,0,0,50,0
    track.ai_path[1].width=14
    local function attacks(final)
        local total=0
        for id=1,120 do
            local ai=driver.new(id);ai.random=random.seed(731,id);ai.final_lap=final;ai.last_stretch=final
            local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
            local front=controller.new{x=0,z=9,y=.28,yaw=0};front.speed=16;front.vz=16
            local p={aggression=.6,overtaking=.35,defending=.5,decision_interval=.1,following_distance=3.1,reaction=.1,risk=1}
            for tick=1,40 do
                traffic.scan(ai,k,{k,front},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,0)
                if ai.state=="OVERTAKE" then total=total+1;break end
            end
        end
        return total
    end
    check(attacks(true)>attacks(false),"the final lap brings more attack attempts than an ordinary lap")
end

-- A kart that yields keeps its own place, but never one off the road (rework package after Sprint 6 C03-T16): beside an occupied lane both side-space rules (traffic.think ten times a second, driver.step on
-- every tick) took the kart's own lateral position as its lane without a limit. A kart that was pushed over the edge therefore held that place, ran along the shoulder at 15 m/s and was set back after 3 s
-- (Cathedral Circuit, headliner, seed 734, nodes 105-111; Iron Chorus, opening act in rain, seed 733, nodes 43-56).
do
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    local config=quality.config(world.ai,difficulty.get('headliner'),entries,731)
    local p1,a1=track.points[1],track.ai_path[1]
    local edge=a1.width/2-.85-.45
    for _,side in ipairs({-1,1}) do
        local function beside(lateral,speed)
            local k=controller.new{x=p1.x+math.cos(p1.yaw)*lateral+p1.dx*.3,z=p1.z-math.sin(p1.yaw)*lateral+p1.dz*.3,y=.28,yaw=p1.yaw}
            k.speed=speed;k.vx,k.vz=math.sin(p1.yaw)*speed,math.cos(p1.yaw)*speed;return k
        end
        local ai=driver.new(1);local k,neighbour=beside(side*(a1.width/2+.6),20),beside(side*(a1.width/2-1.2),20)
        for tick=1,120 do driver.step(ai,k,track,{k,neighbour},config,0,tick/60) end        -- the karts stay where they are: only the decision is looked at
        check(math.abs(ai.lateral)>edge+1,"the kart is off the edge, with a neighbour on the road side")
        check(math.abs(ai.target_lane)<=edge+1e-6 and math.abs(ai.lane)<=edge+.05,string.format("a yielding kart steers back to the road's edge (lane %.2f, edge %.2f)",ai.lane,side*edge))
    end
end

-- Pack pace (docs/ai-pressure.md section 7) is a decision, never a physical bonus: the strength of every difficulty lies inside [0,1], only quality.lua
-- reads the data row (a driver's `pace`), and the module that applies it writes no kart field and reads no top speed, multiplier or participant type.
for _,d in ipairs(difficulty.data) do check(d.rubber_band>=0 and d.rubber_band<=1,"difficulty "..d.id.." has a pack-pace strength inside [0,1]") end
for _,name in ipairs({"driver","speed","special","traffic","mistakes","navigation","path","recovery","random","route_cost"}) do
    local file=assert(io.open("game/core/ai/"..name..".lua","r"));local text=file:read("a");file:close()
    check(not text:find("rubber",1,true),"only quality.lua reads the data row of the pack-pace strength")
end
do
    local file=assert(io.open("game/core/ai/pace.lua","r"));local text=file:read("a");file:close()
    local code=text:gsub("%-%-[^\n]*","")
    check(not code:find("kart%.[%w_]+%s*=[^=]") and not code:find("karts%[[^%]]*%]%.[%w_]+%s*=[^=]"),"the pack-pace module writes no kart field")
    for _,word in ipairs({"maximum_speed","speed_multiplier","grip_multiplier","participants","player_slot","boost_strength","acceleration"}) do
        check(not code:find(word,1,true),"the pack-pace module does not touch "..word)
    end
end
print('RACE POLISH PASS: '..checks..' pairing, launch, shortcut, scenery, severity, final-lap and pack-pace assertions')
