-- S4-23: the two voices of the ambience emitters go to the two best emitters that can really sound (game/core/audio/ambience.lua).
-- Until S4-23 they went to the two best by level. The second of two emitters of a sound with ONE voice (two flame pylons; a press frame beside a layer of the same sound) was refused by the voice service
-- four times a second for as long as it stayed in the top two (67 refusals of mw_machinery_hard in 130 s of a dense field on Razorline Riot), and an emitter of another sound that was in earshot got no voice.
-- The REAL voice service and the REAL ambience module run on stand-ins for the Defold natives; the world is the real Razorline Riot profile.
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
local registry=require "game.content.audio.sounds"
local razorline=require "game.content.audio.worlds.razorline_riot"
audio.attach(razorline.bank,"main:/main#")

local function landmark(id,x,z) return {id=id,position={x=x,y=0,z=z}} end
local function world(landmarks,zone)
    return {mode="solo",karts={{x=0,y=.28,z=0,yaw=0,vx=0,vz=0}},zone={1},clock={time=0},world={audio=razorline},
        track={landmarks=landmarks,art_zones={{id=zone}},timed_hazards={}}}
end
local function sounding_of(state)
    local sounding={}
    for sound,list in pairs(state.emitter_slots or {}) do
        for _,slot in ipairs(list) do if slot.handle and voices.active[slot.handle.serial]==slot.handle then sounding[#sounding+1]=sound end end
    end
    table.sort(sounding)
    return sounding
end
local function run(session,seconds)
    local state=ambience.new(session)
    local refused=voices.denied.same_sound
    for _=1,math.floor(seconds*60) do ambience.step(state,session,1/60) end
    return state,sounding_of(state),voices.denied.same_sound-refused
end
local function release(state)
    for _,layer in pairs(state.layers) do audio.stop_loop(layer.handle) end
    for _,list in pairs(state.emitter_slots or {}) do for _,slot in ipairs(list) do audio.stop_loop(slot.handle) end end
end

-- 1. two flame pylons and a chain in earshot: one fire voice, one chain voice, nothing refused ---------------------------------------------------------------------------------------------------------
do
    local s=world({landmark("arena_pylon_1",3,0),landmark("arena_pylon_2",6,0),landmark("core_chains_1",12,0)},"arena")
    local state,sounding,refused=run(s,4)
    check(#sounding==2 and sounding[1]=="mw_chain_rattle" and sounding[2]=="mw_fire_crackle","one flame and the chain sound ("..table.concat(sounding,",")..")")
    check(refused==0,"nothing is asked of the voice service that it has to refuse ("..refused.." refusals in 4 s; the second pylon is not asked for)")
    release(state)
end

-- 2. a layer of the sound holds a voice: two press frames in earshot, the layer of mw_machinery_hard running (the core), a chain beside them ---------------------------------------------------------------
do
    local s=world({landmark("press_frame_1",4,0),landmark("press_frame_2",7,0),landmark("core_chains_1",10,0)},"core")
    local state,sounding,refused=run(s,4)
    local machines=0;for _,id in ipairs(sounding) do if id=="mw_machinery_hard" then machines=machines+1 end end
    check(state.layers.mw_machinery_hard and state.layers.mw_machinery_hard.handle,"the layer of mw_machinery_hard runs in the core")
    check(machines==1 and #sounding==2,"one press frame (the sound has two voices, the layer holds one) and the chain ("..table.concat(sounding,",")..")")
    check(refused==0,"no refusal ("..refused..")")
    release(state)
end

-- 2b. no layer of the sound: the sound has two voices, so two press frames in earshot both sound (each voice is its own slot) -------------------------------------------------------------------------------
do
    local s=world({landmark("press_frame_1",4,0),landmark("press_frame_2",9,0)},"arena")      -- the arena has no machinery layer
    local state,sounding,refused=run(s,4)
    check(#sounding==2 and sounding[1]=="mw_machinery_hard" and sounding[2]=="mw_machinery_hard","two voices of a two-voice sound ("..table.concat(sounding,",")..")")
    check(refused==0,"no refusal ("..refused..")")
    release(state)
end

-- 3. the old rule, stated: the two best by level would have been the two press frames, the second of them refused every time ---------------------------------------------------------------------------------
do
    local s=world({landmark("press_frame_1",4,0),landmark("press_frame_2",7,0),landmark("core_chains_1",10,0)},"core")
    local state=ambience.new(s)
    for _=1,30 do ambience.step(state,s,1/60) end
    local ranked={};for _,e in ipairs(state.nearest) do ranked[#ranked+1]=e.rule.sound end
    check(ranked[1]=="mw_machinery_hard" and ranked[2]=="mw_machinery_hard","by level the two best emitters are both press frames ("..table.concat(ranked,",")..")")
    release(state)
end

-- 4. an emitter out of earshot takes no voice; a sound with one voice and no layer gives it to the nearest ----------------------------------------------------------------------------------------------------
do
    local s=world({landmark("ring_pylon_1",200,0),landmark("ring_pylon_2",5,0)},"ring")
    local state,sounding,refused=run(s,3)
    check(#sounding==1 and sounding[1]=="mw_fire_crackle" and refused==0,"the pylon in earshot sounds, the one 200 m away is not asked for ("..table.concat(sounding,",").."; "..refused.." refused)")
    local slot=state.emitter_slots.mw_fire_crackle[1]
    local expect=state.emitters[2].target
    check(slot.handle~=nil and math.abs(slot.target-expect)<1e-9 and state.emitters[1].target==0,"the voice carries the near pylon's level ("..string.format("%.3f",slot.target)..")")
    release(state)
end

-- 5. a minute of passing flames never meets a refusal --------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local list={}
    for i=1,10 do list[#list+1]=landmark("ring_pylon_"..i,(i-1)*14,0) end
    list[#list+1]=landmark("core_chains_1",60,3)
    local s=world(list,"ring")
    local state=ambience.new(s)
    local refused=voices.denied.same_sound
    local silent,frames,jump,last=0,0,0,nil
    for f=1,60*60 do
        s.karts[1].x=f/60*35 % 160                          -- 35 m/s along the pylons, around and again
        ambience.step(state,s,1/60)
        if f>120 then
            frames=frames+1
            local fire=state.emitter_slots.mw_fire_crackle
            if fire and last then jump=math.max(jump,math.abs(fire[1].gain-last)) end
            last=fire and fire[1].gain
            if not (fire and fire[1].handle) then silent=silent+1 end
        end
    end
    check(voices.denied.same_sound-refused==0,"a minute along ten pylons and a chain: "..(voices.denied.same_sound-refused).." refusals (639 with a voice for every emitter)")
    check(jump<.06,string.format("the level glides from pylon to pylon: the biggest step of one frame is %.3f (a jump would be the difference of two pylons' levels)",jump))
    check(silent<=frames*.25,string.format("the flame voice follows the kart from pylon to pylon: silent in %d of %d frames (the pylons are 14 m apart, the voice reaches 28 m)",silent,frames))
    release(state)
end

print("AUDIO EMITTERS PASS: "..checks.." checks")
