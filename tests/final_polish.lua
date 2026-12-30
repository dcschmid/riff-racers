-- Final format, identity and fairness regressions. Native races remain authoritative.
local difficulty=require "game.core.race.difficulty"
local participants=require "game.core.race.participants"
local quality=require "game.core.ai.quality"
local traffic=require "game.core.ai.traffic"
local random=require "game.core.ai.random"
local driver=require "game.core.ai.driver"
local controller=require "game.core.kart.controller"
local fixtures=require "tests.fixtures"
local query=require "game.core.track.query"
local path=require "game.core.ai.path"
local world=require "game.worlds.metal.world"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local entries=participants.entries(12,nil,731)
for i,d in ipairs(difficulty.data) do
    check(d.racer_count==12 and d.lap_count==i*2+1,"final race format")
    local c=quality.config(world.ai,d,entries,731)
    local seen,styles={},{}
    for _,p in ipairs(c.personalities) do
        check(not seen[p.identity],"twelve distinct driving profiles");seen[p.identity]=true
        styles[p.identity]=p
        check(p.braking<=1 and p.cornering<=1 and p.throttle<=1,"skill cannot exceed shared capabilities")
    end
    -- Difficulty raises skill; it never erases who a driver is (the pairs are the ones the calibration brief names).
    check(styles['mika_blaze'].aggression>styles['daniel_stormforge'].aggression,"Mika stays bolder than Daniel")
    check(styles['daniel_stormforge'].precision>=styles['jax_monroe'].precision and styles['daniel_stormforge'].consistency>styles['jax_monroe'].consistency,"Daniel stays more precise than Jax")
    check(styles['tex_rivers'].defending>styles['rhythm_kaur'].defending and styles['tex_rivers'].stubborn>styles['rhythm_kaur'].stubborn,"Tex stays the harder driver to pass")
    check(styles['jax_monroe'].risk>styles['sage_chen'].risk and styles['jax_monroe'].jump_skill>styles['sage_chen'].jump_skill,"Jax stays the bigger risk-taker")
    check(styles['jax_monroe'].routes.backstage_cut>styles['sage_chen'].routes.backstage_cut,"route preference survives difficulty")
    check(styles['imani_reed'].closer>styles['mika_blaze'].closer and styles['imani_reed'].composure>styles['jax_monroe'].composure,"Imani stays the composed closer")
    check(styles['sage_chen'].patience>styles['zoe_volt'].patience,"Sage stays the more patient driver")
    check(styles['valen_koa'].grit>styles['nia_solara'].grit and styles['valen_koa'].recovery>=styles['jax_monroe'].recovery,"Valen stays the persistent one")
    check(styles['zoe_volt'].boost_skill>=styles['tex_rivers'].boost_skill,"Zoe stays the sharper boost user")
    check(styles['nia_solara'].drift_exec>styles['rhythm_kaur'].drift_exec,"Nia stays the smoother drifter")
