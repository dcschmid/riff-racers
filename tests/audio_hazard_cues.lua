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
    if hazard.kind=="swing" then return {"bell_toll"} end
    local names={}
    local sets={press={"structure_creak","press_thud"},piston={"steam_vent"},steam={"steam_vent"},flame={"spark_zap","steam_vent"},arc={"spark_zap"}}
    local set=sets[hazard.kind=="burst" and (hazard.cue or "steam") or (hazard.kind=="press" and "press" or "piston")]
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

print("AUDIO HAZARD CUES PASS: "..checks.." checks"..(SKIP_REAL_LAP and " (no real lap)" or " incl. a real lap on Iron Chorus"))
