-- Shared native voices and category settings; soundtrack transitions live in music.lua.
local registry=require "game.content.audio.sounds"
local voices=require "game.core.audio.voices"
local M={volumes={master=1,sfx=1,ambience=1,ui=1,music=1},hooks={},queue={},voices=voices,focused=true}
function M.focus_gain(on)
    M.focused=on;sound.set_group_gain(hash("master"),on and M.volumes.master or 0)
end
local function clamp(v,a,b) return math.max(a,math.min(b,v)) end
local function valid(h) return h and voices.active[h.serial]==h end
function M.set_category_volume(category,value)
    assert(M.volumes[category]~=nil,"Unknown audio category")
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
    return (pcall(sound.set_group_gain,hash(category),M.volumes[category]))
end
function M.attach(bank,prefix,urls)
    voices.release_bank(bank)
    local categories={}
    for _,def in pairs(registry) do if def.bank==bank then categories[def.category]=true end end
    voices.banks[bank]={prefix=prefix,categories=categories,paused=false,urls=urls}
    for category in pairs(categories) do sound.set_group_gain(hash(category),M.volumes[category]) end
end
M.detach=voices.release_bank
local function play(id,owner,options,loop)
    local def=registry[id];assert(def,"Unknown sound: "..tostring(id))
    assert(def.loop==loop,"Incorrect loop API: "..id)
    options=options or {};local bank=voices.banks[def.bank]
    if not bank or bank.paused then return end
    local key=def.bank..':'..id..(options.owner and ':'..tostring(options.owner) or '')
    if not loop and (voices.cooldowns[key] or 0)>voices.time then return end
    local description={};for k,v in pairs(def) do description[k]=v end
    description.id=id;description.priority=options.priority or def.priority
    local h,existing=voices.allocate(description,loop and owner or nil)
    if not h or existing then return h end
    local r=voices.random()
    h.base_gain=def.gain*(def.gain_min+(def.gain_max-def.gain_min)*r)
    h.gain=clamp(options.gain or 1,0,2)
    h.pitch=clamp(options.pitch or def.pitch_min+(def.pitch_max-def.pitch_min)*r,.5,2.5)
    local controlled=loop or def.category=="music"
    h.play_id=sound.play(h.url,{gain=controlled and 1 or h.base_gain*h.gain,pan=controlled and 0 or options.pan or 0,speed=controlled and 1 or h.pitch},function(_,_,data)
        if valid(h) and data.play_id==h.play_id then voices.forget(h) end
    end)
    -- Defold 1.13.2 property updates replace voice parameters. Retain our base gain.
    if controlled then
        -- Set component gain/speed explicitly: reusable slots may carry previous controls.
        go.set(h.url,"gain",h.base_gain*h.gain);go.set(h.url,"speed",h.pitch);go.set(h.url,"pan",options.pan or 0)
    end
    if not loop then
        -- Music lifetime follows native completion and its real-time cue clock.
        if def.category~="music" then h.expires=voices.time+def.duration/h.pitch+.15 end
        voices.cooldowns[key]=voices.time+def.cooldown
    end
    voices.recent[#voices.recent+1]=id;if #voices.recent>6 then table.remove(voices.recent,1) end
    return h
end
function M.play_sfx(id,options) return play(id,nil,options,false) end
M.play_ui=M.play_sfx
M.play_world=M.play_sfx
function M.play_music(id,owner,options)
    local def=registry[id];if not def or def.category~="music" then return end
    return play(id,owner,options,def.loop)
end
function M.start_loop(id,owner,options) assert(owner~=nil,"Loop needs an owner");return play(id,owner,options,true) end
M.stop_loop=voices.stop
function M.set_loop_gain(h,value)
    if valid(h) then
        h.gain=clamp(value,0,2)
        go.set(h.url,"gain",h.base_gain*h.gain)
    end
end
function M.set_loop_pitch(h,value) if valid(h) then h.pitch=clamp(value,.5,2.5);go.set(h.url,"speed",h.pitch) end end
function M.set_loop_pan(h,value) if valid(h) then go.set(h.url,"pan",clamp(value,-1,1)) end end
function M.pause_voice(h,paused) if valid(h) then sound.pause(h.url,paused);h.paused=paused end end
function M.pause_bank(bank,paused)
    local b=voices.banks[bank];if not b or b.paused==paused then return end
    b.paused=paused
    for _,h in pairs(voices.active) do if h.bank==bank then sound.pause(h.url,paused);h.paused=paused end end
end
function M.schedule(id,delay,options) M.queue[#M.queue+1]={id=id,time=voices.time+delay,options=options} end
function M.update(dt)
    voices.update(dt)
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
    return {voices=voices.count(),loops=loops,peak=voices.peak,evictions=voices.evictions,volumes=M.volumes,recent=voices.recent,loop_started=voices.loop_started,loop_ended=voices.loop_ended}
end
return M
