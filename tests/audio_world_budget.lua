-- S4-25 follow-up: the four other metal worlds (Iron Chorus, Razorline Riot, Into the Cathedral, Frostfire Run) get what Thunderforge got, and the weather gets its voices.
-- The REAL voice service, the REAL ambience and weather modules, the REAL profiles and the REAL tracks run on stand-ins for the Defold natives.
--   python3 tools/validation/run_lua.py tests/audio_world_budget.lua
-- 1. `cue_free`: every cue of a hazard whose sound a world frees from the sound's own cooldown STARTS (a sound's cooldown of 6 s swallowed the strike of a steam jet and of an arc while the hazards cycle every 4 to 6 s);
--    without the key the same cues are swallowed (the test has teeth); the cues R11 found overlapping (the creak and the thud of a field of presses, the two steam jets of Frostfire) are NOT freed;
-- 2. the cooldown still holds where it keeps the creak of a field of presses from being a drone (Iron Chorus, Razorline Riot);
-- 3. the weather's loops (one or two rain loops, the wind it adds) have voices: three laps at 40 m/s in the rain (or snow) the track's ladder draws, no layer a zone wants waits for a voice (the category's limit was 8: in rain
--    380 refused starts and a wait of 4.6 s on Thunderforge, 391 and 4.8 s in the Cathedral), the total of all voices stays under the hard cap, and the category stays under its limit.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local next_id=100
sound={set_group_gain=function() end,pause=function() end,stop=function() end,set_gain=function() end,set_pan=function() end,
    play=function() next_id=next_id+1;return next_id end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end

local audio=require "game.core.audio.service"
local voices=audio.voices
local ambience=require "game.core.audio.ambience"
local weather=require "game.core.audio.weather"
local events=require "game.core.audio.events"
local catalog=require "game.content.catalog"

local function track_of(id) for _,t in ipairs(catalog.tracks) do if t.id==id then return t end end end
local function zone_index(rt,node) for i,z in ipairs(rt.art_zones) do if node>=z.nodes[1] and node<=z.nodes[2] then return i end end return 1 end
local function session_at(rt,world_profile,node,over)
    local p=rt.points[node]
    local s={mode="solo",karts={{x=p.x,y=.28,z=p.z,yaw=0,vx=0,vz=0}},zone={zone_index(rt,node)},clock={time=0},world={audio=world_profile},
        track={landmarks=rt.landmarks,art_zones=rt.art_zones,timed_hazards=rt.timed_hazards,points=rt.points}}
    for k,v in pairs(over or {}) do s[k]=v end
    return s
end
local function copy(base) local c={};for k,v in pairs(base) do c[k]=v end return c end
-- the profile with nothing but its hazards: no layers, no accents, no emitters
local function hazards_only(base,keep_free)
    local c=copy(base)
    c.accents={};c.zones={};c.global_layers={};c.emitters={}
    if not keep_free then c.cue_free=nil end
    return c
end
local function release(state)
    for _,layer in pairs(state.layers) do audio.stop_loop(layer.handle) end
    for _,list in pairs(state.emitter_slots or {}) do for _,slot in ipairs(list) do audio.stop_loop(slot.handle) end end
end
local function clear_clock() for k in pairs(voices.cooldowns) do voices.cooldowns[k]=nil end end
local log
local real_play=audio.play_world
audio.play_world=function(id,options) local h=real_play(id,options);if log then log[#log+1]={id=id,started=h~=nil,at=voices.time} end;return h end
local DT=1/60
local function step(state,s,seconds)
    for _=1,math.floor(seconds/DT+.5) do
        s.clock.time=s.clock.time+DT
        voices.update(DT)
        ambience.step(state,s,DT)
    end
end
-- The frames of a running game are never equally long. With equal ones a sound whose cooldown is as long as the cycle of its hazard (the creak of Frostfire's Icefall Signals: 6 s and 6 s) comes free on the very
-- frame that asks for it again, and the last digit of the clock decides: 1, 6 or 10 swallowed cues, by the world that was measured before. 50 to 70 frames a second from a fixed row: the same frames in every run.
local function live(state,s,seconds)
    local seed,t=71,0
    while t<seconds do
        seed=(seed*1103+12345)%65536
        local dt=1/(50+20*seed/65536)
        t=t+dt
        s.clock.time=s.clock.time+dt
        voices.update(dt)
        ambience.step(state,s,dt)
    end
end
local function bare(id) return (id:gsub("^mw_","")) end

-- 1. the cues of the freed sounds start ------------------------------------------------------------------------------------------------------------------------------------------------------------------
local FREE={iron_chorus={"spark_zap","steam_vent"},razorline_riot={"spark_zap","steam_vent"},cathedral_of_ash={"press_thud","steam_vent","structure_creak"},frostfire_run={"spark_zap","structure_creak","press_thud"}}
local ORDER={"iron_chorus","razorline_riot","cathedral_of_ash","frostfire_run"}          -- `pairs` would measure the worlds in another order in every run
-- the cues each world asks for in a minute per hazard (alone), with the profile's `cue_free` and without it: [requested, started] for the freed names
local function minute(world,hazard,keep_free)
    local profile=require("game.content.audio.worlds."..world)
    local rt=track_of(world).runtime
    clear_clock()
    audio.attach(profile.bank,"main:/main#")
    local s=session_at(rt,hazards_only(profile,keep_free),hazard.node)
    s.track.timed_hazards={hazard}
    local state=ambience.new(s)
    log={}
    live(state,s,60)
    local out={}
    for _,r in ipairs(log) do
        local n=bare(r.id)
        local entry=out[n] or {asked=0,started=0}
        out[n]=entry
        entry.asked=entry.asked+1
        if r.started then entry.started=entry.started+1 end
    end
    log=nil
    release(state)
    return out
end
for _,world in ipairs(ORDER) do
    local names=FREE[world]
    local profile=require("game.content.audio.worlds."..world)
    local rt=track_of(world).runtime
    local declared={};for _,n in ipairs(profile.cue_free or {}) do declared[n]=true end
    local want={};for _,n in ipairs(names) do want[n]=true end
    for n in pairs(want) do check(declared[n],world..": `cue_free` names "..n) end
    for n in pairs(declared) do check(want[n],world..": `cue_free` names only what R11 cleared ("..n..")") end
    local asked_free,started_free,swallowed_without=0,0,0
    for _,hazard in ipairs(rt.timed_hazards) do
        if hazard.kind~="swing" then
            local with=minute(world,hazard,true)
            local without=minute(world,hazard,false)
            for n in pairs(want) do
                local w=with[n]
                if w then
                    check(w.started==w.asked,string.format("%s %s: every %s cue starts with `cue_free` (%d of %d)",world,hazard.id,n,w.started,w.asked))
                    asked_free=asked_free+w.asked;started_free=started_free+w.started
                end
                local wo=without[n]
                if wo then swallowed_without=swallowed_without+(wo.asked-wo.started) end
            end
        end
    end
    check(asked_free>=20,world..": the hazards ask for the freed sounds ("..asked_free.." cues in a minute each)")
    check(started_free==asked_free,string.format("%s: %d of %d cues of the freed sounds start",world,started_free,asked_free))
    check(swallowed_without>=3,string.format("%s: without `cue_free` the cooldown swallows %d of them",world,swallowed_without))
    print(string.format("  %-17s freed cues: %d asked in a minute per hazard, %d start; without `cue_free` %d of them are swallowed",world,asked_free,started_free,swallowed_without))
end

-- 2. a sound that overlaps itself in a field of presses keeps its cooldown ----------------------------------------------------------------------------------------------------------------------------------
for world,prefix in pairs({iron_chorus="^forge_press",razorline_riot="^core_press"}) do
    local profile=require("game.content.audio.worlds."..world)
    local rt=track_of(world).runtime
    local declared={};for _,n in ipairs(profile.cue_free or {}) do declared[n]=true end
    check(not declared.structure_creak and not declared.press_thud,world..": the creak and the thud of the presses stay under their cooldown")
    clear_clock()
    audio.attach(profile.bank,"main:/main#")
    local presses={}
    for _,h in ipairs(rt.timed_hazards) do if h.id:find(prefix) then presses[#presses+1]=h end end
    check(#presses>=3,world..": a field of presses ("..#presses..")")
    local s=session_at(rt,hazards_only(profile,true),presses[1].node)
    s.track.timed_hazards=presses
    local state=ambience.new(s)
    log={}
    step(state,s,60)
    local asked,started=0,0
    for _,r in ipairs(log) do if bare(r.id)=="structure_creak" then asked=asked+1;if r.started then started=started+1 end end end
    check(asked>=30 and started<=11 and started*3<asked,string.format("%s: %d creaks asked for in a minute, %d start (one in 6 s at most)",world,asked,started))
    log=nil
    release(state)
end

-- 3. the weather has its voices -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function flight(world,kind,level,laps,limit)
    local profile=require("game.content.audio.worlds."..world)
    local rt=track_of(world).runtime
    clear_clock()
    voices.limits.ambience=limit or voices.limits.ambience
    audio.attach(profile.bank,"main:/main#");audio.attach("race","main:/main#")
    local refused0=voices.denied.category_full
    local p0=rt.points[1]
    local s={mode="solo",karts={{x=p0.x,y=.28,z=p0.z,yaw=0,vx=0,vz=0,speed=40,grounded=true,surface="road"}},zone={1},clock={time=0},world={audio=profile},bus=events.new(),
        track={landmarks=rt.landmarks,art_zones=rt.art_zones,timed_hazards=rt.timed_hazards,points=rt.points},
        weather={enabled=level>0,rain_intensity=kind=="rain" and level or 0,snow_intensity=kind=="snow" and level or 0,
            road_wetness=kind=="rain" and level*.8 or 0,snow_amount=kind=="snow" and level*.8 or 0,shelter=0}}
    local state=ambience.new(s)
    local wx=weather.new(s)
    local longest,who,waiting,peak,total_peak=0,nil,{},0,0
    for _=1,laps do
        for node=1,#rt.points do
            local p=rt.points[node]
            s.karts[1].x,s.karts[1].z=p.x,p.z
            s.zone[1]=zone_index(rt,node)
            for _=1,18 do
                s.clock.time=s.clock.time+DT;voices.update(DT)
                ambience.step(state,s,DT);weather.step(wx,s,DT,"road",nil)
                local n=voices.count("ambience");if n>peak then peak=n end
                local t=voices.count();if t>total_peak then total_peak=t end
                for id,layer in pairs(state.layers) do
                    if (state.target[id] or 0)>.1 and layer.gain>.008 and not (layer.handle and voices.active[layer.handle.serial]==layer.handle) then
                        waiting[id]=(waiting[id] or 0)+DT
                        if waiting[id]>longest then longest=waiting[id];who=id end
                    else waiting[id]=0 end
                end
            end
        end
    end
    local refusals=voices.denied.category_full-refused0
    release(state)
    for _,id in ipairs({"rain_light","rain_heavy","tire","snow"}) do if wx.loops[id].handle then audio.stop_loop(wx.loops[id].handle) end end
    return {refusals=refusals,longest=longest,who=who,peak=peak,total=total_peak}
end
local LIMIT=voices.limits.ambience
check(LIMIT>=11,"the ambience category has the voices of its profile (7), a one-shot (1) and the weather (rain, a crossfade of two, and the wind it adds: 3): "..LIMIT)
-- the weather the ladder of each track draws at its worst (the crossfade of the two rain loops is at 0.6)
local CASES={{"iron_chorus","rain",.6},{"razorline_riot","rain",.6},{"cathedral_of_ash","rain",.6},{"machine_reign","rain",.6},{"machine_reign","rain",1.0},{"frostfire_run","snow",1.0}}
local LONGEST={iron_chorus=.6,razorline_riot=.6,cathedral_of_ash=1.3,machine_reign=.9,frostfire_run=.6}      -- measured with the limit of 11 (0, 0, 1.13, 0.30, 0.57); the wait of the Cathedral is a fade of its own, not the weather's
for _,case in ipairs(CASES) do
    local world,kind,level=case[1],case[2],case[3]
    local r=flight(world,kind,level,3)
    check(r.refusals<=5,string.format("%s, %s %.1f: %d refused starts in three laps at 40 m/s",world,kind,level,r.refusals))
    check(r.longest<=LONGEST[world],string.format("%s, %s %.1f: the longest a layer waits for a voice is %.2f s (%s)",world,kind,level,r.longest,tostring(r.who)))
    check(r.peak<=voices.limits.ambience and r.total<=33,string.format("%s, %s %.1f: ambience peak %d of %d, all voices %d of the cap of 33",world,kind,level,r.peak,voices.limits.ambience,r.total))
    print(string.format("  %-17s %s %.1f: %d refused starts, longest wait %.2f s (%s), ambience peak %d, all voices %d",world,kind,level,r.refusals,r.longest,tostring(r.who),r.peak,r.total))
end
-- with the old limit the same rain was a problem: this is what the limit is for
do
    local r=flight("machine_reign","rain",.6,3,8)
    check(r.refusals>=100 and r.longest>=2.0,string.format("with the old limit of 8 Thunderforge in rain 0.6 had %d refused starts and a wait of %.2f s",r.refusals,r.longest))
    print(string.format("  limit 8: machine_reign rain 0.6: %d refused starts, longest wait %.2f s",r.refusals,r.longest))
    voices.limits.ambience=LIMIT
    local r2=flight("cathedral_of_ash","rain",.6,3,8)
    check(r2.refusals>=100 and r2.longest>=2.0,string.format("... and the Cathedral %d and %.2f s",r2.refusals,r2.longest))
    print(string.format("  limit 8: cathedral_of_ash rain 0.6: %d refused starts, longest wait %.2f s",r2.refusals,r2.longest))
    voices.limits.ambience=LIMIT
end

-- 4. the hard total of 33 voices did not move: a category with room that finds the total full takes the voice of the lowest loop of the category below it in priority --------------------------------------------------------
do
    for serial in pairs(voices.active) do voices.active[serial]=nil end
    for k in pairs(voices.owners) do voices.owners[k]=nil end
    voices.banks.race={prefix="main:/main#",urls=nil,paused=false}
    local function fake(category,priority,n) local comps={};for i=1,n do comps[i]="c"..category..i end return {bank="race",category=category,priority=priority,max_voices=n,components=comps,loop=false,id=category} end
    local function fill(category,priority,count,tag)
        local def=fake(category,priority,count)
        for i=1,count do check(voices.allocate(def,nil,nil,tag..i)~=nil,tag..i.." fits") end
    end
    fill("ambience",12,voices.limits.ambience,"a")
    fill("sfx",70,voices.limits.sfx,"s")
    fill("ui",90,voices.limits.ui,"u")
    check(voices.count()==33,"the three full categories hold the hard total: "..voices.count())
    local before=voices.count("ambience")
    local music=voices.allocate(fake("music",50,3),nil,nil,"m1")
    check(music~=nil and voices.count()==33 and voices.count("ambience")==before-1,"a music voice (category with room) takes the voice of an ambience loop, the total stays 33")
    local weak=voices.allocate(fake("music",5,3),nil,nil,"m2")
    check(weak==nil and voices.count()<=33,"a start under every priority is refused: nothing grows past 33")
    for serial in pairs(voices.active) do voices.active[serial]=nil end
    for k in pairs(voices.owners) do voices.owners[k]=nil end
end

print("AUDIO WORLD BUDGET PASS: "..checks.." checks")