end
-- (Nia Solara, Rhythm Kaur, Zoe Volt, Jax Monroe, Luca Moretti, Leo Cruz, Sage Chen, Valen Koa and Imani Reed are fixed pairs with their own karts, so the human selection ends up in the fixed kart)
local changed=participants.entries(12,{{driver_id='imani_reed',kart_id='iron_valkyrie'}},731)
check(changed[1].driver=='imani_reed' and changed[1].kart=='neo_soul_kart',"human selection retains its own driver and a fixed pair always gets its own kart")
local copies=0;for _,e in ipairs(changed) do if e.driver=='imani_reed' then copies=copies+1 end end
check(copies==1 and #changed==12,"a chosen driver is not spawned a second time as AI")
check(quality.config(world.ai,difficulty.data[1],changed,731).personalities[1].identity=='imani_reed',"the chosen driver keeps their own AI profile")
-- A clear destination does not make a lane change through an overlapping kart fair.
local track=fixtures.loop();query.prepare(track);path.prepare(track)
track.points[1].x,track.points[1].z,track.points[1].dx,track.points[1].dz,track.points[1].yaw=0,0,0,50,0
track.ai_path[1].width=14
local k=controller.new{x=-4,z=0,y=.28,yaw=0};k.speed=20;k.vz=20
local rear=controller.new{x=-4,z=-8,y=.28,yaw=0};rear.speed=26;rear.vz=26
local side=controller.new{x=-1,z=0,y=.28,yaw=0};side.speed=20;side.vz=20
local p={aggression=1,overtaking=1,defending=1,decision_interval=.1,following_distance=3.1,reaction=.1}
local a=driver.new(1);a.lane=-4;a.random=random.seed(731,1)
local karts={k,rear,side}
for tick=1,100 do
    traffic.scan(a,k,karts,track,1,0)
    traffic.think(a,k,track,1,p,tick*.1,0,.02)
    check(a.state~='DEFEND',"defense cannot cross an occupied intermediate lane")
end
side.x=100
for tick=101,200 do
    traffic.scan(a,k,karts,track,1,0)
    traffic.think(a,k,track,1,p,tick*.1,0,.02)
    if a.state=='DEFEND' then break end
end
check(a.state=='DEFEND',"clear space still allows a defensive move")
-- A same-tick photo finish must follow crossing time, not entrant iteration order.
local manager=require "game.core.race.manager"
local finish_track=fixtures.loop{laps=1};query.prepare(finish_track)
local race=manager.new(finish_track,2);race.phase='racing';race.elapsed=10
manager.step(race,1/60)
for _,d in ipairs(race.drivers) do d.next_gate=1;d.last_gate=#finish_track.checkpoints end
local g=finish_track.checkpoints[1]
manager.progress(race,1,g.x-g.nx*.4,g.z-g.nz*.4,g.x+g.nx*.1,g.z+g.nz*.1,.28)
manager.progress(race,2,g.x-g.nx*.1,g.z-g.nz*.1,g.x+g.nx*.4,g.z+g.nz*.4,.28)
check(race.finish_order[1]==2 and race.drivers[2].finish_time<race.drivers[1].finish_time,"photo finish follows sub-tick crossing time")
check(race.drivers[2].position==1 and race.phase=='finished',"both crossings publish the correct result")
-- A clamped segment endpoint can give two side-by-side karts identical progress.
-- Keep their existing order until measurable progress separates them.
local tied=manager.new(finish_track,2);tied.phase='racing'
for _,d in ipairs(tied.drivers) do d.passed=1 end
tied.drivers[1].position,tied.drivers[2].position=2,1
manager.rank(tied,{{x=1,z=10,y=.28},{x=-1,z=10,y=.28}})
check(tied.drivers[2].position==1,"equal-progress side-by-side karts retain their order")
-- The Backstage mouth overlaps the safe road. Passing it is not a shortcut attempt.
local circuit=require "game.worlds.metal.track"
local routes=require "game.core.track.routes"
local events=require "game.core.audio.events"
query.prepare(circuit);routes.prepare(circuit)
local cut;for _,r in ipairs(circuit.shortcuts) do if r.id=='backstage_cut' then cut=r end end
local road={bus=events.new(),track=circuit,karts={{grounded=true}},routes={{}},race={drivers={{next_gate=cut.entry_gate,laps=0}}}}
local entered=0;events.on(road.bus,'special_route_enter',function() entered=entered+1 end)
local ax,az=circuit.points[cut.node-1].x,circuit.points[cut.node-1].z
for node=cut.node-1,cut.node+8 do
    local point=circuit.points[node]
    for step=1,20 do
          local k=road.karts[1];k.x,k.z,k.y=point.x+point.dx*step/20-3*math.cos(point.yaw),point.z+point.dz*step/20+3*math.sin(point.yaw),(point.y or 0)+.28
        routes.step(road,1,ax,az,1/60);ax,az=k.x,k.z
    end
end
check(entered==0 and not road.routes[1].active,"the safe main road does not incur a failed shortcut or wall penalty")
-- Backing away from a ramp is not a successful rejoin. Brief forward bursts
-- between repeated impacts must not keep erasing the existing recovery timeout.
local recovery=require "game.core.ai.recovery"
local stuck=controller.new{x=0,z=0,y=.28,yaw=0};stuck.speed=7;stuck.vz=-7
local recovering={time=1,stats={},recovery_elapsed=3}
recovery.step(recovering,stuck,0,0,1/60,{recovery=1})
check(recovering.recovery_elapsed==3,"reverse speed cannot clear an unresolved recovery")
stuck.vz=7
for tick=1,20 do recovery.step(recovering,stuck,0,0,1/60,{recovery=1}) end
check(recovering.recovery_elapsed==3,"a brief forward burst cannot clear an unresolved recovery")
for tick=1,60 do recovery.step(recovering,stuck,0,0,1/60,{recovery=1}) end
check(recovering.recovery_elapsed==0,"sustained forward driving clears a completed recovery")
print('FINAL POLISH PASS: '..checks..' format, profile and occupied-space assertions')
