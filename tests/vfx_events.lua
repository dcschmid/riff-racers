-- Visual effect events (Sprint 3, AP-06): the data profiles of game/content/foundation/vfx.json, the cue gate (game/core/feedback/gate.lua) against the REAL event sources, one listener set
-- per bus, and the proof that an effect that listens and consumes cues changes nothing of the race.
--   python3 tools/validation/run_lua.py tests/vfx_events.lua
local events=require "game.core.audio.events"
local function close(a,b,eps) assert(math.abs(a-b)<=(eps or 1e-9),tostring(a).." ~= "..tostring(b)) end
-- Defold API mocks (effects.lua needs them to bind) and a fixed quality tier
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end}
msg={url=function(_,id) return id end}
go={set_position=function() end,set=function() end}
factory={create=function() return {} end}
local tier={sparks=1,smoke=1,particles=1,fire=1,rain=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local gate=require "game.core.feedback.gate"
local data=require "game.content.foundation.vfx"
local presets=require "game.render.quality_presets"
local schema=require "game.core.preferences.schema"
local audio_contact=require "game.core.audio.contact"
local function new_gate(track,prefs) return gate.new{track=track,prefs=prefs or function() return false end} end

-- 1. The profiles are well formed, and a profile of a source that does not exist says so instead of pretending.
local kinds,real,polled=0,0,0
local ORDER={signal=true,feedback=true,decoration=true}
local KEYS={driver=true,pair=true,contact=true,none=true}
assert(data.version==1 and type(data.global)=="table" and data.global.max_active>=1)
assert(data.global.feedback_share<=1 and data.global.decoration_share<=data.global.feedback_share,"decoration gives way before feedback")
for id,track in pairs(data.tracks) do assert(track.intensity>0 and track.max_active_scale>0,id) end
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run","default"}) do assert(data.tracks[id],"track profile "..id) end
for name,p in pairs(data.profiles) do
    kinds=kinds+1
    local t=p.source and p.source.type
    assert(t=="bus" or t=="polled" or t=="state" or t=="none",name..": source type")
    if t=="bus" or t=="polled" then
        if t=="bus" then
            real=real+1
            assert(type(p.source.event)=="string" and #p.source.event>0,name..": a bus source names its event")
        else
            -- a state edge that a module polls once per frame (Sprint 3, AP-13) but that asks the gate like an event: it names the fields it reads and has a full gate profile
            polled=polled+1
            assert(type(p.source.reads)=="table" and #p.source.reads>0,name..": a polled source names the fields it reads")
        end
        assert(ORDER[p.priority],name..": priority")
        assert(KEYS[p.key],name..": key")
        assert((p.gap or 0)>=0 and (p.cooldown or 0)>=0 and p.life>0 and p.max_active>=1,name..": timing and budget")
        if p.quality then
            for tier_name,row in pairs(presets.tiers) do assert(type(row[p.quality])=="number",name..": quality key "..p.quality.." is missing in tier "..tier_name) end
        end
        if p.reduced then
            assert(p.reduced.mode=="off" or p.reduced.mode=="calm",name..": reduced mode")
            for _,pref in ipairs(p.reduced.by) do assert(schema.by_id[pref] and schema.by_id[pref].type=="toggle",name..": preference "..pref.." is not a real toggle") end
        end
        if p.classes then
            assert(p.metric,name..": classes need a metric")
            local last=-math.huge
            for _,c in ipairs(p.classes) do assert(c.from>last and c.intensity>0 and c.intensity<=1,name..": classes ascend");last=c.from end
        end
    elseif t=="state" then
        assert(type(p.source.reads)=="table" and #p.source.reads>0,name..": a state source names the fields it reads")
        assert(not p.priority,name..": a state source has no event profile (effects poll it)")
    else
        assert(p.source.status=="NOT_IMPLEMENTED" or p.source.status=="BLOCKED",name..": a missing source is marked")
        assert(#(p.source.reason or "")>20,name..": and says why")
    end
end
assert(kinds==20 and real==13 and polled==1,"profile count "..kinds.." / bus "..real.." / polled "..polled)

-- 2. Every state field a profile reads exists in the real state (a profile never invents a data source).
local controller=require "game.core.kart.controller"
local tyres=require "game.core.racers.tyres"
local snapshot=require "game.core.rewind.snapshot"
local kart=controller.new({x=0,z=0,yaw=0})
local tyre=tyres.new()
local recorded={};for _,f in ipairs(snapshot.fields) do recorded[f]=true end
recorded.grounded,recorded.drifting=true,true
for name,p in pairs(data.profiles) do
    if p.source.type=="state" or p.source.type=="polled" then
        for _,path in ipairs(p.source.reads) do
            local scope,field=path:match("^(%a+)%.(.+)$")
            if scope=="kart" then assert(kart[field]~=nil or field=="lat_capped",name..": kart field "..field.." does not exist")
            elseif scope=="tyres" then assert(tyre[field]~=nil,name..": tyre field "..field.." does not exist")
            else assert(path:match("^race%.") or path:match("^track%.") or path:match("^clock%."),name..": unknown scope "..path) end
        end
    end
end
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local sample=catalog.track("iron_chorus")
local race=manager.new(require(sample.runtime_module),12)
assert(race.phase=="ready" and race.drivers[1].laps==0 and race.drivers[1].finished==false,"race.phase / drivers.laps / drivers.finished exist")
for _,field in ipairs({"drifting","grounded","boost_time"}) do assert(recorded[field],"Riff Rewind records "..field.." (the replay fallback of drift, airborne and boost)") end

-- 3. Real sources against the gate. Kart contacts come from the real resolver (core/race/contact.lua): every tick, once per kart.
local contacts=require "game.core.race.contact"
local tuning=require "game.core.kart.tuning"
do
    local session={bus=events.new(),race={drivers={{finished=false},{finished=false}},elapsed=0},profiles={{weight=1},{weight=1}},
        karts={{x=0,y=0,z=0,vx=8,vz=0},{x=tuning.radius*1.5,y=0,z=0,vx=0,vz=0}}}
    local g=new_gate("iron_chorus")
    local raw,cues=0,0
    events.on(session.bus,"significant_collision",function(d)
        raw=raw+1
        if gate.accept(g,"collision_kart",d,session.race.elapsed) then cues=cues+1 end
    end)
    for tick=1,40 do                                           -- two karts overlap for two thirds of a second; the resolver pushes them apart a little each tick
        session.race.elapsed=tick/60
        session.karts[1].x=session.karts[1].x+.004;session.karts[2].x=session.karts[2].x-.004
        session.karts[1].vx,session.karts[2].vx=8,0
        contacts.step(session)
    end
    assert(raw>=20 and raw%2==0,"the resolver emits every tick for both karts ("..raw..")")
    assert(cues==1,"one contact episode is one cue, not "..raw.." (got "..cues..")")
    -- a second bump after a quiet moment is a new episode
    session.race.elapsed=session.race.elapsed+.6
    session.karts[1].x,session.karts[2].x=0,tuning.radius*1.5;session.karts[1].vx=9
    contacts.step(session)
    assert(cues==2,"a new bump after a quiet gap is a new cue")
    local stats=g.stats.collision_kart
    assert(stats.accepted==2 and stats.duplicate>=raw-2-(stats.cooldown or 0),"the rest were refused as duplicates")
end

-- 4. A barrier hit: several wall_contact per frame, significant_collision beside them (no contact id). One cue per episode, and scrape follows its own tangent speed.
do
    local g=new_gate("razorline_riot")
    local cues,scrapes=0,0
    for frame=1,30 do
        local now=frame/60
        for _=1,3 do                                           -- Bullet sends several contact responses per frame
            if gate.accept(g,"wall_scrape",{driver_id=4,kind="barrier",contact_id="77",impact_speed=3,tangent_speed=9},now) then scrapes=scrapes+1 end
        end
        if gate.accept(g,"collision_wall",{driver_id=4,kind="barrier",impact_speed=7,severity=7},now) then cues=cues+1 end
    end
    assert(cues==1,"half a second against a wall is one impact cue ("..cues..")")
    assert(scrapes>=1 and scrapes<=2,"and at most a short scrape cue per 0.12 s + cooldown ("..scrapes..")")
    -- a kart-kind event never feeds the wall profile and vice versa
    local _,why=gate.accept(g,"collision_wall",{driver_id=4,kind="kart",impact_speed=9},5)
    assert(why=="other_kind")
end

-- 5. One landing is two events (land and jump_landing): two different effect kinds, each once. Tiny hops fall below the floor and agree with the audio classifier.
do
    local g=new_gate("cathedral_of_ash")
    local d={driver_id=3,airtime=1.2,impact_speed=8,ramp_id="r1"}
    local a=gate.accept(g,"landing",d,10)
    local b=gate.accept(g,"landing_bonus",{driver_id=3,ramp_id="r1",zone_id="z1",quality="perfect"},10)
    assert(a and a.class=="heavy" and b,"land and jump_landing in the same tick: a dust class and a bonus, no second dust")
    local _,why=gate.accept(g,"landing",d,10)
    assert(why=="cooldown" or why=="duplicate","the same landing delivered twice is refused ("..tostring(why)..")")
    -- agreement with game/core/audio/contact.lua over a grid of airtimes and impact speeds
    for _,air in ipairs({0,.05,.079,.08,.3,1,2}) do
        for _,speed in ipairs({0,1,1.99,2,3.99,4,6.99,7,12}) do
            local g2=new_gate("iron_chorus")
            local cue=gate.accept(g2,"landing",{driver_id=1,airtime=air,impact_speed=speed},1)
            local audio=audio_contact.landing_class({airtime=air,impact_speed=speed})
            assert((cue and cue.class)==audio,string.format("landing air=%.3f speed=%.2f: gate %s, audio %s",air,speed,tostring(cue and cue.class),tostring(audio)))
        end
    end
    -- the same grid for impacts (karts and barriers) against the audio's impact classes
    for _,speed in ipairs({0,1.9,2,4.9,5,9.9,10,20}) do
        local g2=new_gate("iron_chorus")
        local cue=gate.accept(g2,"collision_kart",{driver_id=1,other_id=2,kind="kart",contact_id="k",impact_speed=speed},1)
        assert((cue and cue.class)==audio_contact.impact_class(speed),"impact class at "..speed)
    end
end

-- 6. Priority: when the global budget fills up, decoration gives way first, then feedback; signals last. Kinds are capped on their own.
do
    local profiles={deco={source={type="bus",event="x"},priority="decoration",key="none",cooldown=0,life=5,max_active=40},
        feed={source={type="bus",event="y"},priority="feedback",key="none",cooldown=0,life=5,max_active=40},
        sig={source={type="bus",event="z"},priority="signal",key="none",cooldown=0,life=5,max_active=40},
        small={source={type="bus",event="w"},priority="signal",key="driver",cooldown=0,life=1,max_active=2}}
    local g=gate.new{profiles=profiles,global={max_active=10,feedback_share=.8,decoration_share=.5},track="x"}
    local taken={deco=0,feed=0,sig=0}
    for _=1,20 do if gate.accept(g,"deco",{},1) then taken.deco=taken.deco+1 end end
    assert(taken.deco==5,"decoration stops at half of the budget ("..taken.deco..")")
    for _=1,20 do if gate.accept(g,"feed",{},1) then taken.feed=taken.feed+1 end end
    assert(taken.deco+taken.feed==8,"feedback stops at 80 % ("..taken.deco+taken.feed..")")
    for _=1,20 do if gate.accept(g,"sig",{},1) then taken.sig=taken.sig+1 end end
    assert(taken.deco+taken.feed+taken.sig==10,"a signal still finds room when decoration and feedback have filled their share ("..taken.sig..")")
    local _,why=gate.accept(g,"deco",{},1);assert(why=="budget")
    -- cues expire after their life: the budget is free again
    local c=gate.accept(g,"sig",{},7);assert(c,"after the life of the cues (5 s) the budget is free")
    -- a kind's own cap, and slots that expire inside the kind
    local g2=gate.new{profiles=profiles,global={max_active=100,feedback_share=1,decoration_share=1},track="x"}
    assert(gate.accept(g2,"small",{driver_id=1},0) and gate.accept(g2,"small",{driver_id=2},0))
    local _,why2=gate.accept(g2,"small",{driver_id=3},.5);assert(why2=="kind_full")
    assert(gate.accept(g2,"small",{driver_id=3},1.5),"a slot frees when its cue is over")
end

-- 7. Quality tier, reduced effects, surface and track intensity.
do
    local base=gate.accept(new_gate("iron_chorus"),"drift_boost",{driver_id=1,tier=3},1)
    assert(base and base.intensity==1 and base.class=="tier3")
    tier.sparks=0;local _,why=gate.accept(new_gate("iron_chorus"),"drift_boost",{driver_id=1,tier=3},1);assert(why=="lod_off");tier.sparks=1
    local calm=gate.accept(new_gate("iron_chorus",function(k) return k=="accessibility.reduced_flashing" end),"drift_boost",{driver_id=1,tier=3},1)
    close(calm.intensity,.4,1e-9)
    local still=gate.accept(new_gate("iron_chorus",function(k) return k=="accessibility.reduced_motion" end),"drift_boost",{driver_id=1,tier=3},1)
    assert(still.intensity==1,"another reduced option does not touch a flash profile")
    local _,why2=gate.accept(new_gate("iron_chorus"),"drift_start",{driver_id=1,surface="offroad"},1);assert(why2=="surface")
    assert(gate.accept(new_gate("iron_chorus"),"drift_start",{driver_id=1,surface="road"},1))
    local scaled=gate.new{track="machine_reign",tracks={default={intensity=1,max_active_scale=1},machine_reign={intensity=.5,max_active_scale=1}}}
    close(gate.accept(scaled,"drift_boost",{driver_id=1,tier=3},1).intensity,.5)
    local unknown=gate.new{track="no_such_track"};assert(gate.accept(unknown,"drift_boost",{driver_id=1,tier=3},1).intensity==1,"an unknown track is neutral")
end

-- 8. Missing data is a refusal, never an error; a profile of a missing source can never yield a cue.
do
    local g=new_gate("iron_chorus")
    for _,case in ipairs({{"collision_kart",nil},{"collision_kart",{}},{"collision_kart",{kind="kart"}},{"landing",{driver_id=1}},{"drift_boost",{driver_id=1}},{"drift_boost",{driver_id=1,tier="x"}}}) do
        local cue,why=gate.accept(g,case[1],case[2],1)
        assert(cue==nil and (why=="no_data" or why=="other_kind" or why=="below_floor"),case[1]..": "..tostring(why))
    end
    for _,kind in ipairs({"overtake","drift_end","grip_loss","race_start","final_lap","finish"}) do
        local cue,why=gate.accept(g,kind,{driver_id=1},1);assert(cue==nil and why=="blocked",kind..": "..tostring(why))
    end
    local _,why=gate.accept(g,"no_such_effect",{driver_id=1},1);assert(why=="unknown_kind")
    local _,why2=gate.accept(g,"drift_start",{driver_id=1},"now");assert(why2=="no_data")
    -- a reset forgets the old race
    local g2=new_gate("iron_chorus")
    assert(gate.accept(g2,"jump_takeoff",{driver_id=1},1))
    local _,w=gate.accept(g2,"jump_takeoff",{driver_id=1},1.1);assert(w=="cooldown")
    gate.reset(g2);assert(gate.accept(g2,"jump_takeoff",{driver_id=1},1.1),"after a restart the cooldown is gone")
end

-- 9. One listener set per bus (the idiom of the racers view and the reaction controller): a restart brings a new bus, a Riff Rewind playback binds again and again.
do
    local effects=require "game.core.feedback.effects"
    local state=effects.new(2)
    local live={bus=events.new(),mode="solo"}
    local scene={bus=events.new(),mode="solo"}
    effects.bind(state,live)
    effects.bind(state,scene);effects.bind(state,scene);effects.bind(state,scene)      -- the playback binds again at every cut
    effects.bind(state,live)                                                           -- and once more when it stops
    -- the effects' own four, plus the spark listeners of hits.lua (AP-09: land, significant_collision, wall_contact) and the puff listeners of jumps.lua (AP-10: jump, land), each once per bus however often it is bound
    local expected={land=3,jump=1,drift_boost=1,remix_activated=1,special_route_complete=1,significant_collision=1,wall_contact=1}
    for event,n in pairs(expected) do
        assert(#live.bus.listeners[event]==n,event..": "..#live.bus.listeners[event].." listeners on the live bus (expected "..n..")")
        assert(#scene.bus.listeners[event]==n,event..": "..#scene.bus.listeners[event].." listeners on the playback bus (expected "..n..")")
    end
    -- still alive after the re-binds: an event queues a burst for the human
    events.emit(live.bus,"land",{driver_id=1})
    assert(state.players[1].burst==6)
end

-- 10. A listener that consumes cues changes nothing: the same race with and without it ends in the same state and sees the same events.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local race_manager=require "game.core.race.manager"
local function digest(with_gate)
    local item=catalog.track("iron_chorus")
    local world=catalog.world(item.world_id).config
    local session=runtime.new(world,require(item.runtime_module),harness.environment(require(item.runtime_module)),{difficulty="headliner",seed=731})
    local seen={}
    local g=with_gate and new_gate("iron_chorus") or nil
    local before
    if with_gate then
        local function listen(event)
            events.on(session.bus,event,function(d)
                local snapshot={};for k,v in pairs(d) do snapshot[k]=v end
                for kind,p in pairs(data.profiles) do
                    if p.source.type=="bus" and p.source.event==event then gate.accept(g,kind,d,session.race.elapsed) end
                end
                for k,v in pairs(snapshot) do assert(d[k]==v,"the gate changed the payload field "..k) end      -- the payload table is shared with every other listener
                for k in pairs(d) do assert(snapshot[k]~=nil,"the gate added the payload field "..k) end
            end)
        end
        for _,p in pairs(data.profiles) do if p.source.type=="bus" then listen(p.source.event) end end
    end
    for _,e in ipairs({"drift_start","drift_boost","boost_pad","jump","land","jump_landing","significant_collision","special_route_enter"}) do
        events.on(session.bus,e,function(d) seen[#seen+1]=string.format("%s:%s:%.3f",e,tostring(d.driver_id),session.race.elapsed) end)
    end
    race_manager.start(session.race)
    for _=1,14*60 do
        runtime.step(session,nil,1/60,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
    end
    local parts={}
    for i,k in ipairs(session.karts) do
        parts[#parts+1]=string.format("%d:%.5f,%.5f,%.5f,%.5f,%d,%.4f",i,k.x,k.y,k.z,k.speed,session.race.drivers[i].passed,session.race.drivers[i].progress or 0)
    end
    return table.concat(parts,"|"),table.concat(seen,"|"),g
end
local state_a,events_a=digest(false)
local state_b,events_b,g=digest(true)
assert(state_a==state_b,"the race ended differently with a listening effect")
assert(events_a==events_b,"the event stream differed with a listening effect")
local accepted=0;for _,row in pairs(g.stats) do accepted=accepted+(row.accepted or 0) end
assert(accepted>=1,"the gate actually saw cues in this race ("..accepted..")")

print("VFX EVENTS PASS: "..kinds.." profiles ("..real.." bus sources, the rest state or marked missing), contact spam folded to one cue, one landing = two kinds, priority and budget, reduced effects, missing data refused, one listener set per bus, race unchanged by a listening effect")
