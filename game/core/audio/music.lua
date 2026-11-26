-- Generic soundtrack coordinator. World identity and all filenames belong to content.
local audio=require "game.core.audio.service"
local registry=require "game.content.audio.music"
local player=require "game.core.audio.music_player"
local scene_audio=require "game.core.audio.music_scene"
local states=require "game.core.audio.music_state"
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
local function world(id) return registry.worlds[id or M.world_id] end
local function play(id,gain,fade,callback,restart)
    return M.state and player.play(M.state,id,gain,fade,callback,restart)
end
local function reset_context(preserve)
    local record=require("game.core.build_info").dev_config("racing.audio_state","0")=="1"      -- dev recorder (S4-21): the ducks that a torn-down race leaves behind, and that this reset clears
    local before_ducks,before_duck
    if record then local list={};for reason in pairs(M.ducks or {}) do list[#list+1]=reason end;before_ducks=table.concat(list,",");before_duck=M.state and M.state.duck or -1 end
    if M.state then
        if preserve then player.leave_context(M.state) else player.stop(M.state) end
    end
    M.plan_in=nil                                      -- (S4-28) no race any more: the plan goes to OUT
    M.mode=nil;M.preview=nil;M.final_pending=nil;M.race_id=nil;M.stingers={};M.sting_seen={}
    M.amplify=false;M.groove={};M.final_energy=0;M.duck_time=0;M.ducks={};M.menu_cue=nil;M.menu_scene=nil;M.menu_step=nil
    if M.state then M.state.energy=1;M.state.duck=1;M.state.sting_duck=1 end
    if record then
        local list={};for reason in pairs(M.ducks or {}) do list[#list+1]=reason end
        print(string.format("MUSIC_RESET preserve=%s ducks_before=[%s] duck_before=%.3f ducks_after=[%s] duck_after=%.3f",tostring(preserve==true),before_ducks,before_duck,table.concat(list,","),M.state and M.state.duck or -1))
    end
end
function M.stop_music() reset_context(false) end
function M.play_menu_music(world_id,scene,step)
    local w=world(world_id);if not w then M.stop_music();return end
    local routing=scene_audio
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
    if force then M.plan=new_plan();M.race_paused=false end                  -- (S4-28) a new race: a new plan
    M.amplify=false;M.groove={};M.final_energy=0;M.state.energy=1;M.state.duck=1
    M.world_id=registry.masters[track.music_id].world
    -- (S4-28: the cue of the race comes from the state plan's route: the same `continuous`, else `main`, as always; a cue music.json does not register is no cue)
    local route=states.route("RACE",{track=track,cues=registry.cues});M.route_gap=route.missing
    play(route.cue,.8,.8,nil,force)
end
function M.enter_final_lap()
    if M.mode~="race" or M.final then return end
    M.final=true;M.mode="final";M.final_energy=1
    local w=world();if w then player.reserve(M.state,w.results_music) end
    local track=registry.tracks[M.race_id]
    -- Missing optional content keeps the current phrase; do not restart the main song. (S4-28: the decision is the state plan's route FINAL_LAP, `keep` where the track has no registered final-lap cue of its own)
    local route=states.route("FINAL_LAP",{track=track,cues=registry.cues});M.route_gap=route.missing
    if route.cue then
        M.final_pending={cue=route.cue,wait=2}
    end
end
function M.play_results_music(world_id)
    local w=world(world_id);if not w or not M.state then return end
    if M.mode=="results" and M.world_id==world_id then return end
    M.preview=nil;M.final_pending=nil;M.ducks={};M.duck_time=0;M.mode="results";M.world_id=world_id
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
function M.sting(name)
    local w=world();local id=w and w[name.."_sting"]
    if M.mode=="results" and cue(id) and not M.sting_seen[name] then
        M.sting_seen[name]=true;M.stingers[#M.stingers+1]=id
    end
end
function M.duck(seconds,reason,active)
    if not M.state then return end
    if reason then M.ducks=M.ducks or {};M.ducks[reason]=active and true or nil
    else M.duck_time=seconds and seconds<0 and 0 or math.max(M.duck_time or 0,seconds or .6) end
end
function M.update(dt)
    if not M.state then return end
    player.update(M.state,dt)
    if M.state.paused then return end
    M.duck_time=math.max(0,(M.duck_time or 0)-dt)
    local target=(M.duck_time>0 or next(M.ducks or {})) and 10^(-3/20) or 1
    M.state.duck=M.state.duck+(target-M.state.duck)*(1-math.exp(-dt/.12))
    local prefs=require "game.core.preferences.runtime"
    local db=prefs.get("audio.dynamic_music") and math.max(M.final_energy or 0,M.amplify and 1 or next(M.groove or {}) and .5 or 0) or 0
    M.state.energy=M.state.energy+(10^(db/20)-M.state.energy)*(1-math.exp(-dt/.4))
    M.state.mix=(M.muted or (scene_audio.menu_setting(M.mode,M.menu_scene) and not prefs.get("audio.menu_music"))) and 0 or 1
    local current=M.state.current
    if M.preview then
        M.preview.wait=M.preview.wait-dt
        if M.preview.wait<=0 and not M.preview.started then
            local t=registry.tracks[M.preview.id];M.preview.started=true
            if M.mode=="preview" and not M.state.menu then player.suspend_menu(M.state) end
            play(t.preview,.65,.8,function() if M.preview then M.preview.elapsed=0 end end)
        elseif M.preview.elapsed then
            M.preview.elapsed=M.preview.elapsed+dt
            if M.preview.elapsed>=registry.tracks[M.preview.id].preview_seconds then M.stop_preview() end
        end
    end
    if M.final_pending and current then
        local request=M.final_pending;request.wait=request.wait-dt
        local boundary=false
        local markers=cue(current.id).transition_markers or registry.tracks[M.race_id].transition_markers or {}
        for _,t in ipairs(markers) do
            if current.time>=t and current.time-dt<t or current.loop and current.time<dt and t==0 then boundary=true end
        end
        if boundary or request.wait<=0 then M.final_pending=nil;play(request.cue,.8,.8) end
    end
    if current and not current.loop and current.time>=current.duration-(M.mode=="menu" and .8 or 2) and not M.state.destination then
        if M.mode=="race" or M.mode=="final" then play(registry.tracks[M.race_id].main,.8,1)
        elseif M.mode=="preview" then M.stop_preview()
        elseif M.mode=="results" then play(world().results_music,.65,.8)
        elseif M.mode=="menu" then M.menu_cue=world().results_music;play(M.menu_cue,.65,.8) end
    end
    if current and not player.valid(current) and not M.state.destination then
        if M.mode=="race" or M.mode=="final" then play(registry.tracks[M.race_id].main,.8,.3)
        elseif M.mode=="preview" then M.stop_preview()
        elseif M.mode=="results" then play(world().results_music,.65,.3)
        elseif M.mode=="menu" then play(M.menu_cue or world().menu_music,.65,.3) end
    end
    if M.mode=="results" and current and not M.state.sting
        and not M.state.fade and not M.state.destination and #M.stingers>0 then
        local id=table.remove(M.stingers,1);player.overlay(M.state,id,.65)
    end
end
function M.init(prefix,world_id,clock)
    M.state=player.new(prefix);M.world_id=world_id;M.stingers={};M.sting_seen={};M.groove={};M.commands={}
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
        local key=name;audio.hooks[name]=function() M.sting(key) end
    end
    audio.hooks.duck=function(d) M.duck(d.seconds,d.reason,d.active) end
    audio.hooks.plan=function(d) M.plan_in=d.input end          -- (S4-28) what the race session publishes each audio step; a plain table, read only
    M.plan=new_plan("OUT");M.plan_in=nil;M.race_paused=false             -- (the app starts outside a race)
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
        if M.state then M.commands[#M.commands+1]={operation=operation,args={...}} end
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
    for _,command in ipairs(commands) do command.operation((unpack or table.unpack)(command.args)) end
    update(dt);M.executing=false
    -- S4-28: the plan, on this clock (a hitch of the app is not a minute of duel)
    -- (while the soundtrack is in a race and the race session has not published yet, the plan waits where it is: PRE_RACE of a new race, not a flicker through OUT)
    local input=M.plan_in
    if not input and M.mode~="race" and M.mode~="final" then input=NO_RACE end
    if M.plan and input then states.step(M.plan,input,math.min(dt,.25),M.race_paused) end
end
return M
