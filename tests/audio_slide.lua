-- S4-17: the drift loop follows how hard the tyres slide (game/core/audio/slide.lua, wired in feedback.lua and weather.lua). What is tested:
--   1. the pure rules: the numbers are the tyre smoke's own, nothing on a straight, the level follows slide, tier and speed, a flickering button is one drift, a drift swells in and dies away;
--   2. the REAL emitter with the REAL voice service: drift on and off, straight driving, a long drift, the boost tiers, a flicker, a jump in the middle of a drift, wet and snow, co-op;
--   3. the tyre audio (squeal and chirp of the Sprint-3 tyre state): pulses of braking and a hand-brake drift start no voice twice;
--   4. the weather: the wet hiss and the snow swish grow with the slide, not with the button;
--   5. real AI laps on all five tracks: the loop starts once per drift (flickers merged), the level follows the real slide, no step above 0.1 per tick, silent outside a drift;
--      and the simulation is not touched (the same twelve-kart race with and without the audio).
-- SKIP_REAL_LAP=true skips part 5 (the second interpreter lane); a table prints with SLIDE_TRACE=true; SLIDE_DUMP=<file> writes the per-frame series of the Iron Chorus lap (the input of drift_reference.py).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local started=0
sound={set_group_gain=function() end,pause=function() end,play=function() started=started+1;return started end,stop=function() end,set_gain=function() end,set_pan=function() end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60

local audio=require "game.core.audio.service"
local voices=audio.voices
local slide=require "game.core.audio.slide"
local feedback=require "game.core.audio.feedback"
local engine_audio=require "game.core.audio.engine"
local weather_audio=require "game.core.audio.weather"
local tyre_audio=require "game.core.audio.tyres"
local racer_tyres=require "game.core.racers.tyres"
local material=require "game.core.track.material"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"
local gameplay=require "game.core.weather.gameplay"
local lines=require "game.core.weather.lines"
local events=require "game.core.audio.events"
local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local TRACE=SLIDE_TRACE

-- 1. the pure rules ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
check(slide.FROM==racer_tyres.DRIFT_SLIP_FROM and slide.FULL==racer_tyres.DRIFT_SLIP_FULL and slide.FLOOR==racer_tyres.DRIFT_FLOOR and slide.TIER==racer_tyres.DRIFT_TIER,"the sound and the smoke share the slide numbers")
check(slide.slide_of({speed=20,vx=0,vz=20,yaw=0})==0,"driving straight: no slide")
check(near(slide.slide_of({speed=20,vx=2,vz=20,yaw=0}),.1,1e-9),"2 m/s across the nose at 20 m/s is a slide of 0.1")
check(slide.slide_of({speed=2,vx=2,vz=2,yaw=0})==0 and slide.slide_of({speed=20})==0 and slide.slide_of({speed=20,vx="x",vz=1,yaw=0})==0,"a crawl, a kart without velocity, a bad value: no slide")
-- the intensity grows with the slide, the tier and the speed
local last=-1
for slip=0,.12,.01 do local v=slide.intensity(slip,3,25);check(v>=last-1e-12,"the level never falls as the slide grows");last=v end
check(near(slide.intensity(0,3,25),slide.FLOOR,1e-9) and near(slide.intensity(.08,3,25),1,1e-9) and near(slide.intensity(.3,3,25),1,1e-9),"from the floor at no slide to full at 0.08 and above")
check(slide.intensity(.05,0,25)<slide.intensity(.05,1,25) and slide.intensity(.05,1,25)<slide.intensity(.05,2,25) and slide.intensity(.05,2,25)<=slide.intensity(.05,3,25),"the boost tiers stage the level")
check(slide.intensity(.1,3,2)==0 and slide.intensity(.1,3,3)==0 and slide.intensity(.1,3,9)>0 and slide.intensity(.1,3,9)<slide.intensity(.1,3,15) and near(slide.intensity(.1,3,15),slide.intensity(.1,3,40)),"nothing below a crawl, the full level from 15 m/s")
check(slide.intensity(.1,7,25)==slide.intensity(.1,3,25),"an unknown tier counts as the highest")
-- a kart that does not drift: silent for ever
local s=slide.new()
local kart={speed=30,vx=0,vz=30,yaw=0,grounded=true,drifting=false,drift_tier=0}
for _=1,600 do slide.step(s,DT,kart,true) end
check(s.level==0 and not s.active and s.drifts==0 and not slide.keep(s,false) and not slide.keep(s,true)," straight driving: no level, no drift, no loop")
-- a drift: swells in, settles on its intensity, dies away
kart.drifting,kart.drift_tier,kart.vx=true,2,3
local want=slide.intensity(slide.slide_of(kart),2,30)
local peak_step,prev=0,0
for i=1,600 do local v=slide.step(s,DT,kart,true);if i==1 then check(s.started and s.active,"the first step of a drift is a start") else check(not s.started,"and only the first") end
    peak_step=math.max(peak_step,math.abs(v-prev));prev=v end
check(near(s.level,want,1e-6) and s.drifts==1,"the level settles on the intensity of the slide ("..s.level.." / "..want..")")
check(peak_step<=.14*want+1e-9,"it swells: no frame moves it by more than 13 % of its target ("..peak_step..")")
kart.drifting,kart.drift_tier=false,0
local ended=0
for _=1,600 do slide.step(s,DT,kart,true);if s.ended then ended=ended+1 end end
check(ended==1 and s.level<slide.SILENT and not s.active,"released: it ends once and the level is gone")
check(not slide.keep(s,true),"and a loop that is running is stopped after the linger")
-- a flicker of the button is the same drift
s=slide.new();kart.drifting,kart.drift_tier=true,3
for _=1,120 do slide.step(s,DT,kart,true) end
local before=s.level
kart.drifting=false
local low=before
for _=1,6 do slide.step(s,DT,kart,true);low=math.min(low,s.level);check(not s.ended,"no end inside the hold") end       -- .1 s
kart.drifting=true
slide.step(s,DT,kart,true)
check(s.resumed and not s.started and s.drifts==2 and s.resumes==1,"a drift that comes back inside the hold is a resume, not a start")
for _=1,120 do slide.step(s,DT,kart,true) end
check(low>=.8*before,"the level dips by less than a fifth through a gap of 0.1 s ("..low.." of "..before..")")
check(near(s.level,before,1e-3),"and is back")
-- a gap longer than the hold ends the drift; the next one is a new one
kart.drifting=false
local ends=0
for _=1,60 do slide.step(s,DT,kart,true);if s.ended then ends=ends+1 end end
kart.drifting=true;slide.step(s,DT,kart,true)
check(ends==1 and s.started and not s.resumed,"after the hold the drift has ended, the next is a start")
-- the air, a finished race and the countdown take everything away at once
kart.grounded=false;slide.step(s,DT,kart,true)
check(s.target==0 and s.hold==0,"in the air the target is nothing at once")
kart.grounded=true;kart.drifting=true;for _=1,60 do slide.step(s,DT,kart,true) end
slide.step(s,DT,kart,false)
check(s.target==0 and s.hold==0,"a race that is not running takes it away at once")
-- a stopped loop does not start without a drift: keep
s=slide.new()
check(not slide.keep(s,false),"silent and not running: not started")
s.level=.5;check(slide.keep(s,false) and slide.keep(s,true),"audible: kept")
s.level=0;s.idle=slide.LINGER-.01;check(slide.keep(s,true) and not slide.keep(s,false),"silent but just now: a running loop lingers, a stopped one stays stopped")
s.idle=slide.LINGER;check(not slide.keep(s,true),"silent for LINGER: stopped")

-- 2. the real emitter ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local TRACKS={}
for _,id in ipairs(IDS) do
    local item=catalog.track(id)
    TRACKS[id]={id=id,item=item,track=require(item.runtime_module),world=overlay.apply(catalog.world(item.world_id).config,item.overlay)}
end
local T=TRACKS.iron_chorus
-- one scenario: the real feedback emitter on the real voice service; `drive(k,time)` sets what the kart does at `time`; returns what the voice did
local function play(seconds,drive,wx,t)
    t=t or T
    audio.attach("race","main:/main#")
    local session=runtime.new(t.world,t.track,harness.environment(t.track))
    session.race.phase="racing";session.race.elapsed=10
    local k=session.karts[1]
    k.speed=30;k.grounded=true;k.boost_time=0;k.drifting=false;k.airtime=0;k.vx,k.vz,k.yaw=0,30,0;k.surface="road";k.drift_tier=0
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local starts,handles,real_start,real_gain,real_stop={}, {},audio.start_loop,audio.set_loop_gain,audio.stop_loop
    local stops0=voices.loop_ended
    local log={gain={},pitch={},level={},drift={}}
    local live
    audio.start_loop=function(id,owner) local before=voices.loop_started;local h=real_start(id,owner);if h then handles[h]=id end;if voices.loop_started>before then starts[id]=(starts[id] or 0)+1 end;return h end
    audio.set_loop_gain=function(h,g,...) if handles[h]=="drift_loop" then log.last_gain=g;live=g end;return real_gain(h,g,...) end
    local real_pitch=audio.set_loop_pitch
    audio.set_loop_pitch=function(h,p,...) if handles[h]=="drift_loop" then log.last_pitch=p end;return real_pitch(h,p,...) end
    local stopped_at
    audio.stop_loop=function(h,...) if handles[h]=="drift_loop" then log.stop_level=log.last_gain;log.stops=(log.stops or 0)+1 end;return real_stop(h,...) end
    local out={starts=starts,gains={},pitches={},levels={},biggest=0,first_gain=nil,state=state,session=session,log=log}
    local prev
    for tick=1,math.floor(seconds*60) do
        local time=tick*DT
        session.race.elapsed=10+time
        drive(k,time,session)
        live=nil
        feedback.step(state,session,DT,wx)
        local g=live or 0
        if live and out.first_gain==nil then out.first_gain=live end
        out.gains[tick]=g;out.pitches[tick]=log.last_pitch;out.levels[tick]=state.slide.level
        if prev then local d=math.abs(g-prev);if d>out.biggest then out.biggest=d end end
        prev=g
    end
    audio.start_loop,audio.set_loop_gain,audio.stop_loop,audio.set_loop_pitch=real_start,real_gain,real_stop,real_pitch
    out.stops=voices.loop_ended-stops0
    audio.detach("race")
    return out
end
local function starts_of(out) return out.starts.drift_loop or 0 end
local function sliding(k,share) k.vx=k.speed*share;k.vz=k.speed*math.sqrt(1-share*share) end
local function straight(k) k.vx,k.vz=0,k.speed end
-- straight driving: not a sound
local run=play(20,function(k) straight(k) end)
check(starts_of(run)==0 and run.stops==0 and run.biggest==0,"straight driving: the drift loop never starts")
-- a drift that slides, on and off
run=play(14,function(k,time) if time>3 and time<9 then k.drifting=true;k.drift_tier=time>5 and 1 or 0;sliding(k,.1) else k.drifting=false;k.drift_tier=0;straight(k) end end)
check(starts_of(run)==1 and run.stops==1,"a drift: one start, one stop ("..starts_of(run).."/"..run.stops..")")
check(run.first_gain<.12,"it starts from nothing, not at 0.4 ("..tostring(run.first_gain)..")")
check((run.log.stop_level or 1)<=.01,"it is stopped only once it has died away ("..tostring(run.log.stop_level)..")")
check(run.biggest<=.1,"no frame moves the level by more than 0.1 ("..run.biggest..")")
local peak=0;for _,g in ipairs(run.gains) do peak=math.max(peak,g) end
check(peak>.3 and peak<=.7+1e-9,"a hard slide on the road reaches the old top level and not more ("..peak..")")
check(run.gains[math.floor(2.5*60)]==0 and run.gains[math.floor(12.5*60)]==0,"silent before and after")
-- proportional: a harder slide is louder, the same drift with no slide is a veil
local function steady(share,tier,speed)
    local out=play(8,function(k,time) k.speed=speed or 30;k.drifting=true;k.drift_tier=tier or 3;sliding(k,share) end)
    return out.gains[#out.gains],out
end
local g0,g1,g2,g3=steady(0),steady(.03),steady(.06),steady(.12)
check(g0<g1 and g1<g2 and g2<g3,"proportional: the harder the slide the louder ("..string.format("%.3f %.3f %.3f %.3f",g0,g1,g2,g3)..")")
check(g0<.6*g3 and g0>0,"a drift without a slide is a veil, not the full loop ("..g0.." of "..g3..")")
local t0,t1,t2,t3=steady(.08,0),steady(.08,1),steady(.08,2),steady(.08,3)
check(t0<t1 and t1<t2 and t2<t3,"the boost tiers stage it ("..string.format("%.3f %.3f %.3f %.3f",t0,t1,t2,t3)..")")
local slow=steady(.1,3,5)
check(slow<g3*.6,"a drift at a crawl is quiet ("..slow..")")
-- a long drift: one voice, a steady level, tier steps that are smooth
run=play(30,function(k,time) k.drifting=true;k.drift_tier=time<6 and 0 or time<12 and 1 or time<18 and 2 or 3;sliding(k,.09) end)
check(starts_of(run)==1 and run.stops==0,"a long drift of 30 s: one voice, never restarted")
local lo,hi=1,0;for i=22*60,#run.gains do lo=math.min(lo,run.gains[i]);hi=math.max(hi,run.gains[i]) end
check(hi-lo<.005,"at a steady slide and tier the level does not move ("..lo.." .. "..hi..")")
check(run.biggest<=.05,"the tier steps are smooth: no frame above 0.05, where the old formula stepped by 0.1 ("..run.biggest..")")
check(run.gains[7*60]>run.gains[5*60] and run.gains[13*60]>run.gains[8*60] and run.gains[19*60]>run.gains[14*60],"each tier is a little louder than the one before")
check(run.pitches[25*60]>run.pitches[2*60+1] and run.pitches[25*60]<=1.18+1e-9,"the pitch rises with the level, to the old top pitch")
-- a flicker of the button: one voice
run=play(14,function(k,time)
    local on=(time>3 and time<6) or (time>6.1 and time<9)
    k.drifting=on;k.drift_tier=on and 2 or 0;if on then sliding(k,.1) else straight(k) end end)
check(starts_of(run)==1 and run.stops==1,"a gap of 0.1 s in a drift: one start and one stop in all ("..starts_of(run).."/"..run.stops..")")
local dip=1;for i=math.floor(5.8*60),math.floor(6.6*60) do dip=math.min(dip,run.gains[i]/run.gains[math.floor(5.5*60)]) end
check(dip>.7,"and the level dips by less than 30 % ("..dip..")")
-- a tap of the button (one in ten presses of the AI field is 0.1 s long, and nothing says humans do not tap): a soft blip that dies away, never a full drift loop and never a step
run=play(8,function(k,time) local on=time>2 and time<2.1;k.drifting=on;k.drift_tier=0;if on then sliding(k,.05) else straight(k) end end)
local tap_peak=0;for _,g in ipairs(run.gains) do tap_peak=math.max(tap_peak,g) end
check(tap_peak>0 and tap_peak<.2 and run.biggest<=.1 and starts_of(run)==1 and (run.log.stop_level or 1)<=.01,"a tap of 0.1 s: a quiet blip (peak "..string.format("%.3f",tap_peak).."), one voice, stopped only when silent")
-- a drift again soon after one has died away: the voice that is still lingering is used; after the linger it has been stopped and a new one starts
local function twice(gap) return play(14,function(k,time) local on=(time>2 and time<5) or (time>5+gap and time<8+gap);k.drifting=on;k.drift_tier=on and 2 or 0;if on then sliding(k,.1) else straight(k) end end) end
run=twice(1.15)
check(starts_of(run)==1 and run.stops==1,"a drift again 1.15 s after the last: the lingering voice is used ("..starts_of(run).."/"..run.stops..")")
run=twice(1.9)
check(starts_of(run)==2 and run.stops==2,"after 1.9 s it has been stopped and the next drift starts a voice ("..starts_of(run).."/"..run.stops..")")
-- the accents: a drift that resumes inside the hold does not play the start cue twice
do
    audio.attach("race","main:/main#")
    local session=runtime.new(T.world,T.track,harness.environment(T.track))
    session.race.phase="racing"
    local k=session.karts[1];k.speed=30;k.grounded=true;k.vx,k.vz,k.yaw=0,30,0
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local cues={}
    local real=audio.play_sfx
    audio.play_sfx=function(id,o) cues[id]=(cues[id] or 0)+1;return real(id,o) end
    local function frames(n,drifting) for _=1,n do k.drifting=drifting;if drifting then sliding(k,.1) else straight(k) end;feedback.step(state,session,DT) end end
    local function begin() events.emit(session.bus,"drift_start",{driver_id=1}) end
    frames(10,false);begin();frames(60,true)
    check((cues.drift_start or 0)==1,"a drift begins with its cue")
    frames(6,false);begin();frames(60,true)
    check((cues.drift_start or 0)==1,"a drift that comes back after 0.1 s does not cue again")
    frames(60,false);begin();frames(10,true)
    check((cues.drift_start or 0)==2,"after a real gap it does")
    audio.play_sfx=real
    audio.detach("race")
end
-- a jump in the middle of a drift: it fades, never a cut, and the landing is quiet again
run=play(10,function(k,time) k.drifting=time<3 or time>6;k.grounded=not (time>3 and time<6);if k.drifting then sliding(k,.1) else straight(k) end end)
check(run.biggest<=.1,"a jump in the middle of a drift: no step above 0.1 ("..run.biggest..")")
check((run.log.stop_level or 1)<=.01,"and the loop is stopped only when it is silent")
-- ground and weather
local function drift_peak(surface_class,wx,k_surface)
    local out=play(8,function(k) k.drifting=true;k.drift_tier=3;sliding(k,.1);if k_surface then k.surface=k_surface end end,wx)
    local p=0;for _,g in ipairs(out.gains) do p=math.max(p,g) end
    return p
end
local dry=drift_peak(nil,nil)
local wet=drift_peak(nil,{wet=.9,snow=0})
local snow=drift_peak(nil,{wet=0,snow=.9})
check(dry>0 and wet<dry and snow<dry and wet>=.35*dry-1e-9 and snow>=.35*dry-1e-9,"a wet or snowy road takes the scrub out of the drift loop, never all of it ("..string.format("%.3f %.3f %.3f",dry,wet,snow)..")")
check(near(wet/dry,1-.45*.9,.01) and near(snow/dry,1-.35*.9,.01),"by the same share for any section: "..string.format("%.3f %.3f",wet/dry,snow/dry))
check(drift_peak(nil,{wet=1,snow=1})>=.35*dry-1e-9,"the floor of the wet factor")
-- co-op: each human has their own model
do
    audio.attach("race","main:/main#")
    local session=runtime.new(T.world,T.track,harness.environment(T.track))
    session.race.phase="racing";session.race.elapsed=10
    local a,b=feedback.bind(session,1,{discovered={},remix={},routes={}}),feedback.bind(session,2,{discovered={},remix={},routes={}})
    for i=1,2 do local k=session.karts[i];k.speed=30;k.grounded=true;k.vx,k.vz,k.yaw=0,30,0;k.surface="road";k.drift_tier=0 end
    for _=1,120 do session.karts[1].drifting=true;sliding(session.karts[1],.1);feedback.step(a,session,DT);feedback.step(b,session,DT) end
    check(a.slide.level>.5 and b.slide.level==0 and a.loops.drift_loop and not b.loops.drift_loop,"co-op: the first driver drifts, the second is silent")
    audio.detach("race")
end

-- 3. the tyre audio: braking pulses and a hand-brake drift start no squeal twice ----------------------------------------------------------------------------------------------------------------
do
    audio.attach("race","main:/main#")
    local counts,real_start={}, audio.start_loop
    local chirps=0
    local real_sfx,real_world=audio.play_sfx,audio.play_world
    audio.start_loop=function(id,owner) local before=voices.loop_started;local h=real_start(id,owner);if voices.loop_started>before then counts[id]=(counts[id] or 0)+1 end;return h end
    audio.play_sfx=function(id,o) if id=="tyre_lockup" then chirps=chirps+1 end;return real_sfx(id,o) end
    local session={mode="solo",karts={{x=0,y=.28,z=0,yaw=0,vx=0,vz=26,speed=26,grounded=true,surface="road",brake=0,drifting=false,drift_tier=0}},tyres={racer_tyres.new()},
        race={phase="racing",paused=false,drivers={{finished=false}}}}
    local k=session.karts[1]
    local state=tyre_audio.new(session)
    local function frames(n,hook) for _=1,n do if hook then hook() end;racer_tyres.step(session.tyres[1],k,DT,1);tyre_audio.step(state,session,DT) end end
    -- braking in pulses the way the AI does (0.1 s on, 0.3 s off, six times): the squeal does not restart for each pulse, one chirp for the first lock
    for _=1,6 do frames(6,function() k.brake=1;k.speed=26 end);frames(18,function() k.brake=0;k.speed=26 end) end
    check((counts.tyre_skid or 0)<=2,"six pulses of braking: at most two squeal voices ("..tostring(counts.tyre_skid)..")")
    check(chirps<=6,"and at most one chirp per pulse ("..chirps..")")
    frames(240,function() k.brake=0 end)
    check(state.karts[1].handle==nil,"all quiet afterwards: the squeal is gone")
    -- a hand-brake drift: one squeal voice for the whole drift, none when it ends
    counts.tyre_skid=0
    frames(10,function() k.drifting=true;k.vx,k.vz,k.drift_tier=2.6,25.8,3 end)
    frames(300,function() k.drifting=true;k.vx,k.vz,k.drift_tier=2.6,25.8,3 end)
    check(counts.tyre_skid==1,"a hand-brake drift of 5 s: one squeal voice ("..counts.tyre_skid..")")
    frames(10,function() k.drifting=false;k.vx,k.vz,k.drift_tier=0,26,0 end)
    frames(240,function() k.drifting=false;k.vx,k.vz=0,26 end)
    check(state.karts[1].handle==nil,"and none after it")
    audio.start_loop,audio.play_sfx,audio.play_world=real_start,real_sfx,real_world
    audio.detach("race")
end

-- 3b. the REAL kart physics under a human-like hard brake (the lone AI laps never hold one): full throttle, then the brake. (A long drift needs a corner: the real AI laps below hold one of 19.8 s.) --
do
    local manager=require "game.core.race.manager"
    local function real_kart(track_id,controls_of,seconds)
        local tr=TRACKS[track_id]
        audio.attach("race","main:/main#")
        local session=runtime.new(tr.world,tr.track,harness.environment(tr.track),{difficulty="headliner",seed=731})
        for i=2,#session.race.drivers do session.race.drivers[i].finished=true;session.karts[i].x,session.karts[i].z=2000+i*20,2000 end
        manager.start(session.race)
        local tyres_of={racer_tyres.new()};session.tyres=tyres_of
        local tstate=tyre_audio.new(session)
        local fb=feedback.bind(session,1,{discovered={},remix={},routes={}})
        local k=session.karts[1]
        local starts,handles,real_start,real_gain,real_stop={}, {},audio.start_loop,audio.set_loop_gain,audio.stop_loop
        local chirps,real_sfx=0,audio.play_sfx
        local live,last_gain=0,nil
        audio.start_loop=function(sid,owner) local before=voices.loop_started;local h=real_start(sid,owner);if h then handles[h]=sid end;if voices.loop_started>before then starts[sid]=(starts[sid] or 0)+1 end;return h end
        audio.set_loop_gain=function(h,g,...) if handles[h]=="drift_loop" then live=g end;return real_gain(h,g,...) end
        audio.play_sfx=function(sid,o) if sid=="tyre_lockup" then chirps=chirps+1 end;return real_sfx(sid,o) end
        local n=0
        while session.race.phase~="racing" and n<1500 do runtime.step(session,{throttle=0,brake=0,steer=0,drift=false,jump=false},DT,false);n=n+1 end
        local t0=session.race.elapsed
        local out={biggest=0,squeal_peak=0,drift_peak=0,drifting_ticks=0,slide_max=0,level_peak=0,at={}}
        local prev=0
        for _=1,math.floor(seconds*60) do
            local el=session.race.elapsed-t0
            runtime.step(session,controls_of(el),DT,false)
            harness.clamp_walls(session.track,k,session);harness.clamp_corridor(session,k)
            racer_tyres.step(tyres_of[1],k,DT,1)
            live=0
            feedback.step(fb,session,DT)
            tyre_audio.step(tstate,session,DT)
            local d=math.abs(live-prev);if d>out.biggest then out.biggest=d end;prev=live
            if live>out.drift_peak then out.drift_peak=live end
            local sq=tstate.karts[1] and tstate.karts[1].skid or 0
            if sq>out.squeal_peak then out.squeal_peak=sq end
            if fb.slide.level>out.level_peak then out.level_peak=fb.slide.level end
            if k.drifting then out.drifting_ticks=out.drifting_ticks+1;out.slide_max=math.max(out.slide_max,slide.slide_of(k)) end
            out.at[math.floor(el)]={live=live,squeal=sq,loops=tyre_audio.count(tstate)}
        end
        out.starts=starts;out.chirps=chirps;out.fb=fb;out.tstate=tstate;out.tyre=tyres_of[1]
        audio.start_loop,audio.set_loop_gain,audio.stop_loop,audio.play_sfx=real_start,real_gain,real_stop,real_sfx
        audio.detach("race")
        return out
    end
    -- a hard brake from top speed: one chirp, a squeal that swells and dies with the speed, nothing left afterwards, no drift sound
    local brake=real_kart("razorline_riot",function(el) return {throttle=el<8 and 1 or 0,brake=(el>=8 and el<11) and 1 or 0,steer=0,drift=false,jump=false} end,16)
    check(brake.chirps==1,"a hard brake from top speed on the real physics: one chirp ("..brake.chirps..")")
    check(brake.squeal_peak>.7,"and the squeal swells ("..brake.squeal_peak..")")
    check((brake.starts.drift_loop or 0)==0 and brake.drift_peak==0,"braking is no drift: the drift loop never starts")
    check(brake.at[15].loops==0 and brake.at[15].squeal<.001,"a few seconds later nothing tyre-like is left ("..brake.at[15].loops.." loops, squeal "..brake.at[15].squeal..")")
    check(brake.at[3].loops==0 and brake.at[3].live==0,"and flat out nothing is heard from the tyres")
end

-- 4. the weather follows the slide ---------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local track={length=1000,width=12,points={},ai_path={}}
    for i=1,100 do track.points[i]={x=(i-1)*10,y=0,z=0,distance=(i-1)*10,width=12,length=10};track.ai_path[i]={lane=0} end
    local w={enabled=true,profile={ladder="rain"},road_wetness=.6,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=0,wet_cap=0,snow_cap=0,cloud_amount=.2,warm=0,gameplay=gameplay.new(),shelter=0}
    local z=lines.build(track,w,{});for _,sec in ipairs(z.sec) do sec.wet={.6,.6} end
    local k={x=100,y=.28,z=0,yaw=0,speed=26,grounded=true,surface="road",drifting=false,track_node=10,track_distance=90,track_lateral=0}
    local s={weather=w,surface=z,track=track,karts={k},bus=events.new()}
    local function hiss(level,button)
        k.drifting=button
        local st=weather_audio.new(s)
        for _=1,360 do weather_audio.step(st,s,DT,"road",level and {level=level} or nil) end
        return st.loops.tire.gain
    end
    local calm,half,full=hiss(0,false),hiss(.5,true),hiss(1,true)
    check(calm<half and half<full and near(full/calm,1.35,.02),"the wet hiss grows with the slide: "..string.format("%.3f %.3f %.3f",calm,half,full))
    check(near(hiss(nil,true)/calm,1.35,.02) and near(hiss(nil,false),calm,1e-6),"without the model (an old call) the button decides, as before")
    check(hiss(0,true)<hiss(1,true)*.8,"the button alone adds nothing when the tyres do not slide")
end

-- 5. real AI laps ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
if not SKIP_REAL_LAP then
    local total={drifts=0,starts=0,resumes=0}
    for _,id in ipairs(IDS) do
        local t=TRACKS[id]
        audio.attach("race","main:/main#")
        local starts,stops0,real_start,real_gain,real_stop,handles=0,voices.loop_ended,audio.start_loop,audio.set_loop_gain,audio.stop_loop,{}
        local live,biggest,prev,idle_loud,stop_level=nil,0,0,0,0
        audio.start_loop=function(sid,owner) local before=voices.loop_started;local h=real_start(sid,owner);if h then handles[h]=sid end;if sid=="drift_loop" and voices.loop_started>before then starts=starts+1 end;return h end
        audio.set_loop_gain=function(h,g,...) if handles[h]=="drift_loop" then live=g end;return real_gain(h,g,...) end
        local live_pitch=1
        local real_pitch=audio.set_loop_pitch
        audio.set_loop_pitch=function(h,p,...) if handles[h]=="drift_loop" then live_pitch=p end;return real_pitch(h,p,...) end
        audio.stop_loop=function(h,...) if handles[h]=="drift_loop" then stop_level=math.max(stop_level,live or 0) end;return real_stop(h,...) end
        local fb,ts,tt,en
        local dump=SLIDE_DUMP and id=="iron_chorus" and io.open(SLIDE_DUMP,"w")
        if dump then dump:write("t,drifting,speed,slide,tier,old_gain,old_pitch,new_gain,new_pitch,skid_gain,skid_pitch,eng_low,eng_high,eng_pitch\n") end
        local n,sx,sy,sxx,syy,sxy=0,0,0,0,0,0
        local drift_ticks,loud_outside=0,0
        local last_drift_t=-10
        local longest={len=0,starts_in=0}
        local cur_start,cur_starts
        -- the old behaviour of the same laps, from its own formula (feedback.lua before S4-17): the loop was on while the button was down, at (ground + 0.1 x tier), cut when it went up
        local old={prev=0,biggest=0,starts=0,stops=0,start_max=0,stop_max=0,on=false,sx=0,sy=0,sxx=0,syy=0,sxy=0,n=0}
        local result=harness.run{world=t.world,track=t.track,laps=1,max_time=330,on_tick=function(session,k,tick)
            if session.race.phase~="racing" then return end
            if not fb then fb=feedback.bind(session,1,{discovered={},remix={},routes={}});tt=tyre_audio.new(session);session.tyres={racer_tyres.new()};if dump then en=engine_audio.new(session) end end
            if en then engine_audio.step(en,session,DT) end
            racer_tyres.step(session.tyres[1],k,DT,1,material.of(t.track,k,nil,fb.metal))
            live=nil
            feedback.step(fb,session,DT)
            tyre_audio.step(tt,session,DT)
            local g=live or 0
            local d=math.abs(g-prev);if d>biggest then biggest=d end;prev=g
            local og=k.drifting and k.grounded and ((fb.surface=="metal" and .65 or (fb.surface=="offroad" or fb.surface=="kerb") and .25 or .4)+.1*(k.drift_tier or 0)) or 0
            if og>0 and not old.on then old.starts=old.starts+1;if og>old.start_max then old.start_max=og end end
            if og==0 and old.on then old.stops=old.stops+1;if old.prev>old.stop_max then old.stop_max=old.prev end end
            old.on=og>0;local od=math.abs(og-old.prev);if od>old.biggest then old.biggest=od end;old.prev=og
            if dump and session.race.elapsed<75 then
                local ks=tt.karts[1]
                dump:write(string.format("%.4f,%d,%.3f,%.4f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",session.race.elapsed,k.drifting and 1 or 0,k.speed,slide.slide_of(k),k.drift_tier or 0,og,1+.06*(k.drift_tier or 0),g,live_pitch,ks and ks.skid or 0,.82+.4*math.min(1,math.max(0,k.speed/28)),en and en.low or 0,en and en.high or 0,en and en.pitch or 1))
            end
            if k.drifting then local want=slide.intensity(slide.slide_of(k),k.drift_tier or 0,k.speed);old.n=old.n+1;old.sx=old.sx+want;old.sy=old.sy+og;old.sxx=old.sxx+want*want;old.syy=old.syy+og*og;old.sxy=old.sxy+want*og end
            local time=session.race.elapsed
            if k.drifting then
                if not cur_start then cur_start=time;cur_starts=starts end
                if time-cur_start>longest.len then longest.len=time-cur_start;longest.starts_in=starts-cur_starts end
                drift_ticks=drift_ticks+1;last_drift_t=time
                -- the level the model asks for at this very moment (the slide, the tier and the speed of the real kart) against the level the voice has: the voice follows it with its swell
                local want=slide.intensity(slide.slide_of(k),k.drift_tier or 0,k.speed)
                local lvl=fb.slide.level
                n=n+1;sx=sx+want;sy=sy+lvl;sxx=sxx+want*want;syy=syy+lvl*lvl;sxy=sxy+want*lvl
            else cur_start=nil;if time-last_drift_t>slide.HOLD+1.5 and g>.01 then loud_outside=loud_outside+1 end end      -- long after a drift: the loop must be silent
        end}
        audio.start_loop,audio.set_loop_gain,audio.stop_loop,audio.set_loop_pitch=real_start,real_gain,real_stop,real_pitch
        if dump then dump:close() end
        local sl=fb.slide
        local den=math.sqrt(math.max(1e-12,(n*sxx-sx*sx)*(n*syy-sy*sy)))
        local corr=n>1 and (n*sxy-sx*sy)/den or 0
        local oden=math.sqrt(math.max(1e-12,(old.n*old.sxx-old.sx*old.sx)*(old.n*old.syy-old.sy*old.sy)))
        local ocorr=old.n>1 and (old.n*old.sxy-old.sx*old.sy)/oden or 0
        if TRACE then
            print(string.format("%-17s NEW drifts %2d (resumed %d) voices started %2d, level against the intensity of the real slide %.2f, biggest step %.3f, loud outside a drift %d ticks, loop level at each stop <= %.3f",id,sl.drifts,sl.resumes,starts,corr,biggest,loud_outside,stop_level))
            print(string.format("%-17s OLD (formula of the switch) voices started %2d, level against the same intensity %.2f, biggest step %.3f, level at a start up to %.2f, cut from up to %.2f",id,old.starts,ocorr,old.biggest,old.start_max,old.stop_max))
        end
        check(result.finished,id..": the lap finished")
        if id=="razorline_riot" then check(longest.len>10 and longest.starts_in<=1,id..string.format(": a real drift of %.1f s is one voice (%d started inside it)",longest.len,longest.starts_in)) end
        if TRACE then print(string.format("%-17s longest drift %.1f s, voices started inside it %d",id,longest.len,longest.starts_in)) end
        -- a voice per drift at the most: a drift that begins while the voice of the one before is still dying away or lingering (about 1.5 s) uses it, a flicker is no start at all
        check(starts<=sl.drifts-sl.resumes and (sl.drifts==0 or starts>=1),id..": at most one voice per drift, a flicker is no start ("..starts.." starts for "..sl.drifts.." drifts and "..sl.resumes.." resumes)")
        check(biggest<=.1,id..": no frame moves the drift level by more than 0.1 ("..biggest..")")
        check(loud_outside==0,id..": silent outside a drift")
        check(stop_level<=.011,id..": every stop is of a silent loop ("..stop_level..")")
        if sl.drifts>0 then check(biggest<old.biggest and starts<old.starts+1 and corr>ocorr,id..": against the old switch: smaller steps, no more voices, a level that follows the slide better") end
        if sl.drifts>0 then check(corr>.85,id..": the level follows the intensity of the real slide (correlation "..string.format("%.2f",corr)..")") end
        total.drifts=total.drifts+sl.drifts;total.starts=total.starts+starts;total.resumes=total.resumes+sl.resumes
        audio.detach("race")
    end
    check(total.drifts>=20,"the five laps hold real drifts ("..total.drifts..")")
    -- the whole AI field (twelve drivers) on every track, 45 s of racing: the solo laps above never saw a wheel lock, and on two of the tracks the lone AI does not drift at all; the field does both,
    -- on all five tracks (measured over 100 s: 25 to 59 drift presses, 105 to 134 wheel locks; in the first 45 s 2 to 14 presses and 28 to 55 locks per track). The models of all twelve karts and the tyre audio of the first one run on it.
    local manager=require "game.core.race.manager"
    local field_total={presses=0,locks=0}
    for _,id in ipairs(IDS) do
        local tr=TRACKS[id]
        audio.attach("race","main:/main#")
        local session=runtime.new(tr.world,tr.track,harness.environment(tr.track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        local models,tyres_of,prev_level,biggest,presses,locks,was_hard={}, {}, {},0,0,0,{}
        for i=1,#session.karts do models[i]=slide.new();tyres_of[i]=racer_tyres.new();prev_level[i]=0 end
        session.tyres=tyres_of
        local tstate=tyre_audio.new(session)
        local chirp_times,opponent_times={},{}
        local real_sfx,real_world=audio.play_sfx,audio.play_world
        audio.play_sfx=function(sid,o) if sid=="tyre_lockup" then chirp_times[#chirp_times+1]=session.race.elapsed end;return real_sfx(sid,o) end
        audio.play_world=function(sid,o) if sid=="tyre_lockup" then chirp_times[#chirp_times+1]=session.race.elapsed;opponent_times[#opponent_times+1]=session.race.elapsed end;return real_world(sid,o) end
        local raced=0
        for _=1,75*60 do
            runtime.step(session,nil,DT,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if session.race.phase=="racing" then
                raced=raced+1
                for i,k in ipairs(session.karts) do
                    local was=models[i].pressed
                    slide.step(models[i],DT,k,not session.race.drivers[i].finished)
                    if models[i].pressed and not was then presses=presses+1 end
                    local d=math.abs(models[i].level-prev_level[i]);if d>biggest then biggest=d end;prev_level[i]=models[i].level
                    racer_tyres.step(tyres_of[i],k,DT,1)
                    if tyres_of[i].hard and not was_hard[i] and k.speed>7 then locks=locks+1 end
                    was_hard[i]=tyres_of[i].hard
                end
                tyre_audio.step(tstate,session,DT)
                if raced>=45*60 then break end
            end
        end
        audio.play_sfx,audio.play_world=real_sfx,real_world
        local function most_in_a_second(times,window) local most=0 for i=1,#times do local n=0 for j=i,#times do if times[j]-times[i]<window then n=n+1 end end if n>most then most=n end end return most end
        local burst,opponents_burst=most_in_a_second(chirp_times,1+1e-6),most_in_a_second(opponent_times,tyre_audio.CHIRP_WINDOW-1e-6)   -- the opponents in the budget's own window (tyres.lua drops a chirp once it is a window old)
        if TRACE then print(string.format("%-17s FIELD 45 s: %d drift presses, %d wheel locks, chirps heard %d (held back %d), most chirps in one second %d, biggest level step %.3f",id,presses,locks,tstate.chirps_heard,tstate.chirps_held,burst,biggest)) end
        if presses>=1 then field_total.tracks_with_drifts=(field_total.tracks_with_drifts or 0)+1 end      -- S5-05: one 45 s trace of one track holds only a handful of presses (Cathedral: 2), so the per-track floor of 1 is a coin toss; the aggregate below carries it
        -- Sprint 6 I01-T16: the budget holds back the opponents only; the own kart's chirp is never held back (game/core/audio/tyres.lua), and a kart that locks, lets go
        -- and locks again inside a second chirps twice (Iron Chorus, the Hot Grates: slot 1 at 42.65 s and 43.38 s, two opponents in between). The opponents alone keep the budget;
        -- with the own kart's chirps on top, a second never holds more than two of its own plus the budget.
        check(opponents_burst<=tyre_audio.CHIRP_BUDGET,id..": the opponents' chirps keep their budget in any second ("..opponents_burst..")")
        check(burst<=2+tyre_audio.CHIRP_BUDGET,id..": no more than two own chirps and the budget of the opponents in any second ("..burst..")")
        check(biggest<=.14,id..": the field's models never step by more than a swell allows ("..biggest..")")
        check(tyre_audio.count(tstate)<=2+tyre_audio.OPPONENTS,id..": at most the own two tyre loops and the nearest opponents' squeal at the end ("..tyre_audio.count(tstate)..")")
        field_total.presses=field_total.presses+presses;field_total.locks=field_total.locks+locks
        audio.detach("race")
    end
    check((field_total.tracks_with_drifts or 0)>=3,"the AI field drifts on at least three of the five tracks ("..tostring(field_total.tracks_with_drifts).." tracks)")
    check(field_total.presses>=20 and field_total.locks>=150,"the field of all five tracks brings real drifts and real locks ("..field_total.presses.." / "..field_total.locks..")")
    -- the simulation is not touched
    local item=catalog.track("razorline_riot")
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local manager=require "game.core.race.manager"
    local function race(ask)
        audio.attach("race","main:/main#")
        local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        local fb,wx
        for _=1,14*60 do
            runtime.step(session,nil,DT,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if ask then
                fb=fb or feedback.bind(session,1,{discovered={},remix={},routes={}});wx=wx or weather_audio.new(session)
                feedback.step(fb,session,DT,wx);weather_audio.step(wx,session,DT,fb.surface,fb.slide)
            end
        end
        local sum=0
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw end
        audio.detach("race")
        return sum
    end
    local a,b=race(false),race(true)
    check(a==b,"the race is the same with and without the drift audio ("..a.." / "..b..")")
end

print("AUDIO SLIDE PASS: "..checks.." checks"..(SKIP_REAL_LAP and "" or " incl. real laps on all five tracks and the isolation of the simulation"))
