-- S4-18: jumps, flight and landings (game/core/audio/air.lua, wired in feedback.lua and session.lua). What is tested:
--   1. the pure rules: the numbers are the Sprint-3 cue's own (vfx.json), the floor of a landing, the class (sample), the continuous gain, the quiet gap and the episode of a rough patch;
--   2. the REAL emitter on the REAL voice service: no jump, no sound; a small and a large landing; an edge hop; rapid contact; several jumps in a row; another driver's events; the flight loop;
--   3. the rivals: the nearest two within earshot, positional and quieter, a budget, nothing from far away or from the player;
--   4. the REAL kart physics on a washboard (contact flutter, measured: the old audio played a landing every 0.2 s) and on a ramp;
--   5. real AI laps and the AI field on the tracks: one jump cue and one landing per ramp jump, nothing without a jump, the flight loop once per flight, the rivals within budget;
--      and the simulation is not touched.
-- SKIP_REAL_LAP=true skips part 5 (the second interpreter lane); a table prints with AIR_TRACE=true; AIR_DUMP=<folder> writes the series of a real ramp jump and of the washboard (the input of air_reference.py).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local started=0
sound={set_group_gain=function() end,pause=function() end,play=function() started=started+1;return started end,stop=function() end,set_gain=function() end,set_pan=function() end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local TRACE=AIR_TRACE

local audio=require "game.core.audio.service"
local voices=audio.voices
local air=require "game.core.audio.air"
local contact=require "game.core.audio.contact"
local feedback=require "game.core.audio.feedback"
local events=require "game.core.audio.events"
local vfx=require "game.content.foundation.vfx"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local harness=require "tests.lap_harness"
local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}

-- 1. the pure rules ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
check(air.FLOOR_AIRTIME==vfx.profiles.landing.floor.airtime and air.FLOOR_IMPACT==vfx.profiles.landing.floor.impact_speed,"the floor of a landing is the Sprint-3 cue's")
check(air.LAND_GAP==vfx.profiles.landing.cooldown and air.TAKEOFF_GAP==vfx.profiles.jump_takeoff.cooldown,"so are the quiet gaps")
check(air.IMPACT_FROM==vfx.jumps.landing.impact_from and air.IMPACT_FULL==vfx.jumps.landing.impact_full and air.LAND_FLOOR==vfx.jumps.landing.floor,"and the intensity of a landing")
check(air.SPEED_FROM==vfx.jumps.takeoff.speed_from and air.SPEED_FULL==vfx.jumps.takeoff.speed_full and air.TAKEOFF_FLOOR==vfx.jumps.takeoff.floor,"and of a take-off")
-- the class (the sample) is what it always was, and contact.landing_class asks the same rule
check(air.class_of(.05,1)==nil and air.class_of(0,1.9)==nil and air.class_of(.079,1.99)==nil,"an edge hop (a short flight AND a small impact) is no landing")
check(air.class_of(.08,0)=="light" and air.class_of(0,2)=="light" and air.class_of(1,3.99)=="light","a flight of 0.08 s or an impact of 2 m/s is a light landing")
check(air.class_of(1,4)=="medium" and air.class_of(1,6.99)=="medium" and air.class_of(1,7)=="heavy" and air.class_of(1,16)=="heavy","medium from 4, heavy from 7 m/s")
for _,case in ipairs({{.03,.7},{.4,4},{1,7},{.08,0},{0,2},{.3,5.5},{1.4,15}}) do
    check(contact.landing_class({airtime=case[1],impact_speed=case[2]})==air.class_of(case[1],case[2]),"contact.landing_class is air.class_of ("..case[1].."/"..case[2]..")")
end
-- the gain follows the impact continuously
local last=-1
for i=0,2000 do local impact=i*.01;local g=air.landing_gain(impact);check(g>=last-1e-12 and g<=1+1e-12,"the gain never falls and never passes 1");last=g end
check(near(air.landing_gain(3),air.LAND_FLOOR) and near(air.landing_gain(15),1) and near(air.landing_gain(40),1),"the floor at impact_from, the whole at impact_full")
check(near(air.landing_gain(1.5),air.LAND_FLOOR/2) and air.landing_gain(0)==0,"below impact_from a fraction of the floor")
for _,border in ipairs({air.LIGHT,air.HEAVY,air.IMPACT_FROM}) do
    check(math.abs(air.landing_gain(border+.01)-air.landing_gain(border-.01))<.01,"no step in the gain at "..border.." m/s (the sample changes there, the level does not jump)")
