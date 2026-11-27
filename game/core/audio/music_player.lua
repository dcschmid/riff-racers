-- Cue-local clocks and bounded complementary fades. No gameplay BPM or speed changes.
local audio=require "game.core.audio.service"
local bank_loader=require "game.core.audio.music_banks"
local registry=require "game.content.audio.music"
local M={RETIRE=.2,STING_OUT=.25}        -- S4-31: STING_OUT = a stinger whose context ends fades out over this many seconds (it was stopped at once: a cut jingle); 0 = the old behaviour. S4-29: a restart of the playing cue lets the old voice fade out over this many seconds (it was stopped at once: a hard cut); 0 = the old behaviour
local function valid(voice) return voice and audio.voices.active[voice.handle.serial]==voice.handle end
local function stop(voice) if voice then audio.stop_loop(voice.handle) end end
local function retire_outgoing(state)
    if state.outgoing and state.outgoing==state.menu then audio.pause_voice(state.menu.handle,true)
    else stop(state.outgoing) end
    state.outgoing=nil
end
function M.new(prefix) return {banks=bank_loader.new(prefix),request=0,mix=1,energy=1,duck=1,chase=1,chase_db=0} end
-- The gain every music voice has on top of its own: the setting, the dynamic energy, the DEEPER of the two ducks (S4-30: the duck of an event, `duck`, and the duel mix, `chase`: they never add, the pit stop's 3 dB
-- under a duel's 2.5 dB is 3 dB, not 5.5), and the sting's duck.
local function level(state) return state.mix*state.energy*math.min(state.duck,state.chase or 1)*(state.sting_duck or 1) end
M.level=level
function M.cancel(state)
    state.request=state.request+1;state.destination=nil;state.restart=nil;bank_loader.cancel(state.banks)
end
function M.clean(state)
    local keep={}
    for _,voice in ipairs({state.current or false,state.outgoing or false,state.menu or false,state.sting or false}) do
        if voice then keep[voice.bank]=true end
    end
    for _,o in ipairs(state.sting_out or {}) do keep[o.voice.bank]=true end
    if state.destination then keep[state.destination.bank]=true end
    if state.preload then keep[state.preload]=true end
    bank_loader.retain(state.banks,keep)
end
function M.reserve(state,id) state.preload=registry.cues[id] and registry.cues[id].bank end
-- `options` (S4-29, optional): `entry` = seconds into the file the cue is entered at (the engine's start_time: the cue's local clock starts there), `law` = "power" for a cross-fade of equal POWER
-- (sqrt weights: two different recordings keep their loudness through the fade; the default is the complementary cosine of amplitudes, which dips by up to 3 dB for two that are not the same signal).
function M.play(state,id,gain,seconds,callback,restart,options)
    local cue=registry.cues[id];if not cue then return false end
    local playing=state.current and valid(state.current) and state.current or nil
    if playing and playing.id==id and not restart then
        playing.gain=gain;if callback then callback(playing) end;return true
    end
    -- a restart of a sound that is playing (the current cue, or the one a fade is still taking out: a sound has ONE voice, the new one could not start beside it)
    if restart and M.RETIRE>0 and ((playing and playing.id==id) or (state.outgoing and state.outgoing.id==id and valid(state.outgoing))) then
        -- (S4-29) the old voice(s) fade out first (RETIRE seconds), THEN the new one starts and fades in; no hard cut of a loud voice
        M.retire(state)
        state.request=state.request+1
        state.restart={id=id,gain=gain,seconds=seconds,callback=callback,options=options}
        state.destination={id=id,bank=cue.bank}
        return true
    end
    if playing and playing.id==id then stop(playing);state.current=nil end
    state.restart=nil
    options=options or {}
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
        local handle=audio.play_music(id,state,{gain=0,start_time=options.entry})
        if not handle then M.clean(state);return end
        state.outgoing=state.current
        state.current={id=id,bank=cue.bank,handle=handle,gain=gain,time=options.entry or 0,duration=cue.duration,loop=cue.loop,weight=0}
        state.fade={time=0,duration=seconds or .8,start_weight=state.outgoing and state.outgoing.weight or 1,law=options.law}
        if callback then callback(state.current) end
        M.clean(state)
    end)
    return true
