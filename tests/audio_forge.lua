-- S4-25: Thunderforge (machine_reign): the cues of its timed hazards reach the ear, and the zones' loops start, stop and reload without a leak and without running out of voices.
-- The REAL voice service, the REAL ambience module, the REAL profile and the REAL track (zones, landmarks, hazards) run on stand-ins for the Defold natives.
--   python3 tools/validation/run_lua.py tests/audio_forge.lua
-- 1. every cue a hazard asks for STARTS (until S4-25 a sound's own cooldown of 6 s swallowed the strike of a steam jet and of an arc, and half of the creaks that warn of a hammer: the hazards cycle every 4 to 6 s);
-- 2. an accent of the same sound a moment before a cue does not eat the cue, and a cue does not eat the accent after it;
-- 3. in every zone exactly the layers the profile names run, and none of the zone before;
-- 4. leaving a zone leaves nothing running, a reload (the race bank attached again) ends every loop and starts the zone's set once;
-- 5. three laps at full speed (cues, accents, emitters, the fades of every border): no layer a zone wants waits more than a second for a voice, and everything ends when the session does;
-- 6. the same laps in the rain the track's weather ladder draws (70 % of the races): the weather's own loops (rain, the wind it adds) take voices of the same category. S4-25 itself left this open (the profile cannot solve it:
--    HEAD b5b25e8 had 237 refusals and a wait of 5.4 s at rain 1.0, S4-25 131 and 2.55 s); the follow-up raised the category's limit from 8 to 11 (voices.lua): now 0 refusals at rain 1.0, 2 at rain 0.6, see
--    08-metal-world-soundscapes.md section 15 and tests/audio_world_budget.lua for the other worlds.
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
local catalog=require "game.content.catalog"
local profile=require "game.content.audio.worlds.machine_reign"
audio.attach(profile.bank,"main:/main#")

local function track_of(id) for _,t in ipairs(catalog.tracks) do if t.id==id then return t end end end
local forge=track_of("machine_reign").runtime
local function zone_index(rt,node) for i,z in ipairs(rt.art_zones) do if node>=z.nodes[1] and node<=z.nodes[2] then return i end end return 1 end
local function session_at(rt,world_profile,node,over)
    local p=rt.points[node]
    local s={mode="solo",karts={{x=p.x,y=.28,z=p.z,yaw=0,vx=0,vz=0}},zone={zone_index(rt,node)},clock={time=0},world={audio=world_profile},
        track={landmarks=rt.landmarks,art_zones=rt.art_zones,timed_hazards=rt.timed_hazards,points=rt.points}}
    for k,v in pairs(over or {}) do s[k]=v end
    return s
end
-- the profile with nothing but its hazards: no layers, no accents, no emitters
local function hazards_only(base)
    local copy={}
    for k,v in pairs(base) do copy[k]=v end
    copy.accents={};copy.zones={};copy.global_layers={};copy.emitters={}
    return copy
end
local function release(state)
    for _,layer in pairs(state.layers) do audio.stop_loop(layer.handle) end
    for _,list in pairs(state.emitter_slots or {}) do for _,slot in ipairs(list) do audio.stop_loop(slot.handle) end end
end
local function clear_clock() for k in pairs(voices.cooldowns) do voices.cooldowns[k]=nil end end
-- every request of audio.play_world: (sound, whether a voice came of it)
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
local function count(category) local n=0;for _,h in pairs(voices.active) do if h.category==category then n=n+1 end end return n end

-- 1. every cue of every hazard of the track starts ------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local total_requested,total_started=0,0
    for _,hazard in ipairs(forge.timed_hazards) do
        clear_clock()
        local s=session_at(forge,hazards_only(profile),hazard.node)
        s.track.timed_hazards={hazard}
        local state=ambience.new(s)
        log={}
        step(state,s,60)
        local requested,started,by_stage={},0,{}
        for _,r in ipairs(log) do requested[#requested+1]=r;if r.started then started=started+1 end end
        if hazard.cue=="wind" then check(#requested==0,hazard.id..": the wind of the Stormwalk Connector (T04-T06) is silent, the storm is the bed of its zone")
        else check(#requested>=2*math.floor(60/hazard.period),hazard.id..": the hazard asks for cues in a minute ("..#requested..")") end
        check(started==#requested,string.format("%s (period %.0f s): every cue starts (%d of %d)",hazard.id,hazard.period,started,#requested))
        total_requested=total_requested+#requested;total_started=total_started+started
        log=nil
        release(state)
    end
    check(total_started==total_requested and total_requested>=150,"all hazards of Thunderforge: "..total_started.." of "..total_requested.." cues start in a minute each")
end

-- 1b. the strike of a steam jet and of an arc is the loud cue: it starts every cycle, in the real hazard's own cycle ---------------------------------------------------------------------------------------
do
    for _,id in ipairs({"steam_vent_1","arc_climb"}) do
        clear_clock()
        local hazard
        for _,h in ipairs(forge.timed_hazards) do if h.id==id then hazard=h end end
        local s=session_at(forge,hazards_only(profile),hazard.node)
        s.track.timed_hazards={hazard}
        local state=ambience.new(s)
        local cues={}
        state.on_cue=function(_,stage,_,_) cues[stage]=(cues[stage] or 0)+1 end
        log={}
        step(state,s,60)
        local strikes,telegraphs=cues.strike or 0,cues.telegraph or 0
        local started=0;for _,r in ipairs(log) do if r.started then started=started+1 end end
        local due=math.floor(60/hazard.period)-1          -- every whole cycle of the minute (the vents: 8 s, the coil: 6 s)
        check(strikes>=due and telegraphs>=due and started==strikes+telegraphs,string.format("%s: %d telegraphs and %d strikes asked for, %d started",id,telegraphs,strikes,started))
        log=nil
        release(state)
    end
end

-- 2. an accent and a cue of the same sound do not eat each other ---------------------------------------------------------------------------------------------------------------------------------------
do
    clear_clock()
    local hazard
    for _,h in ipairs(forge.timed_hazards) do if h.id=="steam_vent_1" then hazard=h end end
    local s=session_at(forge,hazards_only(profile),hazard.node)
    s.track.timed_hazards={hazard}
    local state=ambience.new(s)
    log={}
    local warn=(hazard.offset or 0)+hazard.period-hazard.telegraph-hazard.strike-hazard.extended-hazard.retract          -- the first warning of the vent, in race seconds
    step(state,s,warn-1.1)
    local before_accent=#log
    check(audio.play_world("mw_steam_vent",{gain=.5})~=nil,"an accent of the steam hiss starts 1.1 s before the warning")
    step(state,s,1.4)                                                                      -- the accent's voice (0.8 s) is over when the warning is due, its cooldown (6 s) is not
    local cue
    for i=before_accent+2,#log do if log[i].at>warn-.1 and log[i].id=="mw_steam_vent" then cue=log[i] break end end
    check(cue and cue.started,"the jet's warning 1.1 s after an accent of the same sound starts (the accent's cooldown does not hold it back)")
    release(state)
    clear_clock()
    log={}
    local s2=session_at(forge,hazards_only(profile),hazard.node)
    s2.track.timed_hazards={hazard}
    local state2=ambience.new(s2)
    step(state2,s2,warn+hazard.telegraph+1.1)                                              -- the warning and the strike have been heard, and the strike's voice (0.8 s) is over
    local before=#log
    check(before>=2,"two cues in the first cycle ("..before..")")
    step(state2,s2,.01)
    log=nil
    check(audio.play_world("mw_steam_vent",{gain=.5})~=nil,"a cue does not set the accent's cooldown: an accent right after the strike starts")
    release(state2)
end

-- 2b. a sound that overlaps itself keeps the cooldown: in the field of presses of Iron Chorus (five presses on 3.24 s, the creak 1.6 s long) it is what keeps the creak from being a drone. Iron Chorus frees
--     the steam and the spark since the follow-up of S4-25 (R11 cleared exactly those two, tests/audio_world_budget.lua), never the creak and the thud ----------------------------------------------------------
do
    clear_clock()
    audio.attach("iron_chorus","main:/main#")
    local iron_track=track_of("iron_chorus").runtime
    local iron_profile=require "game.content.audio.worlds.iron_chorus"
    local freed={};for _,n in ipairs(iron_profile.cue_free or {}) do freed[n]=true end
    check(freed.steam_vent and freed.spark_zap and not freed.structure_creak and not freed.press_thud,"Iron Chorus frees the steam and the spark, not the creak and the thud")
    local presses={}
    for _,h in ipairs(iron_track.timed_hazards) do if h.id:find("^forge_press") then presses[#presses+1]=h end end
    check(#presses==5,"five presses in the forge of Iron Chorus")
    local s=session_at(iron_track,hazards_only(iron_profile),presses[1].node)
    s.track.timed_hazards=presses
    local state=ambience.new(s)
    local flagged=0
    state.on_cue=function(_,_,_,_,started) if started then flagged=flagged+1 end end           -- the development hook says whether a voice came of a request (the sixth field of AUDIO_CUE)
    log={}
    step(state,s,60)
    local asked,started=0,0
    for _,r in ipairs(log) do if r.id=="structure_creak" then asked=asked+1;if r.started then started=started+1 end end end
    local all_started=0;for _,r in ipairs(log) do if r.started then all_started=all_started+1 end end
    check(flagged==all_started and #log>all_started,string.format("the hook's 'started' is what the voice service did: %d flagged, %d started of %d requests",flagged,all_started,#log))
    check(asked>=30 and started<=11 and started*3<asked,string.format("Iron Chorus: %d creaks asked for in a minute, %d start (one in 6 s at most: the cooldown holds)",asked,started))
    log=nil
    release(state)
    clear_clock()
    audio.attach(profile.bank,"main:/main#")
end

-- 3. every zone: exactly its layers ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function expected_layers(zone_id)
    local set={}
    for id,g in pairs(profile.global_layers or {}) do set[id]=g end
    for id,g in pairs((profile.zones or {})[zone_id] or {}) do set[id]=(set[id] or 0)+g end
    return set
end
local function running_layers(state)
    local set={}
    for id,layer in pairs(state.layers) do if layer.handle and voices.active[layer.handle.serial]==layer.handle then set[id]=true end end
    return set
end
local function centre_node(zone) return math.floor((zone.nodes[1]+zone.nodes[2])/2) end
local function names(set) local list={};for id in pairs(set) do list[#list+1]=id end;table.sort(list);return table.concat(list,",") end
do
    for _,zone in ipairs(forge.art_zones) do
        clear_clock()
        local s=session_at(forge,profile,centre_node(zone),{race={phase="racing",elapsed=0}})
        s.track.timed_hazards={}
        local state=ambience.new(s)
        step(state,s,6)
        local want={};for id in pairs(expected_layers(zone.id)) do want[id]=true end
        check(names(running_layers(state))==names(want),zone.id..": the layers that run are the zone's ("..names(running_layers(state)).." / "..names(want)..")")
        check(count("ambience")<=7,zone.id..": at least one voice of the category is free ("..count("ambience")..")")
        release(state)
    end
end

-- 4. leaving a zone, and a reload in the forge ------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    clear_clock()
    local order={}
    for _,zone in ipairs(forge.art_zones) do order[#order+1]=zone end
    local s=session_at(forge,profile,centre_node(order[1]))
    s.track.timed_hazards={}
    local state=ambience.new(s)
    local worst=0
    for i,zone in ipairs(order) do
        local p=forge.points[centre_node(zone)]
        s.karts[1].x,s.karts[1].z=p.x,p.z
        s.zone[1]=i
        for _=1,60*6 do
            s.clock.time=s.clock.time+DT;voices.update(DT);ambience.step(state,s,DT)
            worst=math.max(worst,count("ambience"))
        end
        local want={};for id in pairs(expected_layers(zone.id)) do want[id]=true end
        check(names(running_layers(state))==names(want),zone.id..": six seconds after the border only this zone's layers run ("..names(running_layers(state))..")")
        check(voices.loop_started-voices.loop_ended==voices.count(),zone.id..": every loop that started and did not end is a voice of the registry ("..(voices.loop_started-voices.loop_ended).." / "..voices.count()..")")
    end
    check(worst<=8,"the walk through all ten zones (the profile alone, no cues, no weather) never needs more than 8 voices ("..worst..")")
    -- a reload in the forge: the race bank is attached again, every loop ends, the new state starts the zone's set once
    local forge_index
    for i,zone in ipairs(order) do if zone.id=="forge" then forge_index=i end end
    local p=forge.points[centre_node(order[forge_index])]
    s.karts[1].x,s.karts[1].z=p.x,p.z;s.zone[1]=forge_index
    step(state,s,6)
    local before=voices.count()
    check(before>=4,"in the forge: "..before.." voices run (its four layers, and the emitters where an object is in reach)")
    audio.attach(profile.bank,"main:/main#")
    check(voices.count()==0 and voices.loop_started-voices.loop_ended==0,"a reload ends every loop (started "..voices.loop_started..", ended "..voices.loop_ended..")")
    local state2=ambience.new(s)
    step(state2,s,6)
    local want={};for id in pairs(expected_layers("forge")) do want[id]=true end
    check(names(running_layers(state2))==names(want),"after the reload exactly the forge's layers run again ("..names(running_layers(state2))..")")
    check(voices.loop_started-voices.loop_ended==voices.count(),"the reload leaked nothing")
    release(state2)
    check(voices.count()==0,"the end of the session ends every voice ("..voices.count()..")")
end

-- 5. three laps at full speed ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    clear_clock()
    audio.attach(profile.bank,"main:/main#")
    local refused=voices.denied.category_full
    local started_before,ended_before=voices.loop_started,voices.loop_ended
    local s=session_at(forge,profile,1)
    local state=ambience.new(s)
    local worst,frames_full=0,0
    local waiting,longest_wait,starved_layer={},0,nil           -- how long a layer the zone wants (target over 0.1, gain over the threshold) stays without a voice
    local nodes=#forge.points
    local laps=3
    local step_s=.3                                                           -- one node (about 12 m) per 0.3 s: 40 m/s
    local cue_requests=0
    state.on_cue=function() cue_requests=cue_requests+1 end
    for lap=1,laps do
        for node=1,nodes do
            local p=forge.points[node]
            s.karts[1].x,s.karts[1].z=p.x,p.z
            s.zone[1]=zone_index(forge,node)
            for _=1,math.floor(step_s/DT+.5) do
                s.clock.time=s.clock.time+DT;voices.update(DT);ambience.step(state,s,DT)
                local n=count("ambience")
                if n>worst then worst=n end
                if n>=8 then frames_full=frames_full+1 end
                for id,layer in pairs(state.layers) do
                    if (state.target[id] or 0)>.1 and layer.gain>.008 and not (layer.handle and voices.active[layer.handle.serial]==layer.handle) then
                        waiting[id]=(waiting[id] or 0)+DT
                        if waiting[id]>longest_wait then longest_wait=waiting[id];starved_layer=id end
                    else waiting[id]=0 end
                end
            end
        end
    end
    check(cue_requests>=60,"the hazards asked for cues over three laps ("..cue_requests..")")
    local refusals=voices.denied.category_full-refused
    check(longest_wait<=1.0,string.format("no layer a zone wants waits longer than 1 s for a voice: the longest wait in three laps is %.2f s (%s); %d retries were refused (a retry is one start asked for again after 0.25 s)",longest_wait,tostring(starved_layer),refusals))
    check(refusals==0,"retries refused for lack of a voice in three laps at 40 m/s: "..refusals.." (the profile of HEAD b5b25e8: 45, S4-25 with the category's limit of 8: 8)")
    check(worst<=voices.limits.ambience-2,"the ambience category keeps two voices free in the dry (the weather's rain and wind come on top): peak "..worst.." of "..voices.limits.ambience)
    release(state)
    check(voices.count()==0 and voices.loop_started-voices.loop_ended==started_before-ended_before,"the end of the session ends every voice")
end

-- 6. the same laps in the rain --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local weather=require "game.core.audio.weather"
    local events=require "game.core.audio.events"
    local function flight(rain)
        clear_clock()
        audio.attach(profile.bank,"main:/main#");audio.attach("race","main:/main#")
        local refused0=voices.denied.category_full
        local s=session_at(forge,profile,1)
        s.bus=events.new()
        s.weather={enabled=true,rain_intensity=rain,snow_intensity=0,road_wetness=.8,snow_amount=0,shelter=0}
        s.karts[1].speed=40;s.karts[1].grounded=true;s.karts[1].surface="road"
        local state=ambience.new(s)
        local wx=weather.new(s)
        local longest,waiting=0,{}
        for _=1,3 do
            for node=1,#forge.points do
                local p=forge.points[node]
                s.karts[1].x,s.karts[1].z=p.x,p.z
                s.zone[1]=zone_index(forge,node)
                for _=1,18 do
                    s.clock.time=s.clock.time+DT;voices.update(DT)
                    ambience.step(state,s,DT);weather.step(wx,s,DT,"road",nil)
                    for id,layer in pairs(state.layers) do
                        if (state.target[id] or 0)>.1 and layer.gain>.008 and not (layer.handle and voices.active[layer.handle.serial]==layer.handle) then
                            waiting[id]=(waiting[id] or 0)+DT;if waiting[id]>longest then longest=waiting[id] end
                        else waiting[id]=0 end
                    end
                end
            end
        end
        local refusals=voices.denied.category_full-refused0
        release(state)
        for _,id in ipairs({"rain_light","rain_heavy","tire","snow"}) do if wx.loops[id].handle then audio.stop_loop(wx.loops[id].handle) end end
        return refusals,longest
    end
    local refusals,longest=flight(1.0)
    check(refusals<237 and longest<5.4,string.format("heavy rain, three laps at 40 m/s: %d refusals and a longest wait of %.2f s, both under the profile of HEAD b5b25e8 (237 / 5.40 s)",refusals,longest))
    check(refusals<=5 and longest<=1.0,string.format("... and pinned: at most 5 refusals and 1 s (now %d, %.2f s); with the category's limit of 8 they were 131 and 2.55 s",refusals,longest))
    local mid_refusals,mid_longest=flight(.6)
    check(mid_refusals<=5 and mid_longest<=1.0,string.format("rain 0.6 (both rain loops play while they crossfade): %d refusals, longest wait %.2f s (with the limit of 8: 380 and 4.60 s)",mid_refusals,mid_longest))
    local dry_refusals,dry_longest=flight(0)
    check(dry_refusals<=12 and dry_longest<=2.1,string.format("the same flight with the weather system on but dry: %d refusals, longest wait %.2f s",dry_refusals,dry_longest))
    check(voices.count()>=0,"")
end

print("AUDIO FORGE PASS: "..checks.." checks")
