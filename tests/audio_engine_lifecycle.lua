-- S4-11: the player's engine loops. Real audio service and voice registry, counting stand-ins for the native sound/go calls.
-- What this proves (the S4-11 acceptance criteria that a Lua test can prove):
--   * every layer's loop is STARTED ONCE and then only its gain/pitch move: idle, acceleration, deceleration, air, boost, pause, resume - no start per frame, no second loop;
--   * a restart (the race bank is attached again) ends the old loops and starts exactly one new pair; every loop that started ends exactly once (the lifecycle counters);
--   * a voice that vanishes is restarted once, a start that is refused is retried at a calm rate, never once per frame; no registered sound can evict the engine (it has the top priority);
--   * co-op: two engines, four loops, no doubles;
--   * the three formerly sudden things (air factor, boost pitch, intro rev release) now move in small steps, and the steady values are the old ones; the layers leave no gap.
-- Needs the real lap harness for a real session (SKIP_REAL_LAP=true skips the whole file's session part and keeps the pure checks).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
local DT=1/60

local plays,stops,writes,controls={n=0,by_url={}},{n=0},{gain=0,speed=0,pan=0},{}
hash=function(s) return s end
sound={set_group_gain=function() end,play=function(url,options,callback)
    plays.n=plays.n+1;plays.by_url[url]=(plays.by_url[url] or 0)+1;controls[url]={options=options,callback=callback};return plays.n
end,stop=function() stops.n=stops.n+1 end,pause=function() end}
go={set=function(url,key,value) writes[key]=(writes[key] or 0)+1;controls[url]=controls[url] or {};controls[url][key]=value end}
local audio=require "game.core.audio.service"
local voices=audio.voices
local engine=require "game.core.audio.engine"
local profile=require("game.content.audio.engines").standard
local registry=require "game.content.audio.sounds"

-- 0. the registry makes the engine un-evictable ----------------------------------------------------------------------------------------------------------------------------
do
    local engine_priority=registry.engine_low.priority
    local highest_other=0
    for id,def in pairs(registry) do if id~="engine_low" and id~="engine_high" and def.priority>highest_other then highest_other=def.priority end end
    local registered=0;for _ in pairs(registry) do registered=registered+1 end
    check(engine_priority==registry.engine_high.priority and engine_priority>=highest_other,"no registered sound ("..registered..") has a higher priority than the engine layers ("..engine_priority..", the highest other is "..highest_other.."): a newcomer only evicts a STRICTLY lower priority, so none can evict the engine")
    check(registry.engine_low.loop and registry.engine_high.loop and registry.engine_low.max_voices>=2,"both layers are loops and allow the two co-op engines")
    check(#engine.LAYERS==2 and engine.LAYERS[1].sound=="engine_low" and engine.LAYERS[2].sound=="engine_high","the layer table lists the existing assets (idle/low and high; medium is their overlap)")
end

-- 1. the pure pieces (no session): steps, steady values, no gap ------------------------------------------------------------------------------------------------------------
local function state() return {id=1,profile=profile,speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},frame=0} end
local ground={speed=0,throttle=0,boost_time=0,grounded=true}
local function settle(s,kart,maximum,frames) for _=1,frames or 600 do engine.parameters(s,kart,maximum or 25,DT) end return s end
do
    -- the air factor: a flip used to move both layers by up to 0.19 in ONE frame; now by at most 0.06 per frame, and the end values are the old 0.8 x
    local s=settle(state(),{speed=22,throttle=1,boost_time=0,grounded=true})
    local low,high=s.low,s.high
    local worst=0
    for _=1,120 do
        local before_low,before_high=s.low,s.high
        engine.parameters(s,{speed=22,throttle=1,boost_time=0,grounded=false},25,DT)
        worst=math.max(worst,math.abs(s.low-before_low),math.abs(s.high-before_high))
    end
    check(worst<=.06,string.format("lift-off: no layer moves by more than 0.06 in one frame (worst %.4f; it was one jump of about 0.19)",worst))
    check(near(s.low,low*.8,1e-6) and near(s.high,high*.8,1e-6),"in the air both layers settle at 0.8 x the ground value, as before")
    worst=0
    for _=1,120 do
        local before_low,before_high=s.low,s.high
        engine.parameters(s,{speed=22,throttle=1,boost_time=0,grounded=true},25,DT)
        worst=math.max(worst,math.abs(s.low-before_low),math.abs(s.high-before_high))
    end
    check(worst<=.06 and near(s.low,low,1e-6) and near(s.high,high,1e-6),string.format("touch-down: the same gentle step back to the ground value (worst %.4f)",worst))
    -- boost: the pitch used to jump by 0.12 x boost_pitch in one frame
    local b=settle(state(),{speed=22,throttle=1,boost_time=0,grounded=true})
    local pitch=b.pitch;worst=0
    for _=1,120 do
        local before=b.pitch
        engine.parameters(b,{speed=22,throttle=1,boost_time=1,grounded=true},25,DT)
        worst=math.max(worst,math.abs(b.pitch-before))
    end
    check(worst<=.04 and near(b.pitch-pitch,.12*profile.boost_pitch,1e-6),string.format("boost: the pitch rises by 0.12 x boost_pitch in steps of at most 0.04 per frame (worst %.4f; it was one jump of 0.12)",worst))
    worst=0
    for _=1,120 do
        local before=b.pitch
        engine.parameters(b,{speed=22,throttle=1,boost_time=0,grounded=true},25,DT)
        worst=math.max(worst,math.abs(b.pitch-before))
    end
    check(worst<=.04 and near(b.pitch,pitch,1e-6),string.format("and falls back the same way (worst %.4f)",worst))
    -- a state that starts in the air or in a boost starts there: no invented ramp from the ground
    local air=state();engine.parameters(air,{speed=10,throttle=1,boost_time=1,grounded=false},25,DT)
    check(air.air==.8 and near(air.boost,.12*profile.boost_pitch,1e-12),"the first frame snaps to the real situation")
end

-- 2. a real session -------------------------------------------------------------------------------------------------------------------------------------------------------
local runtime,harness,session
if not SKIP_REAL_LAP then
    runtime=require 'game.main.runtime';harness=require 'tests.lap_harness'
    local world=require 'game.worlds.metal.world';local track=require 'game.worlds.metal.track'
    harness.run{world=world,track=track,laps=1,max_time=2,on_tick=function(s,_k,tick) if not session and tick>=5 then session=s end end}
    check(session and session.entries and #session.karts>=3,"a real session with opponents")
end

local function active_ids(id) local n=0;for _,h in pairs(voices.active) do if h.id==id then n=n+1 end end return n end
local function layer_plays() local n=0;for url,c in pairs(plays.by_url) do if url:find("engine_low",1,true) or url:find("engine_high",1,true) then n=n+c end end return n end
local function active_loops() local n=0;for _,h in pairs(voices.active) do if h.loop then n=n+1 end end return n end
local function pair_count(e) return (e.low_handle and voices.active[e.low_handle.serial]==e.low_handle and 1 or 0)+(e.high_handle and voices.active[e.high_handle.serial]==e.high_handle and 1 or 0) end

if session then
    local k=session.karts[1]
    local calls,refuse=0,false
    local real_start=audio.start_loop
    audio.start_loop=function(id,...) if id:find("engine_opponent",1,true) then return real_start(id,...) end calls=calls+1;if refuse then return nil end return real_start(id,...) end
    local e
    local function drive(frames,speed,throttle,mutate)
        for i=1,frames do
            k.speed=speed(i);k.throttle=throttle(i);k.boost_time=0;k.grounded=true
            if mutate then mutate(i) end
            engine.step(e,session,DT)
        end
    end
    audio.attach("race","main:/main#")
    local base_started,base_ended=voices.loop_started,voices.loop_ended
    e=engine.new(session,1)
    session.intro=nil
    -- idle ---------------------------------------------------------------------------------------------------------------------------------------------------------------
    drive(600,function() return 0 end,function() return 0 end)
    check(layer_plays()==2 and e.starts==2 and e.lost==0 and e.failed==0,"idle: exactly one start per layer ("..layer_plays().." native plays of the two layers)")
    check(active_ids("engine_low")==1 and active_ids("engine_high")==1,"one loop of each layer, no doubles")
    check(e.low_handle~=e.high_handle and e.low_handle.url~=e.high_handle.url,"the two layers are two different components")
    local idle_low=e.low_handle
    -- acceleration, full speed, deceleration, with the sudden things in between ----------------------------------------------------------------------------------------------
    drive(600,function(i) return 25*i/600 end,function() return 1 end)
    check(e.high>.5 and e.pitch>1.5,"acceleration: the high layer takes over and the pitch rises")
    drive(300,function() return 25 end,function() return 1 end,function(i) k.grounded=(i%40)>=10;k.boost_time=(i%90)<30 and 1 or 0 end)
    drive(600,function(i) return 25*(1-i/600) end,function() return 0 end)
    check(e.low>.2 and e.high<.4,"deceleration: back to the low layer")
    check(layer_plays()==2 and e.starts==2 and e.low_handle==idle_low,"through acceleration, boost, air and deceleration the same two voices play: still "..layer_plays().." native plays")
    check(calls==2,"start_loop was called twice for the layers in "..(600+600+300+600).." frames (once per layer), not once per frame")
    check(voices.loop_ended==base_ended and voices.loop_started-base_started==active_loops(),"counters: every started loop is still playing, none ended ("..(voices.loop_started-base_started).." started incl. opponents)")
    -- pause and resume --------------------------------------------------------------------------------------------------------------------------------------------------
    audio.pause_bank("race",true)
    local gain_before=e.low_handle.gain
    audio.pause_bank("race",false)
    drive(120,function() return 12 end,function() return .5 end)
    check(layer_plays()==2 and e.starts==2 and e.lost==0 and active_ids("engine_low")==1,"pause and resume: the same voices continue (no restart, no double)")
    -- a pause during which the caller keeps stepping (it must not): the voices stay, nothing starts
    audio.pause_bank("race",true)
    drive(30,function() return 12 end,function() return .5 end)
    audio.pause_bank("race",false)
    check(layer_plays()==2 and e.starts==2 and e.failed==0,"stepping a paused bank starts nothing")
    -- a voice that vanishes is restarted ONCE ----------------------------------------------------------------------------------------------------------------------------------
    audio.stop_loop(e.low_handle)
    check(pair_count(e)==1,"the low layer's voice is gone")
    drive(300,function() return 12 end,function() return .5 end)
    check(e.lost==1 and e.starts==3 and layer_plays()==3 and pair_count(e)==2 and active_ids("engine_low")==1,"a vanished voice is restarted once ("..layer_plays().." layer plays, lost "..e.lost..")")
    -- a refused start is retried calmly, not every frame ----------------------------------------------------------------------------------------------------------------------
    audio.stop_loop(e.high_handle)
    refuse=true
    local before=calls
    drive(60,function() return 12 end,function() return .5 end)
    local attempts=calls-before
    check(attempts>=1 and attempts<=5 and e.failed==attempts,"a refused start is retried about 4 times a second, not 60 ("..attempts.." attempts in one second)")
    refuse=false
    drive(60,function() return 12 end,function() return .5 end)
    check(pair_count(e)==2 and e.starts==4,"when the limit allows it again the layer comes back ("..e.starts.." starts)")
    -- flooding the registry with other sounds never takes the engine -------------------------------------------------------------------------------------------------------------
    local flood=0
    for round=1,40 do
        for id,def in pairs(registry) do
            if not def.loop and def.bank=="race" then flood=flood+1;audio.play_sfx(id,{owner=round..id}) end
        end
        audio.update(.01)
        engine.step(e,session,DT)
    end
    check(flood>200 and pair_count(e)==2 and e.lost==2 and e.starts==4,"after "..flood.." other sounds were requested both engine layers still play and none was restarted (lost "..e.lost..", starts "..e.starts..")")
    -- restart: attach the race bank again ----------------------------------------------------------------------------------------------------------------------------------------
    audio.attach("race","main:/main#")
    check(voices.count()==0 and voices.loop_started-voices.loop_ended==0,"restart: attaching the race bank ends every loop (started "..voices.loop_started..", ended "..voices.loop_ended..")")
    local plays_before=layer_plays()
    local e2=engine.new(session,1)
    for _=1,300 do k.speed,k.throttle,k.boost_time,k.grounded=10,1,0,true;engine.step(e2,session,DT) end
    check(layer_plays()==plays_before+2 and e2.starts==2 and pair_count(e2)==2 and active_ids("engine_low")==1 and active_ids("engine_high")==1,"restart: exactly one new pair starts ("..(layer_plays()-plays_before).." layer plays)")
    check(voices.loop_started-voices.loop_ended==active_loops(),"every loop that started has ended exactly once except the ones that still play ("..active_loops()..")")
    audio.start_loop=real_start

    -- co-op: two engines ---------------------------------------------------------------------------------------------------------------------------------------------------------
    audio.attach("race","main:/main#")
    local coop=runtime.new(require('game.core.overlay').apply(require('game.content.catalog').world(require('game.content.catalog').tracks[1].world_id).config,require('game.content.catalog').tracks[1].overlay),
        require('game.content.catalog').tracks[1].runtime,harness.environment(require('game.content.catalog').tracks[1].runtime),{mode='coop',difficulty='headliner'})
    local p1,p2=engine.new(coop,1),engine.new(coop,2)
    local before_plays=layer_plays()
    for _=1,300 do
        for i=1,2 do local kk=coop.karts[i];kk.speed,kk.throttle,kk.boost_time,kk.grounded=8+i*4,1,0,true end
        engine.step(p1,coop,DT);engine.step(p2,coop,DT)
    end
    check(layer_plays()-before_plays==4 and p1.starts==2 and p2.starts==2 and p1.lost==0 and p2.lost==0,"co-op: each human engine starts its own two loops once ("..(layer_plays()-before_plays).." layer plays)")
    check(active_ids("engine_low")==2 and active_ids("engine_high")==2 and p1.low_handle~=p2.low_handle and p1.low_handle.url~=p2.low_handle.url,"co-op: four layer loops, two of each, on different components")
    audio.detach("race")
    check(voices.count()==0,"detach ends everything")

    -- the intro rev: released softly, equal to the old override while it lasts ----------------------------------------------------------------------------------------------------
    audio.attach("race","main:/main#")
    local intro_session=session
    local pe=engine.new(intro_session,1)       -- the player's own profile (since S4-12 the kart names standard, light or heavy)
    intro_session.intro={rev=1,finished=false}
    k.speed,k.throttle,k.boost_time,k.grounded=0,0,0,true
    for _=1,30 do engine.step(pe,intro_session,DT) end
    check(near(pe.pitch,pe.profile.base_pitch+.42,1e-9) and near(pe.low,.28+.28,1e-9) and near(pe.high,.25,1e-9),"while the intro revs the values are the old override (pitch "..string.format("%.3f",pe.pitch)..", low "..string.format("%.3f",pe.low)..", high "..string.format("%.3f",pe.high)..")")
    intro_session.intro={rev=0,finished=true}
    local worst_p,worst_l,worst_h=0,0,0
    local prev={pitch=pe.pitch,low=pe.low,high=pe.high}
    local frames=0
    while pe.rev>0 and frames<600 do
        engine.step(pe,intro_session,DT);frames=frames+1
        worst_p=math.max(worst_p,math.abs(pe.pitch-prev.pitch));worst_l=math.max(worst_l,math.abs(pe.low-prev.low));worst_h=math.max(worst_h,math.abs(pe.high-prev.high))
        prev={pitch=pe.pitch,low=pe.low,high=pe.high}
    end
    check(pe.rev==0 and frames>30 and frames<120,"the rev is fully released after "..frames.." frames (about "..string.format("%.2f",frames/60).." s)")
    check(worst_p<=.04 and worst_l<=.03 and worst_h<=.03,string.format("the release moves pitch by at most %.3f, low by %.3f, high by %.3f per frame (it was one jump of 0.42 / 0.28 / 0.25)",worst_p,worst_l,worst_h))
    check(near(pe.pitch,pe.profile.base_pitch,1e-9) and near(pe.low,.28,1e-9) and pe.high==0,"and it ends on the idle values")
    intro_session.intro=nil
    audio.detach("race")
end

-- 3. no gap between the layers anywhere ------------------------------------------------------------------------------------------------------------------------------------
do
    local lowest,at=math.huge
    for s=0,24 do
        for t=0,10 do
            local m=state()
            for _=1,2 do engine.parameters(m,{speed=1.2*25*s/24,throttle=t/10,boost_time=0,grounded=true},25,1000) end
            local power=m.low^2+m.high^2
            if power<lowest then lowest=power;at=string.format("speed %.2f, throttle %.1f",s/24*1.2,t/10) end
        end
    end
    check(lowest>=.07,string.format("on the whole speed x throttle grid the combined layer power never falls below %.3f (%.1f dB re 0.28 idle) at %s: no gap while driving",lowest,10*math.log(lowest/.0784)/math.log(10),at))
end

print("AUDIO ENGINE LIFECYCLE PASS: "..checks.." checks"..(SKIP_REAL_LAP and " (no real session)" or " incl. the real-session lifecycle (idle, acceleration, deceleration, boost, air, pause, resume, vanished voice, refused start, flood, restart, co-op, intro release)"))
