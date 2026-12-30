-- Generic soundtrack coordinator. World identity and all filenames belong to content.
local audio=require "game.core.audio.service"
local registry=require "game.content.audio.music"
local player=require "game.core.audio.music_player"
local scene_audio=require "game.core.audio.music_scene"
local states=require "game.core.audio.music_state"
local chase_mix=require "game.core.audio.chase_mix"
local mix_plan=require "game.core.audio.mix_plan"
local access=require "game.core.audio.access"          -- (S4-35) the player's REDUCED DYNAMICS scales the depth of the ducks, the duel mix and the energy swell
local M={}
local function cue(id) return registry.cues[id] end
-- S4-28: the music state plan (music_state.lua) lives HERE: this module runs on the wall clock, in the shell, for the whole life of the app, so the plan keeps going when the shell has paused the race (the results are
-- final: time step 0) and is still there for the finish, the podium and the championship. The race session only publishes what the race says (the hook `plan`, audio/session.lua). READ ONLY: nothing below plays anything.
local NO_RACE={race=false}
local function new_plan(name)
    local plan=states.new(name)
    if require("game.core.build_info").dev_config("racing.audio_state","0")=="1" then
        -- dev recorder: every change of the plan with the wall clock, the race clock, the reason, the duel overlay and what the coordinator is doing at that moment (mode and cue)
        plan.on_change=function(from,to,why,m)
            local d=M.state and M.debug() or {cue="none"}
            print(string.format("MUSIC_STATE %.3f,%.3f,%s,%s,%s,%s,%s,%s",socket and socket.gettime() or 0,M.plan_in and M.plan_in.elapsed or 0,from,to,why,tostring(m.chase),tostring(M.mode),tostring(d.cue)))
        end
    end
    return plan
