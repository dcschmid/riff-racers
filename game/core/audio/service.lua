-- Shared native voices and category settings; soundtrack transitions live in music.lua.
local registry=require "game.content.audio.sounds"
local voices=require "game.core.audio.voices"
local access=require "game.core.audio.access"          -- (S4-35) the player's audio options: a factor per voice, a width for every pan; all 1 without the options
local M={volumes={master=1,sfx=1,ambience=1,ui=1,music=1},hooks={},queue={},voices=voices,focused=true}
function M.focus_gain(on)
    M.focused=on;sound.set_group_gain(hash("master"),on and M.volumes.master or 0)
end
local function clamp(v,a,b) return math.max(a,math.min(b,v)) end
local function valid(h) return h and voices.active[h.serial]==h end
-- Voice parameters go to THE VOICE (Defold 1.14.1 sound.set_gain / sound.set_pan with its play_id: absolute, linear, the same level as writing the value to the component, measured), not
-- to the component, whose properties reach every voice on it. Speed has no per-voice call and stays a component property (safe: a live voice has its component to itself). Without those
-- two functions (an older engine, a test double) the component properties are used, as before.
local function per_voice() return type(sound.set_gain)=="function" and type(sound.set_pan)=="function" end
-- (S4-39) A voice is told a value only when it changes: six modules set the gain and pan of their running loops every frame, and most of those values are the ones the voice already has (a layer that has
-- reached its target, a loop at rest). The native call of the same value changes nothing, so the last value sent to THIS voice is kept on its handle (a handle is never reused: voices.allocate makes a new
-- table for every voice, so a new voice always gets its first value) and an equal one is not sent again. The options table of the call is made once per voice. Only the per-voice path (sound.set_gain /
-- sound.set_pan with the play_id) skips: the component-property fallback of an older engine or a test double is called as before.
local function voice_gain(h)
    local g=h.base_gain*h.gain*(h.access or 1)
    if per_voice() and type(h.play_id)=="number" then
        if h.applied_gain==g then return end
        local o=h.play_opts;if not o then o={play_id=h.play_id};h.play_opts=o end
        sound.set_gain(h.url,g,o)
        h.applied_gain=g
    else go.set(h.url,"gain",g) end
end
local function voice_pan(h,pan)
    h.pan_req=pan;pan=pan*access.state.width          -- (S4-35) the pan the caller asked for is kept: a change of the stereo width re-applies it
    if per_voice() and type(h.play_id)=="number" then
        if h.applied_pan==pan then return end
        local o=h.play_opts;if not o then o={play_id=h.play_id};h.play_opts=o end
        sound.set_pan(h.url,pan,o)
        h.applied_pan=pan
    else go.set(h.url,"pan",pan) end
end
-- The native end of a voice: the answer to a stop we sent, the natural end, or a callback for a voice we have long forgotten (counted, harmless: ids are never reused).
local function finished(h,message)
    local id=type(message)=="table" and message.play_id or nil
    if voices.confirm(id) then return end
    if valid(h) and id==h.play_id then voices.forget(h) else voices.stale_callbacks=voices.stale_callbacks+1 end
end
function M.set_category_volume(category,value)
    assert(M.volumes[category]~=nil,"Unknown audio category")
    if value~=value then return end          -- (S4-33) NaN: the clamp lets it through, the engine's group would get nonsense; the settings never send one (schema.clean), a stray call keeps the stored level
    M.volumes[category]=clamp(value,0,1)
    if category=="master" or category=="music" or category=="ui" then
        sound.set_group_gain(hash(category),category=="master" and not M.focused and 0 or M.volumes[category])
    else
        for _,bank in pairs(voices.banks) do
            if bank.categories[category] then sound.set_group_gain(hash(category),M.volumes[category]);break end
        end
    end
end
-- Pushes a category's stored volume to its mixer group (previews need this when no bank carries the category yet).
-- Returns false when the engine does not know the group, so a preview is skipped instead of playing at a stale gain.
function M.apply_group(category)
    if M.volumes[category]==nil then return false end
    return (pcall(sound.set_group_gain,hash(category),category=="master" and not M.focused and 0 or M.volumes[category]))          -- (S4-33) master keeps its focus gate here too
