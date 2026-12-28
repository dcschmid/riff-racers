-- S4-14 follow-up: the cues of the timed hazards (presses, jets, pistons, bells) must come from a bank that is ATTACHED in the world that has the hazard.
-- Until then ambience.lua asked every world for `mw_*` sounds, which only the metal_world_1 bank has: the presses and jets of Iron Chorus (bank iron_chorus) were requested from a bank that is
-- not attached there and stayed silent (about 150 refused requests a race, counted by the voice registry's `denied` counters in the real engine).
-- 1. for every track of the game: every cue name its hazards can use resolves to a sound of the track's own bank;
-- 2. a real lap on Iron Chorus: the presses creak and thud, the jets hiss, through the real service, and nothing is refused for a missing bank.
-- SKIP_REAL_LAP=true skips the lap (second interpreter lane).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local DT=1/60
hash=function(s) return s end
local started=0
sound={set_group_gain=function() end,pause=function() end,play=function() started=started+1;return started end,stop=function() end,set_gain=function() end,set_pan=function() end}
go={set=function() end}
local audio=require "game.core.audio.service"
local voices=audio.voices
local ambience=require "game.core.audio.ambience"
local registry=require "game.content.audio.sounds"
local catalog=require "game.content.catalog"
local gimmicks=require "game.core.track.gimmicks"

-- which cue names can a hazard of this track use (the same table ambience.lua reads, through the same rules)
local function cue_names(hazard)
    if hazard.silent then return {} end          -- the second and third row of the Thermal Vent Sequence (F05-T09): the first row speaks for the wave
    if hazard.kind=="grate" and hazard.cue=="thermal" then return {"spark_zap","steam_vent"} end          -- its first row keeps the flame set of the lava vents
    if hazard.kind=="grate" and (hazard.cue=="fog" or hazard.cue=="drips") then return {} end          -- Stage Fog (C03-T10) and Stone Drips (C03-T12) are silent: no free cue in the Cathedral's bank (ambience.lua hazard_cues)
    if hazard.kind=="grate" and hazard.cue=="wind" then return {} end          -- the wind of the Stormwalk Connector (T04-T06) is silent: the storm is the bed of the bridge zone already
    if hazard.kind=="grate" and hazard.cue=="icefall" then return {"structure_creak","press_thud"} end          -- the Icefall Signals (F05-T11) keep the sounds of the falling ice
    if hazard.kind=="grate" and (hazard.cue=="icewind" or hazard.cue=="cinder") then return {"gust_rise","gust_blow"} end          -- the Ice Bridge Winds (F05-T10) and the Cinder Drifts (F05-T12): a set of their own
    if hazard.kind=="grate" and hazard.cue=="heat" then return {} end          -- the heat fields of the Lava Vent Bypass (F05-T06) warn with light: the crackle and the hiss of the bank belong to the lava vents before them
    if hazard.kind=="gate" and hazard.cue=="organ" then return {} end          -- the Organ Shutters (C03-T11) are silent too: a pair that closes on one beat cannot share a cue-free sound (rule R11)
    if hazard.kind=="swing" and not hazard.telegraph then return {"bell_toll"} end          -- a held hammer (a swing with a telegraph) uses the press cues
    local names={}
    local sets={press={"structure_creak","press_thud"},piston={"steam_vent"},steam={"steam_vent"},flame={"spark_zap","steam_vent"},arc={"spark_zap"},hammer={"metal_clank"}}
    local set=hazard.kind=="sweep" and hazard.cue=="hammer" and sets.hammer or hazard.cue=="steam" and sets.steam or hazard.kind=="grate" and ((hazard.cue=="forge" or hazard.cue=="gravel" or hazard.cue=="rivets") and sets.press or {"grate_warm","grate_hiss"}) or sets[hazard.kind=="burst" and (hazard.cue or "steam") or ((hazard.kind=="press" or hazard.kind=="swing" or hazard.kind=="sweep") and "press" or "piston")]
    for _,name in ipairs(set or {}) do names[#names+1]=name end
    return names
end

-- 1. every track, every hazard: a sound of the track's own bank ------------------------------------------------------------------------------------------------------------------------------
local tracks_checked,cues_checked=0,0
for _,track in ipairs(catalog.tracks) do
    local config=require('game.core.overlay').apply(catalog.world(track.world_id).config,track.overlay)       -- the track's own audio profile is an overlay on its world
    local bank=config.audio and config.audio.bank
    local hazards=track.runtime.timed_hazards or {}
    if #hazards>0 then
        check(bank~=nil,track.id..": a world with timed hazards names its sound bank")
        tracks_checked=tracks_checked+1
        for _,hazard in ipairs(hazards) do
            for _,name in ipairs(cue_names(hazard)) do
                local id=ambience.cue_sound(bank,name)
                check(id~=nil,track.id..": the cue '"..name.."' of hazard "..hazard.id.." has a sound in bank "..bank)
                check(registry[id].bank==bank,track.id..": '"..id.."' is in bank "..bank)
                cues_checked=cues_checked+1
            end
        end
    end
end
check(tracks_checked>=4 and cues_checked>10,"the check covered "..tracks_checked.." tracks and "..cues_checked.." cues")
-- the two naming schemes
check(ambience.cue_sound("iron_chorus","press_thud")=="press_thud" and ambience.cue_sound("metal_world_1","press_thud")=="mw_press_thud","Iron Chorus uses the plain names, the metal_world_1 worlds the mw_ ones")
check(ambience.cue_sound("iron_chorus","steam_vent")=="steam_vent" and ambience.cue_sound("metal_world_1","steam_vent")=="mw_steam_vent","also for the steam, which Iron Chorus always had")
check(ambience.cue_sound("no_such_bank","press_thud")==nil and ambience.cue_sound("iron_chorus","no_such_cue")==nil,"a bank or a cue that is not there gives nothing: the cue is skipped without a request")
-- the new Iron Chorus entries are the same sounds as the metal_world_1 ones (same file, same level, same limits)
for _,name in ipairs({"press_thud","structure_creak","spark_zap"}) do
    local own,shared=registry[name],registry["mw_"..name]
    check(own.bank=="iron_chorus" and own.asset==shared.asset and own.gain==shared.gain and own.max_voices==shared.max_voices and own.cooldown==shared.cooldown,name..": the Iron Chorus entry is the metal_world_1 sound under its own id")
end

-- 2. a lap on Iron Chorus ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------
if not SKIP_REAL_LAP then
    local harness=require 'tests.lap_harness'
    local world=require 'game.worlds.metal.world';local track=require 'game.worlds.metal.track'
    audio.attach("race","main:/main#");audio.attach("iron_chorus","main:/main#")
    local played={}
    local real=audio.play_world
    audio.play_world=function(id,options) played[id]=(played[id] or 0)+1;return real(id,options) end
    local state
    local ticks=0
    local before_no_bank=voices.denied.no_bank
    harness.run{world=world,track=track,laps=1,max_time=200,on_tick=function(session,_k,tick)
        if not state then state=ambience.new(session) end
        ambience.step(state,session,DT);ticks=ticks+1
    end}
    audio.play_world=real
    check(ticks>3000,"a lap of "..ticks.." ticks went through the real ambience mixer")
    check((played.structure_creak or 0)>=3 and (played.press_thud or 0)>=3,"the presses creak and thud on Iron Chorus ("..tostring(played.structure_creak).." creaks, "..tostring(played.press_thud).." thuds in one lap)")
    check(played.mw_press_thud==nil and played.mw_structure_creak==nil and played.mw_spark_zap==nil and played.mw_steam_vent==nil,"nothing is requested from the bank that is not there")
    check(voices.denied.no_bank==before_no_bank,"and the registry refused nothing for a missing bank ("..(voices.denied.no_bank-before_no_bank).." refusals)")
    local flames=0;for _,h in ipairs(track.timed_hazards or {}) do if h.kind=="burst" then flames=flames+1 end end
    check(flames==0 or (played.spark_zap or 0)+(played.steam_vent or 0)>=1,"the flame jets give their spark and steam cues ("..tostring(played.spark_zap).." sparks, "..tostring(played.steam_vent).." steam)")
end

-- 3. a world profile may name its own sound for a stage of a cue set (S4-23 follow-up: the strike of the riot pyro of Razorline Riot) ------------------------------------------------------------------
-- The profile key is `cue_overrides`. The sound is taken when the bank HAS it; until then (nothing is registered before the owner has heard it) the stage plays the cue the set always had, and a world
-- without the key is not touched by a sound that another world's profile names.
do
    local razorline=require "game.content.audio.worlds.razorline_riot"
    local frostfire=require "game.content.audio.worlds.frostfire_run"
    check(razorline.cue_overrides and razorline.cue_overrides.flame and razorline.cue_overrides.flame.strike[1]=="flame_burst","the Razorline profile names the strike of the flame cue")
    check(frostfire.cue_overrides==nil,"the Frostfire profile (a flame jet too) names nothing")
    local function jet_world(config)
        return {mode="solo",clock={time=0},zone={1},karts={{x=0,y=.28,z=0,yaw=0,vx=0,vz=0}},world={audio=config},
            track={art_zones={{id="pit"}},points={{x=0,z=0}},timed_hazards={{id="jet",kind="burst",cue="flame",node=1,offset=0,period=4.091,telegraph=1.023,strike=.25,extended=.85,retract=.45}}}}
    end
    local function one_period(config)
        local session=jet_world(config)
        local state=ambience.new(session);state.bank=config.bank
        local played={}
        local real=audio.play_world
        audio.play_world=function(id,options) played[#played+1]={id=id,gain=options.gain};return {} end
        for _=1,math.floor(9*60) do
            session.clock.time=session.clock.time+DT
            ambience.step(state,session,DT)
        end
        audio.play_world=real
        return played
    end
    local function ids(list) local out={};for _,c in ipairs(list) do out[#out+1]=c.id end return table.concat(out,",") end
    local before=one_period(razorline)
    check(ids(before):find("mw_spark_zap")==1 and ids(before):find("mw_steam_vent")~=nil and ids(before):find("mw_flame_burst")==nil,"nothing registered: the jet announces with the spark and strikes with the steam it always had ("..ids(before)..")")
    registry.mw_flame_burst={asset="/assets/audio/processed/worlds/metal_world_1/flame_burst_r1.wav",category="ambience",bank="metal_world_1",gain=.3,pitch_min=1,pitch_max=1,gain_min=1,gain_max=1,cooldown=.05,max_voices=1,loop=false,priority=65,positional=false,duration=1}
    local after=one_period(razorline)
    check(ids(after):find("mw_spark_zap")==1 and ids(after):find("mw_flame_burst")~=nil and ids(after):find("mw_steam_vent")==nil,"registered: the strike is the flame burst, the telegraph is the same ("..ids(after)..")")
    for _,c in ipairs(after) do if c.id=="mw_flame_burst" then check(math.abs(c.gain-1.05)<1e-6,"at the level of the profile (1.05 at the nozzle, "..c.gain..")") end end
    check(#after==#before,"one cue per stage, as before ("..#after.." against "..#before..")")
    local other=one_period(frostfire)
    check(ids(other):find("mw_flame_burst")==nil and ids(other):find("mw_steam_vent")~=nil,"a world without the key keeps the steam ("..ids(other)..")")
    registry.mw_flame_burst=nil
end

-- 4. the level of the pendulum bell and of the random accents is the profile's (S4-24) ---------------------------------------------------------------------------------------------------------------------
-- `cue_overrides.swing.swing = {name, level}` scales the toll of a swinging hazard; `accent_levels` scales a random accent of a sound (the default is .65). The Cathedral's bell was 5.5 dB over the engine
-- loop at the pendulum and its random toll rose the engine's bands by 2.6 to 4.6 dB in the recorded mix.
do
    local cathedral=require "game.content.audio.worlds.cathedral_of_ash"
    check(cathedral.cue_overrides and cathedral.cue_overrides.swing.swing[1]=="bell_toll" and cathedral.cue_overrides.swing.swing[2]<1,"the Cathedral profile names a level for the toll of its pendulum")
    check(cathedral.accent_levels and cathedral.accent_levels.mw_bell_toll and cathedral.accent_levels.mw_bell_toll<.65,"and a level for the bell as a random accent")
    local function world(config)
        return {mode="solo",clock={time=0},zone={1},karts={{x=0,y=.28,z=0,yaw=0,vx=0,vz=0}},world={audio=config},
            track={art_zones={{id="bell_tower"}},points={{x=0,z=0}},timed_hazards={{id="bell",kind="swing",node=1,offset=0,period=3.243,amplitude=.96}}}}
    end
    local function played(config,seconds)
        local session=world(config)
        local state=ambience.new(session);state.bank=config.bank
        local list={}
        local real=audio.play_world
        audio.play_world=function(id,options) list[#list+1]={id=id,gain=options.gain};return {} end
        for _=1,math.floor(seconds*60) do session.clock.time=session.clock.time+DT;ambience.step(state,session,DT) end
        audio.play_world=real
        return list
    end
    local plain={bank="metal_world_1",fade_seconds=.5,global_layers={},zones={},emitters={},accents={}}
    local default=played(plain,8)
    local tolls=0;for _,c in ipairs(default) do if c.id=="mw_bell_toll" then tolls=tolls+1;check(math.abs(c.gain-1)<1e-6,"without an override the toll is at the spatial gain (1 at the pendulum): "..c.gain) end end
    check(tolls>=2,"the pendulum tolls at least twice in 8 s ("..tolls..")")
    local scaled=played({bank="metal_world_1",fade_seconds=.5,global_layers={},zones={},emitters={},accents={},cue_overrides={swing={swing={"bell_toll",.35}}}},8)
    local n=0;for _,c in ipairs(scaled) do if c.id=="mw_bell_toll" then n=n+1;check(math.abs(c.gain-.35)<1e-6,"with the override the toll is at the profile's level: "..c.gain) end end
    check(n==tolls,"the same number of tolls ("..n..")")
    -- the accents: a zone that has two sounds, one with its own level
    local accents={bank="metal_world_1",fade_seconds=.5,global_layers={},zones={},emitters={},accents={bell_tower={"mw_bell_toll","mw_structure_creak"}},accent_levels={mw_bell_toll=.3}}
    local session=world(accents);session.track.timed_hazards={}
    local state=ambience.new(session);state.bank="metal_world_1"
    local heard={}
    local real=audio.play_world
    audio.play_world=function(id,options) heard[#heard+1]={id=id,gain=options.gain};return {} end
    for _=1,60*90 do session.clock.time=session.clock.time+DT;ambience.step(state,session,DT) end
    audio.play_world=real
    local bell,creak=0,0
    for _,c in ipairs(heard) do
        if c.id=="mw_bell_toll" then bell=bell+1;check(math.abs(c.gain-.3)<1e-6,"the bell accent is at its own level "..c.gain) end
        if c.id=="mw_structure_creak" then creak=creak+1;check(math.abs(c.gain-.65)<1e-6,"the creak accent at the default .65 "..c.gain) end
    end
    check(bell>=1 and creak>=1,"both accents came in 90 s ("..bell.." bells, "..creak.." creaks)")
end

-- 4. the Ice Bridge Winds (Sprint 6 F05-T10): the gust rises with the warning and falls over the deck with the strike, from its own place on the route, and it is heard further off than the other hazards ----------------
do
    local track=require "game.worlds.metal.frostfire_run.track"
    local wind;for _,h in ipairs(track.timed_hazards) do if h.id=="bridge_wind" then wind=h end end
    check(wind and wind.route=="high_road" and not wind.silent,"the wind lies on the High Road and speaks")
    local function heard(x,z)          -- {id,gain,time} of the cues and the number of ducks in one period
        local list,ducks,session={},0,{mode="solo",clock={time=0},zone={1},karts={{x=x,y=8,z=z,yaw=0,vx=0,vz=0}},world={audio={bank="metal_world_1",fade_seconds=.5,global_layers={},zones={},emitters={},accents={}}},
            track={art_zones={{id="split"}},points=track.points,timed_hazards={wind}}}
        local state=ambience.new(session);state.bank="metal_world_1"
        local play,hook=audio.play_world,audio.music_hook
        audio.play_world=function(id,options) list[#list+1]={id=id,gain=options.gain,time=session.clock.time};return {} end
        audio.music_hook=function(name) if name=="duck" then ducks=ducks+1 end end
        for _=1,math.floor(wind.period*60+.5) do session.clock.time=session.clock.time+DT;ambience.step(state,session,DT) end
        audio.play_world,audio.music_hook=play,hook
        return list,ducks
    end
    local at,ducks=heard(wind.x,wind.z)
    check(#at==2 and at[1].id=="mw_gust_rise" and at[2].id=="mw_gust_blow","one rise and one blow in a period")
    check(math.abs(at[2].time-at[1].time-wind.telegraph)<2*DT,"the blow comes with the strike, "..wind.telegraph.." s after the rise began")
    check(math.abs(at[1].gain-1)<1e-6 and ducks==1,"full level at the field itself, not at the road node beside it")
    local far,none=heard(wind.x+100,wind.z)
    check(#far==2 and math.abs(far[1].gain-.25)<1e-6 and none==0,"heard at 100 m, a quarter of the level, and the music does not give way there")
    check(#heard(wind.x+200,wind.z)==0,"and not at 200 m")
end

print("AUDIO HAZARD CUES PASS: "..checks.." checks"..(SKIP_REAL_LAP and " (no real lap)" or " incl. a real lap on Iron Chorus"))
