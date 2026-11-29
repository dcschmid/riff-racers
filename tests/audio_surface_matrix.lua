-- S4-16 (and its follow-up, the kerb sound): the ground and the weather under a kart, as the sound follows them. What is tested:
--   1. the pure rules of game/core/audio/ground.lua: every material of Sprint 3 (track/material.lua) has a sound class, every class a rolling sound; the fallbacks; the dwell, the linger and the fade;
--   2. the borders, on the REAL geometry of all five tracks, with the REAL emitter (feedback.lua) and the REAL voice service: a graze of the kerb, a weave across the road edge at the frequencies a kart can
--      physically drive, jitter on an edge, a leave-and-return, a jump, the pit lane, a shortcut route (metal and not metal): how many voices start, how often the sound changes class, how big a step the level takes;
--   3. the fallbacks through the emitter: a session without a track, a kart without a track position, an unknown material, no routes;
--   4. the weather: the wet hiss and the snow swish follow the LOCAL road (the numbers of the grip and the HUD words), an ice spot counts as snow, a roofed section stays drier, the global weather is the fallback;
--   5. a real lap on every track: the rolling level is exactly what it was before this package (a kart that stays on one ground hears no change), and the simulation is not touched by any of it.
-- SKIP_REAL_LAP=true skips part 5 (the second interpreter lane); FIELD tables print with SURFACE_TRACE=true.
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
local registry=require "game.content.audio.sounds"
local surfaces=require "game.content.audio.surfaces"
local ground=require "game.core.audio.ground"
local feedback=require "game.core.audio.feedback"
local weather_audio=require "game.core.audio.weather"
local material=require "game.core.track.material"
local query=require "game.core.track.query"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"
local lines=require "game.core.weather.lines"
local gameplay=require "game.core.weather.gameplay"
local events=require "game.core.audio.events"
local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local METAL_ROUTES={iron_chorus=0,razorline_riot=1,cathedral_of_ash=0,machine_reign=2,frostfire_run=1}        -- the audio worlds' `metal_routes` (tests/track_material.lua pins the same numbers)