end
function M.attach(bank,prefix,urls)
    voices.release_bank(bank)
    local categories={}
    -- (S4-33) the mixer group of a sound: the registry's `group` (written by content.py from the sound's bus), the budget `category` when an entry has none (the crowd's one-shots count against sfx and sound in ambience)
    for _,def in pairs(registry) do if def.bank==bank then categories[def.group or def.category]=true end end
    voices.banks[bank]={prefix=prefix,categories=categories,paused=false,urls=urls}
    for category in pairs(categories) do sound.set_group_gain(hash(category),M.volumes[category]) end
end
M.detach=voices.release_bank
local NO_OPTIONS={}
local function play(id,owner,options,loop)
    local def=registry[id]
    if not def then error("Unknown sound: "..tostring(id),3) end            -- (not assert(): its message would be built in every call)
    if def.loop~=loop then error("Incorrect loop API: "..id,3) end
    options=options or NO_OPTIONS;local bank=voices.banks[def.bank]
    if not bank then voices.denied.no_bank=voices.denied.no_bank+1;voices.denied_by["no_bank:"..id]=(voices.denied_by["no_bank:"..id] or 0)+1;return end
    if bank.paused then voices.denied.paused=voices.denied.paused+1;return end
    local key=def.bank..':'..id..(options.owner and ':'..tostring(options.owner) or '')
    -- `options.no_cooldown` (S4-25): the caller schedules this sound itself (the cues of the timed hazards come from the race clock), so the sound's cooldown, which exists to stop a sound that is asked for in a burst,
    -- neither holds it back nor starts for the next accent of the same sound
    if not loop and not options.no_cooldown and (voices.cooldowns[key] or 0)>voices.time then return end
    -- a loop that already runs for this owner is returned as it is: no key string, no table (six modules ask for their running loops every frame)
    if loop and owner~=nil then
        local by_owner=voices.running[id]
        local running=by_owner and by_owner[owner]
        if running and voices.active[running.serial]==running then return running end
    end
    local h,existing=voices.allocate(def,loop and owner or nil,options.priority,id)
    if not h or existing then return h end
    local r=voices.random()
    h.base_gain=def.gain*(def.gain_min+(def.gain_max-def.gain_min)*r)
    if M.solo and not M.solo[def.bus or def.category] and not options.solo_exempt then h.base_gain=0 end          -- (S4-33, development only: racing.audio_solo) the voice runs as ever, the mix of the recording is the named buses alone (S4-35: and the voices a probe starts with `solo_exempt`)
    h.gain=clamp(options.gain or 1,0,2)
    h.pitch=clamp(options.pitch or def.pitch_min+(def.pitch_max-def.pitch_min)*r,.5,2.5)
    h.access=access.voice_factor(def);h.pan_req=options.pan or 0          -- (S4-35)
    local controlled=loop or def.category=="music"
    -- `options.start_time` (S4-29, seconds into the file; the engine's own `start_time` of sound.play): a cue that is entered after its own intro (music.json `final_lap_entry`)
    local props={gain=controlled and 1 or h.base_gain*h.gain*h.access,pan=controlled and 0 or (options.pan or 0)*access.state.width,speed=controlled and 1 or h.pitch}
    if options.start_time and options.start_time>0 then props.start_time=options.start_time end
    local started,play_id=pcall(sound.play,h.url,props,function(_,_,message) finished(h,message) end)
    if not started or type(play_id)~="number" then            -- no id, no voice to address: nothing is registered
        voices.play_failures=voices.play_failures+1;voices.forget(h);return nil
    end
    h.play_id=play_id
    -- A component keeps its last gain, pan and speed for the next voice (and a play option gain is multiplied with them), so a controlled voice is told all three explicitly.
    if controlled then voice_gain(h);voice_pan(h,options.pan or 0);go.set(h.url,"speed",h.pitch);h.applied_pitch=h.pitch end
    if not loop then
        -- Music lifetime follows native completion and its real-time cue clock.
        if def.category~="music" then h.expires=voices.time+def.duration/h.pitch+.15 end
        if not options.no_cooldown then voices.cooldowns[key]=voices.time+def.cooldown end
    end
    voices.recent[#voices.recent+1]=id;if #voices.recent>6 then table.remove(voices.recent,1) end
    return h
end
function M.play_sfx(id,options) return play(id,nil,options,false) end
-- S4-32: the menus' sounds go through the click governor (ui_cue.lua): a held direction, a mashed refusal and a mashed Back are not a machine gun, and a muted UI starts no voice at all. play_world and play_sfx are
-- unchanged. Development only (racing.audio_state=1): one UI_SOUND line for every request, heard or not, with the reason and the screen the shell is on.
local ui_cue=require "game.core.audio.ui_cue"
M.ui_gate=ui_cue.new()
local record,governor_off
function M.play_ui(id,options)
    if record==nil then
        local build=require "game.core.build_info"
        record=build.dev_config("racing.audio_state","0")=="1"
        governor_off=build.dev_config("racing.ui_governor","on")=="off"          -- development only: the same build without the governor, for before/after recordings
    end
    local def=registry[id]
    local muted=M.volumes[def and (def.group or def.category) or "ui"]*M.volumes.master<=0 or not M.focused          -- (S4-33) the group the sound is mixed in: the podium cheer is not muted by the UI slider
    local factor,why
    if governor_off then factor,why=1,"governor off" else factor,why=ui_cue.decide(M.ui_gate,id,voices.time,muted,options and options.exact) end
    if not factor then
        if record then M.record_ui(id,"dropped",why,0,nil) end
        return nil
    end
    if factor~=1 then
        local scaled={};for k,v in pairs(options or NO_OPTIONS) do scaled[k]=v end
        scaled.gain=(scaled.gain or 1)*factor;options=scaled
    end
    local h=play(id,nil,options,false)
    if record then M.record_ui(id,h and "started" or "denied",why,factor,h) end
    return h
end
function M.record_ui(id,result,why,factor,h)
    local ok,state=pcall(require,"game.app.state")
    print(string.format("UI_SOUND %.3f,%s,%s,%s,%.2f,%s",socket and socket.gettime() or 0,id,result,why,factor,ok and tostring(state.current) or "-"))
end
M.play_world=M.play_sfx
function M.play_music(id,owner,options)
    local def=registry[id];if not def or def.category~="music" then return end
    return play(id,owner,options,def.loop)
end
function M.start_loop(id,owner,options) assert(owner~=nil,"Loop needs an owner");return play(id,owner,options,true) end
M.stop_loop=voices.stop
function M.set_loop_gain(h,value)
    if valid(h) and value==value then
        h.gain=clamp(value,0,2)
        voice_gain(h)
    end
end
function M.set_loop_pitch(h,value)
    if valid(h) then
        local pitch=clamp(value,.5,2.5);h.pitch=pitch
        if h.applied_pitch~=pitch then go.set(h.url,"speed",pitch);h.applied_pitch=pitch end          -- (S4-39) the speed of a live voice's own component: an equal value is not sent again
    end
end
function M.set_loop_pan(h,value) if valid(h) and value==value then voice_pan(h,clamp(value,-1,1)) end end
function M.pause_voice(h,paused) if valid(h) then sound.pause(h.url,paused);h.paused=paused end end
function M.pause_bank(bank,paused)
    local b=voices.banks[bank];if not b or b.paused==paused then return end
    b.paused=paused
    for _,h in pairs(voices.active) do if h.bank==bank then sound.pause(h.url,paused);h.paused=paused end end
end
function M.schedule(id,delay,options) M.queue[#M.queue+1]={id=id,time=voices.time+delay,options=options} end
-- (S4-35) the options of the player moved (they are blended, so this runs for a few frames after a change): every live voice gets its factor and its pan again
local function refresh_access()
    local width=access.state.width
    for _,h in pairs(voices.active) do
        local def=registry[h.id]
        if def and type(h.play_id)=="number" then
            local factor=access.voice_factor(def)
            if factor~=(h.access or 1) then h.access=factor;voice_gain(h) end
            if width~=M.width_seen and (h.pan_req or 0)~=0 then voice_pan(h,h.pan_req) end
        end
    end
    M.width_seen=width
end
-- the stable API of the options (docs/engineering/audio-sprint-4/sprint2-audio-settings-handoff.md): a trim for one bus, live and blended; 1 or nil = untouched
function M.set_bus_trim(bus,value) access.set_trim(bus,value) end
M.access=access
local life
function M.update(dt)
    voices.update(dt)
    access.update(dt)
    if life==nil then life=require "game.core.audio.life" end          -- (S4-37) the recorder of the lifecycle: development only, one comparison per frame without its switch
    if life.enabled() then life.update(dt) end
    if access.version~=M.access_seen then M.access_seen=access.version;refresh_access() end
    for i=#M.queue,1,-1 do
        local q=M.queue[i]
        if q.time<=voices.time then M.play_ui(q.id,q.options);table.remove(M.queue,i) end
    end
end
-- Track-aware hook boundary, used by the shell-owned generic music coordinator.
M.music_context={}
function M.music_hook(name,data)
    if not M.hooks[name] then return end
    data=data or {}
    if data.track_id==nil then data.track_id=M.music_context.track_id end
    if data.mureka==nil then data.mureka=M.music_context.mureka end
    M.hooks[name](data)
end
function M.debug()
    local loops=0;for _,h in pairs(voices.active) do if h.loop then loops=loops+1 end end
    return {voices=voices.count(),loops=loops,peak=voices.peak,peak_by_category=voices.peak_by_category,evictions=voices.evictions,volumes=M.volumes,recent=voices.recent,loop_started=voices.loop_started,loop_ended=voices.loop_ended,
        stale_callbacks=voices.stale_callbacks,stop_unconfirmed=voices.stop_unconfirmed,play_failures=voices.play_failures,stop_failures=voices.stop_failures,denied=voices.denied,denied_by=voices.denied_by}
end
return M