end
-- S4-29: the switch to the final-lap cue and the way back. The numbers are tools/audio_pipeline/final_lap_plan.py's (the data per track is in music.json): the earliest and the latest switch after the hook, the
-- fade (equal power), the gain. `racing.music_final=old` (development only, inert in a release) restores the S4-09 behaviour in the SAME build, for before/after recordings: a fixed 2 s wait, the cosine
-- cross-fade of amplitudes, the cue from its start at its own gain, a return to the song's start, a restart that cuts the old voice at once.
M.FINAL_MIN_WAIT,M.FINAL_MAX_WAIT,M.FINAL_FADE,M.FINAL_GAIN=1.0,6.0,.8,1
M.RACE_GAIN=1               -- the race song's own gain (SOUND-01: it was .8, the same as the last lap's; the owner wants the music in front). final_lap_plan.py BASE_GAIN names the same number
local function legacy() if M.legacy==nil then M.legacy=require("game.core.build_info").dev_config("racing.music_final","new")=="old";player.RETIRE=M.legacy and 0 or player.RETIRE end return M.legacy end
-- A marker (seconds on the cue's own looping clock) crossed in the last update, from `previous` to `now`, the clock wrapping at `length`.
local function crossed(markers,previous,now,length)
    local hit
    for _,t in ipairs(markers) do
        local passed
        if now>=previous then passed=t>previous and t<=now else passed=t>previous or t<=now end
        if passed then hit=t end
    end
    return hit
end
local function record() return require("game.core.build_info").dev_config("racing.audio_state","0")=="1" end
local function world(id) return registry.worlds[id or M.world_id] end
local function play(id,gain,fade,callback,restart,options)
    return M.state and player.play(M.state,id,gain,fade,callback,restart,options)
end
local function reset_context(preserve)
    local record=require("game.core.build_info").dev_config("racing.audio_state","0")=="1"      -- dev recorder (S4-21): the ducks that a torn-down race leaves behind, and that this reset clears
    local before_ducks,before_duck
    if record then local list={};for reason in pairs(M.ducks or {}) do list[#list+1]=reason end;before_ducks=table.concat(list,",");before_duck=M.state and M.state.duck or -1 end
    if M.state then
        if preserve then player.leave_context(M.state) else player.stop(M.state) end
    end
    M.plan_in=nil                                      -- (S4-28) no race any more: the plan goes to OUT
    M.switch_t=nil
    M.mode=nil;M.preview=nil;M.final_pending=nil;M.race_id=nil;M.stingers={}
    M.amplify=false;M.groove={};M.final_energy=0;M.duck_time=0;M.telegraph_time=0;M.mix_state=nil;M.ducks={};M.menu_cue=nil;M.menu_scene=nil;M.menu_step=nil
    if M.state then M.state.energy=1;M.state.duck=1;M.state.sting_duck=1 end
    -- (S4-30) the duel mix goes with the voices: all stopped = no duel mix left for the next cue to start under; a context that KEEPS its voices (a restart, the way to the menu) lets it release on its own (a step on a voice that is
    -- fading out would be audible)
    if M.state and not preserve then M.state.chase=1;M.state.chase_db=0 end
    if record then
        local list={};for reason in pairs(M.ducks or {}) do list[#list+1]=reason end
        print(string.format("MUSIC_RESET preserve=%s ducks_before=[%s] duck_before=%.3f ducks_after=[%s] duck_after=%.3f",tostring(preserve==true),before_ducks,before_duck,table.concat(list,","),M.state and M.state.duck or -1))
    end
end
function M.stop_music() reset_context(false) end
function M.play_menu_music(world_id,scene,step)
    local w=world(world_id);if not w then M.stop_music();return end
    local routing=scene_audio
    if routing.defers(scene) then return end
    if routing.inherits(scene) and M.state.current then return end
    local id=routing.cue(w,scene,step) or w.menu_music
    if not cue(id) then id=w.menu_music;scene=nil;step=nil end
    if M.mode=="menu" and M.world_id==world_id and M.menu_cue==id then return end
    if M.mode=="preview" and M.world_id==world_id and M.menu_cue==id then M.stop_preview();return end
    reset_context(true);M.world_id=world_id;M.mode="menu";M.menu_cue=id;M.menu_scene=scene;M.menu_step=step
    play(id,.65,1)
    if cue(id) and not cue(id).loop then player.reserve(M.state,w.results_music) end
end
function M.play_track_preview(track_id)
    local track=registry.tracks[track_id];if not track or not M.state then return end
    if M.preview and M.preview.id==track_id then return end
    player.cancel(M.state)
    M.preview={id=track_id,wait=.5};M.mode="preview"
end
function M.stop_preview()
    M.preview=nil
    if M.mode~="preview" then return end
    M.mode="menu"
    if not player.resume_menu(M.state) then
        player.cancel(M.state)
        local w=world();if w then play(M.menu_cue or w.menu_music,.65,.8) end
    end
end
function M.start_race_music(track_id,force)
    local track=registry.tracks[track_id];if not track or not M.state then return end
    if not force and M.race_id==track_id and (M.mode=="race" or M.mode=="final") then return end
    reset_context(true);M.race_id=track_id;M.mode="race";M.final=false
    if force then M.plan=new_plan();M.race_paused=false;M.sting_ledger={} end                  -- (S4-28) a new race: a new plan; (S4-31) a new race has results of its own: the stingers of the old ones are forgotten
    M.amplify=false;M.groove={};M.final_energy=0;M.state.energy=1;M.state.duck=1;M.telegraph_time=0;M.mix_state=nil
    M.world_id=registry.masters[track.music_id].world
    -- (S4-28: the cue of the race comes from the state plan's route: the same `continuous`, else `main`, as always; a cue music.json does not register is no cue)
    local route=states.route("RACE",{track=track,cues=registry.cues});M.route_gap=route.missing
    play(route.cue,M.RACE_GAIN,.8,nil,force)
end
function M.enter_final_lap()
    if M.mode~="race" or M.final then return end
    M.final=true;M.mode="final";M.final_energy=1
    local w=world()
    local track=registry.tracks[M.race_id]
    -- Missing optional content keeps the current phrase; do not restart the main song. (S4-28: the decision is the state plan's route FINAL_LAP, `keep` where the track has no registered final-lap cue of its own)
    local route=states.route("FINAL_LAP",{track=track,cues=registry.cues});M.route_gap=route.missing
    if route.cue then
        M.final_pending={cue=route.cue,age=0,wait=2}
        -- (S4-29) the cue's bank is loaded FIRST (the switch only starts on a marker once the bank is resident: the cue then starts in the same update, not a load later); the results bank after the switch
        player.reserve(M.state,route.cue)
    elseif w then player.reserve(M.state,w.results_music) end
end
function M.play_results_music(world_id)
    local w=world(world_id);if not w or not M.state then return end
    if M.mode=="results" and M.world_id==world_id then return end
    M.preview=nil;M.final_pending=nil;M.ducks={};M.duck_time=0;M.telegraph_time=0;M.mix_state=nil;M.mode="results";M.world_id=world_id
    M.amplify=false;M.groove={};M.final_energy=0;player.pause(M.state,false)
    play(w.results_music,.65,1.5)
end
function M.finish_race() M.play_results_music(M.world_id) end
function M.restart_music()
    local mode,track,world_id,scene,step=M.mode,M.race_id,M.world_id,M.menu_scene,M.menu_step
    local preview=M.preview and M.preview.id
    if mode=="race" or mode=="final" then M.start_race_music(track,true)
    elseif mode=="preview" and preview then M.stop_preview();M.play_track_preview(preview)
    else
        M.stop_music()
        if mode=="results" then M.play_results_music(world_id)
        else M.play_menu_music(world_id,scene,step) end
    end
end
function M.pause(paused)
    M.race_paused=paused and true or false                                    -- (S4-28) the plan's race timers follow the pause of the race, whatever the music mode
    if M.state and (M.mode=="race" or M.mode=="final") then player.pause(M.state,paused) end
end
-- S4-28: where the music stands in the plan: the race's state while a race is published, else the menu's scene (CHAMPIONSHIP) or OUT. Read only.
function M.situation()
    if M.plan_in and M.plan_in.race and not M.plan_in.playback then return M.plan.name end
    return states.context(M.mode,M.menu_scene)
end
-- S4-31: the stingers of the presentation (`victory`, `reward_unlock`, `new_record`: worlds.<world>_sting, short non-looping cues played OVER the music of the screen).
-- The screens say WHEN: the hook comes from the moment that is visible (the winner steps up, the champion appears, the record banner, the unlocked track: ui/presentation/moments, ui/results/cues.lua),
-- never from a state of the race that nobody sees (the classification of the field). The coordinator only decides whether it may sound NOW, and keeps three promises:
--   * ONE stinger at a time, and a second one that arrives while the first is still sounding is not heard after it: a queued stinger that cannot start within STING_LATE seconds of its hook is dropped
--     (its moment is over; stingers stacked one after the other were three jingles in a row). Of several that arrive together the highest priority starts: victory, then reward_unlock, then new_record.
--   * ONCE for every result: the hook carries the id of what it is about (`data.result`: the race, the series), and a stinger is played once for it, whatever the screens do (a screen that is built
--     again, a return from the saved highlights, a second visit of the finale); the ledger holds what has been HEARD (a stinger that was dropped before it began may still come with a later hook of its
--     own moment), a hook for something that is already waiting is dropped; the ledger is emptied when a new race starts.
--   * only where the music is the music of a presentation: the results music (mode `results`) and the podium and champion scenes of the menu (the 3D finish, the finale). Before S4-31 only `results`
--     counted, and the finish screen of every real race switches to the podium scene at once: the stingers of the pages after it were dropped, and the one queued before it was cut off.
-- A stinger that is playing when its context ends fades out (music_player.lua STING_OUT) instead of being cut.
M.STING_LATE=2.0
M.STING_GAIN=.65
M.STING_PRIORITY={victory=3,reward_unlock=2,new_record=1}
local function stamp() return socket and socket.gettime() or 0 end
local function sting_log(event,name,detail)
    if M.recording then print(string.format("MUSIC_STING %.3f,%s,%s,%s,mode=%s,scene=%s",stamp(),event,tostring(name),tostring(detail),tostring(M.mode),tostring(M.menu_scene))) end
end
local function sting_context() return M.mode=="results" or (M.mode=="menu" and (M.menu_scene=="podium" or M.menu_scene=="champion")) end
function M.sting(name,data)
    local w=world();local id=w and w[name.."_sting"]
    local key=tostring(data and data.result or "")..":"..name
    M.sting_ledger=M.sting_ledger or {}
    if not cue(id) then sting_log("dropped",name,"no cue")
    elseif not sting_context() then sting_log("dropped",name,"context")
    elseif M.sting_ledger[key] then sting_log("dropped",name,"already played")
    else
        local waiting
        for _,q in ipairs(M.stingers) do if q.key==key then waiting=true end end
        if waiting then sting_log("dropped",name,"already queued")
        else
            M.stingers[#M.stingers+1]={name=name,id=id,key=key,age=0,priority=M.STING_PRIORITY[name] or 0}
            sting_log("queued",name,id)
        end
    end
end
-- S4-34: the mix plan (mix_plan.lua). `racing.mix_priority=off` (development only, inert in a release) is the build before it: every duck -3 dB with 0.12 s, a hazard's warning an ordinary event, the pit stop -3 dB: for A/B.
local function mix_off() if M.mix_priority_off==nil then M.mix_priority_off=require("game.core.build_info").dev_config("racing.mix_priority","on")=="off" end return M.mix_priority_off end
function M.duck(seconds,reason,active,cause)
    if not M.state then return end
    -- dev recorder (S4-34, racing.audio_state=1): every request of a duck, with the race clock (what asks for it, how long, on or off)
    if M.recording then print(string.format("MUSIC_DUCK %.3f,%.3f,%s,%s,%s",socket and socket.gettime() or 0,M.plan_in and M.plan_in.elapsed or 0,tostring(reason or cause or "event"),tostring(seconds),tostring(active))) end
    if reason then M.ducks=M.ducks or {};M.ducks[reason]=active and true or nil
    elseif cause=="telegraph" and not mix_off() then M.telegraph_time=math.max(M.telegraph_time or 0,mix_plan.lifetime("telegraph",seconds))
    else M.duck_time=seconds and seconds<0 and 0 or math.max(M.duck_time or 0,seconds or .6) end
end
function M.update(dt)
    if not M.state then return end
    player.update(M.state,dt)
    if M.state.paused then return end
    M.duck_time=math.max(0,(M.duck_time or 0)-dt)
    M.telegraph_time=math.max(0,(M.telegraph_time or 0)-dt)
    if mix_off() then
        local target=(M.duck_time>0 or next(M.ducks or {})) and 10^(-3/20) or 1
        M.state.duck=M.state.duck+(target-M.state.duck)*(1-math.exp(-dt/.12))
    else
        M.mix_state=M.mix_state or mix_plan.new()
        M.mix_active=mix_plan.causes(M.duck_time,M.telegraph_time,M.ducks,M.mix_active)
        M.state.duck=mix_plan.gain(mix_plan.step(M.mix_state,M.mix_active,dt,access.duck_scale()))
    end
    -- dev recorder (S4-34): the gain factors of the soundtrack (dB: event/pit duck, duel mix, energy, sting duck, and what they make together), twice a second, in the same clock as the other lines
    if M.recording then
        M.mix_log=(M.mix_log or 0)+dt
        if M.mix_log>=.5 then
            M.mix_log=0
            local st=M.state
            local function d(x) return 20*math.log(math.max(x or 1,1e-4),10) end
            print(string.format("MUSIC_MIX %.3f,%.3f,%.2f,%.2f,%.2f,%.2f,%.2f",socket and socket.gettime() or 0,M.plan_in and M.plan_in.elapsed or 0,d(st.duck),d(st.chase),d(st.energy),d(st.sting_duck),d(st.mix*st.energy*math.min(st.duck,st.chase or 1)*(st.sting_duck or 1))))
        end
    end
    local prefs=require "game.core.preferences.runtime"
    local db=prefs.get("audio.dynamic_music") and math.max(M.final_energy or 0,M.amplify and 1 or next(M.groove or {}) and .5 or 0) or 0
    M.state.energy=M.state.energy+(10^(db*access.energy_scale()/20)-M.state.energy)*(1-math.exp(-dt/.4))
    M.state.mix=(M.muted or (scene_audio.menu_setting(M.mode,M.menu_scene) and not prefs.get("audio.menu_music"))) and 0 or 1
    local current=M.state.current
    if M.preview then
        M.preview.wait=M.preview.wait-dt
        if M.preview.wait<=0 and not M.preview.started then
            local t=registry.tracks[M.preview.id];M.preview.started=true
            -- (S4-37) only the MENU's own cue is kept as the bed the preview hands back: a race or results cue that is still current because the preview cancelled the menu cue's load (leaving a race straight
            -- into the track select) is not the menu, it fades out and the menu cue is loaded again when the preview ends (it used to stay as the menu music until the next race)
            if M.mode=="preview" and not M.state.menu and M.state.current and M.state.current.id==M.menu_cue then player.suspend_menu(M.state) end
            play(t.preview,.65,.8,function() if M.preview then M.preview.elapsed=0 end end)
        elseif M.preview.elapsed then
            M.preview.elapsed=M.preview.elapsed+dt
            if M.preview.elapsed>=registry.tracks[M.preview.id].preview_seconds then M.stop_preview() end
        end
    end
    if M.final_pending and current then
        local request=M.final_pending;request.age=request.age+dt
        local track=registry.tracks[M.race_id]
        local go,marker
        if legacy() then
            -- the S4-09 rule: a fixed 2 s wait (the markers were empty), the cue from its start
            request.wait=request.wait-dt
            go=request.wait<=0
        else
            -- the new rule: the first MARKER (a downbeat of the race song where its level fits the cue's entry: music.json) after FINAL_MIN_WAIT, once the cue's bank is resident; else FINAL_MAX_WAIT
            local resident=M.state.banks.loaded[cue(request.cue).bank]
            if request.age>=M.FINAL_MIN_WAIT and current.loop and current.duration>0 then
                local markers=cue(current.id).transition_markers or track.transition_markers or {}
                marker=crossed(markers,(current.time-dt)%current.duration,current.time,current.duration)
            end
            go=(marker and resident) and true or (request.age>=M.FINAL_MAX_WAIT and (resident or request.age>=M.FINAL_MAX_WAIT+2))
            request.resident=resident
        end
        if go then
            M.final_pending=nil
            local entry=not legacy() and track.final_lap_entry or 0
            local trim=not legacy() and track.final_lap_trim_db or 0
            if record() then print(string.format("MUSIC_FINAL %.3f,%s,%s,marker=%s,age=%.2f,time=%.3f,resident=%s,entry=%.1f,trim=%.1f",socket and socket.gettime() or 0,tostring(M.race_id),request.cue,tostring(marker),request.age,current.time,tostring(request.resident~=nil and request.resident~=false),entry,trim)) end
            play(request.cue,M.FINAL_GAIN*10^(trim/20),M.FINAL_FADE,function()
                local w=world();if w and M.state then player.reserve(M.state,w.results_music) end          -- the results bank loads after the switch
                M.switch_t=0
                if record() then print(string.format("MUSIC_FINAL_STARTED %.3f,%s,entry=%.1f",socket and socket.gettime() or 0,request.cue,entry)) end
            end,false,{entry=entry,law=not legacy() and "power" or nil})
        end
    end
    local leave=current and current.duration-(M.mode=="menu" and .8 or 2)
    if leave and (M.mode=="race" or M.mode=="final") and not legacy() then
        -- (S4-29) a final-lap cue is LEFT where its own loudness falls away (`final_lap_leave`, seconds of the file: files that fade out in their last seconds, F-19), not two seconds before its end
        local t=registry.tracks[M.race_id]
        if t and t.final_lap_leave and current.id==t.final_lap then leave=math.min(leave,t.final_lap_leave) end
    end
    if current and not current.loop and current.time>=leave and not M.state.destination then
        if M.mode=="race" or M.mode=="final" then
            -- (S4-29) the final-lap cue ends before the lap does (Frostfire: 60 s against a lap of 104 s): back to the race song AT a downbeat where it is loud (`final_lap_return`), in an equal-power fade, not at the song's start
            local track=registry.tracks[M.race_id]
            local back=not legacy() and track.final_lap_return or nil
            if record() then print(string.format("MUSIC_FINAL_BACK %.3f,%s,entry=%.3f,cue_time=%.2f",socket and socket.gettime() or 0,tostring(M.race_id),back or 0,current.time)) end
            play(track.main,M.RACE_GAIN,1,nil,false,back and {entry=back,law="power"} or nil)
        elseif M.mode=="preview" then M.stop_preview()
        elseif M.mode=="results" then play(world().results_music,.65,.8)
        elseif M.mode=="menu" then M.menu_cue=world().results_music;play(M.menu_cue,.65,.8) end
    end
    if current and not player.valid(current) and not M.state.destination then
        if M.mode=="race" or M.mode=="final" then play(registry.tracks[M.race_id].main,M.RACE_GAIN,.3)
        elseif M.mode=="preview" then M.stop_preview()
        elseif M.mode=="results" then play(world().results_music,.65,.3)
        elseif M.mode=="menu" then play(M.menu_cue or world().menu_music,.65,.3) end
    end
    if #M.stingers>0 then
        for i=#M.stingers,1,-1 do
            local q=M.stingers[i];q.age=q.age+dt
            if q.age>M.STING_LATE then table.remove(M.stingers,i);sting_log("dropped",q.name,"late") end
        end
        if sting_context() and current and not M.state.sting and not M.state.fade and not M.state.destination and #M.stingers>0 then
            local best=1
            for i=2,#M.stingers do if M.stingers[i].priority>M.stingers[best].priority then best=i end end
            local q=M.stingers[best]
            local started=player.overlay(M.state,q.id,M.STING_GAIN)
            if started then table.remove(M.stingers,best);M.sting_ledger[q.key]=true end
            sting_log("start",q.name,started)
        end
    end
    if M.recording then
        local live=M.state.sting and M.state.sting.id or nil
        if live~=M.sting_live then if M.sting_live and not live then sting_log("end",M.sting_live,"") end;M.sting_live=live end
        local id=current and current.id or nil
        if id~=M.cue_seen then M.cue_seen=id;print(string.format("MUSIC_CUE %.3f,%s,mode=%s,scene=%s",stamp(),tostring(id),tostring(M.mode),tostring(M.menu_scene))) end
    end
end
-- S4-29, development only (racing.music_script="p30:restart,2:restart,s0.3:pause,s2.3:resume"; seconds on the coordinator's clock after the plan entered RACE (`p`), after it entered FINAL_LAP (no letter),
-- after the final-lap cue STARTED (`s`)): scripted restarts, pauses and resumes at a chosen moment of the race and in the middle of the final-lap transition, for recordings in the real engine. The steps run in
-- the order of the list. Inert in a release (dev_config returns the empty default there).
-- S4-31: the clock `t` counts wall seconds from the moment the plan first reaches FINISH and runs on through the menu scenes that follow (the plan itself is OUT by then), and the steps `results`, `victory`,
-- `record`, `unlock`, `cheer` (the crowd of the podium), `podium`, `champion`, `menu`, `rewind`, `newrace` send what the shell sends at the screens of the finish, the finale and the way on: "t4:podium,t6:victory,t6.2:record,t14:newrace" is a finish
-- that opens on the podium scene, a win, a record 0.2 s later (the second stinger must not follow the first), and the next race.
-- S4-30: `duel` / `noduel` force the raw duel condition the plan reads (`free` hands it back to the race): "p8:duel,p20:noduel,p30:duel,p30.5:noduel" is a duel that holds, one that is gone and a flicker, on a
-- race that has no grudge (the music-only recordings of the S4-30 evidence).
local function parse_script(text)
    local list={}
    for since,t,action in tostring(text or ""):gmatch("([pst]?)([%d%.]+):(%a+)") do list[#list+1]={t=tonumber(t),action=action,since=since} end
    return #list>0 and list or nil
end
local function run_script(dt)
    local name=M.plan and M.plan.name
    if name=="RACE" or name=="CHASE" then M.script_p=(M.script_p or 0)+dt end
    if name=="FINAL_LAP" then M.script_t=M.script_t+dt end
    if name=="FINISH" or name=="RESULTS" or name=="VICTORY" then M.script_f=M.script_f or 0 end
    if M.script_f then M.script_f=M.script_f+dt end
    if M.race_id then M.script_race=M.race_id end
    if M.switch_t then M.switch_t=M.switch_t+dt end
    local step=M.script[M.script_i]
    while step do
        local clock=step.since=="p" and M.script_p or step.since=="s" and M.switch_t or step.since=="t" and M.script_f or step.since=="" and M.script_t
        if not clock or clock<step.t then break end
        M.script_i=M.script_i+1
        if record() then print(string.format("MUSIC_SCRIPT %.3f,%s,%.2f",socket and socket.gettime() or 0,step.action,clock)) end
        if step.action=="restart" then M.restart_music() elseif step.action=="pause" then M.pause(true) elseif step.action=="resume" then M.pause(false)
        elseif step.action=="duel" then M.forced_duel=true elseif step.action=="noduel" then M.forced_duel=false elseif step.action=="free" then M.forced_duel=nil
        elseif step.action=="results" then M.finish_race()
        elseif step.action=="cheer" then audio.play_ui("crowd_podium_cheer")
        elseif step.action=="victory" then M.sting("victory",{result="script"})
        elseif step.action=="record" then M.sting("new_record",{result="script"})
        elseif step.action=="unlock" then M.sting("reward_unlock",{result="script"})
        elseif step.action=="podium" or step.action=="champion" or step.action=="rewind" then M.play_menu_music(M.world_id or "metal",step.action)
        elseif step.action=="menu" then M.play_menu_music(M.world_id or "metal","TRACK_SELECT")
        elseif step.action=="newrace" then M.start_race_music(M.script_race,true) end
        step=M.script[M.script_i]
    end
end
function M.init(prefix,world_id,clock)
    M.state=player.new(prefix);M.world_id=world_id;M.stingers={};M.sting_ledger={};M.groove={};M.commands={}
    M.clock=clock or (socket and socket.gettime);M.wall_time=M.clock and M.clock() or 0
    for _,id in ipairs(registry.optional_fallbacks or {}) do print("MUSIC optional cue unavailable; main fallback: "..id) end
    audio.hooks.menu=function(d) M.play_menu_music(d.world_id or M.world_id,d.scene,d.step) end
    audio.hooks.world_preview=function(d)
        if d.track then M.play_track_preview(d.track.id)
        elseif d.world then M.play_menu_music(d.world.id) end
    end
    audio.hooks.stop_preview=M.stop_preview
    audio.hooks.race_start=function(d) M.start_race_music(d.track_id,true) end
    audio.hooks.race=function(d) M.start_race_music(d.track_id) end
    audio.hooks.final_lap=M.enter_final_lap
    audio.hooks.results=M.finish_race
    audio.hooks.amplify=function(d) M.amplify=d.active end
    audio.hooks.groove_high=function(d) M.groove[d.driver_id or 1]=d.active and true or nil end
    audio.hooks.solo=function() end -- existing SFX carry short-route emphasis
    for _,name in ipairs({"victory","new_record","reward_unlock"}) do
        local key=name;audio.hooks[name]=function(d) M.sting(key,d) end
    end
    audio.hooks.duck=function(d) M.duck(d.seconds,d.reason,d.active,d.cause) end
    audio.hooks.plan=function(d) M.plan_in=d.input end          -- (S4-28) what the race session publishes each audio step; a plain table, read only
    M.plan=new_plan("OUT");M.plan_in=nil;M.race_paused=false             -- (the app starts outside a race)
    M.legacy=nil;legacy()                                                  -- (S4-29) the development switch of the final-lap transition is read once
    M.chase_off=nil;M.mix_priority_off=nil;M.recording=record();M.forced_duel=nil;M.chase_target=nil;M.duel_seen=nil;M.chase_log=0                  -- (S4-30) the development switch of the duel mix is read on first use; no script has forced a duel
    M.script=parse_script(require("game.core.build_info").dev_config("racing.music_script",""));M.script_t,M.script_i,M.script_f=0,1,nil
end
function M.finalize()
    M.executing=true;M.stop_music();M.executing=false
    require("game.core.audio.music_banks").close(M.state.banks)
    for _,name in ipairs({"menu","world_preview","stop_preview","race_start","race","final_lap","results","amplify","groove_high","solo","victory","new_record","reward_unlock","duck","plan"}) do audio.hooks[name]=nil end
    M.state=nil
end
function M.debug() return M.state and player.debug(M.state) or {cue="none",time=0,resident_banks=0} end
-- Native go.set/delete/create must execute in the persistent shell collection.
-- Hooks may originate in a race proxy; enqueue every operation touching shell objects.
for _,name in ipairs({"stop_music","play_menu_music","play_track_preview","stop_preview","start_race_music",
    "enter_final_lap","play_results_music","finish_race","restart_music","sting","duck"}) do
    local operation=M[name]
    M[name]=function(...)
        if M.executing then return operation(...) end
        if M.state then M.commands[#M.commands+1]={operation=operation,args={...},n=select("#",...)} end          -- (S4-34) the argument COUNT travels with them: LuaJIT's `#` of {0.6,nil,nil,"telegraph"} is 1, and the cause of a duck was lost on the way to the coordinator
    end
end
-- S4-30: the duel mix. The plan says CHASE (or FINAL_LAP with the duel as its overlay), chase_mix.lua turns that into a gain with an attack and a release, music_player.lua applies it on top of everything else (the
-- deeper of it and the event duck: they never add). Only in a race the soundtrack plays (a Riff Rewind playback has no plan, the menu has none), and not while the music stands still (the race is paused: the plan's
-- timers stand, the gain stands with them, and the music comes back where it stopped). `racing.music_chase=off` (development only, inert in a release) leaves the gain at 0 dB: the build without the mix, for A/B.
local function chase_off() if M.chase_off==nil then M.chase_off=require("game.core.build_info").dev_config("racing.music_chase","on")=="off" end return M.chase_off end
function M.chase_step(input,dt)
    local state=M.state
    if not state or state.paused then return end
    local target=0
    -- the plan is the one source (a Rewind playback, a menu, no race at all: its state is OUT and has no target); the soundtrack's own mode keeps a late CHASE out of the results music
    if (M.mode=="race" or M.mode=="final") and M.plan and not chase_off() then target=chase_mix.target(M.plan.name,M.plan.chase)*access.duck_scale() end
    local was=state.chase_db
    state.chase_db=chase_mix.step(state.chase_db,target,dt)
    state.chase=chase_mix.gain(state.chase_db)
    if M.recording then
        -- dev recorder (racing.audio_state=1; read once in init: this runs every update): every change of the target (wall clock, race clock, plan state, duel overlay, target, gain) and the gain itself every 0.1 s while it moves
        local wall=socket and socket.gettime() or 0
        if target~=M.chase_target then
            M.chase_target=target
            print(string.format("MUSIC_CHASE %.3f,%.3f,%s,%s,%.2f,%.3f",wall,M.plan_in and M.plan_in.elapsed or 0,tostring(M.plan and M.plan.name),tostring(M.plan and M.plan.chase),target,state.chase_db))
        end
        local duel=input and input.duel and true or false
        if duel~=M.duel_seen then M.duel_seen=duel;print(string.format("MUSIC_DUEL %.3f,%.3f,%s",wall,M.plan_in and M.plan_in.elapsed or 0,tostring(duel))) end
        M.chase_log=(M.chase_log or 0)+dt
        if state.chase_db~=was or state.chase_db~=target then
            if M.chase_log>=.1 then M.chase_log=0;print(string.format("MUSIC_CHASE_G %.3f,%.3f",wall,state.chase_db)) end
        end
    end
end
local update=M.update
function M.update(dt)
    if not M.state then return end
    -- Native audio runs in real time even when engine dt is capped or scaled.
    if M.clock then local now=M.clock();dt=math.max(0,now-M.wall_time);M.wall_time=now end
    M.elapsed_dt=dt
    M.executing=true
    local commands=M.commands;M.commands={}
    for _,command in ipairs(commands) do command.operation((unpack or table.unpack)(command.args,1,command.n or #command.args)) end
    update(dt);M.executing=false
    -- S4-28: the plan, on this clock (a hitch of the app is not a minute of duel)
    -- (while the soundtrack is in a race and the race session has not published yet, the plan waits where it is: PRE_RACE of a new race, not a flicker through OUT)
    local input=M.plan_in
    if not input and M.mode~="race" and M.mode~="final" then input=NO_RACE end
    if input and M.forced_duel~=nil then      -- (S4-30, development only: the script forces the raw duel; a copy, the race's own table stays as the race wrote it)
        M.forced_input=M.forced_input or {};for k,v in pairs(input) do M.forced_input[k]=v end;M.forced_input.duel=M.forced_duel;input=M.forced_input
    end
    if M.plan and input then states.step(M.plan,input,math.min(dt,.25),M.race_paused) end
    M.chase_step(input,dt)
    if M.script and M.script_i<=#M.script then run_script(dt) end
end
return M