end
-- The playing voices fade out and stop (a restart): `state.retiring` holds them until their fade is over, then `update` starts what was asked for.
function M.retire(state)
    state.retiring=state.retiring or {}
    for _,voice in ipairs({state.current or false,state.outgoing or false}) do
        if voice then state.retiring[#state.retiring+1]={voice=voice,time=0,start=voice.weight or 1} end
    end
    if state.current and state.menu==state.current then state.menu=nil end
    state.current,state.outgoing,state.fade=nil,nil,nil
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
    for _,r in ipairs(state.retiring or {}) do audio.pause_voice(r.voice.handle,paused) end
    for _,o in ipairs(state.sting_out or {}) do audio.pause_voice(o.voice.handle,paused) end
end
-- The stinger that is playing when its context ends (a screen change, a restart) fades out instead of being cut; its weight at that moment is where the fade starts.
function M.release_sting(state)
    local v=state.sting
    if not v then return end
    state.sting=nil
    if M.STING_OUT>0 and valid(v) then
        state.sting_out=state.sting_out or {}
        state.sting_out[#state.sting_out+1]={voice=v,time=0,start=math.min(1,v.time/.08,(v.duration-v.time)/.12)}
    else stop(v) end
end
function M.leave_context(state)
    M.cancel(state)
    if state.menu~=state.current and state.menu~=state.outgoing then stop(state.menu) end
    state.menu=nil;state.preload=nil;M.release_sting(state)
    M.pause(state,false);M.clean(state)
end
function M.stop(state)
    M.cancel(state)
    stop(state.current);stop(state.outgoing);stop(state.menu);stop(state.sting)
    for _,o in ipairs(state.sting_out or {}) do stop(o.voice) end
    state.sting_out=nil
    for _,r in ipairs(state.retiring or {}) do stop(r.voice) end
    state.retiring,state.restart=nil,nil
    state.current,state.outgoing,state.menu,state.fade=nil,nil,nil,nil
    state.sting=nil;state.paused=false;state.preload=nil;M.clean(state)
end
function M.update(state,dt)
    bank_loader.update(state.banks)
    if state.preload and not state.banks.loaded[state.preload] and not state.banks.loading and not state.banks.pending and not state.destination then
        bank_loader.ensure(state.banks,state.preload,function() M.clean(state) end)
    end
    if state.paused then return end
    local outs=state.sting_out
    if outs and #outs>0 then
        for i=#outs,1,-1 do
            local o=outs[i];o.time=o.time+dt
            local k=math.min(1,o.time/M.STING_OUT)
            if k>=1 or not valid(o.voice) then stop(o.voice);table.remove(outs,i);M.clean(state)
            else audio.set_loop_gain(o.voice.handle,o.voice.gain*o.start*(1-k)*state.mix) end
        end
    end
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
    -- (S4-29) the voices of a restart fade out; when the last one is gone the new cue starts (one voice per sound: it could not start before)
    local retiring=state.retiring
    if retiring and #retiring>0 then
        for i=#retiring,1,-1 do
            local r=retiring[i];r.time=r.time+dt
            local k=math.min(1,r.time/M.RETIRE)
            r.voice.weight=r.start*(.5+.5*math.cos(math.pi*k))
            audio.set_loop_gain(r.voice.handle,r.voice.gain*r.voice.weight*level(state))
            if k>=1 then stop(r.voice);table.remove(retiring,i) end
        end
        if #retiring==0 then
            local again=state.restart;state.restart=nil;state.destination=nil
            if again then M.play(state,again.id,again.gain,again.seconds,again.callback,false,again.options) end
        end
    end
    local fade=state.fade
    if fade then
        fade.time=math.min(fade.duration,fade.time+dt)
        local k=.5-.5*math.cos(math.pi*fade.time/fade.duration)
        local into,out=k,1-k
        if fade.law=="power" then into,out=math.sqrt(k),math.sqrt(1-k) end        -- (S4-29) equal power: the sum of the two squared weights is 1 all the way
        if state.current then state.current.weight=into end
        if state.outgoing then state.outgoing.weight=out*fade.start_weight end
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
            audio.set_loop_gain(v.handle,v.gain*v.weight*level(state))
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
