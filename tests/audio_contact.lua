-- S4-19: collisions and wall contacts as the sound follows them (game/core/audio/contact.lua, rivals.lua; wired in feedback.lua and session.lua). What is tested:
--   1. the pure rules: the numbers are the Sprint-3 spark cue's own (vfx.json), the class of an impact, the CONTINUOUS strength (no step where the sample changes), the pitch, the scrape level, the props;
--   2. the emitter: one press is one knock whatever the contact id and however many events the physics sends, two bodies at one instant, a rebound, a clank inside the cooldown, an escalation, a kart against a
--      wall at once, a sandwich of karts, the material of the wall, kart against kart, a clock that goes back, an event below the light class;
--   3. the REAL voice service (a clank is one voice, the cooldown of the service agrees with ours) and the scrape loop (swells in, dies away, follows the speed, one voice, darker on stone);
--   4. the REAL streams of the engine (tests/fixtures/audio_contact_engine_*.csv, cut from AUDIO_CONTACT lines by tools/audio_pipeline/contact_stream.py): one clank per press, none for a press that goes on,
--      and in step with the Sprint-3 sparks (the same events through the real cue gate);
--   5. the feedback binding on a real session: the material from the road node (stone at the Cathedral, ice on Frostfire Run, metal elsewhere), a prop by its name, the other drivers' events;
--   6. the rivals: the nearest two within 50 m, positional, one budget with the landings, nothing from far away, one cue for a collision of two rivals, none twice for a collision with the player;
--   7. the REAL kart-kart contact of the race (race/contact.lua): sustained overlap, a sandwich, a bounce, a scrum of twelve karts: bounded sound, no false impact, the simulation untouched;
--   8. the AI field for N seconds (CONTACT_SECONDS, default 60; the evidence run uses 11 laps) and the two interpreter lanes.
-- SKIP_REAL_LAP=true skips part 8 (the second interpreter lane); CONTACT_TRACE=true prints the tables; CONTACT_SECONDS=<n> sets the length of the field run, CONTACT_TRACK="<id>" its track and CONTACT_LAPS=<n> runs
-- whole laps instead (the evidence run: eleven laps of one track).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local started=0
sound={set_group_gain=function() end,pause=function() end,play=function() started=started+1;return started end,stop=function() end,set_gain=function() end,set_pan=function() end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local TRACE=CONTACT_TRACE

local audio=require "game.core.audio.service"
local voices=audio.voices
local contact=require "game.core.audio.contact"
local rivals=require "game.core.audio.rivals"
local air=require "game.core.audio.air"
local feedback=require "game.core.audio.feedback"
local events=require "game.core.audio.events"
local vfx=require "game.content.foundation.vfx"
local gate=require "game.core.feedback.gate"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local race_contact=require "game.core.race.contact"
local harness=require "tests.lap_harness"
local material=require "game.core.track.material"
local TRACKS={}
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local item=catalog.track(id)
    TRACKS[id]={id=id,item=item,track=require(item.runtime_module),world=overlay.apply(catalog.world(item.world_id).config,item.overlay)}
end

-- 1. the pure rules ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local wall,scrape=vfx.profiles.collision_wall,vfx.profiles.wall_scrape
check(contact.LIGHT==wall.classes[1].from and contact.MEDIUM==wall.classes[2].from and contact.HEAVY==wall.classes[3].from,"the classes are the Sprint-3 cue's own (2 / 5 / 10 m/s)")
check(contact.LIGHT==2 and contact.MEDIUM==5 and contact.HEAVY==10,"and they are the classes the audio always had")
check(contact.GAP==wall.gap and contact.COOLDOWN==wall.cooldown and contact.GAP==vfx.profiles.collision_kart.gap and contact.COOLDOWN==vfx.profiles.collision_kart.cooldown,"so are the quiet gap and the cooldown, for walls and for karts")
check(contact.SCRAPE_FROM==scrape.classes[1].from and contact.SCRAPE_FULL==scrape.classes[2].from and contact.SCRAPE_GAP==scrape.gap,"and the scrape's from, whole and tail")
check(contact.impact_class(1.99)==nil and contact.impact_class(2)=="light" and contact.impact_class(4.99)=="light" and contact.impact_class(5)=="medium" and contact.impact_class(9.99)=="medium" and contact.impact_class(10)=="heavy","the class of an impact")
-- the strength follows the impact continuously (the old gain stepped 0.5 / 0.78 / 1.0 at the class borders)
local last,lastpitch=-1,9
for i=0,3000 do
    local impact=i*.01
    local g,p=contact.hit_gain(impact),contact.hit_pitch(impact)
    check(g>=last-1e-12 and g<=1+1e-12,"the gain never falls and never passes 1");last=g
    if impact>=contact.LIGHT then check(p<=lastpitch+1e-12 or lastpitch==9,"a harder knock is never higher");lastpitch=p end
end
check(contact.hit_gain(1.99)==0 and near(contact.hit_gain(2),contact.FLOOR) and near(contact.hit_gain(12),1) and near(contact.hit_gain(40),1),"nothing below the light class, the floor at 2 m/s, the whole from 12")
for _,border in ipairs({contact.MEDIUM,contact.HEAVY}) do
    check(math.abs(contact.hit_gain(border+.01)-contact.hit_gain(border-.01))<.01 and math.abs(contact.hit_pitch(border+.01)-contact.hit_pitch(border-.01))<.01,"no step in gain or pitch at "..border.." m/s (the sample changes there, the level does not jump)")
end
-- it keeps the old level at the middle of each class (3.5 / 7.5 / 12 m/s were 0.5 / 0.78 / 1.0)
check(near(contact.hit_gain(3.5),.5,.06) and near(contact.hit_gain(7.5),.78,.06) and near(contact.hit_gain(12),1,.01),"and is where the old class gains were at the middle of each class")
check(near(contact.hit_pitch(2),contact.PITCH_LIGHT) and near(contact.hit_pitch(12),contact.PITCH_HEAVY) and contact.hit_pitch(2)>contact.hit_pitch(12),"a light knock is higher than a hard one")
check(contact.scrape_level(3.99)==0 and near(contact.scrape_level(4),contact.SCRAPE_FLOOR) and near(contact.scrape_level(10),1) and near(contact.scrape_level(30),1),"the scrape: nothing below 4 m/s, the floor at 4, the whole from 10")
last=-1
for i=0,2000 do local t=i*.01;local l=contact.scrape_level(t);check(l>=last-1e-12,"the scrape level never falls with the speed");last=l end
-- the props
check(contact.prop_style("hash: [/circuit/wall295]")==nil and contact.prop_style("wall295")==nil and contact.prop_style(nil)==nil and contact.prop_style(7)==nil and contact.prop_style("kart:1:3")==nil,"a wall, a kart, nothing: no prop")
check(contact.prop_style("hash: [/circuit/landmark_cut_crate_1_body]")=="metal" and contact.prop_style("hash: [/circuit/landmark_start_gantry_1_solid2]")=="metal","a crate and a gantry are metal")
check(contact.prop_style("landmark_mouth_crystal_2_body")=="ice" and contact.prop_style("landmark_debris_3_body")=="stone","a crystal is ice, debris is stone")
for style,def in pairs(contact.STYLES) do
    check(style=="metal" or style=="rail" or style=="heavy" or style=="stone" or style=="ice","a known wall style: "..style)
    if def.sound then check(audio.voices and require("game.content.audio.sounds")[def.sound]~=nil,"the sound of "..style.." is registered ("..def.sound..")") end
end
for _,style in ipairs({"metal","rail","heavy","stone","ice"}) do check(contact.STYLES[style]~=nil,"every style of the Sprint-3 walls has a sound ("..style..")") end
for name in pairs(vfx.sparks.walls.styles) do check(contact.STYLES[name]~=nil,"the styles are the sparks' own: "..name) end

-- 2. the emitter ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- a rig: a contact state whose clanks are collected, stepped at 60 Hz; `script(time)` sends the events of this frame
local function rig(env)
    local out={clanks={},now=0}
    env=env or {}
    local style=env.style
    out.state=contact.new(1,1,{style=style,scrape=env.scrape,emit=function(sound_id,gain,pitch,other) out.clanks[#out.clanks+1]={t=out.now,sound=sound_id,gain=gain,pitch=pitch};return true end})
    function out.hit(data) contact.hit(out.state,data,out.now) end
    function out.frame() contact.step(out.state,out.now,DT) end
    function out.run(seconds,script,t0)
        t0=t0 or 1
        for i=0,math.floor(seconds*60) do
            out.now=t0+i*DT
            script(out.now-t0,i)
            out.frame()
        end
    end
    return out
end
local function wallhit(impact,id,tangent) return {kind="barrier",driver_id=1,contact_id=id or "wall1",impact_speed=impact,tangent_speed=tangent or 0} end
-- one press: 90 events over 1.5 s, the impact dying away, the id changing three times: ONE clank, as hard as the first event
do
    local r=rig()
    local first,at
    r.run(2,function(t,i)
        if i>=12 and i<102 then
            local impact=8.8*math.exp(-(i-12)*DT*9)
            if not first then first,at=impact,r.now end
            r.hit(wallhit(impact,"wall"..(300+math.floor((i-12)/30)),12))
        end
    end)
    check(#r.clanks==1 and r.clanks[1].sound=="collision_medium" and near(r.clanks[1].gain,contact.hit_gain(first)),"one press with 90 events, the impact dying away, the contact id changing: one medium clank at its impact ("..#r.clanks..")")
    check(near(r.clanks[1].t,at,1e-9),"at the first event, no later")
    check(r.state.counts.episodes==1 and r.state.counts.hits==1 and r.state.counts.events==90,"counted: one episode, one hit, "..r.state.counts.events.." events")
end
-- two bodies at one instant (a corner: wall605 and wall606 and a prop): ONE clank, as hard as the hardest of them, whatever the order
for _,order in ipairs({{2.15,3.06,2.4},{3.06,2.15,2.4},{2.4,3.06,2.15}}) do
    local r=rig()
    r.run(.5,function(t,i) if i==10 then for n,impact in ipairs(order) do r.hit(wallhit(impact,"wall60"..n)) end end end)
    check(#r.clanks==1 and near(r.clanks[1].gain,contact.hit_gain(3.06)),"two or three bodies at one instant are one clank at the hardest ("..order[1].."/"..order[2].."/"..order[3]..")")
end
-- a rebound: the impact dies away below 1 m/s and comes back above 2 after the cooldown: a second knock; inside the cooldown: held
do
    local r=rig()
    r.run(3,function(t,i)
        if t<.1 then r.hit(wallhit(8)) elseif t<.4 then r.hit(wallhit(.4)) elseif t>=.5 and t<.6 then r.hit(wallhit(3)) elseif t>=.6 and t<.9 then r.hit(wallhit(.3)) elseif t>=.95 and t<1.2 then r.hit(wallhit(4.1)) end
    end)
    check(#r.clanks==3 and r.state.counts.held==0,"a rebound is a new knock whenever the impact has died away first, 0.5 s and 0.95 s after the first one ("..#r.clanks.." clanks)")
end
do
    local r=rig()
    r.run(2,function(t,i) if t<.05 then r.hit(wallhit(8)) elseif t<.1 then r.hit(wallhit(.4)) elseif t>=.15 and t<.2 then r.hit(wallhit(3)) elseif t>=.2 and t<.3 then r.hit(wallhit(.3)) elseif t>=.4 and t<.45 then r.hit(wallhit(3)) end end)
    check(#r.clanks==2 and r.state.counts.held==1,"a rebound 0.15 s after the first knock is held by the cooldown (a stack of two clanks), one 0.4 s after plays ("..#r.clanks.." clanks, "..r.state.counts.held.." held)")
end
-- a knock that merely goes on is no new knock: the impact stays above the rearm level for a second
do
    local r=rig()
    r.run(2,function(t,i) if t<1.2 then r.hit(wallhit(2.5+.5*math.sin(t*20))) end end)
    check(#r.clanks==1 and r.state.counts.deduped>=60,"a kart pushing against a wall (the impact stays above 2 m/s for 1.2 s) is one clank ("..#r.clanks..", deduped "..r.state.counts.deduped..")")
end
-- the cooldown and the escalation: a harder knock inside it is heard when it is clearly harder (1.6 times), a similar or weaker one is not
do
    local r=rig()
    r.run(2,function(t,i) if i==10 then r.hit(wallhit(2.5)) end;if i==20 then r.hit(wallhit(3.5)) end end)
    check(#r.clanks==1,"a similar knock 0.17 s after a light one is held back")
    r=rig()
    r.run(2,function(t,i) if i==10 then r.hit(wallhit(2.5)) end;if i==20 then r.hit(wallhit(2.6)) end;r.state.wall.armed=true end)
    check(#r.clanks==1,"even a re-armed one")
    r=rig()
    r.run(2,function(t,i) if i==10 then r.hit(wallhit(2.5)) end;if i==13 then r.hit(wallhit(.2)) end;if i==20 then r.hit(wallhit(14)) end end)
    check(#r.clanks==2 and r.clanks[2].sound=="collision_heavy" and r.state.counts.escalated==1,"a crash of 14 m/s 0.17 s after a tap of 2.5 is heard too ("..#r.clanks.." clanks, escalated "..r.state.counts.escalated..")")
    r=rig()
    r.run(2,function(t,i) if i==10 then r.hit(wallhit(14)) end;if i==13 then r.hit(wallhit(.2)) end;if i==20 then r.hit(wallhit(2.5)) end end)
    check(#r.clanks==1 and r.state.counts.held==1,"and a tap after a crash is not")
end
-- a press that goes on with a second, MUCH harder collision (another kart, measured in the engine: a ram of 5.8 m/s and 0.1 s later a crash of 20.4 m/s with a second kart, the events of both never stopped):
-- both are heard; a similar one (the same class) or a weaker one is not
do
    local function press(first,second,delay)
        local r=rig()
        r.run(2,function(t,i)
            if i>=10 and i<40 then r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=first*math.exp(-(i-10)*DT*9)}) end
            if i>=10+delay and i<40+delay then r.hit({kind="kart",driver_id=1,other_id=9,contact_id="kart:1:9",impact_speed=second*math.exp(-(i-10-delay)*DT*9)}) end
        end)
        return r
    end
    local r=press(5.8,20.4,6)
    check(#r.clanks==2 and r.clanks[1].sound=="collision_medium" and r.clanks[2].sound=="collision_heavy" and r.state.counts.escalated==1 and near(r.clanks[2].t-r.clanks[1].t,.1,.001),"a ram of 5.8 and 0.1 s later a crash of 20.4 m/s with another kart: both are heard ("..#r.clanks..", escalated "..r.state.counts.escalated..")")
    r=press(5.8,8,6)
    check(#r.clanks==1 and r.state.counts.escalated==0,"a similar second collision (8 after 5.8, the same class) is part of the press")
    r=press(20.4,5.8,6)
    check(#r.clanks==1,"and a weaker one after a crash is too")
    r=press(5.8,20.4,40)
    check(#r.clanks==2 and r.state.counts.escalated==0,"a crash 0.67 s after the ram is a knock of its own, not an escalation")
    r=press(2.5,4.1,6)
    check(#r.clanks==1,"4.1 after 2.5 is not 1.6 times harder in a higher class: one clank")
end
-- a kart against a wall in the same frame as a kart against a kart: the harder one only
do
    local r=rig()
    r.run(.5,function(t,i) if i==10 then r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=3});r.hit(wallhit(9,"wall7")) end end)
    check(#r.clanks==1 and r.clanks[1].sound=="collision_medium","a wall (9 m/s) and a kart (3 m/s) in one frame: the wall's clank only ("..#r.clanks..")")
    r=rig()
    r.run(.5,function(t,i) if i==10 then r.hit(wallhit(3,"wall7"));r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=9}) end end)
    check(#r.clanks==1 and r.clanks[1].sound=="collision_medium" and r.state.counts.karts==1 and r.state.counts.held==1,"and the kart's, when it is the harder one ("..#r.clanks..")")
end
-- a sandwich: two karts at once (both pairs of one driver) are one clank, however long they overlap
do
    local r=rig()
    r.run(2,function(t,i) if t<1 then r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=6*math.exp(-t*5)});r.hit({kind="kart",driver_id=1,other_id=3,contact_id="kart:1:3",impact_speed=4*math.exp(-t*5)}) end end)
    check(#r.clanks==1 and r.state.counts.karts==1 and near(r.clanks[1].gain,contact.hit_gain(6)*contact.KART_GAIN),"a sandwich of two karts: one clank at the harder impact, a little lighter ("..#r.clanks..")")
end
-- kart against kart is higher and lighter than a wall at the same impact, wall and kart are told apart
do
    local a,b=rig(),rig()
    a.run(.3,function(t,i) if i==5 then a.hit(wallhit(8)) end end)
    b.run(.3,function(t,i) if i==5 then b.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=8}) end end)
    check(a.clanks[1].sound==b.clanks[1].sound and b.clanks[1].pitch>a.clanks[1].pitch*1.1 and b.clanks[1].gain<a.clanks[1].gain,"kart against kart sounds higher ("..string.format("%.2f against %.2f",b.clanks[1].pitch,a.clanks[1].pitch)..") and a little lighter than a wall")
end
-- below the light class nothing: not a tap at 1.9 m/s, not a thousand of them
do
    local r=rig()
    r.run(3,function(t,i) r.hit(wallhit(1.9));r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=1.99}) end)
    check(#r.clanks==0 and r.state.counts.hits==0,"1.99 m/s is no collision, however often it is sent")
end
-- the material: the sample by the wall, a prop by its name
do
    local function with(style,id)
        local r=rig({style=function(contact_id) return style end})
        r.run(.3,function(t,i) if i==5 then r.hit(wallhit(8,id or "wall1")) end end)
        return r.clanks[1],r.state.counts
    end
    local metal,rail,heavy,stone,ice=with("metal"),with("rail"),with("heavy"),with("stone"),with("ice")
    check(metal.sound=="collision_medium" and rail.sound=="collision_medium" and heavy.sound=="collision_medium","metal, rail and heavy walls: the class set")
    check(stone.sound=="wall_stone_hit" and ice.sound=="wall_ice_hit","a stone wall and an ice wall have their own samples")
    check(near(stone.gain,metal.gain) and near(ice.pitch,metal.pitch),"at the same strength")
    local _,counts=with("stone")
    check(counts.stone==1 and counts.ice==0 and counts.walls==1,"counted by material")
    local c,counts2=with("metal","hash: [/circuit/landmark_cut_crate_1_body]")
    check(c.sound=="collision_medium" and counts2.props==1,"a prop is counted as a prop")
    check(with(nil).sound=="collision_medium","a state without a material resolver is metal")
    check(with("lava").sound=="collision_medium","an unknown material is metal")
end
-- every class of an impact picks its sample (the class set) for walls
for impact,expect in pairs({[2]="collision_light",[4.99]="collision_light",[5]="collision_medium",[9.99]="collision_medium",[10]="collision_heavy",[30]="collision_heavy"}) do
    local r=rig()
    r.run(.3,function(t,i) if i==5 then r.hit(wallhit(impact)) end end)
    check(r.clanks[1] and r.clanks[1].sound==expect,"an impact of "..impact.." m/s is "..expect)
end
-- a clock that goes back (a restart of the race): the first press of the new race is heard
do
    local r=rig()
    r.run(.5,function(t,i) if i==5 then r.hit(wallhit(8)) end end,100)
    r.run(.5,function(t,i) if i==5 then r.hit(wallhit(8)) end end,1)
    check(#r.clanks==2,"after the clock went back from 100 s to 1 s the next press is heard ("..#r.clanks..")")
end
-- events of another kind or without data cost nothing and break nothing
do
    local r=rig()
    r.run(.5,function(t,i) if i==5 then r.hit({}) ;r.hit({kind="barrier"});r.hit({kind="kart"}) end end)
    check(#r.clanks==0,"an event without an impact is no collision")
end


-- 3. the real voice service and the scrape loop --------------------------------------------------------------------------------------------------------------------------------------------------
-- A state with the default emitter (audio.play_sfx on the real service): the clank and the scrape loop as the voices see them.
local function real(env)
    audio.attach("race","main:/main#")
    local out={clanks={},gain={},pitch={},starts=0,stops=0,biggest=0,peak=0,handles={},now=0,prev=0}
    local real_sfx,real_start,real_gain,real_pitch,real_stop=audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.set_loop_pitch,audio.stop_loop
    audio.play_sfx=function(id,o) if id:find("^collision_") or id:find("^wall_") then out.clanks[#out.clanks+1]={t=out.now,sound=id,gain=o and o.gain,pitch=o and o.pitch} end;return real_sfx(id,o) end
    audio.start_loop=function(id,owner) local before=voices.loop_started;local h=real_start(id,owner);if h then out.handles[h]=id end;if id=="scrape" and voices.loop_started>before then out.starts=out.starts+1 end;return h end
    audio.set_loop_gain=function(h,g,...) if out.handles[h]=="scrape" then out.live=g;out.peak=math.max(out.peak,g) end;return real_gain(h,g,...) end
    audio.set_loop_pitch=function(h,p,...) if out.handles[h]=="scrape" then out.live_pitch=p end;return real_pitch(h,p,...) end
    audio.stop_loop=function(h,...) if out.handles[h]=="scrape" then out.stops=out.stops+1;out.stop_level=out.last end;return real_stop(h,...) end
    out.state=contact.new(1,1,env)
    function out.hit(data) contact.hit(out.state,data,out.now) end
    function out.run(seconds,script,t0)
        t0=t0 or 1
        for i=0,math.floor(seconds*60) do
            out.now=t0+i*DT
            script(out.now-t0,i)
            out.live=nil
            contact.step(out.state,out.now,DT);audio.update(DT)
            local g=out.live or 0
            out.gain[#out.gain+1]=g;out.pitch[#out.pitch+1]=out.live_pitch
            local d=math.abs(g-out.prev);if d>out.biggest then out.biggest=d end
            out.prev=g;if out.live then out.last=g end
        end
    end
    function out.done() audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.set_loop_pitch,audio.stop_loop=real_sfx,real_start,real_gain,real_pitch,real_stop;audio.detach("race") end
    return out
end
-- a press into a wall at speed: one clank voice, one scrape voice that swells in, follows the speed, dies away and is stopped when silent
do
    local before=started
    local r=real()
    r.run(4,function(t,i) if t>=.5 and t<2 then r.hit(wallhit(8.8*math.exp(-(t-.5)*9),"wall"..(300+math.floor(t*2)),12)) end end)
    check(#r.clanks==1 and r.starts==1 and r.stops==1,"a press: one clank, one scrape voice, started once and stopped once ("..#r.clanks.." / "..r.starts.." / "..r.stops..")")
    check(started-before==2,"two voices in all (the clank and the scrape): "..(started-before))
    check(r.biggest<=.2,"the scrape swells in without a step above 0.2 (the old switch was 0.6 in one frame) ("..r.biggest..")")
    check(r.peak<=contact.SCRAPE_GAIN+1e-9 and r.peak>.5*contact.SCRAPE_GAIN,"at the level of the old flat scrape at full speed ("..r.peak..")")
    check((r.stop_level or 1)<=.02,"stopped only when silent ("..tostring(r.stop_level)..")")
    check(r.gain[#r.gain]==0 and voices.count("sfx")<=1,"nothing is left")
    local first=1;while r.gain[first]==0 do first=first+1 end
    check(r.gain[first]<.3*contact.SCRAPE_GAIN,"it begins quietly: the first frame is under a third of the whole ("..r.gain[first]..")")
    r.done()
end
-- the scrape follows the speed along the wall, and is darker on stone
do
    local function steady(tangent,style)
        local r=real({style=style and function() return style end})
        r.run(2,function(t,i) r.hit(wallhit(.5,"wall1",tangent)) end)
        local g,p=r.gain[#r.gain],r.pitch[#r.gain];r.done();return g,p
    end
    local slow,mid,fast=steady(5),steady(7),steady(13)
    check(slow>0 and slow<mid and mid<fast,"the scrape follows the speed along the wall: "..string.format("%.3f %.3f %.3f",slow,mid,fast))
    local g_metal,p_metal=steady(12,"metal");local g_stone,p_stone=steady(12,"stone");local g_ice,p_ice=steady(12,"ice")
    check(g_stone<g_metal and p_stone<p_metal and g_ice<g_metal and p_ice<p_metal and p_stone<p_ice,"darker and quieter on stone and ice")
    local none=steady(3.9)
    check(none==0,"no scrape below 4 m/s along the wall")
end
-- a graze: a press whose impact never reaches the light class is no clank, but it scrapes
do
    local r=real()
    r.run(2,function(t,i) if t<1 then r.hit(wallhit(1.2,"wall1",14)) end end)
    check(#r.clanks==0 and r.starts==1 and r.stops==1,"a graze at 14 m/s along the wall with 1.2 m/s into it: no clank, one scrape")
    r.done()
end
-- seven presses, the second to the seventh a second apart: seven clanks, seven scrapes, never two voices of a kind at once
do
    local r=real()
    local peak_voices=0
    r.run(9,function(t,i)
        local n=math.floor(t)
        if t-n<.3 and n>=1 and n<=7 then r.hit(wallhit(6,"wall"..n,11)) end
        peak_voices=math.max(peak_voices,voices.count("sfx"))
    end)
    check(#r.clanks==7 and r.starts==7 and r.stops==7,"seven presses, a second apart: seven clanks, seven scrapes ("..#r.clanks.."/"..r.starts.."/"..r.stops..")")
    check(peak_voices<=3,"never more than a clank, its tail and a scrape at once ("..peak_voices..")")
    r.done()
end
-- the service's own cooldown agrees with ours: a clank we play is never refused by it, so the counters match what is heard
do
    local r=real()
    local before=started
    r.run(3,function(t,i) if i==10 then r.hit(wallhit(9)) end;if i==70 then r.hit(wallhit(9)) end;if i==130 then r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=9}) end end)
    check(started-before==3 and r.state.counts.hits==3 and r.state.counts.held==0,"three knocks, three voices, nothing refused ("..(started-before).." voices, "..r.state.counts.hits.." hits, "..r.state.counts.held.." held)")
    r.done()
end

-- 4. the real streams ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function read_csv(path)
    local rows,first={}, true
    for line in io.lines(path) do
        if first then first=false else
            local p={};for v in (line..","):gmatch("([^,]*),") do p[#p+1]=v end
            rows[#rows+1]={t=tonumber(p[1]),event=p[2],driver=tonumber(p[3]),kind=p[4],contact=p[5],impact=tonumber(p[6]),tangent=tonumber(p[7]),other=p[8],speed=tonumber(p[9]),node=tonumber(p[10])}
        end
    end
    return rows
end
local function data_of(r) return {driver_id=r.driver,kind=r.kind=="k" and "kart" or "barrier",contact_id=r.contact~="-" and r.contact or nil,impact_speed=r.impact,tangent_speed=r.tangent,other_id=tonumber(r.other)} end
-- the presses a stream holds (events of one driver no further apart than the quiet gap) and the first impact of each, counted without the module under test
local function presses_of(rows,driver)
    local list,last={}, nil
    for _,r in ipairs(rows) do
        if r.driver==driver and r.event=="w" and r.kind=="b" then
            if not last or r.t-last>=contact.GAP then list[#list+1]={t=r.t,first=r.impact} end
            last=r.t
        end
    end
    return list
end
-- replay a stream through the module as the engine would: the events of a frame, then the step; `session_track` resolves the material from the node of the row
local function replay(rows,track,driver)
    local fake={track=track,karts={{track_node=0}}}
    audio.attach("race","main:/main#")
    local out={clanks={},scrape_active={}}
    local real_sfx,real_start,real_stop=audio.play_sfx,audio.start_loop,audio.stop_loop
    audio.play_sfx=function(id,o) if id:find("^collision_") or id:find("^wall_") then out.clanks[#out.clanks+1]={t=out.now,sound=id,gain=o.gain,pitch=o.pitch} end;return real_sfx(id,o) end
    local real_pitch=audio.set_loop_pitch
    audio.set_loop_pitch=function(h,p,...) out.live_pitch=p;return real_pitch(h,p,...) end
    local state=contact.new(1,1,{style=contact.style_resolver(fake,1)})
    out.state=state
    local i=1
    local t=rows[1].t-.05
    local last=rows[#rows].t+2
    while t<last do
        t=t+DT
        local stamp=t
        while rows[i] and rows[i].t<=t+1e-6 do
            local r=rows[i]
            if r.driver==driver then
                fake.karts[1].track_node=r.node
                if r.event=="w" or r.kind=="k" then contact.hit(state,data_of(r),r.t) end
            end
            stamp=r.t;i=i+1
        end
        out.now=t
        contact.step(state,t,DT);audio.update(DT)
        out.scrape_active[#out.scrape_active+1]={t=t,level=state.scrape_level*(state.scrape_style and state.scrape_style.scrape_gain or 1),pitch=out.live_pitch}
    end
    audio.play_sfx,audio.start_loop,audio.stop_loop,audio.set_loop_pitch=real_sfx,real_start,real_stop,real_pitch
    audio.detach("race")
    return out
end
local STREAMS={
    {name="cathedral_cross",track="cathedral_of_ash",presses=6,style="metal"},      -- the start straight: no zone of the Cathedral names it, so the wall is the default (metal)
    {name="cathedral_stone",track="cathedral_of_ash",presses=6,style="mixed"},      -- nodes 61 to 66: the last stone stretch (up to 63) and the rail stretch behind it
    {name="frostfire_cross",track="frostfire_run",presses=6,style="ice"},
    {name="iron_graze",track="iron_chorus",presses=7,style="metal"},
    {name="iron_race",track="iron_chorus",presses=1,style="metal"},
}
-- The rule this package replaced, kept here as the reference the numbers are measured against (the unchanged code of contact.lua before S4-19: an episode PER CONTACT ID, class gains 0.5 / 0.78 / 1.0, one scrape
-- loop at a flat 0.6, switched by the 0.12 s tail). `old_replay` plays a stream through it; a play is HEARD when the voice service would not refuse it (its own cooldown of 0.25 s per sample).
local function old_class(speed) if speed<2 then return end return speed>=10 and "heavy" or speed>=5 and "medium" or "light" end
local function old_replay(rows,driver)
    local state={contacts={},scrape_time=-1}
    local out={calls={},heard={},scrape={}}
    local last_sample={}
    local i,t=1,rows[1].t-.05
    while t<rows[#rows].t+2 do
        t=t+DT
        while rows[i] and rows[i].t<=t+1e-6 do
            local r=rows[i]
            if r.driver==driver and (r.event=="w" or r.kind=="k") then
                local data=data_of(r)
                local id=data.contact_id or data.kind or "barrier"
                local seen=state.contacts[id];local fresh=not seen or r.t-seen.last>.12
                local weight=old_class(data.impact_speed or 0)
                if fresh and (not seen or r.t-(seen.played or -100)>.25) then
                    if weight then
                        local gain=weight=="heavy" and 1 or weight=="medium" and .78 or .5
                        out.calls[#out.calls+1]={t=r.t,sound="collision_"..weight,gain=gain}
                        local ok=not last_sample[weight] or r.t-last_sample[weight]>=.25
                        if ok then last_sample[weight]=r.t;out.heard[#out.heard+1]=out.calls[#out.calls] end
                        state.contacts[id]={last=r.t,played=r.t}
                    end
                end
                state.contacts[id]=state.contacts[id] or {played=-100};state.contacts[id].last=r.t
                if data.kind=="barrier" and (data.tangent_speed or 0)>4 then state.scrape_time=r.t+.12 end
            end
            i=i+1
        end
        out.scrape[#out.scrape+1]={t=t,level=state.scrape_time>t and .6 or 0}
    end
    return out
end
local OLD={cathedral_cross={calls=7,heard=6},cathedral_stone={calls=6,heard=6},frostfire_cross={calls=8,heard=6},iron_graze={calls=8,heard=8},iron_race={calls=1,heard=1}}      -- measured with the unchanged module on these streams
local DUMP={}
for _,s in ipairs(STREAMS) do
    local rows=read_csv("tests/fixtures/audio_contact_engine_"..s.name..".csv")
    local tr=TRACKS[s.track]
    local presses=presses_of(rows,1)
    local out=replay(rows,tr.track,1)
    local c=out.state.counts
    check(#presses==s.presses,s.name..": the stream holds "..s.presses.." presses of the player ("..#presses..")")
    local loud=0;for _,p in ipairs(presses) do if p.first>=contact.LIGHT then loud=loud+1 end end
    check(#out.clanks==loud,s.name..": one clank for every press that begins with a knock ("..#out.clanks.." for "..loud..")")
    check(c.hits==#out.clanks,s.name..": counted")
    for n=2,#out.clanks do check(out.clanks[n].t-out.clanks[n-1].t>=contact.COOLDOWN-1e-9 or out.clanks[n].gain>=out.clanks[n-1].gain*contact.ESCALATE,s.name..": no two clanks inside the cooldown unless the second is clearly harder") end
    local old=old_replay(rows,1)
    check(#old.calls==OLD[s.name].calls and #old.heard==OLD[s.name].heard,s.name..": the old rule, replayed here, played "..#old.calls.." clanks of which "..#old.heard.." were heard (measured with the unchanged module: "..OLD[s.name].calls.."/"..OLD[s.name].heard..")")
    check(#out.clanks==loud and #out.clanks<=#old.heard,s.name..": one clank per press, never more than the old rule's audible ones ("..#out.clanks.." against "..#old.heard..")")
    -- every clank is at the sound of the wall the stream was recorded at
    for _,k in ipairs(out.clanks) do
        local expect=(s.style=="stone" and "wall_stone_hit") or (s.style=="ice" and "wall_ice_hit") or nil
        if s.style=="mixed" then check(k.sound=="wall_stone_hit" or k.sound:find("^collision_"),s.name..": stone, or the class set where the Cathedral's wall is rail ("..k.sound..")")
        elseif expect then check(k.sound==expect,s.name..": the wall's own sound ("..k.sound..")") else check(k.sound:find("^collision_")~=nil,s.name..": the class set ("..k.sound..")") end
        check(k.gain>=contact.FLOOR*.99 and k.gain<=1,s.name..": a gain between the floor and 1")
    end
    -- in step with the Sprint-3 sparks: the real cue gate on the same events; a spark cue has a clank in the same frame, a clank without a spark is below the sparks' minimum
    local g=gate.new{track=tr.id,quality=function() return {sparks=1} end,prefs=function() return false end}
    local sparks,min=0,vfx.sparks.kinds.collision_wall.min
    local spark_times={}
    for _,r in ipairs(rows) do
        if r.driver==1 and r.event=="s" and r.kind=="b" and r.impact>=min then
            local cue=gate.accept(g,"collision_wall",{kind="barrier",driver_id=1,impact_speed=r.impact},r.t,"road",3)
            if cue then spark_times[#spark_times+1]=r.t end
        end
    end
    for _,t in ipairs(spark_times) do
        local found=false
        for _,k in ipairs(out.clanks) do if math.abs(k.t-t)<=DT+1e-6 then found=true end end
        check(found,s.name..": a spark cue at "..t.." s has its clank in the same frame")
    end
    local only_audio=0
    for _,k in ipairs(out.clanks) do
        local sparked=false
        for _,t in ipairs(spark_times) do if math.abs(k.t-t)<=DT+1e-6 then sparked=true end end
        if not sparked then only_audio=only_audio+1 end
    end
    check(#spark_times+only_audio==#out.clanks,s.name..": every clank is either a sparked one or a light one below the sparks' minimum")
    local g2=gate.new{track=tr.id,quality=function() return {sparks=1} end,prefs=function() return false end}
    local scrape_cues,in_step=0,0
    local lookup={};for _,e in ipairs(out.scrape_active) do lookup[#lookup+1]=e end
    for _,r in ipairs(rows) do
        if r.driver==1 and r.event=="w" and r.kind=="b" and r.tangent>=vfx.sparks.kinds.wall_scrape.min then
            local cue=gate.accept(g2,"wall_scrape",{kind="barrier",driver_id=1,tangent_speed=r.tangent},r.t,"road",3)
            if cue then
                scrape_cues=scrape_cues+1
                for _,e in ipairs(lookup) do if e.t>=r.t-1e-6 and e.t<=r.t+DT+1e-6 and e.level>0 then in_step=in_step+1;break end end
            end
        end
    end
    check(in_step==scrape_cues,s.name..": every scrape spark has the scrape sound running in the same frame ("..in_step.."/"..scrape_cues..")")
    if TRACE then print(string.format("%-16s presses %d, the old rule played %d clanks (%d heard), now %d (held %d, deduped %d, scrapes %d, stone %d, ice %d, sparked %d)",s.name,#presses,#old.calls,#old.heard,#out.clanks,c.held,c.deduped,c.scrape_starts,c.stone,c.ice,#spark_times)) end
    DUMP[s.name]={old=old,new=out,rows=rows}
end
if CONTACT_DUMP then
    -- the input of tools/audio_pipeline/contact_reference.py: every clank and the scrape level of the old rule and of the new one, per stream
    for name,d in pairs(DUMP) do
        local f=io.open(CONTACT_DUMP.."/"..name..".csv","w")
        f:write("t,which,kind,sound,gain,pitch,level\n")
        for _,c in ipairs(d.old.heard) do f:write(string.format("%.4f,old,clank,%s,%.4f,1,0\n",c.t,c.sound,c.gain)) end
        for _,c in ipairs(d.new.clanks) do f:write(string.format("%.4f,new,clank,%s,%.4f,%.4f,0\n",c.t,c.sound,c.gain,c.pitch or 1)) end
        for _,e in ipairs(d.old.scrape) do f:write(string.format("%.4f,old,scrape,,0,1,%.4f\n",e.t,e.level)) end
        for _,e in ipairs(d.new.scrape_active) do f:write(string.format("%.4f,new,scrape,,0,%.4f,%.4f\n",e.t,e.pitch or 1,e.level*contact.SCRAPE_GAIN)) end
        f:close()
    end
    -- the same impacts on every wall and between karts, one after the other: how the material and the kind tell themselves apart
    local f=io.open(CONTACT_DUMP.."/demo.csv","w")
    f:write("t,which,kind,sound,gain,pitch,level\n")
    local t=0
    for _,spec in ipairs({{"metal","wall"},{"stone","wall"},{"ice","wall"},{"metal","kart"}}) do
        for _,impact in ipairs({3,6,11}) do
            local r=rig({style=function() return spec[1] end})
            r.run(.2,function(tt,i) if i==3 then if spec[2]=="kart" then r.hit({kind="kart",driver_id=1,other_id=2,contact_id="kart:1:2",impact_speed=impact}) else r.hit(wallhit(impact)) end end end)
            local c=r.clanks[1]
            f:write(string.format("%.4f,%s_%s_%d,clank,%s,%.4f,%.4f,0\n",t,spec[1],spec[2],impact,c.sound,c.gain,c.pitch))
            t=t+1.2
        end
    end
    f:close()
end
-- The engine against the model: the AUDIO_HITS line the engine printed last in the run that produced each stream (racing.audio_debug=1, every 5 s) carries the counters of the player's contact state. The first
-- `events` events of the player's stream, replayed through the module of THIS test, give the same counters: what the engine did with the events is what the model does with them.
local ENGINE={
    {file="frostfire_cross",track="frostfire_run",events=556,episodes=6,hits=6,walls=6,karts=0,props=0,stone=0,ice=6,deduped=0,held=2,escalated=0,scrape_starts=6},
    {file="iron_graze",track="iron_chorus",events=340,episodes=6,hits=6,walls=6,karts=0,props=0,stone=0,ice=0,deduped=1,held=0,escalated=0,scrape_starts=6},
    {file="cathedral_stone",track="cathedral_of_ash",events=465,episodes=6,hits=4,walls=4,karts=0,props=0,stone=2,ice=0,deduped=3,held=2,escalated=0,scrape_starts=6},
    {file="iron_race",track="iron_chorus",events=150,episodes=4,hits=1,walls=1,karts=0,props=0,stone=0,ice=0,deduped=0,held=0,escalated=0,scrape_starts=1},
    -- the contact probe (game/main/contact_probe.lua): a rival rams the player at 6, 11 and 3 m/s in the real race, a crash of 20 m/s from behind follows the first ram by 0.1 s; the counters are the probe's own
    -- CONTACT_PROBE_DONE line (the end of the run)
    {file="karts",track="razorline_riot",events=233,episodes=6,hits=6,walls=2,karts=4,deduped=0,held=0,escalated=1},
    -- a real co-op race (two humans): the first human rams a rival at 6 m/s, the second at 11 m/s (CONTACT_PROBE_DONE: player_ and player2_ counters)
    {file="coop",track="razorline_riot",events=1,episodes=1,hits=1,karts=1,deduped=0,held=0,escalated=0},
    {file="coop",track="razorline_riot",driver=2,events=1,episodes=1,hits=1,karts=1,deduped=0,held=0,escalated=0},
}
for _,e in ipairs(ENGINE) do
    local name,driver=e.file,e.driver or 1
    local rows=read_csv("tests/fixtures/audio_contact_engine_"..name..".csv")
    local own,subset={}, {}
    for _,r in ipairs(rows) do
        if r.driver==driver and (r.event=="w" or r.kind=="k") then
            if #own>=e.events then break end
            own[#own+1]=r;subset[#subset+1]=r
        end
    end
    local label=name..(driver==2 and " (the second human)" or "")
    check(#own==e.events,label..": the stream holds the "..e.events.." events the engine counted")
    local out=replay(subset,TRACKS[e.track].track,driver)
    for key,value in pairs(e) do
        if key~="events" and key~="file" and key~="track" and key~="driver" then check(out.state.counts[key]==value,label..": the engine counted "..key.."="..value.." and the replay of its events counts "..tostring(out.state.counts[key])) end
    end
    check(out.state.counts.events==e.events,label..": every event of the stream reached the state")
end
-- the real rams of the engine: a rival runs into the player at 5.8, 11.4 and 3.4 m/s; between the first and the second ram a rear-end crash of 20.4 m/s of another rival (kart 9) follows the first ram by 0.1 s
-- while the events of the first never stopped. The first model of this package swallowed that crash as a part of the press; the engine showed it. Now it is heard, and the old rule heard it as well.
do
    local rows=read_csv("tests/fixtures/audio_contact_engine_karts.csv")
    local karts={};for _,r in ipairs(rows) do if r.kind=="k" then karts[#karts+1]=r end end
    local out=replay(karts,TRACKS.razorline_riot.track,1)
    local old=old_replay(karts,1)
    local sounds={};for _,k in ipairs(out.clanks) do sounds[#sounds+1]=k.sound end
    check(table.concat(sounds,",")=="collision_medium,collision_heavy,collision_heavy,collision_light","the rams of the engine: medium (5.8), heavy (the crash of 20.4 m/s), heavy (11.4), light (3.4): "..table.concat(sounds,","))
    check(#old.heard==#out.clanks,"the old rule heard four as well ("..#old.heard.."): a second kart is a second collision")
    check(near(out.clanks[2].t-out.clanks[1].t,.1,.01) and out.state.counts.escalated==1,"the crash follows the first ram by 0.1 s and is an escalation")
    local rub=0;for _,r in ipairs(karts) do if r.driver==1 and r.impact>=1 and r.impact<contact.LIGHT then rub=rub+1 end end
    check(rub>=2 and out.state.counts.hits==4,"the two rubs of the player's kart with a rival at 1.1 to 1.7 m/s ("..rub.." events) are silent")
    for _,k in ipairs(out.clanks) do check(near(k.pitch,contact.hit_pitch(({collision_medium=5.78,collision_heavy=11.4,collision_light=3.43})[k.sound] or 20.44)*contact.KART_PITCH,.08),"a kart clank is at the kart pitch ("..k.sound..")") end
end
-- the co-op engine run: the first human rams at 5.7 m/s (one medium clank), the second at 11.1 (one heavy), each through its own emitter; a collision with a human kart is never the rival emitter's
do
    local rows=read_csv("tests/fixtures/audio_contact_engine_coop.csv")
    local first,second=replay(rows,TRACKS.razorline_riot.track,1),replay(rows,TRACKS.razorline_riot.track,2)
    local function names(out) local list={};for _,k in ipairs(out.clanks) do list[#list+1]=k.sound end return table.concat(list,",") end
    check(names(first)=="collision_medium","co-op: the first human hears one medium clank ("..names(first)..")")
    check(names(second)=="collision_heavy","co-op: the second human hears one heavy clank ("..names(second)..")")
    -- the rival emitter of a two-human race: kart 3 and 4 each had a collision with a human; neither is a rival's cue
    local s={mode="coop",karts={{x=0,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true},{x=3,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true},{x=6,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true,track_node=7},
        {x=9,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true,track_node=18}},bus=events.new(),race={elapsed=0,phase="racing"},track=TRACKS.razorline_riot.track}
    audio.attach("race","main:/main#")
    local crash=contact.bind_rivals(s)
    local heard=0
    local real=audio.play_world
    audio.play_world=function() heard=heard+1;return nil end
    for _,r in ipairs(rows) do if r.kind=="k" then s.race.elapsed=r.t;events.emit(s.bus,"significant_collision",data_of(r)) end end
    crash.step(10)
    audio.play_world=real
    audio.detach("race")
    check(heard==0,"co-op: no rival cue for a collision that has a human kart in it ("..heard..")")
end
-- a hazard hit sends no contact event: the engine's hazard run holds three hits of the press (the ambience's own thud sounds with each, see the Python test) and not one wall or kart event
do
    local rows=read_csv("tests/fixtures/audio_contact_engine_hazard.csv")
    local kinds={};for _,r in ipairs(rows) do kinds[r.event..r.kind]=(kinds[r.event..r.kind] or 0)+1 end
    check(#rows==3 and kinds.hh==3,"the hazard stream holds exactly three hazard hits and nothing else")
    local fed=0;for _,r in ipairs(rows) do if r.driver==1 and (r.event=="w" or r.kind=="k") then fed=fed+1 end end
    check(fed==0,"so the contact state sees no event of them")
end
-- the stream of the race holds the rivals' presses too: the player's own state only plays its own (driver 1), a rival's state ignores the player's (checked in part 6)
do
    local rows=read_csv("tests/fixtures/audio_contact_engine_iron_race.csv")
    local own,rival,kart=0,0,0
    for _,r in ipairs(rows) do if r.driver==1 then own=own+1 else rival=rival+1 end;if r.kind=="k" then kart=kart+1 end end
    check(own>0 and rival>own and kart==6,"the race stream holds the player's contacts, the rivals' (more of them), and six kart events (three contacts, one per kart): "..own.."/"..rival.."/"..kart)
    local silent=0;for _,r in ipairs(rows) do if r.kind=="k" and r.impact<contact.LIGHT then silent=silent+1 end end
    check(silent==6,"every kart contact of the 260 s race closes below 1 m/s: all six are silent (no false impact)")
end


-- 5. the feedback binding on a real session: the material of the wall from the road node, a prop by its name, the other drivers' events ------------------------------------------------------------------
local function node_with(track,style)
    for n=1,#track.points do if material.wall_style(track,n)==style then return n end end
end
local function bound(id,node)
    local t=TRACKS[id]
    audio.attach("race","main:/main#")
    local session=runtime.new(t.world,t.track,harness.environment(t.track))
    session.race.phase="racing";session.race.elapsed=10
    local k=session.karts[1]
    k.speed=25;k.grounded=true;k.airtime=0;k.drifting=false;k.boost_time=0;k.vx,k.vz,k.yaw=0,25,0;k.surface="road";k.track_node=node
    local state=feedback.bind(session,1,{discovered={},remix={},routes={}})
    local out={clanks={},session=session,state=state,k=k}
    local real_sfx=audio.play_sfx
    audio.play_sfx=function(sid,o) if sid:find("^collision_") or sid:find("^wall_") then out.clanks[#out.clanks+1]={sound=sid,gain=o and o.gain,pitch=o and o.pitch,t=session.race.elapsed} end;return real_sfx(sid,o) end
    function out.send(name,data) data.driver_id=data.driver_id or 1;events.emit(session.bus,name,data) end
    function out.frames(n,script)
        for i=1,n do session.race.elapsed=session.race.elapsed+DT;if script then script(i) end;feedback.step(state,session,DT) end
    end
    function out.done() audio.play_sfx=real_sfx;audio.detach("race") end
    return out
end
do
    local cath=TRACKS.cathedral_of_ash.track
    local stone,rail,heavy=node_with(cath,"stone"),node_with(cath,"rail"),node_with(cath,"heavy")
    check(stone and rail and heavy,"the Cathedral names its stone, rail and heavy stretches (nodes "..tostring(stone).."/"..tostring(rail).."/"..tostring(heavy)..")")
    local function press(id,node,contact_id,impact)
        local b=bound(id,node)
        b.frames(2)
        b.send("wall_contact",{kind="barrier",contact_id=contact_id or "hash: [/circuit/wall295]",impact_speed=impact or 8,tangent_speed=0})
        b.send("significant_collision",{kind="barrier",impact_speed=impact or 8})         -- the barrier twin of the same press: never a second clank
        b.frames(30)
        local c=b.clanks;b.done();return c
    end
    local c=press("cathedral_of_ash",stone)
    check(#c==1 and c[1].sound=="wall_stone_hit","the Cathedral at a stone stretch: the stone sound, one clank ("..#c..")")
    c=press("cathedral_of_ash",rail);check(#c==1 and c[1].sound=="collision_medium","at a rail stretch: the class set")
    c=press("cathedral_of_ash",heavy);check(#c==1 and c[1].sound=="collision_medium","at a heavy stretch: the class set")
    c=press("cathedral_of_ash",stone,"hash: [/circuit/landmark_start_gantry_1_solid2]");check(#c==1 and c[1].sound=="collision_medium","a gantry on a stone stretch is a metal prop")
    c=press("iron_chorus",50,"hash: [/circuit/landmark_mouth_crystal_1_body]");check(#c==1 and c[1].sound=="wall_ice_hit","a crystal on a metal track is ice")
    c=press("iron_chorus",50);check(#c==1 and c[1].sound=="collision_medium","Iron Chorus: the class set")
    c=press("frostfire_run",50);check(#c==1 and c[1].sound=="wall_ice_hit","Frostfire Run: the ice sound")
    c=press("razorline_riot",50,nil,12);check(#c==1 and c[1].sound=="collision_heavy","Razorline Riot at 12 m/s: heavy")
    -- the other driver's events: never the player's clank; a kart event: the class set at the kart's pitch; co-op: the mix
    local b=bound("iron_chorus",50)
    b.frames(2)
    b.send("wall_contact",{driver_id=2,kind="barrier",contact_id="wall1",impact_speed=9})
    b.send("significant_collision",{driver_id=2,other_id=3,kind="kart",contact_id="kart:2:3",impact_speed=9})
    b.frames(30)
    check(#b.clanks==0,"the contacts of other drivers are not the player's clank")
    b.send("significant_collision",{driver_id=1,other_id=2,kind="kart",contact_id="kart:1:2",impact_speed=7})
    b.frames(30)
    check(#b.clanks==1 and b.clanks[1].sound=="collision_medium" and near(b.clanks[1].pitch,contact.hit_pitch(7)*contact.KART_PITCH),"a collision with a kart: its own pitch")
    b.done()
    -- the stone wall at 5 m/s: the level is the same continuous curve as for metal
    local lo=press("cathedral_of_ash",stone,nil,2.5)[1];local hi=press("cathedral_of_ash",stone,nil,11)[1]
    check(lo.gain<hi.gain and lo.pitch>hi.pitch,"on stone too: harder is louder and deeper")
end

-- 6. the rivals -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    audio.attach("race","main:/main#")
    local function field(positions,coop)
        local karts={}
        for i,p in ipairs(positions) do karts[i]={x=p[1],y=.28,z=p[2],yaw=0,vx=0,vz=25,speed=25,grounded=true,track_node=1} end
        return {mode=coop and "coop" or "solo",karts=karts,bus=events.new(),race={elapsed=10,phase="racing"}}
    end
    local function run(s,fn)
        local cues,starts={}, 0
        local real,real_start=audio.play_world,audio.start_loop
        audio.play_world=function(id,o) cues[#cues+1]={id=id,owner=o.owner,gain=o.gain,pan=o.pan,pitch=o.pitch,t=s.race.elapsed};return nil end
        audio.start_loop=function(id,...) if id=="scrape" then starts=starts+1 end;return real_start(id,...) end
        fn()
        audio.play_world,audio.start_loop=real,real_start
        return cues,starts
    end
    local function frames(s,crash,n,script) for i=1,n do s.race.elapsed=s.race.elapsed+DT;if script then script(i) end;crash.step(s.race.elapsed) end end
    local function wallhit(s,id,impact,contact_id,tangent) events.emit(s.bus,"wall_contact",{driver_id=id,kind="barrier",contact_id=contact_id or "wall1",impact_speed=impact,tangent_speed=tangent or 0}) end
    -- a rival's press near the player is heard once: quieter than the player's own, panned, positional, no scrape voice
    local s=field({{0,0},{6,0},{40,0},{60,0}})
    local crash=contact.bind_rivals(s)
    local cues,scrapes=run(s,function() frames(s,crash,60,function(i) if i>=5 and i<=40 then wallhit(s,2,9*math.exp(-(i-5)*.2),"wall"..(100+math.floor(i/10)),13) end end) end)
    check(#cues==1 and cues[1].id=="collision_medium" and cues[1].owner==2,"a rival's press 6 m from the player: one clank, from the rival ("..#cues..")")
    check(cues[1].gain>0 and cues[1].gain<=contact.hit_gain(9)*contact.RIVAL_SCALE and math.abs(cues[1].pan)<=1.0001,"quieter than the player's own and panned")
    check(near(cues[1].gain,contact.hit_gain(9*math.exp(-0))*contact.RIVAL_SCALE*(1-6/rivals.RANGE)^2,.05),"by the distance of the rival ("..string.format("%.3f",cues[1].gain)..")")
    check(scrapes==0,"a rival has no scrape loop")
    -- out of earshot
    cues=run(s,function() frames(s,crash,60,function(i) if i==5 then wallhit(s,4,9) end end) end)
    check(#cues==0 and crash.heard.far==1,"a rival 60 m away is not heard ("..#cues..")")
    -- the nearest two of four that hit at once, and one budget with the landings
    local s2=field({{0,0},{20,0},{12,0},{6,0},{9,0}})
    local shared=rivals.new(s2)
    local landings=air.new(s2,shared)
    local crash2=contact.bind_rivals(s2,shared)
    cues=run(s2,function() frames(s2,crash2,5,function(i) if i==1 then for id=2,5 do wallhit(s2,id,9) end end end) end)
    local who={};for _,c in ipairs(cues) do who[c.owner]=true end
    check(#cues==rivals.BUDGET and who[4] and who[5],"four rivals hit at once: the nearest two are heard (karts 4 and 5), the budget is "..rivals.BUDGET.." ("..#cues..")")
    check(crash2.heard.held==2,"the other two are counted as held back")
    s2.race.elapsed=s2.race.elapsed+2
    cues=run(s2,function()
        events.emit(s2.bus,"land",{driver_id=4,airtime=1.2,impact_speed=11})
        events.emit(s2.bus,"land",{driver_id=5,airtime=1.2,impact_speed=11})
        frames(s2,crash2,3,function(i) if i==1 then wallhit(s2,3,9) end end)
    end)
    check(#cues==rivals.BUDGET,"two landings and a crash inside one second share one budget of "..rivals.BUDGET.." ("..#cues..")")
    check(landings.heard>=2 or landings.heard+landings.held>=2,"and the landings are counted as before")
    -- the player's own events are not the rivals' business; a collision with the player is the player's emitter's
    local s3=field({{0,0},{6,0},{8,0}})
    local crash3=contact.bind_rivals(s3)
    cues=run(s3,function() frames(s3,crash3,30,function(i) if i==2 then wallhit(s3,1,9);events.emit(s3.bus,"significant_collision",{driver_id=2,other_id=1,kind="kart",contact_id="kart:1:2",impact_speed=9});events.emit(s3.bus,"significant_collision",{driver_id=1,other_id=2,kind="kart",contact_id="kart:1:2",impact_speed=9}) end end) end)
    check(#cues==0,"the player's wall hit and a rival's collision with the player are not the rivals' cues")
    -- a collision of two rivals: two events (one for each kart), one cue, from the nearer of the two
    local s4=field({{0,0},{30,0},{8,0}})
    local crash4=contact.bind_rivals(s4)
    cues=run(s4,function() frames(s4,crash4,30,function(i) if i<=10 then
        events.emit(s4.bus,"significant_collision",{driver_id=2,other_id=3,kind="kart",contact_id="kart:2:3",impact_speed=7})
        events.emit(s4.bus,"significant_collision",{driver_id=3,other_id=2,kind="kart",contact_id="kart:2:3",impact_speed=7})
    end end) end)
    check(#cues==1 and cues[1].owner==3,"two rivals collide: one clank, from the nearer one ("..#cues..", owner "..tostring(cues[1] and cues[1].owner)..")")
    check(near(cues[1].pitch,contact.hit_pitch(7)*contact.KART_PITCH),"at the kart's own pitch")
    -- co-op: the second human is no rival
    local s5=field({{0,0},{5,0},{8,0}},true)
    local crash5=contact.bind_rivals(s5)
    cues=run(s5,function() frames(s5,crash5,30,function(i) if i==2 then wallhit(s5,2,9);wallhit(s5,3,9) end end) end)
    check(#cues==1 and cues[1].owner==3,"in co-op the second human kart has its own emitter, only kart 3 is a rival")
    audio.detach("race")
end

-- 7. the real kart contact of the race (race/contact.lua) --------------------------------------------------------------------------------------------------------------------------------------------
local function crowd(id,seed)
    local t=TRACKS[id or "razorline_riot"]
    audio.attach("race","main:/main#")
    local session=runtime.new(t.world,t.track,harness.environment(t.track),{difficulty="headliner",seed=seed or 731})
    session.race.phase="racing";session.race.elapsed=10
    local shared={discovered={},remix={},routes={}}
    local state=feedback.bind(session,1,shared)
    local near_budget=rivals.new(session)
    local crash=contact.bind_rivals(session,near_budget)
    local out={session=session,state=state,crash=crash,clanks={},world={},events={},impacts={}}
    local real_sfx,real_world=audio.play_sfx,audio.play_world
    out.calls=0
    audio.play_sfx=function(sid,o)
        local h=real_sfx(sid,o)
        if sid:find("^collision_") or sid:find("^wall_") then out.calls=out.calls+1;if h then out.clanks[#out.clanks+1]={sound=sid,gain=o and o.gain,t=session.race.elapsed} end end
        return h
    end
    audio.play_world=function(sid,o) if sid:find("^collision_") or sid:find("^wall_") then out.world[#out.world+1]={sound=sid,owner=o.owner,gain=o.gain,t=session.race.elapsed} end;return nil end
    events.on(session.bus,"significant_collision",function(d) if d.kind=="kart" then out.events[#out.events+1]={t=session.race.elapsed,driver=d.driver_id,impact=d.impact_speed} end end)
    function out.place(i,x,z,vx,vz) local k=session.karts[i];k.x,k.z,k.vx,k.vz,k.speed,k.y,k.grounded,k.airtime=x,z,vx,vz,math.sqrt(vx*vx+vz*vz),.28,true,0 end
    function out.park(from) for i=from,#session.karts do out.place(i,3000+i*30,3000,0,0);session.race.drivers[i].finished=true end end
    function out.frames(n,script)
        for i=1,n do
            session.race.elapsed=session.race.elapsed+DT
            if script then script(i) end
            race_contact.step(session)
            feedback.step(state,session,DT)
            crash.step(session.race.elapsed)
            audio.update(DT)
        end
    end
    function out.done() audio.play_sfx,audio.play_world=real_sfx,real_world;audio.detach("race") end
    return out
end
-- two karts, one closing on the other at 15 m/s and staying in contact for a second: ONE heavy clank, then the real response pushes them apart
do
    local c=crowd()
    c.park(3)
    c.place(1,0,0,0,25);c.place(2,0,1.2,0,10)
    c.frames(90,function(i) end)
    local heavy=0;for _,k in ipairs(c.clanks) do if k.sound=="collision_heavy" then heavy=heavy+1 end end
    check(heavy==1 and #c.clanks<=2,"a kart rams another at 15 m/s: one heavy clank for the real contact ("..#c.clanks.." clanks)")
    check(#c.events>=2 and c.events[1].impact>=14,"the contact really sent its events ("..#c.events..", first "..string.format("%.1f",c.events[1] and c.events[1].impact or 0)..")")
    c.done()
end
-- a sandwich: kart 1 between two karts, both overlapping it for a second
do
    local c=crowd()
    c.park(4)
    c.frames(60,function(i)
        if i==1 or i%2==0 then c.place(1,0,0,0,20);c.place(2,0,1.1,0,10);c.place(3,0,-1.1,0,30) end
    end)
    check(#c.clanks>=1 and #c.clanks<=4 and c.calls<=4,"a sandwich re-struck every other frame for a second: at most one attempt per cooldown ("..#c.clanks.." clanks, "..c.calls.." calls)")
    for n=2,#c.clanks do check(c.clanks[n].t-c.clanks[n-1].t>=contact.COOLDOWN-1e-6 or c.clanks[n].gain>=c.clanks[n-1].gain*contact.ESCALATE,"sandwich: no stack") end
    c.done()
end
-- a bounce: two karts touch for 0.05 s, apart for 0.2 s, again, for two seconds (4 Hz): at most one clank per cooldown, and every clank has an impact of at least the light class behind it.
-- (A pattern with gaps under the quiet gap, 0.12 s, is ONE press: one clank, as the sparks have one cue: checked below.)
do
    local c=crowd()
    c.park(3)
    c.frames(120,function(i)
        local phase=(i-1)%15
        if phase<3 then c.place(1,0,0,0,25);c.place(2,0,1.2,0,10) else c.place(1,0,0,0,25);c.place(2,0,6,0,25) end
    end)
    check(#c.clanks<=math.ceil(2/contact.COOLDOWN)+1,"a bounce pattern at 4 Hz for two seconds: at most "..(math.ceil(2/contact.COOLDOWN)+1).." clanks ("..#c.clanks..")")
    check(#c.clanks>=3,"and every other knock is heard ("..#c.clanks..")")
    for _,k in ipairs(c.clanks) do local ok=false;for _,e in ipairs(c.events) do if e.driver==1 and math.abs(e.t-k.t)<=DT+1e-6 and e.impact>=contact.LIGHT then ok=true end end;check(ok,"every clank has an impact of 2 m/s or more behind it ("..string.format("%.2f",k.t)..")") end
    c.done()
end
-- touches closer together than the quiet gap (0.1 s apart) are one press: one clank for two seconds of them, as the sparks make one cue
do
    local c=crowd()
    c.park(3)
    c.frames(120,function(i)
        local phase=(i-1)%9
        if phase<3 then c.place(1,0,0,0,25);c.place(2,0,1.2,0,10) else c.place(1,0,0,0,25);c.place(2,0,6,0,25) end
    end)
    check(#c.clanks==1 and c.state.contacts.counts.deduped>=10,"touches 0.1 s apart for two seconds are one press: one clank ("..#c.clanks..", deduped "..c.state.contacts.counts.deduped..")")
    c.done()
end
-- a gentle touch (the field's own contacts close at 0.6 to 0.7 m/s): not a sound
do
    local c=crowd()
    c.park(3)
    c.frames(120,function(i) c.place(1,0,0,0,25);c.place(2,0,1.4,0,24.3) end)
    check(#c.events>=100 and #c.clanks==0 and #c.world==0,"two karts rubbing at 0.7 m/s for two seconds: "..#c.events.." events, no sound")
    c.done()
end
-- a scrum: twelve karts in a pile with random speeds for twenty seconds: the sound stays inside the cooldown and the budget, and every sound has an impact behind it
do
    local c=crowd()
    local seed=12345
    local function rnd() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648 end
    local peak=0
    local function second_of(list,t0) local n=0;for _,e in ipairs(list) do if e.t>=t0 and e.t<t0+1 then n=n+1 end end return n end
    c.frames(1200,function(i)
        if i%30==1 then for n=1,#c.session.karts do c.place(n,(n%4)*1.3+rnd()*.4,math.floor(n/4)*1.3+rnd()*.4,(rnd()-.5)*20,(rnd()-.5)*20+15) end end
        local v=voices.count("sfx");if v>peak then peak=v end
    end)
    local worst_own,worst_world=0,0
    for t=10,30,.25 do worst_own=math.max(worst_own,second_of(c.clanks,t));worst_world=math.max(worst_world,second_of(c.world,t)) end
    if TRACE then print(string.format("SCRUM 12 karts, 20 s: %d kart events, player %d clanks (most in a second %d), rivals %d cues (most in a second %d), voices peak %d",#c.events,#c.clanks,worst_own,#c.world,worst_world,peak)) end
    check(#c.events>=500,"the scrum really sends events ("..#c.events..")")
    check(worst_own<=math.ceil(1/contact.COOLDOWN)+1,"the player hears at most one clank per cooldown (+1 for an escalation): "..worst_own.." in the busiest second")
    check(worst_world<=rivals.BUDGET,"the rivals' cues stay inside the budget: "..worst_world.." in the busiest second")
    check(peak<=8,"voices of the sfx category never pile up ("..peak..")")
    for _,k in ipairs(c.clanks) do local ok=false;for _,e in ipairs(c.events) do if e.driver==1 and math.abs(e.t-k.t)<=DT+1e-6 and e.impact>=contact.LIGHT then ok=true end end;check(ok,"scrum: every clank of the player has an impact of 2 m/s or more behind it") end
    for _,k in ipairs(c.world) do local ok=false;for _,e in ipairs(c.events) do if (e.driver==k.owner or true) and math.abs(e.t-k.t)<=DT+1e-6 and e.impact>=contact.LIGHT then ok=true end end;check(ok,"scrum: every rival cue has an impact of 2 m/s or more behind it") end
    c.done()
end


-- the rivals' presses of the real race stream, replayed through the rivals' emitter: the nearest two of three rivals (10 m, 20 m, 30 m from the player) are heard once per press, the third is held back
do
    local rows=read_csv("tests/fixtures/audio_contact_engine_iron_race.csv")
    local s={mode="solo",karts={{x=0,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true},{x=100,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true},{x=10,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true,track_node=272},
        {x=20,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true,track_node=272},{x=30,y=.28,z=0,yaw=0,vx=0,vz=25,speed=25,grounded=true,track_node=272}},bus=events.new(),race={elapsed=0,phase="racing"},track=TRACKS.iron_chorus.track}
    audio.attach("race","main:/main#")
    local crash=contact.bind_rivals(s)
    local heard={}
    local real=audio.play_world
    audio.play_world=function(id,o) heard[#heard+1]={t=s.race.elapsed,id=id,owner=o.owner,gain=o.gain};return nil end
    local wanted={}
    for _,d in ipairs({3,4,5}) do wanted[d]=0;for _,p in ipairs(presses_of(rows,d)) do if p.first>=contact.LIGHT then wanted[d]=wanted[d]+1 end end end
    local i,t=1,rows[1].t-.05
    while t<rows[#rows].t+2 do
        t=t+DT
        while rows[i] and rows[i].t<=t+1e-6 do
            local r=rows[i]
            if r.driver>=3 and (r.event=="w" or r.kind=="k") then s.race.elapsed=r.t;events.emit(s.bus,r.event=="w" and "wall_contact" or "significant_collision",data_of(r)) end
            i=i+1
        end
        s.race.elapsed=t;crash.step(t)
    end
    audio.play_world=real
    audio.detach("race")
    local by={};for _,h in ipairs(heard) do by[h.owner]=(by[h.owner] or 0)+1 end
    if TRACE then print(string.format("RIVALS in the race stream: presses with a knock %d/%d/%d (karts 3/4/5), heard %s, budget-held %d",wanted[3],wanted[4],wanted[5],table.concat({tostring(by[3] or 0),tostring(by[4] or 0),tostring(by[5] or 0)},"/"),crash.heard.held)) end
    check((by[3] or 0)==wanted[3] and (by[4] or 0)==wanted[4],"the nearest two rivals: one cue per press that begins with a knock ("..tostring(by[3]).."/"..tostring(by[4]).." for "..wanted[3].."/"..wanted[4]..")")
    check(by[5]==nil and crash.heard.held>=wanted[5] and wanted[5]>=1,"the third rival is beyond the nearest two: held back ("..crash.heard.held..")")
    local ev=crash.karts[3].counts.events+crash.karts[4].counts.events+crash.karts[5].counts.events
    check(ev>=400 and #heard<=wanted[3]+wanted[4],"the "..ev.." events of those presses made "..#heard.." cues")
end

-- 8. the AI field -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- twelve karts on the real physics, the real contact of the race, the real events: what the player and the rivals' emitters make of them; and the same race without any of the audio (the simulation is not touched)
if not SKIP_REAL_LAP then
    local seconds=CONTACT_SECONDS or 60
    local function field(id,with_audio)
        local tr=TRACKS[id]
        audio.attach("race","main:/main#")
        local session=runtime.new(tr.world,tr.track,harness.environment(tr.track),{difficulty="headliner",seed=731})
        -- the length of a race is the difficulty's (headliner: 7 laps, a copy of the track in the session): the evidence run sets the session's own copy to eleven laps for the whole field
        if CONTACT_LAPS then session.track.laps=CONTACT_LAPS;session.race.track.laps=CONTACT_LAPS end
        manager.start(session.race)
        local out={clanks={},world={},events={},wall_events=0,session=session}
        local state,crash
        local real_sfx,real_world,real_start=audio.play_sfx,audio.play_world,audio.start_loop
        if with_audio then
            state=feedback.bind(session,1,{discovered={},remix={},routes={}})
            crash=contact.bind_rivals(session,rivals.new(session))
            audio.play_sfx=function(sid,o) local h=real_sfx(sid,o);if sid:find("^collision_") or sid:find("^wall_") then out.clanks[#out.clanks+1]={t=session.race.elapsed,sound=sid,gain=o.gain,got=h~=nil} end;return h end
            audio.play_world=function(sid,o) if sid:find("^collision_") or sid:find("^wall_") then out.world[#out.world+1]={t=session.race.elapsed,sound=sid,owner=o.owner,gain=o.gain} end;return nil end
        end
        events.on(session.bus,"significant_collision",function(d) if d.kind=="kart" then out.events[#out.events+1]={t=session.race.elapsed,driver=d.driver_id,other=d.other_id,impact=d.impact_speed} end end)
        local raced,steps=0,(CONTACT_LAPS and 1e9 or seconds*60)
        for _=1,CONTACT_LAPS and 60*60*40 or 100*60+steps do
            runtime.step(session,nil,DT,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if session.race.phase=="racing" then
                raced=raced+1
                if with_audio then feedback.step(state,session,DT);crash.step(session.race.elapsed);audio.update(DT) end
                if TRACE and CONTACT_LAPS and raced%3600==0 then io.stdout:write(string.format("field %s %s: %d s, lap %d, cpu %.0f s\n",id,with_audio and "with audio" or "without",raced/60,session.race.drivers[1].laps,os.clock()));io.stdout:flush() end
                if raced>=steps then break end
            end
            -- (outside the phase test: the race leaves "racing" in the very step the player finishes, and the loop must end there)
            if CONTACT_LAPS and (session.race.drivers[1].finished or raced>=60*60*30) then break end
        end
        audio.play_sfx,audio.play_world,audio.start_loop=real_sfx,real_world,real_start
        audio.detach("race")
        out.raced=raced;out.state=state;out.crash=crash
        local sum=0;for _,k in ipairs(session.karts) do sum=sum+k.x*1.1+k.z*1.3+k.vx*.7+k.vz*.9 end
        out.sum=sum
        return out
    end
    for _,id in ipairs(CONTACT_TRACK and {CONTACT_TRACK} or {"razorline_riot","cathedral_of_ash"}) do
        local a=field(id,true)
        local b=field(id,false)
        local loud=0;for _,e in ipairs(a.events) do if e.impact>=contact.LIGHT then loud=loud+1 end end
        if TRACE then print(string.format("%-17s FIELD %.0f s, %d laps: %d kart events (%d at 2 m/s or more), player %d clanks, rivals %d cues, player's counters hits %d deduped %d held %d",id,a.raced/60,a.session.race.drivers[1].laps,#a.events,loud,#a.clanks,#a.world,a.state.contacts.counts.hits,a.state.contacts.counts.deduped,a.state.contacts.counts.held)) end
        if CONTACT_LAPS then check(a.session.race.drivers[1].laps>=CONTACT_LAPS or a.session.race.drivers[1].finished,id..": the player drove "..CONTACT_LAPS.." laps ("..a.session.race.drivers[1].laps..", "..string.format("%.0f",a.raced/60).." s)")
        else check(a.raced>=seconds*60-1,id..": the field raced "..seconds.." s ("..a.raced..")") end
        for _,k in ipairs(a.clanks) do local ok=false;for _,e in ipairs(a.events) do if (e.driver==1 or e.other==1) and math.abs(e.t-k.t)<=DT+1e-6 and e.impact>=contact.LIGHT then ok=true end end;check(ok,id..": the player's clank at "..string.format("%.2f",k.t).." has an impact of 2 m/s or more behind it (no false impact)") end
        for _,k in ipairs(a.world) do local ok=false;for _,e in ipairs(a.events) do if math.abs(e.t-k.t)<=DT+1e-6 and e.impact>=contact.LIGHT then ok=true end end;check(ok,id..": a rival's clank at "..string.format("%.2f",k.t).." has an impact behind it") end
        if loud==0 then check(#a.clanks==0 and #a.world==0,id..": no hard contact, no sound") end
        for n=2,#a.clanks do check(a.clanks[n].t-a.clanks[n-1].t>=contact.COOLDOWN-1e-6 or a.clanks[n].gain>=a.clanks[n-1].gain*contact.ESCALATE or not a.clanks[n].got,id..": no stack of the player's clanks") end
        local burst=0
        for n=1,#a.world do local m=0 for j=n,#a.world do if a.world[j].t-a.world[n].t<rivals.WINDOW then m=m+1 end end if m>burst then burst=m end end
        check(burst<=rivals.BUDGET,id..": the rivals' cues stay inside the budget ("..burst..")")
        check(a.sum==b.sum,id..": the race with the audio and without it ends in the same state (the simulation is not touched)")
    end
end

print("AUDIO CONTACT PASS: "..checks.." checks")