-- 1. the pure rules ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local ALL={material.ASPHALT,material.PIT,material.ROUTE,material.METAL,material.KERB,material.DECK,material.GROUND}
for _,m in ipairs(ALL) do check(ground.CLASS[m]~=nil,"material "..m.." has a sound class") end
local count=0;for m in pairs(ground.CLASS) do count=count+1;local known=false;for _,n in ipairs(ALL) do if n==m then known=true end end;check(known,"the class table names a material that does not exist: "..m) end
check(count==#ALL,"one class per material ("..count..")")
local used={};for _,class in pairs(ground.CLASS) do used[class]=true end
for class,config in pairs(surfaces) do
    check(used[class],"the rolling sound of class "..class.." belongs to at least one real material")
    local def=registry[config.sound]
    check(def and def.loop and def.category=="sfx","class "..class..": "..config.sound.." is a registered sfx loop")
end
for class in pairs(used) do check(surfaces[class]~=nil,"every class a material maps to has a rolling sound: "..class) end
-- the family of the handling: the kerb, the deck and the ground are what query.surface calls off-road, the rest is road (the classes of tests/track_material.lua); the kerb has a sound of its own
check(ground.CLASS.asphalt=="road" and ground.CLASS.pit=="road" and ground.CLASS.route=="road" and ground.CLASS.metal=="metal","road materials roll like the road, a metal route like metal")
check(ground.CLASS.kerb=="kerb" and ground.CLASS.deck=="offroad" and ground.CLASS.ground=="offroad","the kerb rolls like a kerb, the deck and the ground like off-road")
check(ground.is_offroad("kerb") and ground.is_offroad("offroad") and not ground.is_offroad("road") and not ground.is_offroad("metal") and not ground.is_offroad(nil) and not ground.is_offroad("gravel"),
    "for everything but the rolling sound the kerb is off the road like the floor; anything unknown is road")
for material_name,class in pairs(ground.CLASS) do
    check((material_name=="kerb" or material_name=="deck" or material_name=="ground")==ground.is_offroad(class),"the family of "..material_name.." follows the handling's off-road words")
end
check(surfaces.kerb and surfaces.kerb.sound=="surface_kerb" and registry.surface_kerb.loop and registry.surface_kerb.asset:find("surface_kerb",1,true),"the kerb has its own registered loop")
check(surfaces.kerb.gain>=surfaces.offroad.gain*.9 and surfaces.kerb.gain<=surfaces.offroad.gain*1.5,"and it is not quieter than the floor, not much louder")
-- gravel, sand and grass are not grounds of these tracks: no class, no sound
for _,word in ipairs({"gravel","sand","grass","dirt","snow","ice"}) do check(ground.CLASS[word]==nil,word.." is not a ground of these tracks (material.lua)") end
-- fallbacks
check(ground.class_of(nil,nil)=="road" and ground.class_of(nil,"road")=="road" and ground.class_of(nil,"offroad")=="offroad","no material: the handling's word, else the road")
check(ground.class_of("lava","offroad")=="offroad" and ground.class_of("lava","road")=="road" and ground.class_of("lava",nil)=="road","an unknown material falls back the same way")
check(ground.class_of(42,nil)=="road" and ground.class_of({},"offroad")=="offroad" and ground.class_of("metal","offroad")=="metal","a material of the wrong type is unknown; a known one wins over the word")
check(ground.class_of("kerb",nil)=="kerb" and ground.class_of("deck",nil)=="offroad" and ground.class_of("pit",nil)=="road","the materials map as documented")
check(ground.class_of("kerb","road")=="kerb" and ground.class_of("kerb","offroad")=="kerb","a known material wins over the handling's word: the kerb is the kerb")
-- dwell
local g=ground.new()
check(ground.commit(g,"offroad",DT)=="offroad","the first sample of a race is taken at once")
check(ground.commit(g,"road",DT)=="offroad" and g.pending=="road","a change waits")
local ticks=0
while ground.commit(g,"road",DT)~="road" and ticks<100 do ticks=ticks+1 end
check(ticks>=math.floor(ground.DWELL/DT)-2 and ticks<=math.ceil(ground.DWELL/DT)+1,"the change commits after DWELL ("..ticks.." more ticks of "..DT..")")
g=ground.new();ground.commit(g,"road",DT)
for _=1,5 do ground.commit(g,"offroad",DT) end
check(ground.commit(g,"road",DT)=="road" and g.pending==nil,"a graze shorter than DWELL never gets through")
for i=1,600 do ground.commit(g,i%2==0 and "offroad" or "road",DT) end
check(g.class=="road","a flicker every tick never commits")
for i=1,600 do ground.commit(g,i%8<4 and "offroad" or "road",DT) end
check(g.class=="road","a change that is gone before DWELL (4 ticks of 6) never commits")
g=ground.new();ground.commit(g,"road",DT)
check(ground.commit(g,"metal",ground.DWELL+.01)=="metal","a step longer than DWELL commits at once (a slow frame)")
g=ground.new();ground.commit(g,"road",DT);ground.commit(g,"offroad",DT);ground.commit(g,"metal",DT)
check(g.pending=="metal" and g.held<=DT+1e-9,"a different change restarts the wait")
-- fade and linger
g=ground.new()
local level=0
for _=1,math.floor(ground.FADE/DT) do level=ground.follow(g,"road",1,DT) end
check(near(level,1-math.exp(-1),.02),"the level follows its target with the time constant FADE ("..level..")")
for _=1,600 do level=ground.follow(g,"road",1,DT) end
check(near(level,1,1e-6),"and settles on it")
check(ground.keep(g,"road",false) and ground.keep(g,"road",true),"audible: kept")
local silent=0
repeat level=ground.follow(g,"road",0,DT);silent=silent+1 until level<=ground.SILENT or silent>2000
check(not ground.keep(g,"road",false),"silent and not running: not started")
check(ground.keep(g,"road",true),"silent, running, just now: lingers")
for _=1,math.floor(ground.LINGER/DT)+2 do ground.follow(g,"road",0,DT) end
check(not ground.keep(g,"road",true),"silent for LINGER: stopped")
ground.follow(g,"road",.5,DT)
check(ground.keep(g,"road",true) and g.idle.road==0,"a new target ends the silence at once")

-- 2. the borders on the real tracks --------------------------------------------------------------------------------------------------------------------------------------------------------------
local TRACKS={}
for _,id in ipairs(IDS) do
    local item=catalog.track(id)
    local track=require(item.runtime_module);query.prepare(track)
    TRACKS[id]={id=id,item=item,track=track,world=overlay.apply(catalog.world(item.world_id).config,item.overlay)}
    TRACKS[id].metal=material.metal_set(TRACKS[id].world)
end
-- a node whose lateral positions give exactly the materials we want (flat: kerb at +.3, ground at +1.5; elevated: kerb, deck)
local function kart_at(t,node,lateral)
    local p=t.track.points[node]
    local k={x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,y=p.y or 0,grounded=true,track_node=node,track_lateral=lateral}
    k.surface=query.surface(t.track,k.x,k.z,k.y)
    return k
end
local function find_node(t,want_far)
    for node=20,#t.track.points-20 do
        local half=(t.track.points[node].width or t.track.width)/2
        if material.of(t.track,kart_at(t,node,half-.3),nil,t.metal)=="asphalt" and material.of(t.track,kart_at(t,node,half+.3),nil,t.metal)=="kerb"
           and material.of(t.track,kart_at(t,node,half+1.5),nil,t.metal)==want_far and material.of(t.track,kart_at(t,node,-(half-.3)),nil,t.metal)=="asphalt" then return node,half end
    end
end
-- the real border between two materials at a node, found by bisection with the real classifier (the road edge lies a few centimetres beyond half the width: the polyline, not the formula)
local function border(t,node,inside,low,high)
    for _=1,24 do
        local mid=(low+high)/2
        if material.of(t.track,kart_at(t,node,mid),nil,t.metal)==inside then low=mid else high=mid end
    end
    return (low+high)/2
end
-- one scenario on one track: the real emitter and the real voice service for `seconds`; returns what the sound did
local function play(t,seconds,lateral_of,extra,node,speed)
    audio.attach("race","main:/main#")
    local session=runtime.new(t.world,t.track,harness.environment(t.track))
    session.race.phase="racing";session.race.elapsed=10
    local k=session.karts[1]
    k.speed=speed or 30;k.grounded=true;k.boost_time=0;k.drifting=false;k.airtime=0
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local starts,stops0={}, voices.loop_ended
    local real=audio.start_loop
    audio.start_loop=function(id,owner) local before=voices.loop_started;local h=real(id,owner);if voices.loop_started>before then starts[id]=(starts[id] or 0)+1 end;return h end
    local out={starts=starts,step={},peak={},changes=0,classes={},material={}}
    local last,lastclass={},nil
    for tick=1,math.floor(seconds*60) do
        local time=tick*DT
        session.race.elapsed=10+time
        local place=kart_at(t,node,lateral_of(time))
        for key,value in pairs(place) do k[key]=value end
        if extra then extra(session,k,time) end
        feedback.step(state,session,DT)
        if lastclass and state.surface~=lastclass then out.changes=out.changes+1 end
        lastclass=state.surface;out.classes[state.surface]=true
        for id in pairs(surfaces) do
            local value=state.rolling[id] or 0
            if last[id] then local d=math.abs(value-last[id]);if d>(out.step[id] or 0) then out.step[id]=d end end
            last[id]=value;if value>(out.peak[id] or 0) then out.peak[id]=value end
        end
        if state.material then out.material[state.material]=(out.material[state.material] or 0)+1 end
    end
    audio.start_loop=real
    out.stops=voices.loop_ended-stops0
    out.alive=voices.count("sfx")
    out.state=state
    audio.detach("race")
    return out
end
local function starts_of(out,class) return out.starts[surfaces[class].sound] or 0 end
local TWO_PI=2*math.pi
-- the highest frequency a kart can weave at, from its own lateral limit (weather/gameplay.lua: steering strength x high-speed steering x top speed = 34.9 m/s^2)
local LATERAL=require("game.core.kart.tuning").steering_strength*require("game.core.kart.tuning").steering_high_speed*require("game.core.kart.tuning").maximum_speed
local function max_weave(amplitude) return math.sqrt(LATERAL/amplitude)/TWO_PI end
check(near(LATERAL,34.875,.01),"the kart's lateral limit is the one the weather's grip table uses ("..LATERAL..")")
check(max_weave(1.5)<.8 and max_weave(.3)>1.6 and max_weave(.3)<1.8,"a 3.0 m weave is at most ~0.77 Hz, a 0.6 m one ~1.7 Hz")

local TRACE=SURFACE_TRACE
for _,id in ipairs(IDS) do
    local t=TRACKS[id]
    local flat,half=find_node(t,"ground")
    local elevated,half_e=find_node(t,"deck")
    local edge=border(t,flat,"asphalt",half-.3,half+.3)            -- asphalt -> kerb
    local kerb_end=border(t,flat,"kerb",edge+.05,half+1.5)         -- kerb -> ground
    check(edge>half-.1 and edge<half+.2 and near(kerb_end-edge,.45,.12),id..": the real borders: road edge at half width "..string.format("%+.3f",edge-half)..", the kerb is "..string.format("%.3f",kerb_end-edge).." m wide")
    check(flat and elevated,id..": the track has a flat place and an elevated one with the borders asphalt / kerb / ground and asphalt / kerb / deck")
    local function report(name,out)
        if TRACE then print(string.format("%-17s %-34s road %d kerb %d off %d metal %d starts, class changes %d, stops %d, steps %.3f/%.3f/%.3f",id,name,starts_of(out,"road"),starts_of(out,"kerb"),starts_of(out,"offroad"),starts_of(out,"metal"),out.changes,out.stops,out.step.road or 0,out.step.kerb or 0,out.step.offroad or 0)) end
    end
    -- a graze of the kerb for 0.08 s (shorter than the dwell): nothing is heard, no voice starts
    local graze=play(t,6,function(time) return (time>2 and time<2.08) and edge+.2 or 0 end,nil,flat)
    report("graze 0.08 s",graze)
    check(graze.changes==0 and starts_of(graze,"kerb")==0 and starts_of(graze,"offroad")==0 and (graze.peak.kerb or 0)<ground.SILENT and (graze.peak.offroad or 0)<ground.SILENT,id..": a graze of the kerb is not heard (peak "..tostring(graze.peak.kerb)..")")
    -- a kerb cut of 0.3 s is a change: one start, no step bigger than the fade allows
    local cut=play(t,8,function(time) return (time>2 and time<2.3) and edge+.2 or 0 end,nil,flat)
    report("kerb cut 0.3 s",cut)
    check(cut.changes==2 and starts_of(cut,"kerb")==1 and starts_of(cut,"offroad")==0 and (cut.peak.kerb or 0)>.2 and (cut.peak.offroad or 0)<ground.SILENT,id..": a cut of 0.3 s is the kerb, heard once ("..cut.changes.." changes, peak "..tostring(cut.peak.kerb)..")")
    check((cut.step.kerb or 0)<=.1 and (cut.step.road or 0)<=.1,id..": every level moves in steps of at most 0.1 per tick")
    -- riding the kerb for 3 s (the racing line over it): the kerb sound, once, and only the kerb: not the floor's rattle, no second voice for the same ground
    local ride=play(t,10,function(time) return (time>2 and time<5) and edge+.2 or 0 end,nil,flat)
    report("ride the kerb 3 s",ride)
    check(ride.changes==2 and ride.classes.kerb and not ride.classes.offroad and starts_of(ride,"kerb")==1 and starts_of(ride,"offroad")==0 and (ride.peak.kerb or 0)>.8,id..": three seconds on the kerb are one kerb voice at full level ("..tostring(ride.peak.kerb)..")")
    check((ride.peak.offroad or 0)<ground.SILENT and (ride.step.kerb or 0)<=.1,id..": and the floor's rattle is not heard on the kerb")
    -- leaving over the kerb at the speed a kart crosses it (lateral speed 1.5 / 3 / 6 m/s: the kerb is under the kart for 0.30 / 0.15 / 0.075 s): the ground the kart reaches is what is heard at the end;
    -- the kerb is heard on the way out only if the kart stays on it for the dwell, and nothing restarts
    for _,speed in ipairs({1.5,3,6}) do
        local out=play(t,10,function(time) return time<2 and 0 or math.min(edge+3,(time-2)*speed+edge-1.0) end,nil,flat)
        report(string.format("leave at %.1f m/s",speed),out)
        check(out.classes.offroad and starts_of(out,"offroad")==1 and starts_of(out,"kerb")<=1 and starts_of(out,"road")<=1 and out.stops<=starts_of(out,"road")+starts_of(out,"kerb")+starts_of(out,"offroad")-1,id..string.format(": leaving at %.1f m/s lands on the floor, one voice per ground, the grounds left are stopped once they have lingered (%d/%d/%d starts, %d stops)",speed,starts_of(out,"road"),starts_of(out,"kerb"),starts_of(out,"offroad"),out.stops))
        check((out.step.road or 0)<=.1 and (out.step.kerb or 0)<=.1 and (out.step.offroad or 0)<=.1,id..string.format(": leaving at %.1f m/s: every level moves in steps of at most 0.1 per tick",speed))
        if speed==1.5 then check((out.peak.kerb or 0)>.3,id..": a slow crossing is heard as the kerb ("..tostring(out.peak.kerb)..")") end
        if speed==6 then check((out.peak.kerb or 0)<.3,id..": a fast crossing hardly shows the kerb ("..tostring(out.peak.kerb)..")") end
    end
    -- weaving over the edge at the frequencies the kart can drive: road <-> kerb (0.6 m) and road <-> ground (3 m); the sound changes class with the kart, but no voice is restarted
    for _,weave in ipairs({{"road<->kerb 1.0 Hz",.3,1.0,"steady"},{"road<->kerb 1.7 Hz",.3,1.7,"steady"},{"road<->ground 0.77 Hz",1.5,.77,"steady"},{"road<->ground 0.4 Hz",1.5,.4,"visits"}}) do
        local out=play(t,20,function(time) return edge+weave[2]*math.sin(TWO_PI*weave[3]*time-math.pi/2) end,nil,flat)      -- starts on the road (a weave that starts exactly on the border would start on the kerb)
        report(weave[1],out)
        check(weave[3]<=max_weave(weave[2])+.01,id..": "..weave[1].." is a weave a kart can drive")
        if weave[4]=="steady" then
            -- the ground that was left is back before its voice has faded out and lingered (about 1.15 s): nothing restarts
            check(starts_of(out,"road")<=1 and starts_of(out,"kerb")<=1 and starts_of(out,"offroad")<=1 and out.stops==0,id..": "..weave[1]..": no voice starts twice and none stops ("..starts_of(out,"road").."/"..starts_of(out,"kerb").."/"..starts_of(out,"offroad").." starts, "..out.stops.." stops)")
        else
            -- a ground that was left for longer than the fade and the linger (1.25 s here) is stopped, and starts again when the kart comes back: one start per visit, never more
            local visits=math.floor(weave[3]*20)+1
            check(starts_of(out,"road")<=visits and starts_of(out,"kerb")<=visits and starts_of(out,"offroad")<=visits and out.stops<=starts_of(out,"road")+starts_of(out,"kerb")+starts_of(out,"offroad"),id..": "..weave[1]..": one start per visit at most ("..starts_of(out,"road").."/"..starts_of(out,"kerb").."/"..starts_of(out,"offroad").." starts for "..visits.." visits)")
        end
        check((out.step.road or 0)<=.1 and (out.step.kerb or 0)<=.1 and (out.step.offroad or 0)<=.1,id..": "..weave[1]..": every level moves in steps of at most 0.1 per tick")
    end
    -- a weave no kart can drive (24 g): the voices still do not restart
    local wild=play(t,20,function(time) return edge+1.5*math.sin(TWO_PI*2*time-math.pi/2) end,nil,flat)
    report("2 Hz x 3 m (impossible)",wild)
    check(starts_of(wild,"road")<=1 and starts_of(wild,"kerb")<=1 and starts_of(wild,"offroad")<=1 and wild.stops==0,id..": even a weave of 24 g restarts no voice")
    -- jitter of 3 cm on the road edge and on the kerb/ground border: the sound never changes class
    for _,edge in ipairs({{"jitter on the road edge",edge},{"jitter on kerb/ground",kerb_end}}) do
        local out=play(t,20,function(time) return edge[2]+.03*math.sin(TWO_PI*17*time+math.sin(time*7)) end,nil,flat)
        report(edge[1],out)
        check(out.changes==0 and out.stops==0,id..": "..edge[1]..": no class change, no stop ("..out.changes..")")
    end
    -- leaving the road for 3 s and coming back: each ground is started once per visit
    local leave=play(t,12,function(time) return (time>3 and time<6) and edge+3 or 0 end,nil,flat)
    report("leave for 3 s",leave)
    check(leave.changes==2 and starts_of(leave,"offroad")==1 and starts_of(leave,"road")<=2,id..": leaving the road for 3 s is two changes and one off-road start")
    -- the elevated run: the deck beside the kerb is the same sound as the ground
    local deck=play(t,6,function(time) return time>2 and half_e+1.5 or 0 end,nil,elevated)
    report("deck",deck)
    check(deck.material.deck and deck.classes.offroad and not deck.classes.kerb and not deck.material.ground,id..": beside the kerb on an elevated run is deck, and it rolls like off-road, not like the kerb")
    local floor=play(t,6,function(time) return time>2 and kerb_end+1 or 0 end,nil,flat)
    check(floor.material.ground and floor.classes.offroad and not floor.classes.kerb,id..": beside the kerb on a flat run is ground, and it rolls like off-road, not like the kerb")
    -- the drift loop is as loud on the kerb as on the floor (for everything but the rolling sound the kerb is off the road)
    local function drift_level(lateral)
        local levels,real_set,real_start,handles={}, audio.set_loop_gain, audio.start_loop,{}
        audio.start_loop=function(sound,owner) local h=real_start(sound,owner);if h then handles[h]=sound end;return h end
        audio.set_loop_gain=function(h,gain,...) if handles[h]=="drift_loop" then levels[#levels+1]=gain end;return real_set(h,gain,...) end
        local out=play(t,6,function() return lateral end,function(_,k) k.drifting=true;k.drift_tier=0 end,flat)
        audio.set_loop_gain,audio.start_loop=real_set,real_start
        return levels[#levels],out
    end
    local on_kerb,kerb_run=drift_level(edge+.2)
    local on_floor,floor_run=drift_level(kerb_end+1)
    -- the drift loop of S4-17: the ground sets how loud a hard slide is (.25 off the road), the slide model (slide.lua) scales it; this kart drifts at tier 0 without any slide: the veil of the floor
    local veil=.25*require("game.core.audio.slide").intensity(0,0,30)
    check(kerb_run.classes.kerb and floor_run.classes.offroad and on_kerb and on_floor and near(on_kerb,on_floor,1e-9) and near(on_kerb,veil,.002),id..": the drift loop is as loud on the kerb as on the floor ("..tostring(on_kerb).."/"..tostring(on_floor).." of "..veil..")")
    -- the air: a grounded flicker and a jump of 0.5 s every 3 s start the rolling sound once
    local flicker=play(t,20,function() return 0 end,function(_,k,time) k.grounded=math.sin(TWO_PI*4*time)>0 end,flat)
    check(starts_of(flicker,"road")==1 and flicker.stops==0,id..": a 4 Hz flicker of the ground contact starts one voice")
    local jumps=play(t,20,function() return 0 end,function(_,k,time) k.grounded=(time%3)>.5 end,flat)
    check(starts_of(jumps,"road")==1 and jumps.stops==0,id..": a jump of 0.5 s every 3 s starts one voice ("..starts_of(jumps,"road").." starts, "..jumps.stops.." stops)")
    local long=play(t,12,function() return 0 end,function(_,k,time) k.grounded=not (time>3 and time<6) end,flat)
    check(long.stops==1 and starts_of(long,"road")==2,id..": a flight of 3 s stops the voice once and starts it once on landing ("..starts_of(long,"road").." starts, "..long.stops.." stops)")
    -- the pit lane: asphalt in every sense, no change of sound
    local pit_place
    for _,sg in ipairs(t.track.pitlane and t.track.pitlane.segments or {}) do
        local x,z=sg.x+sg.dx*sg.length*.5,sg.z+sg.dz*sg.length*.5
        local node,_,distance=query.nearest(t.track,x,z)
        local k=kart_at(t,node,distance)
        k.x,k.z=x,z;k.surface=query.surface(t.track,x,z,k.y)
        if k.surface=="road" and distance>(t.track.points[node].width or t.track.width)/2 and material.of(t.track,k,nil,t.metal)=="pit" then pit_place={x=x,z=z,y=k.y,node=node,lateral=distance};break end
    end
    check(pit_place~=nil,id..": a place in the pit lane was found")
    if pit_place then
        local pit=play(t,6,function(time) return time>2 and 0 or 0 end,function(_,k,time)
            if time>2 then k.x,k.z,k.y,k.track_node,k.track_lateral=pit_place.x,pit_place.z,pit_place.y,pit_place.node,pit_place.lateral;k.surface="road" end
        end,flat)
        check(pit.material.pit and pit.changes==0 and starts_of(pit,"offroad")==0,id..": the pit lane rolls like the road, the sound does not change")
    end
    -- the shortcut routes: a route that is not metal rolls like the road; a metal route like metal, and only on a track that has one
    local metal_starts=0
    for _,route in ipairs(t.track.shortcuts or {}) do
        local is_metal=t.metal[route.id] or false
        local out=play(t,20,function() return 0 end,function(session,_,time) session.routes[1].active=(math.sin(TWO_PI*.5*time)>0) and {id=route.id} or nil end,flat)
        report("route "..route.id..(is_metal and " (metal)" or ""),out)
        if is_metal then
            check(out.material.metal and starts_of(out,"metal")==1 and starts_of(out,"road")<=1 and out.stops==0,id..": metal route "..route.id..": the metal sound starts once, no voice restarts ("..starts_of(out,"metal").."/"..starts_of(out,"road")..")")
        else
            check(out.material.route and not out.material.metal and out.changes==0 and starts_of(out,"metal")==0,id..": route "..route.id.." is not metal: it rolls like the road")
        end
        metal_starts=metal_starts+starts_of(out,"metal")
    end
    local metal_count=0;for _ in pairs(t.metal) do metal_count=metal_count+1 end
    check(metal_count==METAL_ROUTES[id],id..": "..metal_count.." metal routes in the audio world")
    check(METAL_ROUTES[id]>0 or metal_starts==0,id..": a track without a metal route never plays the metal sound")
    for route_id in pairs(t.metal) do
        local found=false;for _,route in ipairs(t.track.shortcuts or {}) do if route.id==route_id then found=true end end
        check(found,id..": the metal route "..route_id.." is a real shortcut of the track (otherwise the metal sound could never play)")
    end
end

-- 3. fallbacks through the emitter ----------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    audio.attach("race","main:/main#")
    local t=TRACKS.iron_chorus
    local session=runtime.new(t.world,t.track,harness.environment(t.track))
    session.race.phase="racing"
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local k=session.karts[1];k.speed=30;k.grounded=true
    -- no track position yet (before the race manager has stepped): an off-road kart is on the ground, a road kart on the asphalt
    k.track_node,k.track_lateral=nil,nil;k.surface="offroad"
    for _=1,30 do feedback.step(state,session,DT) end
    check(state.surface=="offroad" and state.material=="ground","an off-road kart without a position rolls like off-road ("..tostring(state.material)..")")
    k.surface="road"
    for _=1,30 do feedback.step(state,session,DT) end
    check(state.surface=="road" and state.material=="asphalt","and back on the road")
    -- no surface word at all
    k.surface=nil
    local ok,err=pcall(function() for _=1,30 do feedback.step(state,session,DT) end end)
    check(ok,"a kart without a surface word does not raise ("..tostring(err)..")")
    k.surface="road"
    -- no routes table, no track points: the handling's word decides
    local saved_routes,saved_track=session.routes,session.track
    session.routes=nil
    ok,err=pcall(function() for _=1,30 do feedback.step(state,session,DT) end end)
    check(ok,"a session without routes does not raise ("..tostring(err)..")")
    session.routes=saved_routes
    session.track={laps=3}
    k.surface="offroad"
    ok,err=pcall(function() for _=1,40 do feedback.step(state,session,DT) end end)
    check(ok and state.material==nil and state.surface=="offroad","a session without track points falls back to the handling's word ("..tostring(err)..")")
    session.track=saved_track
    k.surface="road"
    for _=1,40 do feedback.step(state,session,DT) end
    check(state.surface=="road","and recovers")
    -- an unknown material from a future track builder is the handling's word
    local real=material.of
    material.of=function() return "lava" end
    k.surface="offroad"
    for _=1,40 do feedback.step(state,session,DT) end
    check(state.surface=="offroad","an unknown material rolls like the handling's word")
    material.of=function() return nil end
    k.surface="road"
    for _=1,40 do feedback.step(state,session,DT) end
    check(state.surface=="road","a missing material rolls like the road")
    material.of=real
    audio.detach("race")
end

-- a real recording of the engine: the surface word of a kart in the real Bullet scene (tests/fixtures/audio_drive_state_engine_wallhit.csv, 20 Hz, 201 rows, one real change road -> offroad)
do
    local file=assert(io.open("tests/fixtures/audio_drive_state_engine_wallhit.csv","r"))
    local header,words=nil,{}
    for line in file:lines() do
        if line:sub(1,1)~="#" then
            local cells={};for cell in line:gmatch("[^,]+") do cells[#cells+1]=cell end
            if not header then header={};for i,name in ipairs(cells) do header[name]=i end
            else words[#words+1]=cells[header.surface] end
        end
    end
    file:close()
    check(#words==201,"the recording has 201 rows ("..#words..")")
    local raw_change
    for i=2,#words do if words[i]~=words[i-1] then check(raw_change==nil,"the recording has exactly one change");raw_change=i end end
    check(raw_change~=nil and words[1]=="road" and words[#words]=="offroad","a real change from road to off-road")
    local g2=ground.new()
    local committed
    for i,word in ipairs(words) do
        local before=g2.class
        ground.commit(g2,ground.class_of(nil,word),.05)
        if g2.class~=before then check(committed==nil,"one committed change");committed=i end
    end
    check(committed and committed-raw_change<=math.ceil(ground.DWELL/.05),"the sound follows the real change within the dwell ("..tostring(committed and committed-raw_change).." ticks of 0.05 s)")
    check(g2.class=="offroad","and ends on off-road")
end

-- 4. the weather under the kart ------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local track={length=1000,width=12,points={},ai_path={}}
    for i=1,100 do track.points[i]={x=(i-1)*10,y=0,z=0,distance=(i-1)*10,width=12,length=10};track.ai_path[i]={lane=0} end
    local function weather(over)
        local w={enabled=true,profile={ladder="rain"},road_wetness=0,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=0,wet_cap=0,snow_cap=0,cloud_amount=.2,warm=0,
            gameplay=gameplay.new(),shelter=0}
        for key,value in pairs(over or {}) do w[key]=value end
        return w
    end
    local function session_of(w,z,kart)
        return {weather=w,surface=z,track=track,karts={kart},bus=events.new()}
    end
    local function kart(node,over)
        local k={x=(node-1)*10,y=.28,z=0,yaw=0,speed=26,grounded=true,surface="road",drifting=false,track_node=node,track_distance=(node-1)*10,track_lateral=0}
        for key,value in pairs(over or {}) do k[key]=value end
        return k
    end
    local function run(state,session,seconds,ground_class) for _=1,math.floor(seconds*60) do weather_audio.step(state,session,DT,ground_class) end end
    -- the global weather says wet, the road under the kart says dry (the line has dried): no hiss
    local w=weather({road_wetness=.9})
    local z=lines.build(track,w,{})
    for _,sec in ipairs(z.sec) do sec.wet={0,0} end
    local s=session_of(w,z,kart(10))
    local state=weather_audio.new(s);run(state,s,4,"road")
    check(state.loops.tire.gain<.02,"the global weather is wet, the road under the kart is dry: no hiss ("..state.loops.tire.gain..")")
    -- the road under the kart is wet
    for _,sec in ipairs(z.sec) do sec.wet={.9,.9} end
    run(state,s,4,"road")
    check(state.loops.tire.gain>.4,"a wet road under the kart hisses ("..state.loops.tire.gain..")")
    -- the same wet road, a different place: the numbers come from the kart's own section
    for i,sec in ipairs(z.sec) do sec.wet=(i<=3) and {0,0} or {.9,.9} end
    s.karts[1]=kart(5)         -- section 1 (nodes 1..)
    state=weather_audio.new(s);run(state,s,4,"road")
    check(state.loops.tire.gain<.02,"section 1 is dry")
    s.karts[1]=kart(95);s.karts[1].track_distance=950
    run(state,s,4,"road")
    check(state.loops.tire.gain>.4,"and a section further on is wet")
    -- an ice spot counts as snow (the grip does the same): the swish, never the hiss
    for _,sec in ipairs(z.sec) do sec.wet={.9,.9};sec.snow={0,0};sec.ice=.8 end
    s.karts[1]=kart(10)
    state=weather_audio.new(s);run(state,s,4,"road")
    check(state.loops.snow.gain>.4 and state.loops.tire.gain<.02,"an ice spot swishes like snow, the wet hiss gives way ("..state.loops.snow.gain..")")
    -- S4-26: and it is ice, not snow: the same loop at a higher pitch (weather.lua ICE_PITCH, 1 + 0.3 x ice); a snow road without ice keeps the old pitch
    check(state.snow_pitch>1.2 and state.snow_pitch<=1.3+1e-6,"an ice spot lifts the swish's pitch ("..state.snow_pitch..")")
    for _,sec in ipairs(z.sec) do sec.snow={.8,.8};sec.ice=0 end
    run(state,s,6,"road")
    check(state.snow_pitch<1.02,"snow without ice: the pitch is back at 1 ("..state.snow_pitch..")")
    for _,sec in ipairs(z.sec) do sec.ice=0;sec.snow={.8,.8};sec.packed={.8,.8} end
    run(state,s,4,"road")
    check(state.loops.snow.gain>.4 and state.loops.tire.gain<.02,"packed snow swishes")
    -- beside the road, in the air: nothing
    run(state,s,4,"offroad")
    check(state.loops.snow.gain<.02,"the committed ground says off-road: no swish")
    run(state,s,4,"road");run(state,s,4,"kerb")
    check(state.loops.snow.gain<.02,"the committed ground says kerb: it is off the road like the floor, no swish")
    for _,sec in ipairs(z.sec) do sec.ice=0;sec.snow={0,0};sec.packed={0,0};sec.wet={.9,.9} end
    run(state,s,4,"road");check(state.loops.tire.gain>.4,"the wet hiss is back on the road ("..state.loops.tire.gain..")")
    run(state,s,4,"kerb");check(state.loops.tire.gain<.02,"and gone on the kerb ("..state.loops.tire.gain..")")
    for _,sec in ipairs(z.sec) do sec.ice=0;sec.snow={.8,.8};sec.packed={.8,.8};sec.wet={.9,.9} end
    run(state,s,4,"road");s.karts[1].grounded=false;run(state,s,4,"road")
    check(state.loops.snow.gain<.02,"in the air: no swish")
    -- without the committed class the kart's own surface word decides (the old call)
    s.karts[1].grounded=true;s.karts[1].surface="offroad"
    run(state,s,4)
    check(state.loops.snow.gain<.02,"without a committed ground the handling's word decides")
    s.karts[1].surface="road"
    -- the global weather is the fallback: no local surface, no track position, a locked developer weather
    local global=weather({road_wetness=.9})
    local fallback={session_of(global,nil,kart(10)),session_of(global,z,kart(10,{track_node=false})),session_of(weather({road_wetness=.9,lock={wetness=.9}}),z,kart(10))}
    for i,sess in ipairs(fallback) do
        if sess.karts[1].track_node==false then sess.karts[1].track_node=nil end
        for _,sec in ipairs(z.sec) do sec.wet={0,0};sec.snow={0,0};sec.ice=0;sec.packed={0,0} end
        local st=weather_audio.new(sess);run(st,sess,4,"road")
        check(st.loops.tire.gain>.4,"fallback "..i..": the global weather is used ("..st.loops.tire.gain..")")
    end
    -- continuity: crossing from a dry section into a wet one never steps
    for i,sec in ipairs(z.sec) do sec.wet=(i<=4) and {0,0} or {.9,.9};sec.snow={0,0} end
    local k=kart(1);local sess=session_of(global,z,k);global.road_wetness=0
    local st=weather_audio.new(sess);run(st,sess,3,"road")
    local last,biggest=st.loops.tire.gain,0
    for node=1,100 do
        k.track_node=node;k.track_distance=(node-1)*10
        for _=1,20 do weather_audio.step(st,sess,DT,"road");local d=math.abs(st.loops.tire.gain-last);if d>biggest then biggest=d end;last=st.loops.tire.gain end
    end
    -- the loop follows its target with a time constant of 0.5 s (weather.lua FADE): a jump of the target (up to 1.2) can move the level by 1.2 x (1 - e^(-dt/0.5)) per tick and by no more
    local allowed=1.2*(1-math.exp(-DT/.5))
    check(biggest<=allowed,"crossing a border between a dry and a wet section moves the hiss no faster than its own smoothing allows ("..biggest.." of "..allowed..")")
end

-- 5. a real lap on every track ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
if not SKIP_REAL_LAP then
    for _,id in ipairs(IDS) do
        local t=TRACKS[id]
        audio.attach("race","main:/main#")
        local state,reference={}, {}
        local ticks,worst,changes=0,0,0
        local ref={road=0,metal=0,offroad=0,kerb=0}
        local result=harness.run{world=t.world,track=t.track,laps=1,max_time=330,on_tick=function(session,k,tick)
            if not state.s then state.s=feedback.bind(session,1,{discovered={},remix={},routes={}}) end
            feedback.step(state.s,session,DT)
            if session.race.phase~="racing" then return end
            ticks=ticks+1
            -- the rolling level as it was before this package: the handling's word, the metal override, a first-order follow with 0.15 s
            local surface=k.surface
            local active=session.routes[1].active
            if active and t.metal[active.id] then surface="metal" end
            for class,config in pairs(surfaces) do
                local target=(k.grounded and surface==class) and math.min(1,k.speed/35)*config.gain or 0
                ref[class]=ref[class]+(target-ref[class])*(1-math.exp(-DT/.15))
                local d=math.abs(ref[class]-state.s.rolling[class]);if d>worst then worst=d end
            end
            if state.last and state.last~=state.s.surface then changes=changes+1 end
            state.last=state.s.surface
        end}
        check(result.finished and ticks>3000,id..": a lap of "..ticks.." racing ticks went through the emitter")
        check(worst<1e-9,id..": the rolling level on a real lap is exactly what it was before ("..worst..")")
        check(changes==0,id..": the AI stays on one ground for the whole lap ("..changes.." changes)")
        audio.detach("race")
    end
    -- the simulation is not touched: the same twelve-kart race with and without the whole ground and weather audio asked every step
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
                feedback.step(fb,session,DT);weather_audio.step(wx,session,DT,fb.surface)
            end
        end
        local sum=0
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw end
        audio.detach("race")
        return sum
    end
    local a,b=race(false),race(true)
    check(a==b,"the race is the same with and without the ground and weather audio ("..a.." / "..b..")")
end

print("AUDIO SURFACE MATRIX PASS: "..checks.." checks"..(SKIP_REAL_LAP and "" or " incl. a real lap on every track and the isolation of the simulation"))
