local audio=require "game.core.audio.service"
local engine=require "game.core.audio.engine"
local feedback=require "game.core.audio.feedback"
local ambience=require "game.core.audio.ambience"
local weather_audio=require "game.core.audio.weather"
local tyre_audio=require "game.core.audio.tyres"
local drive_state=require "game.core.audio.drive_state"
local M={bank=nil}
local boundaries={.1,.25,.5,1,2,5,100}
function M.new(session)
    M.bank=(session.world.audio or {}).bank
    audio.music_context={track_id=session.track.id,mureka=session.mureka}
    audio.music_hook("race_start")
    audio.attach("race","main:/main#");if M.bank then audio.attach(M.bank,"main:/main#") end
    local shared={discovered={},remix={},routes={}}
    local result={engine=engine.new(session),feedback=feedback.bind(session,1,shared),ambience=ambience.new(session),weather=weather_audio.new(session),tyres=tyre_audio.new(session),time=0,update_peak=0,update_sum=0,updates=0,buckets={0,0,0,0,0,0,0}}
    if session.mode=="coop" then result.engine2=engine.new(session,2);result.feedback2=feedback.bind(session,2,shared) end
    -- Read-only driving state of the human karts (S4-10): the adapter owns its snapshot, the kart is never written. Consumers (S4-11 and later) read state.drive[id].s.
    result.drive={[1]=drive_state.new()};result.drive_ctx={}
    if session.mode=="coop" then result.drive[2]=drive_state.new() end
    result.debug={};return result
end
function M.step(state,session,dt)
    audio.pause_bank("race",session.race.paused);if M.bank then audio.pause_bank(M.bank,session.race.paused) end
    for id,adapter in pairs(state.drive) do                 -- also under pause: the pause is part of the adapter's contract
        local profile=session.profiles and session.profiles[id]
        local maximum=type(profile)=="table" and type(profile.tuning)=="table" and type(profile.handling)=="table" and profile.tuning.maximum_speed and profile.handling.speed_multiplier and profile.tuning.maximum_speed*profile.handling.speed_multiplier or nil
        drive_state.update(adapter,session.karts[id],drive_state.context(state.drive_ctx,session,maximum),dt)
    end
    if session.race.paused then return end
    local intro=session.intro
    local teaser=intro and not intro.finished or false
    if state.intro_music_duck~=teaser then
        state.intro_music_duck=teaser;audio.music_hook("duck",{reason="race_intro",active=teaser})
    end
    if intro and intro.rev>0 and not intro.ducked then
        intro.ducked=true;audio.music_hook("duck",{seconds=intro.rev_time+.1})
    end
    local started=socket.gettime()
    engine.step(state.engine,session,dt);feedback.step(state.feedback,session,dt)
    if state.engine2 then engine.step(state.engine2,session,dt);feedback.step(state.feedback2,session,dt) end
    ambience.step(state.ambience,session,dt)
    weather_audio.step(state.weather,session,dt)
    tyre_audio.step(state.tyres,session,dt)
    require("game.core.audio.pit").step(state,session)
    local elapsed=(socket.gettime()-started)*1000
    state.update_peak=math.max(state.update_peak,elapsed);state.update_sum=state.update_sum+elapsed;state.updates=state.updates+1
    for i,b in ipairs(boundaries) do if elapsed<=b then state.buckets[i]=state.buckets[i]+1;break end end
    local count=0
    for i,n in ipairs(state.buckets) do count=count+n;if count>=state.updates*.95 then state.update_p95=boundaries[i];break end end
    local debug=state.debug
    debug.speed,debug.low,debug.high,debug.pitch=state.engine.speed,state.engine.low,state.engine.high,state.engine.pitch
    debug.surface,debug.zone=state.feedback.surface,state.ambience.zone;session.audio_debug=debug
    state.time=state.time+dt
    if state.time>=5 and require("game.core.build_info").dev_config("racing.audio_debug","0")=="1" then
        state.time=0;local d=audio.debug();local a=session.audio_debug
        print(string.format("AUDIO_DEBUG speed=%.2f low=%.2f high=%.2f pitch=%.2f surface=%s zone=%s voices=%d loops=%d tyre_loops=%d peak=%d update_ms=%.3f mean_ms=%.3f p95_ms=%.2f",a.speed,a.low,a.high,a.pitch,a.surface,a.zone,d.voices,d.loops,tyre_audio.count(state.tyres),d.peak,state.update_peak,state.update_sum/state.updates,state.update_p95))
    end
end
function M.stop()
    audio.music_context={}
    audio.detach("race");if M.bank then audio.detach(M.bank);M.bank=nil end
end
function M.pause(paused)
    require("game.core.audio.music").pause(paused)
    audio.pause_bank("race",paused);if M.bank then audio.pause_bank(M.bank,paused) end
end
return M