end
check(air.landing_gain(10.5)>.8 and air.landing_gain(10.5)<.9 and air.landing_gain(16)==1,"a ramp landing of 10.5 m/s is a little under the whole, one of 16 m/s the whole")
check(near(air.takeoff_gain(8),.7) and near(air.takeoff_gain(26),1) and near(air.takeoff_gain(0),.7) and air.takeoff_gain(17)>.8 and air.takeoff_gain(17)<.9,"a take-off is as loud as the speed it was taken at")
-- the gate
local gate=air.gate_new()
local class,gain=air.landing(gate,1,.2,3,10)
check(class=="light" and near(gain,air.LAND_FLOOR),"the first landing plays")
check(air.landing(gate,1,.1,2.5,10.1)==nil and gate.debounced==1,"a touch-down 0.1 s later is contact flutter")
check(air.landing(gate,1,.1,2.5,10.45)==nil and gate.debounced==2,"and one 0.45 s later is the tail of the same rough patch")
check(air.landing(gate,1,.1,2.5,10.9)==nil,"the episode goes on as long as touch-downs keep coming (0.45 s after the last one)")
check(air.landing(gate,1,.1,2.5,11.6)=="light","after a quiet 0.7 s the next one is heard")
check(air.landing(gate,1,1,9,11.7)==nil and gate.debounced==4,"a heavy landing inside the quiet gap of 0.3 s is still flutter")
check(air.landing(gate,1,1,9,12.1)=="heavy","but a heavy one is never swallowed by a rough patch (0.5 s after the last)")
check(air.landing(gate,2,.2,3,12.1)=="light","another kart has its own quiet gap")
check(air.landing(gate,3,.05,1,12.2)==nil and gate.dropped==1,"an edge hop is dropped and counted")
local g2=air.gate_new()
check(air.takeoff(g2,1,25,5)~=nil and air.takeoff(g2,1,25,5.3)==nil and air.takeoff(g2,1,25,5.6)~=nil and g2.debounced==1,"a take-off 0.3 s after the last is held back, 0.6 s after it is not")
-- the flight loop model
local f=air.flight_new()
local k={grounded=false,airtime=0}
local first,biggest,prev=nil,0,0
for i=1,120 do
    k.airtime=i*DT
    local level=air.flight_step(f,DT,k,true)
    if air.flight_keep(f) and not first then first=level end
    biggest=math.max(biggest,math.abs(level-prev));prev=level
    if i*DT<=air.START then check(level==0,"no flight loop before "..air.START.." s") end
end
check(first and first<.05 and biggest<=.1,"the loop begins quietly and swells ("..tostring(first).." / "..biggest..")")
k.grounded=true;k.airtime=0
local steps,dying=0,0
repeat air.flight_step(f,DT,k,true);steps=steps+1;dying=math.max(dying,0) until not air.flight_keep(f) or steps>120
check(steps>6 and steps<40,"after the touch-down it dies away in a few frames, not at once and not for long ("..steps..")")
local f2=air.flight_new()
for i=1,60 do k.grounded=false;k.airtime=math.min(i*DT,air.START-.01);air.flight_step(f2,DT,k,true) end
check(f2.level==0,"a flight that does not get past START makes no sound")
for i=1,60 do k.grounded=false;k.airtime=1;air.flight_step(f2,DT,k,false) end
check(f2.level==0,"nothing while the race does not run for the kart")

-- 2. the real emitter ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local TRACKS={}
for _,id in ipairs(IDS) do
    local item=catalog.track(id)
    TRACKS[id]={id=id,item=item,track=require(item.runtime_module),world=overlay.apply(catalog.world(item.world_id).config,item.overlay)}
