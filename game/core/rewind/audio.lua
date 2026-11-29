-- Presentation-only remix. Original voices stop; speed never changes the music clock or sample pitch.
local audio=require "game.core.audio.service"
local engine=require "game.core.audio.engine"
-- S4-17/S4-18 (named exception S4-E4, owner's word 2026-11-24): the drift loop, the flight loop and the landing use the same models as the race (audio/slide.lua, audio/air.lua) instead of their own
-- switches: a drift follows how hard the tyres slide and fades, the flight loop swells and dies away, a touch-down is one landing by its impact (and not one `landing_medium` per touch-down). Nothing else in
-- this file changed, and nothing here writes into the scene: it reads the recorded kart.
local slide=require "game.core.audio.slide"
local air=require "game.core.audio.air"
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
        state.slide,state.flight,state.gate,state.prev=slide.new(),air.flight_new(),air.gate_new(),nil      -- a cut is another place and another moment: nothing of the clip before it carries over
        audio.play_ui("screen_transition",{gain=.3})
    end
    if p.intro<1.15 then return end
    engine.step(state.engine,p.scene,dt)
    -- Lower the vehicle mix in slow motion, keeping its original clean pitch under the music.
    local gain=p.speed<.8 and .45 or .72
    audio.set_loop_gain(state.engine.low_handle,state.engine.low*gain)
    audio.set_loop_gain(state.engine.high_handle,state.engine.high*gain)
    local k=p.scene.karts[p.clip.driver]
    -- the drift: one level from the slide, the tier and the speed (slide.lua), a loop that swells and dies away
    local level=slide.step(state.slide,dt,k,true)
    if slide.keep(state.slide,state.drift~=nil) then
        state.drift=audio.start_loop("drift_loop",state) or state.drift
        audio.set_loop_gain(state.drift,.3*gain*level);audio.set_loop_pitch(state.drift,.98+.2*level)
    elseif state.drift then audio.stop_loop(state.drift);state.drift=nil end
    -- the flight: after 0.4 s in the air, swelling with the flight, dying away at the touch-down (air.lua)
    local flight=air.flight_step(state.flight,dt,k,true)
    if air.flight_keep(state.flight) then
        state.wind=audio.start_loop("airtime",state) or state.wind;audio.set_loop_gain(state.wind,flight*gain)
    elseif state.wind then audio.stop_loop(state.wind);state.wind=nil end
    -- the touch-down: the recorded kart has no vertical speed, it is the change of its height over the playback time of the frame before the ground was found (as the particles of the playback derive it)
    local prev=state.prev
    local step_time=dt*p.speed
    if state.was_grounded==false and k.grounded then
        local impact=-(prev and prev.vy or 0)
        local class,level_of=air.landing(state.gate,p.clip.driver,prev and prev.air or 0,impact,p.time)
        if class then audio.play_sfx("landing_"..class,{gain=.5*level_of}) end
    end
    state.was_grounded=k.grounded
    if prev==nil then prev={};state.prev=prev end
    prev.vy=(prev.y and step_time>0) and (k.y-prev.y)/step_time or 0
    prev.y,prev.air=k.y,k.airtime or 0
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
