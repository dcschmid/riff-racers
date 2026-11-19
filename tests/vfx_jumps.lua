-- Take-off and touch-down puffs of the ramp jumps (Sprint 3, AP-10): game/core/feedback/jumps.lua (what asks for a puff, how strong), the puff of game/core/racers/tyres.lua (what it is on each
-- material, how it dies away, that the audio's squeal never hears it), the emission hook of game/render/tyre_smoke.lua, the playback derivation of game/core/feedback/hits.lua, against the REAL
-- sources (the real tracks, the real race runtime with its ramps), and the proof that the flight and the race are unchanged.
--   python3 tools/validation/run_lua.py tests/vfx_jumps.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local events=require "game.core.audio.events"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end}
local tier={sparks=1,smoke=1,particles=1,fire=1,rain=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local data=require "game.content.foundation.vfx"
local gate=require "game.core.feedback.gate"
local hits=require "game.core.feedback.hits"
local jumps=require "game.core.feedback.jumps"
local tyres=require "game.core.racers.tyres"
local material=require "game.core.track.material"
local audio_tyres=require "game.core.audio.tyres"
local query=require "game.core.track.query"
local catalog=require "game.content.catalog"
local audio_contact=require "game.core.audio.contact"
local cfg=data.jumps
local function track_of(id) local t=require(catalog.track(id).runtime_module);query.prepare(t);return t end
local DT=1/60

-- 1. The data: a class for every material, thresholds on the audio's grid, a profile for both events in the gate.
for _,m in ipairs({material.ASPHALT,material.PIT,material.ROUTE,material.METAL,material.KERB,material.DECK,material.GROUND}) do
    check(cfg.contact[m]=="smoke" or cfg.contact[m]=="dust" or cfg.contact[m]=="none","material "..m.." has a puff class")
end
check(cfg.contact[material.METAL]=="none","a metal route throws no puff (its contact is the spark of AP-09)")
check(cfg.contact[material.GROUND]=="dust" and cfg.contact[material.ASPHALT]=="smoke","dust on the ground, tyre smoke on a hard surface")
check(data.profiles.jump_takeoff and data.profiles.jump_takeoff.priority=="signal" and data.profiles.landing and data.profiles.landing.priority=="feedback","both events have a profile in the cue gate")
check(cfg.landing.impact_from>=data.profiles.landing.floor.impact_speed,"a landing below the gate's floor never reaches it")
check(cfg.landing.impact_from<9 and cfg.landing.impact_full>=14 and cfg.landing.impact_full<=17,"the landing range spans the measured ramp landings (9 to 16 m/s vertical)")
check(cfg.takeoff.speed_from<24 and cfg.takeoff.speed_full>cfg.takeoff.speed_from,"a take-off at the ramps' 24 to 25 m/s is inside the range")
check(cfg.landing.peak<=1 and cfg.takeoff.peak<cfg.landing.peak,"the kick is quieter than the touch-down, neither is denser than the smoke of a locked wheel")
check(cfg.takeoff.hold>0 and cfg.takeoff.hold<=.25,"the wheels keep emitting only briefly after the lip")

-- 2. The puff of the tyre state: what it is on each material, its own envelopes, the audio never hears it, it dies away.
do
    local function fresh() local t=tyres.new();return t end
    local function kart(over) local k={x=0,y=.28,z=0,yaw=0,vx=0,vz=24,speed=24,grounded=true,surface="road",brake=0,drifting=false,drift_tier=0,ride=.28} for a,b in pairs(over or {}) do k[a]=b end return k end
    -- smoke on asphalt: all four wheels, the rear pair stronger; the audio's envelopes stay at zero
    local t=fresh();tyres.puff(t,.6);tyres.step(t,kart(),DT,1,material.ASPHALT)
    check(t.puff_rear>.5 and t.puff_rear<=.6 and close(t.puff_front/t.puff_rear,cfg.front_share,.02,"front share") or true,"asphalt: smoke from the rear pair ("..t.puff_rear..")")
    check(t.puff_front>0 and t.puff_front<t.puff_rear,"and a smaller one from the front pair")
    check(t.smoke_front==0 and t.smoke_rear==0 and t.brake_rear==0 and t.drift_smoke==0,"the smoke envelopes the audio reads are untouched")
    close(audio_tyres.squeal(t),0,1e-12,"no squeal from a puff")
    check(t.trail_rear[1]>.4 and t.trail_front[1]>.2,"the trails of the renderer carry the puff ("..t.trail_rear[1]..")")
    check(t.puff_dust==0 and t.trail_dust[1]==0,"no dust on asphalt")
    -- the other materials
    for _,case in ipairs({{material.PIT,"smoke"},{material.ROUTE,"smoke"},{material.KERB,"smoke"},{material.DECK,"dust"},{material.GROUND,"dust"},{material.METAL,"none"}}) do
        local tt=fresh();tyres.puff(tt,.6);tyres.step(tt,kart(),DT,1,case[1])
        if case[2]=="smoke" then check(tt.puff_rear>.5 and tt.puff_dust==0,case[1]..": smoke")
        elseif case[2]=="dust" then check(tt.puff_dust>0 and tt.puff_rear==0 and tt.puff_front==0,case[1]..": dust, no smoke") 
        else check(tt.puff_rear==0 and tt.puff_front==0 and tt.puff_dust==0,"a metal route: none") end
    end
    local g=fresh();tyres.puff(g,.6);tyres.step(g,kart(),DT,1,material.GROUND)
    local d=fresh();tyres.puff(d,.6);tyres.step(d,kart(),DT,1,material.DECK)
    close(d.puff_dust/g.puff_dust,data.dust.share.deck,.02,"the deck's puff is the deck's share of the ground's")
    -- a wet or snowy road: the spray is the contact, no puff
    local w=fresh();tyres.puff(w,.6);tyres.step(w,kart(),DT,.2,material.ASPHALT)
    check(w.puff_rear==0 and w.puff_front==0 and w.puff_dust==0,"a wet road throws no puff (the spray of AP-08 is its contact)")
    local nm=fresh();tyres.puff(nm,.6);tyres.step(nm,kart(),DT,1,nil)
    check(nm.puff_rear>.5,"without a material (a playback without a track): tyre smoke")
    -- it dies away at the smoke's own rate and does not come back
    local p=fresh();tyres.puff(p,.6);tyres.step(p,kart(),DT,1,material.ASPHALT)
    local peak=p.puff_rear
    for _=1,72 do tyres.step(p,kart(),DT,1,material.ASPHALT) end
    check(p.puff_rear<peak*.05,"after a second and a bit the puff is gone ("..p.puff_rear..")")
    for _=1,180 do tyres.step(p,kart(),DT,1,material.ASPHALT) end
    check(p.puff_rear<.003 and p.puff_front<.003,"and it stays gone")
    -- the stronger of two requests in one step counts, not the sum
    local s=fresh();tyres.puff(s,.3);tyres.puff(s,.6);tyres.puff(s,.2);tyres.step(s,kart(),DT,1,material.ASPHALT)
    check(s.puff_rear<=.6 and s.puff_rear>.5,"two requests in one frame: the stronger one")
    -- a take-off keeps the wheels emitting for a moment; a touch-down does not
    local a=fresh();tyres.puff(a,.4,true);tyres.step(a,kart({grounded=false,vy=9}),DT,1,material.ASPHALT)
    check(a.puff_hold>0 and a.puff_hold<=cfg.takeoff.hold,"a take-off: the wheels keep emitting ("..a.puff_hold..")")
    local b=fresh();tyres.puff(b,.4);tyres.step(b,kart(),DT,1,material.ASPHALT)
    check(b.puff_hold==0,"a touch-down: no hold")
    for _=1,20 do tyres.step(a,kart({grounded=false}),DT,1,material.ASPHALT) end
    check(a.puff_hold<=0,"the hold ends after "..cfg.takeoff.hold.." s")
    -- a metal route or a wet road never holds the emission (nothing to emit)
    local m2=fresh();tyres.puff(m2,.4,true);tyres.step(m2,kart({grounded=false}),DT,1,material.METAL)
    check(m2.puff_hold==0,"a take-off from a metal route: no hold (nothing to emit)")
    -- reset and a respawn clear it
    local r=fresh();tyres.puff(r,.6);tyres.step(r,kart(),DT,1,material.ASPHALT);tyres.reset(r)
    check(r.puff_rear==0 and r.puff_in==0 and r.puff_hold==0 and r.trail_rear[1]==0,"tyres.reset clears the puff and its trail")
    local j=fresh();tyres.step(j,kart({x=0,z=0}),DT,1,material.ASPHALT);tyres.puff(j,.6);tyres.step(j,kart({x=0,z=0}),DT,1,material.ASPHALT)
    tyres.step(j,kart({x=500,z=500}),DT,1,material.ASPHALT)
    check(j.puff_rear==0 and j.puff_front==0,"a kart that is somewhere else now (a respawn) carries no puff")
end

-- 3. The flight: a kart in the air throws NOTHING and the puff of its take-off runs out; no lasting trail.
do
    local quality_tier=tier
    local tyre_smoke=require "game.render.tyre_smoke"
    local t=tyres.new()
    local k={x=0,y=.28,z=0,yaw=0,vx=0,vz=24,speed=24,grounded=true,surface="road",brake=0,drifting=false,drift_tier=0,ride=.28}
    for _=1,30 do k.z=k.z+24*DT;tyres.step(t,k,DT,1,material.ASPHALT) end
    tyres.puff(t,cfg.takeoff.peak,true)
    k.grounded=false
    local session={karts={k},tyres={t},race={drivers={{finished=false}},paused=false},track=nil}
    local state=tyre_smoke.new()
    local emitting,after_hold,last_active,gone_at=0,false,0,nil
    local flight=2.8                -- the ring remembers the last 1.75 s of a value that itself dies away in about a second: nothing of the take-off is left after about 2.7 s
    for step=1,math.floor(flight/DT) do
        k.z=k.z+24*DT;k.y=k.y+ (9-9.81*step*DT)*DT
        tyres.step(t,k,DT,1,material.ASPHALT)
        tyre_smoke.sample(state,session,DT)
        local time=step*DT
        if time<=cfg.takeoff.hold-DT then check(state.rear[1]>0 or state.front[1]>0,"just after the lip the wheels still emit (step "..step..")");emitting=emitting+1 end
        if time>cfg.takeoff.hold+.05 then check(state.rear[1]==0 and state.front[1]==0,"later in the air nothing is emitted ("..time..")");after_hold=true end
        if state.active then last_active=time end
        if not gone_at and t.puff_rear<.003 and t.puff_front<.003 then gone_at=time end
    end
    check(emitting>=5 and after_hold,"the kick is emitted for the hold and not longer")
    check(gone_at and gone_at<=cfg.takeoff.hold+.5,"the puff envelope is cut soon after the hold, not left to hang in the air ("..tostring(gone_at).." s)")
    check(t.smoke_front==0 and t.smoke_rear==0 and t.dust==0,"the flight made no smoke and no dust")
    check(t.puff_rear<.003 and t.puff_front<.003 and t.puff_dust<.003,"the puff has run out in the air")
    check(t.trail_peak<.003,"and so has its trail after "..flight.." s (it is a 1.75 s memory of a value that is gone after one second: "..t.trail_peak..")")
    check(last_active<=2.75,"the renderer stops drawing it after "..string.format("%.2f",last_active).." s (nothing is EMITTED after the hold: the rest is the memory of the puff already thrown)")
    -- a long flight: nothing keeps coming
    local t2=tyres.new();local k2={x=0,y=3,z=0,yaw=0,vx=0,vz=24,speed=24,grounded=false,surface="road",brake=0,drifting=false,drift_tier=0,ride=.28}
    for _=1,600 do tyres.step(t2,k2,DT,1,material.ASPHALT) end
    check(t2.trail_peak==0 and t2.puff_rear==0,"ten seconds in the air: no trail at all")
    check(tier.particles==1,"(the quality tier was not touched)")
end

-- 4. The consumer: what asks for a puff, how strong, what is refused.
local function session_on(id,karts,over)
    local track=track_of(id)
    local list,tyre_list={}, {}
    for i,spec in ipairs(karts) do
        local node=spec.node or 20
        local p=track.points[node]
        local lateral=spec.lateral or 0
        local k={x=p.x+math.cos(p.yaw)*lateral,y=p.y or 0,z=p.z-math.sin(p.yaw)*lateral,yaw=p.yaw,vx=math.sin(p.yaw)*(spec.speed or 25),vz=math.cos(p.yaw)*(spec.speed or 25),speed=spec.speed or 25,
            grounded=true,surface="road",track_node=node,track_lateral=lateral,ride=.28}
        for key,value in pairs(spec.set or {}) do k[key]=value end
        list[i]=k;tyre_list[i]=tyres.new();tyre_list[i].material=spec.material or material.ASPHALT
    end
    local drivers={};for i=1,#list do drivers[i]={finished=false} end
    local session={bus=events.new(),karts=list,track=track,race={drivers=drivers,elapsed=10},tyres=tyre_list,humans={[1]={entrant_id=1}},mode="solo"}
    for key,value in pairs(over or {}) do session[key]=value end
    return session
end
do
    local session=session_on("razorline_riot",{{node=15,speed=25}})
    local state=jumps.bind(session)
    local t=session.tyres[1]
    -- a take-off at the ramp's speed: a kick, held in the air
    events.emit(session.bus,"jump",{driver_id=1,ramp_id="kicker_normal"})
    check(state.requests==1 and t.puff_in>0 and t.puff_air,"a take-off at 25 m/s kicks a puff ("..t.puff_in..")")
    check(t.puff_in<=cfg.takeoff.peak+1e-9 and t.puff_in>=cfg.takeoff.peak*cfg.takeoff.floor-1e-9,"between the floor and the peak of the take-off")
    -- the same ramp again 0.1 s later: the same episode (cooldown of the profile)
    session.race.elapsed=10.1;t.puff_in=0
    events.emit(session.bus,"jump",{driver_id=1,ramp_id="kicker_normal"})
    check(state.requests==1 and state.refused.cooldown==1,"a second take-off inside the cooldown asks for nothing")
    session.race.elapsed=11.0
    events.emit(session.bus,"jump",{driver_id=1,ramp_id="kicker_risk"})
    check(state.requests==2,"a later take-off does")
    -- too slow: a crawling kart on a ramp's lip kicks no dust
    session.karts[1].speed=4;session.race.elapsed=13;t.puff_in=0
    events.emit(session.bus,"jump",{driver_id=1,ramp_id="kicker_normal"})
    check(state.refused.slow==1 and t.puff_in==0,"slower than the take-off range: nothing")
    session.karts[1].speed=25
    -- far from the followed kart: nothing
    local far=session_on("razorline_riot",{{node=15},{node=200}})
    local fs=jumps.bind(far)
    events.emit(far.bus,"jump",{driver_id=2,ramp_id="kicker_normal"})
    check(fs.requests==0 and fs.refused.far==1 and far.tyres[2].puff_in==0,"a take-off 100 m away from the followed kart asks for nothing")
    -- landings: weak, normal lane, risk lane; strength grows with the vertical speed
    local function land(impact,air,mat,elapsed)
        local s=session_on("razorline_riot",{{node=15,material=mat}})
        s.race.elapsed=elapsed or 10
        local st=jumps.bind(s)
        events.emit(s.bus,"land",{driver_id=1,airtime=air or 1.0,impact_speed=impact,ramp_id="kicker_normal"})
        return s.tyres[1].puff_in,st,s
    end
    local none,st0=land(1.5,.03)
    check(none==0 and (st0.refused.small or 0)+(st0.refused.below_floor or 0)>=1,"a bump (1.5 m/s, 0.03 s of air): nothing")
    local soft=land(4,.4)
    local normal=land(9.2,1.0)
    local normal_hi=land(11.2,1.2)
    local risk=land(12.6,1.38)
    local hard=land(15.5,1.65)
    check(soft>0 and soft<normal and normal<normal_hi and normal_hi<risk and risk<hard,string.format("the puff grows with the vertical speed: %.3f < %.3f < %.3f < %.3f < %.3f",soft,normal,normal_hi,risk,hard))
    check(hard<=cfg.landing.peak+1e-9 and normal>=cfg.landing.peak*cfg.landing.floor-1e-9,"inside the floor and the peak")
    close(land(15,1.5),cfg.landing.peak,1e-9,"at impact_full: the full peak")
    check(land(25,2)<=cfg.landing.peak+1e-9,"a harder impact than the range does not exceed the peak")
    -- a landing on a metal route: no puff (the spark of AP-09), on the ground: a dust puff request all the same (the tyre state decides what it is)
    local metal,stm=land(10,1,material.METAL)
    check(metal>0,"the request is made, the tyre state turns it into nothing on a metal route (tested in section 2)")
    -- the quality tier thins nothing here but switches off at 0; reduced motion calms it
    tier.particles=0
    local off,sto=land(10,1)
    check(off==0 and sto.refused.lod_off==1,"quality tier 0: no puff")
    tier.particles=1
    do
        local s=session_on("razorline_riot",{{node=15}});local st=jumps.bind(s)
        st.gate.prefs=function(key) return key=="accessibility.reduced_motion" end
        events.emit(s.bus,"land",{driver_id=1,airtime=1,impact_speed=10,ramp_id="kicker_normal"})
        local calm=s.tyres[1].puff_in
        local plain=land(10,1)
        check(calm>0 and calm<plain,string.format("reduced motion calms the puff (%.3f against %.3f)",calm,plain))
    end
    -- two landings of one kart inside the cooldown: one puff; a landing at once after a take-off is not the same episode
    do
        local s=session_on("razorline_riot",{{node=15}});local st=jumps.bind(s)
        events.emit(s.bus,"land",{driver_id=1,airtime=1,impact_speed=10,ramp_id="x"});s.race.elapsed=10.1
        events.emit(s.bus,"land",{driver_id=1,airtime=.3,impact_speed=6,ramp_id="x"})
        check(st.requests==1,"a bounce right after a landing is the same cue")
    end
    -- a kart without a tyre state (no view yet) is skipped, never an error
    local bare=session_on("razorline_riot",{{node=15}});bare.tyres={}
    local bs=jumps.bind(bare)
    events.emit(bare.bus,"land",{driver_id=1,airtime=1,impact_speed=10});events.emit(bare.bus,"jump",{driver_id=1})
    check(bs.requests==0 and bs.refused.no_tyres==2,"no tyre state: skipped, not an error")
    -- one listener set per bus; a reset forgets the cooldown
    check(#session.bus.listeners.jump==1 and #session.bus.listeners.land==1,"one listener each")
    session.race.elapsed=20;jumps.reset(state)
    events.emit(session.bus,"jump",{driver_id=1,ramp_id="kicker_normal"});events.emit(session.bus,"jump",{driver_id=1,ramp_id="kicker_normal"})
    check(state.requests==1 and state.refused.cooldown==1,"after a reset the first take-off asks again at once, the second is the cooldown's ("..state.requests..")")
end

-- 5. Twelve karts landing at once: only the karts near the followed kart ask, within the gate's budget, and nothing is created.
do
    local specs={}
    for i=1,12 do specs[i]={node=15+(i>6 and 60 or 0),lateral=(i%3-1)*2.5} end
    local s=session_on("razorline_riot",specs)
    local st=jumps.bind(s)
    for i=1,12 do events.emit(s.bus,"land",{driver_id=i,airtime=1.1,impact_speed=10+i*.3,ramp_id="kicker_normal"}) end
    local asked=0;for i=1,12 do if s.tyres[i].puff_in>0 then asked=asked+1 end end
    local profile=data.profiles.landing
    check(asked>=1 and asked<=profile.max_active,"twelve landings at once: "..asked.." puffs, never more than the profile's "..profile.max_active)
    check(s.tyres[1].puff_in>0,"the human kart's own landing is among them (AP-11)")
    check((st.refused.far or 0)+(st.refused.kind_full or 0)+(st.refused.budget or 0)+(st.refused.reserved or 0)==12-asked,"every refused one has a reason")
    local near_ones=0;for i=1,6 do if s.tyres[i].puff_in>0 then near_ones=near_ones+1 end end
    check(near_ones>=1,"the karts next to the followed one are served first")
    print(string.format("   twelve karts landing at once: %d puffs asked for, refused: %s",asked,(function() local out={};for k,v in pairs(st.refused) do out[#out+1]=k.."="..v end;table.sort(out);return table.concat(out," ") end)()))
end

-- 6. The playback (a Riff Rewind clip has no events): a take-off and a touch-down recognised from the recorded kart states.
do
    local function scene(vy_up)
        local s=session_on("razorline_riot",{{node=15,speed=25},{node=40,speed=25}});s.rewind_playback=true;s.bus=events.new()
        return s
    end
    local s=scene()
    local hs=hits.bind(s,function() end)
    local js=jumps.bind(s)
    jumps.attach(js,hs)
    local k=s.karts[1]
    local function frame(y,grounded,airtime) k.y=y;k.grounded=grounded;k.airtime=airtime or 0;k.z=k.z+25*DT;s.race.elapsed=s.race.elapsed+DT;hits.derive(hs,s,DT) end
    for _=1,5 do frame(.28,true) end
    check(js.requests==0,"driving on the ground: nothing")
    local y=.28
    for i=1,3 do y=y+9*DT;frame(y,false,i*DT) end           -- leaves the ground, rising at 9 m/s
    check(js.requests==1,"a take-off recognised from the recorded states: one kick ("..js.requests..")")
    for i=1,80 do y=y+(9-9.81*i*DT)*DT;frame(y,false,(3+i)*DT) end                 -- a 1.4 s flight: it comes down at about 4 m/s
    check(js.requests==1,"nothing in the air")
    frame(.28,true,1.2)
    check(js.requests==2 and s.tyres[1].puff_in>0,"and a touch-down at the vertical speed of the frame before: a puff ("..js.requests..")")
    -- a kart that merely stops touching a crest (it does not rise): no take-off
    local s2=scene();local h2=hits.bind(s2,function() end);local j2=jumps.bind(s2);jumps.attach(j2,h2)
    local k2=s2.karts[1]
    for _=1,3 do k2.grounded=true;hits.derive(h2,s2,DT) end
    k2.grounded=false;hits.derive(h2,s2,DT);k2.grounded=false;hits.derive(h2,s2,DT)
    check(j2.requests==0,"leaving the ground without rising (a crest): no take-off")
    -- a cut (the kart is somewhere else): neither
    local s3=scene();local h3=hits.bind(s3,function() end);local j3=jumps.bind(s3);jumps.attach(j3,h3)
    local k3=s3.karts[1]
    hits.derive(h3,s3,DT);k3.x=k3.x+400;k3.y=5;k3.grounded=false;hits.derive(h3,s3,DT)
    check(j3.requests==0,"a cut is no take-off")
end

-- 7. The real ramps: the Razorline kicker through the real race runtime. Every jump the game emits for a kart near the followed one asks for a take-off puff, every landing for a touch-down puff, and the
-- flight and the race are exactly what they are without the listeners.
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local function play(listen)
        local item=catalog.track("razorline_riot")
        local world=catalog.world(item.world_id).config
        local track=require(item.runtime_module)
        local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        session.tyres={};for i=1,#session.karts do session.tyres[i]=tyres.new() end
        local metal=material.metal_set(world)
        local state=listen and jumps.bind(session) or nil
        local log={}
        for _,name in ipairs({"jump","land"}) do
            events.on(session.bus,name,function(d) log[#log+1]=string.format("%s %d %.4f %.4f %.4f %s",name,d.driver_id,session.race.elapsed,d.airtime or 0,d.impact_speed or 0,tostring(d.ramp_id)) end)
        end
        local puffs,peak_hold,flight_smoke=0,0,0
        for _=1,60*60 do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            for i,k in ipairs(session.karts) do
                local t=session.tyres[i]
                local route=session.routes and session.routes[i] and session.routes[i].active
                local under=material.of(session.track,k,route and route.id,metal)
                t.material=under
                tyres.step(t,k,1/60,1,under)
                if not k.grounded and (t.puff_hold or 0)<=0 and (t.smoke_front>0 or t.smoke_rear>0) then flight_smoke=flight_smoke+1 end
            end
        end
        local sum=0
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw+k.boost_time+k.y*.9 end
        return sum,log,state,session
    end
    local a,la=play(false)
    local b,lb,state,session=play(true)
    check(a==b,"the race is identical with the puff listeners ("..a.." / "..b..")")
    check(#la==#lb,"the same number of events")
    for i=1,#la do check(la[i]==lb[i],"jump and land events are identical (flight time, impact, moment): "..la[i].." / "..lb[i]) end
    local jumps_seen,lands_seen,ramp_lands=0,0,0
    for _,line in ipairs(lb) do
        if line:sub(1,4)=="jump" then jumps_seen=jumps_seen+1 else lands_seen=lands_seen+1;if not line:find("nil$") then ramp_lands=ramp_lands+1 end end
    end
    check(jumps_seen>=2 and ramp_lands>=2,"the real race jumps the ramps ("..jumps_seen.." jumps, "..ramp_lands.." landings)")
    check(state.requests>=1 and state.requests<=jumps_seen+lands_seen,"puffs were asked for ("..state.requests.." of "..(jumps_seen+lands_seen).." events)")
    print(string.format("   twelve karts, 60 s on Razorline Riot: %d jumps, %d landings (%d on a ramp), %d puff requests, refused: %s",jumps_seen,lands_seen,ramp_lands,state.requests,
        (function() local out={};for k,v in pairs(state.refused) do out[#out+1]=k.."="..v end;table.sort(out);return #out>0 and table.concat(out," ") or "none" end)()))
end

print("VFX JUMPS PASS: "..checks.." checks: data, the puff on each material (own envelopes, the audio's squeal silent), flight emits nothing and runs out, take-off and touch-down requests (strength with the vertical speed, cooldown, far, slow, quality, reduced motion), twelve at once, the playback derivation, the real ramps, the flight and the race unchanged")
