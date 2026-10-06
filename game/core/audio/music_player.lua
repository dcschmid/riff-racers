-- Cue-local clocks and bounded complementary fades. No gameplay BPM or speed changes.
local audio=require "game.core.audio.service"
local bank_loader=require "game.core.audio.music_banks"
local registry=require "game.content.audio.music"
local M={}
local function valid(voice) return voice and audio.voices.active[voice.handle.serial]==voice.handle end
local function stop(voice) if voice then audio.stop_loop(voice.handle) end end
local function retire_outgoing(state)
    if state.outgoing and state.outgoing==state.menu then audio.pause_voice(state.menu.handle,true)
    else stop(state.outgoing) end
    state.outgoing=nil
end
function M.new(prefix) return {banks=bank_loader.new(prefix),request=0,mix=1,energy=1,duck=1} end
function M.cancel(state)
    state.request=state.request+1;state.destination=nil;bank_loader.cancel(state.banks)
end
function M.clean(state)
    local keep={}
    for _,voice in ipairs({state.current or false,state.outgoing or false,state.menu or false,state.sting or false}) do
        if voice then keep[voice.bank]=true end
    end
    if state.destination then keep[state.destination.bank]=true end
    if state.preload then keep[state.preload]=true end
    bank_loader.retain(state.banks,keep)
end
function M.reserve(state,id) state.preload=registry.cues[id] and registry.cues[id].bank end
function M.play(state,id,gain,seconds,callback,restart)
    local cue=registry.cues[id];if not cue then return false end
    if state.current and state.current.id==id and valid(state.current) then
        if not restart then
            state.current.gain=gain;if callback then callback(state.current) end;return true
        end
        stop(state.current);state.current=nil
    end
    state.request=state.request+1;local request=state.request
    state.destination={id=id,bank=cue.bank}
    bank_loader.ensure(state.banks,cue.bank,function(ready)
        if state.request~=request or not ready then
            if state.request==request then state.destination=nil end
            M.clean(state);return
        end
        state.destination=nil
        -- A rapid request can retire an older fade before starting a new one.
        retire_outgoing(state)
        local handle=audio.play_music(id,state,{gain=0})
        if not handle then M.clean(state);return end
        state.outgoing=state.current
        state.current={id=id,bank=cue.bank,handle=handle,gain=gain,time=0,duration=cue.duration,loop=cue.loop,weight=0}
        state.fade={time=0,duration=seconds or .8,start_weight=state.outgoing and state.outgoing.weight or 1}
        if callback then callback(state.current) end
        M.clean(state)
    end)
    return true
end
function M.overlay(state,id,gain)
    local cue=registry.cues[id]
    if not cue or cue.loop or state.sting or state.destination then return false end
    state.request=state.request+1;local request=state.request
    state.destination={id=id,bank=cue.bank}
    bank_loader.ensure(state.banks,cue.bank,function(ready)
        if state.request~=request then return end
        state.destination=nil
        if ready then
            local handle=audio.play_music(id,state,{gain=0})
            if handle then state.sting={id=id,bank=cue.bank,handle=handle,gain=gain,time=0,duration=cue.duration} end
        end
        M.clean(state)
    end)
    return true
end
function M.suspend_menu(state)
    if not state.menu and state.current then state.menu=state.current end
end
function M.resume_menu(state)
    local voice=state.menu
    if not valid(voice) then return false end
    M.cancel(state)
    retire_outgoing(state);state.outgoing=state.current~=voice and state.current or nil
    state.current=voice;state.menu=nil
    audio.pause_voice(voice.handle,false);voice.weight=0
    state.fade={time=0,duration=.8,start_weight=state.outgoing and state.outgoing.weight or 1}
    M.clean(state);return true
end
function M.pause(state,paused)
    state.paused=paused
    for _,v in ipairs({state.current or false,state.outgoing or false,state.sting or false}) do if v then audio.pause_voice(v.handle,paused) end end
end
function M.leave_context(state)
    M.cancel(state)
    if state.menu~=state.current and state.menu~=state.outgoing then stop(state.menu) end
    state.menu=nil;state.preload=nil;stop(state.sting);state.sting=nil
    M.pause(state,false);M.clean(state)
end
function M.stop(state)
    M.cancel(state)
    stop(state.current);stop(state.outgoing);stop(state.menu);stop(state.sting)
    state.current,state.outgoing,state.menu,state.fade=nil,nil,nil,nil
    state.sting=nil;state.paused=false;state.preload=nil;M.clean(state)
end
function M.update(state,dt)
    bank_loader.update(state.banks)
    if state.preload and not state.banks.loaded[state.preload] and not state.banks.loading and not state.banks.pending and not state.destination then
        bank_loader.ensure(state.banks,state.preload,function() M.clean(state) end)
    end
    if state.paused then return end
    if state.sting then
        local v=state.sting;v.time=v.time+dt
        if not valid(v) or v.time>=v.duration then stop(v);state.sting=nil;M.clean(state)
        else
            local weight=math.min(1,v.time/.08,(v.duration-v.time)/.12)
            audio.set_loop_gain(v.handle,v.gain*weight*state.mix)
        end
    end
    local duck=state.sting and 10^(-3/20) or 1
    state.sting_duck=(state.sting_duck or 1)+(duck-(state.sting_duck or 1))*(1-math.exp(-dt/.12))
    local fade=state.fade
    if fade then
        fade.time=math.min(fade.duration,fade.time+dt)
        local k=.5-.5*math.cos(math.pi*fade.time/fade.duration)
        if state.current then state.current.weight=k end
        if state.outgoing then state.outgoing.weight=(1-k)*fade.start_weight end
        if fade.time>=fade.duration then
            if state.outgoing and state.outgoing==state.menu then audio.pause_voice(state.menu.handle,true)
            else stop(state.outgoing) end
            state.outgoing=nil;state.fade=nil;M.clean(state)
        end
    end
    for _,v in ipairs({state.current or false,state.outgoing or false}) do
        if v then
            v.time=v.time+dt
            if v.loop and v.duration>0 then v.time=v.time%v.duration end
            audio.set_loop_gain(v.handle,v.gain*v.weight*state.mix*state.energy*state.duck*state.sting_duck)
        end
    end
end
function M.debug(state)
    local n=0;for _ in pairs(state.banks.loaded) do n=n+1 end
    return {cue=state.current and state.current.id or "none",time=state.current and state.current.time or 0,
        resident_banks=n,loading=state.banks.loading and state.banks.loading.bank,paused=state.paused}
end
M.valid=valid
return M