end
local T=TRACKS.razorline_riot
-- A scenario: the real feedback emitter, the real voice service. `script` is called every frame with the time and the kart and may emit events. Returns the cues played and what the flight loop did.
local function play(seconds,script,t,wx)
    t=t or T
    audio.attach("race","main:/main#")
    local session=runtime.new(t.world,t.track,harness.environment(t.track))
    session.race.phase="racing";session.race.elapsed=10
    local k=session.karts[1]
    k.speed=25;k.grounded=true;k.airtime=0;k.drifting=false;k.boost_time=0;k.vx,k.vz,k.yaw=0,25,0;k.surface="road"
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local out={cues={},gains={},flight={starts=0,gain={},stop_level=nil,stops=0,biggest=0},session=session,state=state}
    local real_sfx,real_start,real_gain,real_stop=audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.stop_loop
    local handles={}
    audio.play_sfx=function(id,o) if id=="jump" or id:find("^landing_") or id=="wx_splash" or id=="solo_success" then out.cues[#out.cues+1]={id=id,gain=o and o.gain,pitch=o and o.pitch,t=session.race.elapsed-10} end;return real_sfx(id,o) end
    audio.start_loop=function(id,owner) local before=voices.loop_started;local h=real_start(id,owner);if h then handles[h]=id end;if id=="airtime" and voices.loop_started>before then out.flight.starts=out.flight.starts+1 end;return h end
    local last_gain,live
    audio.set_loop_gain=function(h,g,...) if handles[h]=="airtime" then live=g;last_gain=g end;return real_gain(h,g,...) end
    audio.stop_loop=function(h,...) if handles[h]=="airtime" then out.flight.stops=out.flight.stops+1;out.flight.stop_level=last_gain end;return real_stop(h,...) end
    local prev=0
    for tick=1,math.floor(seconds*60) do
        local time=tick*DT
        session.race.elapsed=10+time
        script(time,k,session)
        live=nil
        feedback.step(state,session,DT,wx)
        local g=live or 0
        out.flight.gain[tick]=g
        local d=math.abs(g-prev);if d>out.flight.biggest then out.flight.biggest=d end;prev=g
    end
    audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.stop_loop=real_sfx,real_start,real_gain,real_stop
    audio.detach("race")
    return out
end
local function emit(session,name,data) data.driver_id=data.driver_id or 1;events.emit(session.bus,name,data) end
local function count(out,id) local n=0;for _,c in ipairs(out.cues) do if c.id==id then n=n+1 end end return n end
local function jumps_and_lands(out) return count(out,"jump"),count(out,"landing_light")+count(out,"landing_medium")+count(out,"landing_heavy") end
local function landing_cues(out) local list={};for _,c in ipairs(out.cues) do if c.id:find("^landing_") then list[#list+1]=c end end return list end
-- no event, no sound: twenty seconds of driving, and an airborne flag that nothing caused for less than a flight
local out=play(20,function() end)
check(#out.cues==0 and out.flight.starts==0,"driving on the ground: no jump, no landing, no flight loop")
-- a small, a medium and a large landing: the sample by the class, the gain by the impact
out=play(8,function(time,k,s)
    if near(time,1,DT/2) then emit(s,"land",{airtime=.2,impact_speed=3}) end
    if near(time,3,DT/2) then emit(s,"land",{airtime=.5,impact_speed=5.5}) end
    if near(time,5,DT/2) then emit(s,"land",{airtime=1.4,impact_speed=14}) end
end)
check(#out.cues==3 and out.cues[1].id=="landing_light" and out.cues[2].id=="landing_medium" and out.cues[3].id=="landing_heavy","a small, a medium and a large landing: the three samples")
check(near(out.cues[1].gain,air.landing_gain(3)) and near(out.cues[2].gain,air.landing_gain(5.5)) and near(out.cues[3].gain,air.landing_gain(14)) and out.cues[1].gain<out.cues[2].gain and out.cues[2].gain<out.cues[3].gain,"each as loud as its impact: "..string.format("%.2f %.2f %.2f",out.cues[1].gain,out.cues[2].gain,out.cues[3].gain))
-- the gain is monotone in the impact through the real emitter, with a gap of a second between the touch-downs (nothing is debounced)
local gains={}
out=play(20,function(time,k,s) for n=0,13 do if near(time,1+n*1.2,DT/2) then emit(s,"land",{airtime=.5,impact_speed=2+n}) end end end)
for _,c in ipairs(out.cues) do gains[#gains+1]=c.gain end
local monotone=#gains==14;for i=2,#gains do if gains[i]<gains[i-1]-1e-12 then monotone=false end end
check(monotone,"14 landings from 2 to 15 m/s: every one is heard and none is quieter than the one before ("..#gains..")")
-- an edge hop is nothing, an impact of 2 m/s is a landing even with a short flight
out=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"land",{airtime=.05,impact_speed=1}) end;if near(time,2.5,DT/2) then emit(s,"land",{airtime=.05,impact_speed=2.5}) end end)
check(#out.cues==1 and out.cues[1].id=="landing_light" and out.cues[1].t>2,"an edge hop plays nothing, a short hop with an impact of 2.5 m/s a light landing")
check(out.state.air.dropped==1,"the hop is counted as dropped")
-- rapid contact: eight touch-downs every 0.1 s, then a pause: ONE landing; after the pause the next one
out=play(6,function(time,k,s) for n=0,7 do if near(time,1+n*.1,DT/2) then emit(s,"land",{airtime=.1,impact_speed=2.5}) end end;if near(time,3,DT/2) then emit(s,"land",{airtime=.1,impact_speed=2.5}) end end)
check(#out.cues==2 and out.cues[1].t<1.1 and out.cues[2].t>2.9,"rapid contact: eight touch-downs inside 0.7 s are one landing, the one after a quiet second is another ("..#out.cues..")")
check(out.state.air.debounced==7,"seven held back and counted ("..out.state.air.debounced..")")
-- a rough patch every 0.5 s (a bumpy road): the first is heard, the rest is the same episode
out=play(8,function(time,k,s) for n=0,11 do if near(time,1+n*.5,DT/2) then emit(s,"land",{airtime=.12,impact_speed=2.2}) end end end)
check(#out.cues==1,"touch-downs every 0.5 s are one rough patch ("..#out.cues..")")
-- a real landing is not swallowed by the flutter before it
out=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"land",{airtime=.1,impact_speed=2.5}) end;if near(time,1.4,DT/2) then emit(s,"land",{airtime=1.2,impact_speed=11}) end end)
check(#out.cues==2 and out.cues[2].id=="landing_heavy","a heavy landing 0.4 s after a hop is heard")
-- several jumps in a row: every jump and every landing once, in order
out=play(14,function(time,k,s)
    for n=0,2 do
        if near(time,1+n*4,DT/2) then emit(s,"jump",{ramp_id="r"..n}) end
        if near(time,2.4+n*4,DT/2) then emit(s,"land",{airtime=1.4,impact_speed=10+n}) end
    end
end)
local j,l=jumps_and_lands(out)
check(j==3 and l==3 and #out.cues==6,"three jumps in a row: three cues of take-off and three landings ("..j.."/"..l..")")
check(out.cues[1].id=="jump" and out.cues[2].id=="landing_heavy" and out.cues[3].id=="jump","in the order of the events")
check(out.cues[2].gain<out.cues[4].gain and out.cues[4].gain<out.cues[6].gain,"the harder landing is the louder")
-- the take-off: a second one inside the quiet gap of 0.5 s is held back, the gain follows the speed
out=play(4,function(time,k,s) if near(time,1,DT/2) then k.speed=25;emit(s,"jump",{ramp_id="a"}) end;if near(time,1.3,DT/2) then emit(s,"jump",{ramp_id="b"}) end;if near(time,2.5,DT/2) then k.speed=9;emit(s,"jump",{ramp_id="c"}) end end)
check(count(out,"jump")==2 and out.cues[1].gain>out.cues[2].gain and near(out.cues[1].gain,air.takeoff_gain(25)),"two take-offs 0.3 s apart are one; a slow one is quieter")
-- another driver's events are not the player's cues
out=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"jump",{driver_id=2,ramp_id="x"});emit(s,"land",{driver_id=2,airtime=1.2,impact_speed=12}) end end)
check(#out.cues==0,"the events of another driver play nothing for the player")
-- the road under the landing: a wet road adds the splash of a puddle, snow takes the edge off, a dry road changes nothing
local dry=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"land",{airtime=1.2,impact_speed=10}) end end,nil,{wet=.2,snow=0})
local wetr=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"land",{airtime=1.2,impact_speed=10}) end end,nil,{wet=.9,snow=0})
local snowy=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"land",{airtime=1.2,impact_speed=10}) end end,nil,{wet=0,snow=.9})
check(#dry.cues==1 and count(dry,"wx_splash")==0 and near(dry.cues[1].gain,air.landing_gain(10)),"a dry road: the landing and nothing else")
check(#wetr.cues==2 and count(wetr,"wx_splash")==1 and near(wetr.cues[1].gain,air.landing_gain(10)),"a wet road: the same landing and a splash")
local splash;for _,c in ipairs(wetr.cues) do if c.id=="wx_splash" then splash=c end end
check(near(splash.gain,air.splash_gain(.9,air.landing_gain(10),10)) and splash.gain>0 and splash.gain<air.landing_gain(10),"the splash is a share of the landing ("..splash.gain..")")
check(#snowy.cues==1 and near(snowy.cues[1].gain,air.landing_gain(10)*air.snow_factor(.9)) and snowy.cues[1].gain<dry.cues[1].gain,"snow: the landing is quieter ("..snowy.cues[1].gain.." against "..dry.cues[1].gain..")")
local soft=play(4,function(time,k,s) if near(time,1,DT/2) then emit(s,"land",{airtime=.3,impact_speed=2.5}) end end,nil,{wet=1,snow=0})
check(count(soft,"wx_splash")==0 and #soft.cues==1,"a small landing on a wet road makes no splash")
local flutter=play(4,function(time,k,s) for n=0,5 do if near(time,1+n*.1,DT/2) then emit(s,"land",{airtime=.2,impact_speed=6}) end end end,nil,{wet=1,snow=0})
check(count(flutter,"wx_splash")==1 and #landing_cues(flutter)==1,"contact flutter on a wet road: one landing and one splash, not six")
check(air.snow_factor(0)==1 and air.snow_factor(1)==1-air.SNOW_DAMP and air.splash_gain(.49,1,10)==nil and air.splash_gain(1,1,2)==nil and air.splash_gain(1,1,10)<=1,"the rules of the road effects")
-- the accent of a landing zone: a perfect landing gets the reward chime a little after the thud, a clean one nothing
local zone=play(6,function(time,k,s)
    if near(time,1,DT/2) then emit(s,"land",{airtime=1.2,impact_speed=11});emit(s,"jump_landing",{zone_id="z1",quality="perfect"}) end
    if near(time,3,DT/2) then emit(s,"land",{airtime=1.2,impact_speed=11});emit(s,"jump_landing",{zone_id="z2",quality="clean"}) end
    if near(time,4.5,DT/2) then emit(s,"jump_landing",{driver_id=2,zone_id="z3",quality="perfect"}) end
end)
local chime=count(zone,"solo_success")
check(chime==1 and zone.state.air.accents==1,"one perfect landing: one chime; a clean one and another driver's: none ("..chime..")")
local at;for _,c in ipairs(zone.cues) do if c.id=="solo_success" then at=c end end
check(at.t>1.15 and at.t<1.35 and near(at.gain,air.ZONE_ACCENT.perfect.gain),"a little after the thud ("..string.format("%.2f s",at.t)..")")
local twice=play(5,function(time,k,s) if near(time,1,DT/2) then emit(s,"jump_landing",{zone_id="a",quality="perfect"}) end;if near(time,1.5,DT/2) then emit(s,"jump_landing",{zone_id="b",quality="perfect"}) end;if near(time,3,DT/2) then emit(s,"jump_landing",{zone_id="c",quality="perfect"}) end end)
check(count(twice,"solo_success")==2,"two zone hits inside a second are one chime, the one after a second is another ("..count(twice,"solo_success")..")")
check(air.zone(air.gate_new(),"unknown",1)==nil,"an unknown quality gets no accent")
-- the flight loop through the emitter: a flight of 1.4 s
out=play(8,function(time,k,s)
    if time>2 and time<3.4 then k.grounded=false;k.airtime=time-2
    elseif near(time,3.4,DT/2) then k.grounded=true;k.airtime=0;emit(s,"land",{airtime=1.4,impact_speed=11}) end
end)
check(out.flight.starts==1 and out.flight.stops==1,"one flight, one loop ("..out.flight.starts.."/"..out.flight.stops..")")
check(out.flight.gain[math.floor(2.3*60)]==0 and out.flight.gain[math.floor(2.6*60)]>0,"it begins after 0.4 s in the air")
check(out.flight.biggest<=.1,"without a step above 0.1 ("..out.flight.biggest..")")
check((out.flight.stop_level or 1)<=.011,"and it is stopped only once it has died away ("..tostring(out.flight.stop_level)..")")
check(out.flight.gain[math.floor(4.2*60)]==0,"nothing left of it after the landing")
out=play(6,function(time,k,s) if time>2 and time<2.35 then k.grounded=false;k.airtime=time-2 elseif near(time,2.35,DT/2) then k.grounded=true;k.airtime=0 end end)
check(out.flight.starts==0,"a hop of 0.35 s in the air is no flight")

-- 3. the rivals ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    audio.attach("race","main:/main#")
    local function field(positions,coop)
        local karts={}
        for i,p in ipairs(positions) do karts[i]={x=p[1],y=.28,z=p[2],yaw=0,vx=0,vz=25,speed=25,grounded=true} end
        return {mode=coop and "coop" or "solo",karts=karts,bus=events.new(),race={elapsed=10,phase="racing"}}
    end
    local function run(s,fn)
        local cues={}
        local real=audio.play_world
        audio.play_world=function(id,o) cues[#cues+1]={id=id,owner=o.owner,gain=o.gain,pan=o.pan};return nil end
        fn()
        audio.play_world=real
        return cues
    end
    local s=field({{0,0},{20,0},{12,0},{6,0},{60,0}})
    local state=air.new(s)
    local cues=run(s,function() for i=2,5 do events.emit(s.bus,"land",{driver_id=i,airtime=1.2,impact_speed=11}) end end)
    local who={};for _,c in ipairs(cues) do who[c.owner]=true end
    check(#cues==air.BUDGET and who[4] and who[3],"four rivals land at once: the nearest two are heard (karts 4 and 3), the budget is two ("..#cues..")")
    check(state.far==1 and state.held==1,"one is out of earshot (60 m), one is held back by the rank/budget")
    check(cues[1].gain>0 and cues[1].gain<=air.RIVAL_LAND*air.landing_gain(11) and math.abs(cues[1].pan or 0)<=1.0001,"quieter than the player's own and panned")
    local by={};for _,c in ipairs(cues) do by[c.owner]=c.gain end
    check(by[4]>by[3],"the nearer (6 m) is louder than the farther (12 m) ("..by[4].." / "..by[3]..")")
    -- the player's own events are not the rivals' business
    cues=run(s,function() events.emit(s.bus,"land",{driver_id=1,airtime=1.2,impact_speed=11});events.emit(s.bus,"jump",{driver_id=1}) end)
    check(#cues==0,"the player's own jump and landing play nothing here")
    -- inside the same second the budget is used up; a second later it is not
    s.race.elapsed=20
    local s2=field({{0,0},{6,0},{9,0},{12,0}});local st2=air.new(s2)
    cues=run(s2,function() s2.race.elapsed=20;events.emit(s2.bus,"jump",{driver_id=2});events.emit(s2.bus,"jump",{driver_id=3});s2.race.elapsed=20.4;events.emit(s2.bus,"land",{driver_id=2,airtime=1,impact_speed=11}) end)
    check(#cues==2,"two take-offs fill the budget, a landing 0.4 s later is held back ("..#cues..")")
    cues=run(s2,function() s2.race.elapsed=21.6;events.emit(s2.bus,"land",{driver_id=3,airtime=1,impact_speed=11}) end)
    check(#cues==1,"and 1.6 s later a landing is heard again")
    -- co-op: the second human is not a rival
    local s3=field({{0,0},{5,0},{9,0}},true);local st3=air.new(s3)
    cues=run(s3,function() events.emit(s3.bus,"land",{driver_id=2,airtime=1,impact_speed=11});events.emit(s3.bus,"land",{driver_id=3,airtime=1,impact_speed=11}) end)
    check(#cues==1 and cues[1].owner==3,"in co-op the second human plays nothing here, the third kart is a rival")
    -- a rival's edge hop and flutter
    local s4=field({{0,0},{8,0}});local st4=air.new(s4)
    cues=run(s4,function() s4.race.elapsed=30;events.emit(s4.bus,"land",{driver_id=2,airtime=.03,impact_speed=.5});for n=1,6 do s4.race.elapsed=30+n*.1;events.emit(s4.bus,"land",{driver_id=2,airtime=.1,impact_speed=2.5}) end end)
    check(#cues==1,"a rival's edge hop and its flutter play one light landing ("..#cues..")")
    audio.detach("race")
end

-- 4. the real kart physics ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- a washboard under the real controller: the ground steps down by `depth` metres every other `period` seconds
local function washboard(period,depth,seconds)
    local item=catalog.track("razorline_riot")
    local world=overlay.apply(catalog.world(item.world_id).config,item.overlay)
    local env=harness.environment(T.track)
    local base,clock=env.ground,0
    env.ground=function(x,y,z,yaw)
        local h,p=base(x,y,z,yaw)
        if h==nil then return h,p end
        return h-((math.floor(clock/period)%2==1) and depth or 0),p
    end
    local session=runtime.new(world,T.track,env)
    for i=2,#session.race.drivers do session.race.drivers[i].finished=true;session.karts[i].x,session.karts[i].z=2000+i*20,2000 end
    manager.start(session.race)
    audio.attach("race","main:/main#")
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local lands,old,played={}, 0,0
    local series={}
    events.on(session.bus,"land",function(d) if d.driver_id==1 then lands[#lands+1]=d;if contact.landing_class(d) then old=old+1;local c=contact.landing_class(d);series[#series+1]={t=session.race.elapsed,old=true,id='landing_'..c,gain=c=='heavy' and 1 or c=='medium' and .75 or .5} end end end)
    local real_sfx=audio.play_sfx
    audio.play_sfx=function(id,o) if id:find("^landing_") then played=played+1;series[#series+1]={t=session.race.elapsed,new=true,id=id,gain=o and o.gain} end;return real_sfx(id,o) end
    local n=0
    while session.race.phase~="racing" and n<1500 do runtime.step(session,{throttle=0,brake=0,steer=0,drift=false,jump=false},DT,false);n=n+1 end
    local t0=session.race.elapsed
    local k=session.karts[1]
    for _=1,math.floor(seconds*60) do
        clock=session.race.elapsed-t0
        runtime.step(session,{throttle=1,brake=0,steer=0,drift=false,jump=false},DT,false)
        harness.clamp_walls(session.track,k,session);harness.clamp_corridor(session,k)
        feedback.step(state,session,DT)
    end
    audio.play_sfx=real_sfx
    audio.detach("race")
    WASHBOARD_SERIES=series
    return #lands,old,played
end
local events_n,old_n,new_n=washboard(.1,.8,8)
if AIR_DUMP then local f=io.open(AIR_DUMP.."/washboard.csv","w");f:write("t,which,sound,gain\n");for _,e in ipairs(WASHBOARD_SERIES) do f:write(string.format("%.4f,%s,%s,%.4f\n",e.t,e.old and "old" or "new",e.id,e.gain or 0)) end;f:close() end
if TRACE then print(string.format("WASHBOARD 0.1 s / 0.8 m, 8 s: %d touch-downs, the old audio would play %d landings, the new plays %d",events_n,old_n,new_n)) end
check(events_n>=30 and old_n>=30,"the real kart on a fast washboard really flutters: "..events_n.." touch-downs, "..old_n.." of them above the old floor")
check(new_n<=2,"and the sound plays at most two landings for it (the patch and the ramp ahead), not one every 0.2 s ("..new_n..")")
events_n,old_n,new_n=washboard(.25,.8,8)
if TRACE then print(string.format("WASHBOARD 0.25 s / 0.8 m, 8 s: %d touch-downs, old %d, new %d",events_n,old_n,new_n)) end
check(events_n>=10 and new_n<=2 and old_n-new_n>=10,"a bumpy road with a touch-down every 0.5 s: one landing for the patch, and the real ramp of the road ahead (it is taken after about 6 s) is the second ("..events_n.." touch-downs, "..old_n.." before, "..new_n.." now)")
-- a real ramp: the kart of the AI line takes it once
do
    local t=TRACKS.cathedral_of_ash
    audio.attach("race","main:/main#")
    local cues,state={}, nil
    local real_sfx=audio.play_sfx
    audio.play_sfx=function(id,o) if id=="jump" or id:find("^landing_") then cues[#cues+1]={id=id,gain=o and o.gain} end;return real_sfx(id,o) end
    local ev={jump=0,land=0}
    local dump=AIR_DUMP and io.open(AIR_DUMP.."/ramp.csv","w")
    if dump then dump:write("t,airtime,grounded,speed,new_flight,old_flight,jump_new,jump_old,landing_new,landing_old,landing_sound_new,landing_sound_old\n") end
    local live_flight,pending_jump,pending_land=0,nil,nil
    local real_gain2,real_start2=audio.set_loop_gain,audio.start_loop
    local handles2={}
    audio.start_loop=function(sid,owner) local h=real_start2(sid,owner);if h then handles2[h]=sid end;return h end
    audio.set_loop_gain=function(h,g,...) if handles2[h]=="airtime" then live_flight=g end;return real_gain2(h,g,...) end
    local cues_seen
    harness.run{world=t.world,track=t.track,laps=1,max_time=330,on_tick=function(session,k,tick)
        if session.race.phase~="racing" then return end
        if not state then
            state=feedback.bind(session,1,{discovered={},remix={},routes={}})
            for name in pairs(ev) do events.on(session.bus,name,function(d) if d.driver_id==1 then ev[name]=ev[name]+1 end end) end
        end
        live_flight=0
        local before=cues_seen or 0      -- the events of this frame were handled by the emitter inside runtime.step, before this hook: the cues since the last frame are the ones of this frame
        feedback.step(state,session,DT)
        cues_seen=#cues
        if dump and session.race.elapsed>40 then
            local jn,ln,ls,lo,lso=0,0,"",0,""
            for n=before+1,#cues do if cues[n].id=="jump" then jn=cues[n].gain else ln=cues[n].gain;ls=cues[n].id end end
            local old_flight=(not k.grounded and k.airtime>.4) and math.min(.7,k.airtime*.3) or 0
            dump:write(string.format("%.4f,%.3f,%d,%.2f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%s,%s\n",session.race.elapsed,k.airtime or 0,k.grounded and 1 or 0,k.speed,live_flight,old_flight,jn,jn>0 and 1 or 0,ln,0,ls,""))
        end
    end}
    audio.set_loop_gain,audio.start_loop=real_gain2,real_start2
    if dump then dump:close() end
    audio.play_sfx=real_sfx
    local j,l=0,0;for _,c in ipairs(cues) do if c.id=="jump" then j=j+1 else l=l+1 end end
    check(ev.jump>=1 and j==ev.jump and l==ev.land,"a real lap: a cue for every jump and every landing, and no other ("..j.."/"..l.." for "..ev.jump.."/"..ev.land..")")
    check(cues[2].id=="landing_heavy" and cues[2].gain>.8 and cues[2].gain<=1,"the ramp landing is a heavy one at "..string.format("%.2f",cues[2].gain))
    audio.detach("race")
end

-- 5. real AI laps and the AI field ----------------------------------------------------------------------------------------------------------------------------------------------------------
if not SKIP_REAL_LAP then
    local total={jumps=0,lands=0}
    for _,id in ipairs(IDS) do
        local t=TRACKS[id]
        audio.attach("race","main:/main#")
        local state,ev,flights={}, {jump=0,land=0},0
        local zones={perfect=0,clean=0}
        local cues={}
        local real_sfx,real_start,real_gain,real_stop=audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.stop_loop
        local handles,live,prev,biggest,stop_level,last_gain,starts={}, nil,0,0,0,nil,0
        audio.play_sfx=function(sid,o) if sid=="jump" or sid:find("^landing_") or sid=="solo_success" then cues[#cues+1]={id=sid,gain=o and o.gain} end;return real_sfx(sid,o) end
        audio.start_loop=function(sid,owner) local before=voices.loop_started;local h=real_start(sid,owner);if h then handles[h]=sid end;if sid=="airtime" and voices.loop_started>before then starts=starts+1 end;return h end
        audio.set_loop_gain=function(h,g,...) if handles[h]=="airtime" then live=g;last_gain=g end;return real_gain(h,g,...) end
        audio.stop_loop=function(h,...) if handles[h]=="airtime" then stop_level=math.max(stop_level,last_gain or 0) end;return real_stop(h,...) end
        local silent_flight_ticks,air_ticks=0,0
        local result=harness.run{world=t.world,track=t.track,laps=1,max_time=330,on_tick=function(session,k,tick)
            if session.race.phase~="racing" then return end
            if not state.s then
                state.s=feedback.bind(session,1,{discovered={},remix={},routes={}})
                for name in pairs(ev) do events.on(session.bus,name,function(d) if d.driver_id==1 then ev[name]=ev[name]+1 end end) end
                events.on(session.bus,"jump_landing",function(d) if d.driver_id==1 and zones[d.quality]~=nil then zones[d.quality]=zones[d.quality]+1 end end)
            end
            live=nil
            feedback.step(state.s,session,DT)
            local g=live or 0
            local d=math.abs(g-prev);if d>biggest then biggest=d end;prev=g
            if not k.grounded then air_ticks=air_ticks+1 end
        end}
        audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.stop_loop=real_sfx,real_start,real_gain,real_stop
        local j,l,heavy,chimes=0,0,0,0;for _,c in ipairs(cues) do if c.id=="jump" then j=j+1 elseif c.id=="solo_success" then chimes=chimes+1 else l=l+1;if c.id=="landing_heavy" then heavy=heavy+1 end end end
        if TRACE then print(string.format("%-17s lap: %d jump events, %d landing events (%d perfect / %d clean zone hits) -> %d jump cues, %d landing cues (%d heavy), %d zone chimes, %d flight loops, biggest step %.3f, loop stopped at <= %.3f",id,ev.jump,ev.land,zones.perfect,zones.clean,j,l,heavy,chimes,starts,biggest,stop_level)) end
        check(chimes==zones.perfect,id..": a chime for every perfect landing zone hit and no other ("..chimes.." for "..zones.perfect..")")
        check(result.finished,id..": the lap finished")
        check(j==ev.jump and l==ev.land,id..": a cue for every jump and every landing the lap had, and no other ("..j.."/"..l.." for "..ev.jump.."/"..ev.land..")")
        check(starts==ev.jump,id..": one flight loop per flight ("..starts.." for "..ev.jump..")")
        check(biggest<=.1 and stop_level<=.015,id..": the flight loop never steps above 0.1 and is stopped only when silent ("..biggest.." / "..stop_level..")")      -- S5-05: .015 (about -36 dB) instead of .011 on the real laps: the level at the stop depends on the exact landing of the traced lap (the unit scenario above keeps .011)
        if ev.jump==0 then check(air_ticks==0 and #cues==0,id..": no ramp, no flight, no sound") end
        for _,c in ipairs(cues) do if c.id:find("^landing_") then check(c.gain>=air.landing_gain(air.HEAVY)-1e-9 and c.gain<=1,id..": a ramp landing is heavy and between "..string.format("%.2f and 1.00 (%.2f)",air.landing_gain(air.HEAVY),c.gain)) end end
        total.jumps=total.jumps+ev.jump;total.lands=total.lands+ev.land
        audio.detach("race")
    end
    check(total.jumps>=2 and total.lands==total.jumps,"the five laps hold real jumps ("..total.jumps..")")          -- 2 since F05-T08: beside the narrow ramp of the Glacier Shelf Hop lies flat road, and the pilot of this test takes it
    -- the AI field on two tracks: every kart jumps and lands; what the player hears of the rivals stays inside the budget
    local field={jump=0,land=0,heard=0}      -- S5-05: the floors (5 jumps and landings, one heard rival cue) are totals of the two tracks now: one 60 s trace of one track holds only a few jumps (Cathedral: 6)
    for _,id in ipairs({"razorline_riot","cathedral_of_ash"}) do
        local tr=TRACKS[id]
        audio.attach("race","main:/main#")
        local session=runtime.new(tr.world,tr.track,harness.environment(tr.track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        local rivals=air.new(session)
        local own=feedback.bind(session,1,{discovered={},remix={},routes={}})
        local heard={}
        local real_world,real_sfx=audio.play_world,audio.play_sfx
        audio.play_world=function(sid,o) heard[#heard+1]={t=session.race.elapsed,id=sid,owner=o.owner,gain=o.gain};return nil end
        local own_cues=0
        audio.play_sfx=function(sid,o) if sid=="jump" or sid:find("^landing_") then own_cues=own_cues+1 end;return real_sfx(sid,o) end
        local ev={jump=0,land=0,own_jump=0,own_land=0}
        events.on(session.bus,"jump",function(d) ev.jump=ev.jump+1;if d.driver_id==1 then ev.own_jump=ev.own_jump+1 end end)
        events.on(session.bus,"land",function(d) ev.land=ev.land+1;if d.driver_id==1 then ev.own_land=ev.own_land+1 end end)
        local raced=0
        for _=1,100*60 do
            runtime.step(session,nil,DT,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if session.race.phase=="racing" then raced=raced+1;feedback.step(own,session,DT);if raced>=60*60 then break end end
        end
        audio.play_world,audio.play_sfx=real_world,real_sfx
        local burst=0
        for i=1,#heard do local n=0 for j=i,#heard do if heard[j].t-heard[i].t<air.WINDOW then n=n+1 end end if n>burst then burst=n end end
        if TRACE then print(string.format("%-17s FIELD 60 s: %d jumps and %d landings by all karts (own %d/%d) -> player's cues %d, rivals heard %d (held %d, far %d), most in one second %d",id,ev.jump,ev.land,ev.own_jump,ev.own_land,own_cues,rivals.heard,rivals.held,rivals.far,burst)) end
        check(ev.jump>=1 and ev.land>=1,id..": the field jumps ("..ev.jump.."/"..ev.land..")")
        field.jump,field.land=field.jump+ev.jump,field.land+ev.land
        -- an edge hop is an event without a cue by design (dropped; see the unit scenarios above): C03-T15 moved the Crypt Passage and driver 1 now makes two of its 0.02 s hops at the kinks, as the other drivers always did
        local silent=own.air.dropped+own.air.debounced
        check(own_cues==ev.own_jump+ev.own_land-silent,id..": the player's cues are the player's events ("..own_cues.." for "..ev.own_jump.."+"..ev.own_land..", "..silent.." silent hops)")
        check(rivals.heard==#heard and rivals.heard+rivals.held+rivals.far<=ev.jump+ev.land-ev.own_jump-ev.own_land,id..": the rivals' cues are counted ("..rivals.heard.." heard)")
        check(burst<=air.BUDGET,id..": never more than the budget of rival cues in a second ("..burst..")")
        field.heard=field.heard+rivals.heard
        audio.detach("race")
    end
    check(field.jump>=5 and field.land>=5,"the AI field jumps and lands on the two tracks ("..field.jump.."/"..field.land..")")
    check(field.heard>=1,"a rival's jump or landing near the player is heard on at least one of the two tracks ("..field.heard..")")
    -- the simulation is not touched
    local item=catalog.track("razorline_riot")
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local function race(ask)
        audio.attach("race","main:/main#")
        local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        local fb,rv
        for _=1,14*60 do
            runtime.step(session,nil,DT,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if ask then
                rv=rv or air.new(session);fb=fb or feedback.bind(session,1,{discovered={},remix={},routes={}})
                feedback.step(fb,session,DT)
            end
        end
        local sum=0
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw+k.y*.9 end
        audio.detach("race")
        return sum
    end
    local a,b=race(false),race(true)
    check(a==b,"the race is the same with and without the jump and landing audio ("..a.." / "..b..")")
end

print("AUDIO AIR PASS: "..checks.." checks"..(SKIP_REAL_LAP and "" or " incl. real laps, the AI field and the isolation of the simulation"))
