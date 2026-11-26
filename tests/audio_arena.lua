-- S4-22: the arena of Iron Chorus: ONE crowd loop in every zone, and a crowd that answers the arena's swell without ever being a roar (game/core/audio/ambience.lua `crowd_reaction`,
-- game/content/audio/worlds/iron_chorus.json). The REAL voice service, the REAL ambience module, the REAL swell of Sprint 3 (game/core/environment/cheer.lua) and the REAL profile run on stand-ins for
-- the Defold natives.
--   python3 tools/validation/run_lua.py tests/audio_arena.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local next_id=100
sound={set_group_gain=function() end,pause=function() end,stop=function() end,set_gain=function() end,set_pan=function() end,
    play=function() next_id=next_id+1;return next_id end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local audio=require "game.core.audio.service"
local voices=audio.voices
local ambience=require "game.core.audio.ambience"
local cheer=require "game.core.environment.cheer"
local comfort=require "game.core.environment.comfort"
local data=require "game.content.foundation.vfx"
local iron=require "game.content.audio.worlds.iron_chorus"
local razorline=require "game.content.audio.worlds.razorline_riot"
audio.attach(iron.bank,"main:/main#")
comfort.override({flashing=false,motion=false,brightness=false})          -- the swell at its full size (the settings are the accessibility test's, below)

local ZONES={"arena","canyon","guitar","forge","backstage","jump","finale","pit"}
local LANDMARKS={{id="main_stage_1",position={x=0,y=0,z=252}},{id="forge_furnace_1",position={x=111,y=0,z=281}}}
local function index_of(name) for i,z in ipairs(ZONES) do if z==name then return i end end end
local function session_in(zone,over)
    local art={};for i,id in ipairs(ZONES) do art[i]={id=id} end
    local s={mode="solo",karts={{x=0,y=.28,z=-600,yaw=0,vx=0,vz=0}},zone={index_of(zone)},clock={time=0},world={audio=iron},
        track={id="iron_chorus",laps=3,points={{x=0,z=0}},landmarks=LANDMARKS,art_zones=art,timed_hazards={}},
        race={phase="ready",paused=false,elapsed=0,drivers={},go_serial=nil},humans={[1]={entrant_id=1}}}
    for k,v in pairs(over or {}) do s[k]=v end
    for i=1,12 do s.race.drivers[i]={laps=0,finished=false} end
    return s
end
local function crowd_voices()
    local list={}
    for _,h in pairs(voices.active) do if tostring(h.id):find("^crowd") then list[#list+1]=h.id end end
    table.sort(list)
    return list
end
local function release(state)
    for _,layer in pairs(state.layers) do audio.stop_loop(layer.handle) end
    for _,list in pairs(state.emitter_slots or {}) do for _,slot in ipairs(list) do audio.stop_loop(slot.handle) end end
end
local function advance(state,s,seconds,swell)
    local dt=1/60
    for _=1,math.floor(seconds/dt+.5) do
        if swell then swell.step(swell.state,s,dt) end
        ambience.step(state,s,dt)
    end
end

-- 1. one crowd loop in every zone, the one the profile says --------------------------------------------------------------------------------------------------------------------------------------------------
do
    local expect={arena="crowd_stage",canyon="crowd_distant",guitar="crowd_stage",forge="crowd_distant",backstage="crowd_stage",jump="crowd_stage",finale="crowd_stage",pit="crowd_stage"}
    for _,zone in ipairs(ZONES) do
        local s=session_in(zone)
        local state=ambience.new(s)
        advance(state,s,4)
        local loops=crowd_voices()
        check(#loops==1 and loops[1]==expect[zone],zone..": one crowd loop, "..expect[zone].." ("..table.concat(loops,",")..")")
        release(state)
    end
end

-- 2. a walk through every zone: two crowd loops only while a fade overlaps, one again three seconds into the next zone ---------------------------------------------------------------------------------
do
    local s=session_in("arena")
    local state=ambience.new(s)
    local worst,settled_ok=0,true
    for _,zone in ipairs(ZONES) do
        s.zone[1]=index_of(zone)
        for frame=1,60*6 do
            ambience.step(state,s,1/60)
            local n=#crowd_voices()
            if n>worst then worst=n end
            if frame>=60*5 and n~=1 then settled_ok=false end
        end
    end
    check(worst<=2,"crossing every zone: at most two crowd loops, only while the fade overlaps ("..worst..")")
    check(settled_ok,"five seconds into every zone (the fade of 0.75 s needs about four to let a voice go): exactly one crowd loop")
    release(state)
end

-- 3. the stage emitter (crowd_stage, 100 m round the stage) never makes a second crowd voice: the layer of the zone holds the voice ------------------------------------------------------------------
do
    local s=session_in("arena");s.karts[1].z=200          -- 52 m from the stage
    local state=ambience.new(s)
    advance(state,s,4)
    check(#crowd_voices()==1,"next to the stage: one crowd voice ("..#crowd_voices()..")")
    release(state)
end

-- 4. the swell lifts the crowd of the zone, by the profile's gain, never past the ceiling the check rule R9 keeps ---------------------------------------------------------------------------------------
local rest=iron.zones.arena.crowd_stage
local gain=iron.crowd_reaction.gain
do
    local s=session_in("arena")
    local swell={state=cheer.new(),step=cheer.step}
    local state=ambience.new(s)
    advance(state,s,4,swell)
    close(state.target.crowd_stage,rest,1e-9,"before the start: the crowd is at its rest level")
    local layer=state.layers.crowd_stage
    close(layer.gain,rest,.01,"... and the voice has reached it")
    local voices_before=voices.count()
    s.race.phase="racing";s.race.go_serial=1
    local top,top_gain=0,0
    for _=1,60*12 do
        swell.step(swell.state,s,1/60);ambience.step(state,s,1/60)
        top=math.max(top,state.target.crowd_stage);top_gain=math.max(top_gain,layer.gain)
        check(voices.count()==voices_before,"the swell never starts a voice")
    end
    check(top>rest*1.15,string.format("the start lifts the crowd: target %.3f over rest %.3f",top,rest))
    check(top<=rest*(1+gain*data.tracks.iron_chorus.atmosphere.cheer.go)+1e-6,string.format("... by the profile's gain x the start's swell, not more (%.3f)",top))
    check(top_gain>rest*1.1,string.format("the voice follows (%.3f)",top_gain))
    -- whatever the swell: the ceiling of the profile (`max`, the number rule R9 of tools/audio_pipeline/world_mix.py keeps under the engine) holds, also for the biggest swell a track can have (the cap of its profile)
    s.cheer=data.tracks.iron_chorus.atmosphere.cheer.cap
    advance(state,s,.5)
    check(state.target.crowd_stage<=iron.crowd_reaction.max+1e-9 and state.target.crowd_stage>rest,string.format("a swell at the profile's cap (%.1f) is held at the ceiling %.2f (%.3f)",s.cheer,iron.crowd_reaction.max,state.target.crowd_stage))
    s.cheer=nil
    advance(state,s,6,swell)
    close(state.target.crowd_stage,rest,1e-9,"ten seconds after the start the swell is gone, the crowd is back at rest")
    close(layer.gain,rest,.01,"... and the voice with it")
    release(state)
end

-- 5. the biggest event, the flag, is the ceiling of the profile; a pass is a small lift, a pass every six seconds (the cooldown) never keeps the crowd up -------------------------------------------------
do
    local s=session_in("finale")
    local swell={state=cheer.new(),step=cheer.step}
    local state=ambience.new(s)
    s.race.phase="racing";s.race.go_serial=1
    advance(state,s,20,swell)
    s.race.drivers[1].finished=true
    local top=0
    for _=1,60*8 do swell.step(swell.state,s,1/60);ambience.step(state,s,1/60);top=math.max(top,state.target.crowd_stage) end
    local rest_finale=iron.zones.finale.crowd_stage
    check(top>rest_finale*1.3 and top<=rest_finale*(1+gain*1.1)+1e-6,string.format("the flag lifts the finale's crowd by up to %.0f %% and not past the ceiling (%.3f of %.3f)",gain*110,top,rest_finale*(1+gain*1.1)))
    -- a minute of passes at the fastest rate the swell's cooldown allows
    local p=session_in("arena");p.race.phase="racing";p.race.go_serial=1
    local st={state=cheer.new(),step=cheer.step}
    local pst=ambience.new(p)
    advance(pst,p,40,st)                                                    -- the start dies away first
    local pass=data.tracks.iron_chorus.atmosphere.cheer.pass
    local above_half,above_one,frames,top_p=0,0,0,0
    for f=1,60*120 do
        if f%(60*6)==1 then st.state.target=math.max(st.state.target,pass) end         -- a pass every 6 s: the cooldown of the profile (cheer.pass_cooldown)
        st.step(st.state,p,1/60);ambience.step(pst,p,1/60)
        if f>60*6 then
            frames=frames+1
            local lift=20*math.log(pst.target.crowd_stage/rest,10)
            if lift>.5 then above_half=above_half+1 end
            if lift>1.05 then above_one=above_one+1 end
            top_p=math.max(top_p,lift)
        end
    end
    check(above_one==0 and top_p<=1.05,string.format("passes every 6 s for two minutes: the crowd never rises more than 1.05 dB over rest (%.2f dB)",top_p))
    check(above_half<=frames*.3,string.format("... and is more than 0.5 dB up for %.0f %% of the time (limit 30 %%)",100*above_half/frames))
    release(state);release(pst)
end

-- 6. where the crowd is not (the canyon, the forge), nothing rises; a world without the key and a session without a swell are as before ---------------------------------------------------------------------------
do
    local s=session_in("canyon");s.cheer=1.1
    local state=ambience.new(s)
    advance(state,s,4)
    close(state.target.crowd_distant,.55,1e-9,"the canyon's distant crowd does not answer the swell")
    check(state.target.crowd_stage==nil and #crowd_voices()==1,"... and no stage crowd starts there")
    release(state)
    local a=session_in("arena");a.cheer=nil
    local st=ambience.new(a);advance(st,a,2)
    close(st.target.crowd_stage,rest,1e-9,"a session without a swell (a Riff Rewind playback, a track without the profile): the rest level")
    release(st)
    -- (S4-27: Razorline Riot and Frostfire Run have their own `crowd_reaction` now; the Cathedral's crowd sits under its zone and has none)
    local cathedral=require "game.content.audio.worlds.cathedral_of_ash"
    local r=session_in("pit",{world={audio=cathedral}});r.cheer=1.1
    audio.attach(cathedral.bank,"main:/main#")
    local rs=ambience.new(r);advance(rs,r,2)
    close(rs.target.mw_crowd_distant or 0,cathedral.zones.pit.mw_crowd_distant or 0,1e-9,"a world without `crowd_reaction` is not lifted (the Cathedral)")
    release(rs)
    audio.attach(iron.bank,"main:/main#")
end

-- 7. the accessibility settings of Sprint 2 reach the swell as they do the lights: under reduced flashing the lift is 40 % (the swell's own `calm`), the profile does not look at the setting -----------------
do
    local lift={}
    for _,calm in ipairs({false,true}) do
        comfort.override({flashing=calm,motion=false,brightness=false})
        local s=session_in("arena");local swell={state=cheer.new(),step=cheer.step}
        local state=ambience.new(s);advance(state,s,2,swell)
        s.race.phase="racing";s.race.go_serial=1
        local top=0
        for _=1,60*4 do swell.step(swell.state,s,1/60);ambience.step(state,s,1/60);top=math.max(top,state.target.crowd_stage) end
        lift[calm and "calm" or "plain"]=top/rest-1
        release(state)
    end
    close(lift.calm/lift.plain,.4,.03,"reduced flashing: the lift of the crowd is the swell's 40 %")
    comfort.override({flashing=false,motion=false,brightness=false})
end

-- 8. restarts: the old loops end, the new race starts exactly one crowd loop, whatever swell the old one died in -------------------------------------------------------------------------------------------------
do
    local counts={}
    local s=session_in("arena");local swell={state=cheer.new(),step=cheer.step}
    local state=ambience.new(s)
    for restart=1,6 do
        s.race.phase="racing";s.race.go_serial=restart
        advance(state,s,restart%2==0 and .4 or 2.5,swell)                         -- some restarts hit the race in the middle of the start's swell
        local before=voices.count()
        -- the restart: the race bank is attached again (every loop ends), a new ambience state, the swell forgets (cheer.reset), the new race counts from zero
        audio.attach(iron.bank,"main:/main#")
        check(voices.count()==0 and voices.loop_started-voices.loop_ended==0,"restart "..restart..": attaching the bank ends every loop ("..voices.count().." left of "..before..")")
        cheer.reset(swell.state)
        s=session_in("arena");swell.state=swell.state
        s.race.phase="ready"
        state=ambience.new(s)
        advance(state,s,3,swell)
        counts[#counts+1]=#crowd_voices()
        close(state.target.crowd_stage,rest,1e-9,"restart "..restart..": the new race's crowd starts at rest")
    end
    local all_one=true;for _,n in ipairs(counts) do if n~=1 then all_one=false end end
    check(all_one,"six restarts: one crowd loop each time ("..table.concat(counts,",")..")")
    release(state)
end

print("AUDIO ARENA PASS: "..checks.." checks")
