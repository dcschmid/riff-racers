-- Presentation-only remix. Original voices stop; speed never changes the music clock or sample pitch.
local audio=require "game.core.audio.service"
local engine=require "game.core.audio.engine"
local M={}
function M.clear()
    local handles={}
    for _,h in pairs(audio.voices.active) do if h.bank=="race" then handles[#handles+1]=h end end
    for _,h in ipairs(handles) do audio.stop_loop(h) end
end
function M.new()
    M.clear();audio.pause_bank("race",false)
    return {last=nil,drift=nil}
end
function M.step(state,p,dt)
    if state.last~=p.index then
        M.clear();state.engine=engine.new(p.scene,p.clip.driver);state.last=p.index
        state.cued=false;state.drift=nil;state.wind=nil;state.was_grounded=nil;state.pit_audio=nil
        audio.play_ui("screen_transition",{gain=.3})
    end
    if p.intro<1.15 then return end
    engine.step(state.engine,p.scene,dt)
    -- Lower the vehicle mix in slow motion, keeping its original clean pitch under the music.
    local gain=p.speed<.8 and .45 or .72
    audio.set_loop_gain(state.engine.low_handle,state.engine.low*gain)
    audio.set_loop_gain(state.engine.high_handle,state.engine.high*gain)
    local k=p.scene.karts[p.clip.driver]
    if k.drifting then
        state.drift=audio.start_loop("drift_loop",state) or state.drift
        audio.set_loop_gain(state.drift,.3*gain)
    elseif state.drift then audio.stop_loop(state.drift);state.drift=nil end
    if not k.grounded and (k.airtime or 0)>.4 then
        state.wind=audio.start_loop("airtime",state) or state.wind;audio.set_loop_gain(state.wind,.35*gain)
    elseif state.wind then audio.stop_loop(state.wind);state.wind=nil end
    if state.was_grounded==false and k.grounded then audio.play_sfx("landing_medium",{gain=.4}) end
    state.was_grounded=k.grounded
    require("game.core.audio.pit").step(state,p.scene)
    if not state.cued and p.time>=p.clip.time then
        state.cued=true
        local sounds={collision="collision_medium",pileup="collision_heavy",shortcut="solo_success"}
        local sound=sounds[p.clip.kind]
        if sound then audio.play_sfx(sound,{gain=.55}) end
    end
end
function M.stop() M.clear();audio.pause_bank("race",true);audio.music_hook("duck",{reason="pit_service",active=false}) end
return M
