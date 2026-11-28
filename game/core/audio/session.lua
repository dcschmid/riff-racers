local audio=require "game.core.audio.service"
local engine=require "game.core.audio.engine"
local feedback=require "game.core.audio.feedback"
local air=require "game.core.audio.air"
local contact=require "game.core.audio.contact"
local rivals=require "game.core.audio.rivals"
local ambience=require "game.core.audio.ambience"
local crowd=require "game.core.audio.crowd"
local music_state=require "game.core.audio.music_state"
local weather_audio=require "game.core.audio.weather"
local tyre_audio=require "game.core.audio.tyres"
local drive_state=require "game.core.audio.drive_state"
local listener=require "game.core.audio.listener"
local M={bank=nil}
local boundaries={.1,.25,.5,1,2,5,100}
-- Dev-only recorder of the player's kart (racing.audio_state=1, never in a release): one AUDIO_STATE line per 50 ms with the raw controller fields, in the column order of
-- tests/fixtures/audio_drive_state_*.csv. It only reads the kart. A missing throttle/brake (the 3 s countdown) is written as 0, like the fixtures.
local function state_line(session,k,clock)
    return string.format("AUDIO_STATE %.3f,%.4f,%.4f,%.4f,%.5f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%d,%.3f,%s,%d,%d,%.3f,%.3f,%.3f,%.3f,%s",clock,k.x or 0,k.y or 0,k.z or 0,k.yaw or 0,k.vx or 0,k.vy or 0,k.vz or 0,
        k.speed or 0,k.throttle or 0,k.brake or 0,k.grounded and 1 or 0,k.airtime or 0,tostring(k.surface or "road"),k.drifting and 1 or 0,k.drift_tier or 0,k.charge or 0,k.boost_time or 0,k.boost_strength or 0,k.groove or 0,tostring(session.race.phase))
end
function M.new(session)
    M.bank=(session.world.audio or {}).bank
    audio.music_context={track_id=session.track.id,mureka=session.mureka}
    audio.music_hook("race_start")
    audio.attach("race","main:/main#");if M.bank then audio.attach(M.bank,"main:/main#") end
    require("game.core.audio.life").snapshot("begin")          -- (S4-37, development only, nothing without racing.audio_life)
    local shared={discovered={},remix={},routes={}}
    -- the other karts' jumps, landings and crashes share one budget of cues near the player (rivals.lua)
    local near=rivals.new(session)
    local result={engine=engine.new(session),feedback=feedback.bind(session,1,shared),ambience=ambience.new(session),weather=weather_audio.new(session),tyres=tyre_audio.new(session),air=air.new(session,near),crash=contact.bind_rivals(session,near),time=0,update_peak=0,update_sum=0,updates=0,buckets={0,0,0,0,0,0,0}}
    if session.mode=="coop" then result.engine2=engine.new(session,2);result.feedback2=feedback.bind(session,2,shared) end
    -- Read-only driving state of the human karts (S4-10): the adapter owns its snapshot, the kart is never written. Consumers (S4-11 and later) read state.drive[id].s.
    result.drive={[1]=drive_state.new()};result.drive_ctx={}
    if session.mode=="coop" then result.drive[2]=drive_state.new() end
    result.record=require("game.core.build_info").dev_config("racing.audio_state","0")=="1";result.record_clock=0;result.record_time=0
    -- dev (S4-24, only with the recorder switch): what the engine's `sound` module offers at all (a reverb, a filter or an effect would be a function here): one line per race start
    if result.record then
        local names={};for key,value in pairs(sound) do names[#names+1]=key..(type(value)=="function" and "" or ":"..type(value)) end
        table.sort(names);print("AUDIO_API sound="..table.concat(names,","))
    end
    -- dev (S4-23, only with the recorder switch): racing.audio_bed_only=1 silences everything but the world's ambience, so the bed of a zone can be measured in the recorded mix (tools/audio_pipeline/world_mix.py)
    if result.record and require("game.core.build_info").dev_config("racing.audio_bed_only","0")=="1" then for _,category in ipairs({"sfx","ui","music"}) do audio.set_category_volume(category,0) end end
    -- dev (S4-29, the same recorder switch): racing.audio_music_only=1 silences everything but the soundtrack, so the recording IS the music (the final-lap transition is measured in it)
    if result.record and require("game.core.build_info").dev_config("racing.audio_music_only","0")=="1" then for _,category in ipairs({"sfx","ui","ambience"}) do audio.set_category_volume(category,0) end end
    -- dev (S4-33, the same recorder switch): racing.audio_solo=<bus>[,<bus>] (the buses of tools/audio_pipeline/buses.py, `music` too) lets only those buses sound: every other voice runs as ever with a gain of 0 (service.lua), so the
    -- recording of the same race is that bus alone and its loudness against the rest can be read off (tools/audio_pipeline/bus_levels.py). Nothing happens without the switch.
    if result.record then
        local solo=require("game.core.build_info").dev_config("racing.audio_solo","")
        if solo~="" then
            audio.solo={};for name in solo:gmatch("[^,]+") do audio.solo[name]=true end
            if not audio.solo.music then audio.set_category_volume("music",0) end
        end
    end
    -- S4-19, the same dev switch: every contact of every kart as the bus carries it, one AUDIO_CONTACT line each (never in a release): time (race clock), event, driver, kind, contact id, impact speed,
    -- tangent speed, the other kart, the driver's speed and road node (the wall's material follows from the node), the contact normal. The fixtures tests/fixtures/audio_contact_engine_*.csv are cut from it.
    if result.record then
        local events=require "game.core.audio.events"
        local function line(event) return function(d)
            local k=session.karts and session.karts[d.driver_id] or {}
            print(string.format("AUDIO_CONTACT %.3f,%s,%s,%s,%s,%.3f,%.3f,%s,%.2f,%s,%.3f,%.3f",session.race.elapsed or 0,event,tostring(d.driver_id),tostring(d.kind),tostring(d.contact_id or "-"),d.impact_speed or 0,d.tangent_speed or 0,
                tostring(d.other_id or "-"),k.speed or 0,tostring(k.track_node or "-"),d.nx or 0,d.nz or 0))
        end end
        events.on(session.bus,"wall_contact",line("wall_contact"))
        events.on(session.bus,"significant_collision",line("significant_collision"))
        -- the timed hazards (S4-19, the decision about GM-CON-06): the hit of a hazard on a kart (kind "hazard", the contact id column is the hazard's id) and every cue of the ambience for a hazard
        events.on(session.bus,"hazard_hit",function(d)
            local k=session.karts and session.karts[d.driver_id] or {}
            print(string.format("AUDIO_CONTACT %.3f,hazard_hit,%s,hazard,%s,0.000,0.000,-,%.2f,%s,0.000,0.000",session.race.elapsed or 0,tostring(d.driver_id),tostring(d.hazard_id),k.speed or 0,tostring(k.track_node or "-")))
        end)
        -- S4-20, the pit stop: every sound of the service (marker, sound, level, pan, the service fraction and the duration of the stop) and the player's request, one AUDIO_PIT line each
        result.on_pit_cue=function(kart,marker,sound_id,gain,pan,service,pit_state,duration,granted,taken)
            print(string.format("AUDIO_PIT %.3f,%d,%s,%s,%.3f,%.2f,%.4f,%s,%.2f,%s,%s",session.race.elapsed or 0,kart,marker,sound_id,gain,pan,service,pit_state,duration,tostring(granted),tostring(taken or false)))
        end
        -- A-19, the pit limiter: the edges the player's kart makes (engaged, released), the state the audio saw them in, whether the game has a sound registered for them and whether the voice service gave one
        result.on_pit_limiter=function(kart,event,sound_id,pit_state,registered,granted)
            print(string.format("AUDIO_LIMITER %.3f,%d,%s,%s,%s,%s,%s",session.race.elapsed or 0,kart,event,sound_id,pit_state,tostring(registered),tostring(granted)))
        end
        -- S4-24: every random accent of the world profile (zone, sound, level, pan), to be set against the engine in the recorded mix
        result.ambience.on_accent=function(zone,sound_id,gain,pan) print(string.format("AUDIO_ACCENT %.3f,%.3f,%s,%s,%.3f,%.3f",socket.gettime(),session.race.elapsed or 0,tostring(zone),tostring(sound_id),gain,pan)) end
        result.ambience.on_cue=function(hazard,stage,sound_id,gain,started) print(string.format("AUDIO_CUE %.3f,%s,%s,%s,%.3f,%d",session.race.elapsed or 0,tostring(hazard),tostring(stage),tostring(sound_id),gain or 0,started and 1 or 0)) end
    end
    -- S4-27: the crowd's swells at the edges of the race (game/core/audio/crowd.lua; nil for a world whose profile has no `crowd_events`)
    result.crowd=crowd.new(session)
    -- dev recorder: every event the crowd module sees (race clock, kind, driver, sound, level, distance to the listener, outcome, zone, crowd voices now: the loops of the world's crowd and the swells)
    if result.record and result.crowd then
        result.crowd.on_event=function(kind,id,sound_id,gain,distance,outcome)
            local zone=session.zone and session.zone[1]
            print(string.format("AUDIO_CROWD %.3f,%.3f,%s,%s,%s,%.3f,%.1f,%s,%s,%d",socket.gettime(),session.race.elapsed or 0,kind,tostring(id),sound_id,gain,distance,outcome,
                zone and session.track.art_zones[zone] and session.track.art_zones[zone].id or "pit",crowd.voice_count()))
        end
    end
    -- S4-28: the music state plan of the race (game/core/audio/music_state.lua): READ ONLY, nothing is played by it
    -- The plan lives in the soundtrack coordinator (music.lua: it runs on the wall clock and survives the shell's pause of the race); this session only PUBLISHES what the race says (the hook `plan`).
    result.plan_input={};result.plan_hook={input=result.plan_input}
    result.debug={};return result
end
function M.step(state,session,dt)
    audio.pause_bank("race",session.race.paused);if M.bank then audio.pause_bank(M.bank,session.race.paused) end
    for id,adapter in pairs(state.drive) do                 -- also under pause: the pause is part of the adapter's contract
        local profile=session.profiles and session.profiles[id]
        local maximum=type(profile)=="table" and type(profile.tuning)=="table" and type(profile.handling)=="table" and profile.tuning.maximum_speed and profile.handling.speed_multiplier and profile.tuning.maximum_speed*profile.handling.speed_multiplier or nil
        drive_state.update(adapter,session.karts[id],drive_state.context(state.drive_ctx,session,maximum),dt)
    end
    -- S4-28: what the race says, for the music state plan: also under pause (the plan freezes its race timers itself)
    music_state.read(session,state.plan_input);audio.music_hook("plan",state.plan_hook)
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
    -- the listener of the human kart for every positional sound of this frame: the camera's heading, at the kart (at the camera while the intro presenter owns the picture)
    local presenter=session.intro        -- the same condition as game/main/cameras.lua uses to let the intro presenter own the picture
    state.listener_source=listener.sync(listener.main,session.karts[1],presenter~=nil and not presenter.released and session.shell_reveal and true or false)
    local drive1,drive2=state.drive[1],state.drive[2]
    engine.step(state.engine,session,dt,drive1 and drive1.s);feedback.step(state.feedback,session,dt,state.weather)
    if state.engine2 then engine.step(state.engine2,session,dt,drive2 and drive2.s);feedback.step(state.feedback2,session,dt,state.weather) end
    state.crash.step(session.race.elapsed)
    ambience.step(state.ambience,session,dt)
    crowd.step(state.crowd,session,dt)
    weather_audio.step(state.weather,session,dt,state.feedback.surface,state.feedback.slide)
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
    if state.record then
        state.bed_clock=(state.bed_clock or 0)+dt
        if state.bed_clock>=1 then state.bed_clock=state.bed_clock-1;print(ambience.bed_line(state.ambience,session)) end
        state.record_clock=state.record_clock+dt
        if state.record_clock>=.05 then
            state.record_clock=state.record_clock-.05
            -- S4-22: the arena's swell (Sprint-3 state `session.cheer`, read only) every time it moves by 0.01 or more, with the wall clock of the recording: the start, a pass, the last lap and the flag
            -- are the places where it rises; tools/audio_pipeline/world_mix.py cuts the recorded mix there
            local cheer=session.cheer
            if cheer~=nil and math.abs(cheer-(state.cheer_last or -1))>=.01 then
                state.cheer_last=cheer
                print(string.format("AUDIO_CHEER %.3f,%.3f,%.3f,%s",socket.gettime(),session.race.elapsed or 0,cheer,tostring(session.race.phase)))
            end
            local crowd_now=crowd.voice_count()
            if crowd_now>(state.crowd_voice_peak or 0) then state.crowd_voice_peak=crowd_now end
            local k=session.karts[1]
            state.record_time=state.record_time+.05
            if type(k)=="table" then
                print(state_line(session,k,state.record_time))
                -- S4-13: what the listener model has to work with: the real camera (position and the raw quaternion, read from the game object) and the rivals within earshot
                local got_position,position=pcall(go.get_world_position,"/camera")
                local got_rotation,rotation=pcall(go.get_world_rotation,"/camera")
                if got_position and got_rotation then
                    print(string.format("AUDIO_LISTENER %.3f,%.4f,%.4f,%.5f,%.4f,%.4f,%.4f,%.6f,%.6f,%.6f,%.6f",state.record_time,k.x or 0,k.z or 0,k.yaw or 0,position.x,position.y,position.z,rotation.x,rotation.y,rotation.z,rotation.w))
                end
                for i=2,#session.karts do
                    local o=session.karts[i]
                    if type(o)=="table" and o.x and o.z and (o.x-k.x)^2+(o.z-k.z)^2<42*42 then
                        print(string.format("AUDIO_OPP %.3f,%d,%.4f,%.4f,%.4f,%.4f",state.record_time,i,o.x,o.z,o.vx or 0,o.vz or 0))
                    end
                end
            end
        end
    end
    state.time=state.time+dt
    if state.time>=5 and require("game.core.build_info").dev_config("racing.audio_debug","0")=="1" then
        state.time=0;local d=audio.debug();local a=session.audio_debug
        local ranked={};for key,count in pairs(d.denied_by) do ranked[#ranked+1]={key,count} end
        table.sort(ranked,function(a,b) return a[2]>b[2] end)
        local denied_top={};for i=1,math.min(3,#ranked) do denied_top[#denied_top+1]=ranked[i][1].."="..ranked[i][2] end
        denied_top=#denied_top>0 and table.concat(denied_top,",") or "none"
        local report=audio.voices.audit()
        local voice_audit=(report.without_play_id+report.duplicate_components+report.duplicate_owners==0) and "ok" or string.format("BAD(no_id=%d,dup_components=%d,dup_owners=%d)",report.without_play_id,report.duplicate_components,report.duplicate_owners)
        local engine_voices=0;for _,h in pairs(audio.voices.active) do if h.id:sub(1,7)=="engine_" then engine_voices=engine_voices+1 end end      -- player layers + opponent engines
        print(string.format("AUDIO_DEBUG speed=%.2f low=%.2f high=%.2f pitch=%.2f surface=%s zone=%s voices=%d loops=%d tyre_loops=%d peak=%d update_ms=%.3f mean_ms=%.3f p95_ms=%.2f engine_starts=%d engine_lost=%d engine_failed=%d loop_started=%d loop_ended=%d engine_voices=%d listener=%s stale_callbacks=%d stop_unconfirmed=%d voice_failures=%d voice_audit=%s denied=%d/%d/%d/%d/%d denied_top=%s",a.speed,a.low,a.high,a.pitch,a.surface,a.zone,d.voices,d.loops,tyre_audio.count(state.tyres),d.peak,state.update_peak,state.update_sum/state.updates,state.update_p95,
            state.engine.starts+(state.engine2 and state.engine2.starts or 0),state.engine.lost+(state.engine2 and state.engine2.lost or 0),state.engine.failed+(state.engine2 and state.engine2.failed or 0),d.loop_started,d.loop_ended,engine_voices,state.listener_source or "none",d.stale_callbacks,d.stop_unconfirmed,d.play_failures+d.stop_failures,voice_audit,d.denied.no_bank,d.denied.paused,d.denied.same_sound,d.denied.category_full,d.denied.no_component,denied_top))
        -- the field of rivals (S4-15): how many are in earshot, how many have a voice, how often the voices changed hands, how much of the audible level the voices carry
        local f=state.engine.field;local pc=d.peak_by_category
        print(string.format("AUDIO_FIELD in_range=%d/%d rival_voices_peak=%d starts=%d swaps=%d leaves=%d near=%d/%d crowded=%d level_carried=%.3f peak_sfx=%d peak_ambience=%d peak_ui=%d peak_music=%d",
            f.in_range,f.in_range_peak,f.voices_peak,f.starts,f.swaps,f.leaves,f.near_covered,f.near_frames,f.crowded_frames,f.level_total>0 and f.level_voiced/f.level_total or 1,pc.sfx,pc.ambience,pc.ui,pc.music))
        -- the ground and the road under the kart (S4-16): the class the sound follows, how often it changed, how many voices each rolling sound started, the local wet/snow numbers against the global weather
        local fb,wx,w=state.feedback,state.weather,session.weather
        print(string.format("AUDIO_GROUND class=%s material=%s raw=%d absorbed=%d changes=%d starts=%d/%d/%d/%d wet=%.2f/%.2f snow=%.2f/%.2f local_road=%s hiss=%.2f swish=%.2f",
            tostring(fb.surface),tostring(fb.material),fb.raw,fb.ground.absorbed,fb.changes,fb.starts.road or 0,fb.starts.metal or 0,fb.starts.offroad or 0,fb.starts.kerb or 0,
            wx.wet or 0,w and w.road_wetness or 0,wx.snow or 0,w and w.snow_amount or 0,tostring(wx.local_road.used==true),wx.loops.tire.gain,wx.loops.snow.gain))
        -- jumps, flight and landings (S4-18): what the player's cues did (take-offs and landings played, edge hops dropped, touch-downs held back inside the quiet gap, flight loops started) and the rivals'
        local g,rv=fb.air,state.air
        print(string.format("AUDIO_AIR takeoffs=%d landings=%d dropped=%d debounced=%d flights=%d level=%.2f rivals heard=%d held=%d far=%d accents=%d splashes=%d",g.takeoffs,g.landings,g.dropped,g.debounced,fb.flight.started,fb.flight.level,rv.heard,rv.held,rv.far,g.accents,g.splashes))
        -- contacts (S4-19): the events the physics sent, the knocks they came to, what was held back (the same press again, a clank inside the cooldown, below the light class) and what the rivals' crashes did
        local h,r=fb.contacts.counts,state.crash.heard
        local rk={events=0,hits=0,deduped=0,held=0};for _,s in pairs(state.crash.karts) do for key in pairs(rk) do rk[key]=rk[key]+s.counts[key] end end
        print(string.format("AUDIO_HITS events=%d episodes=%d hits=%d walls=%d karts=%d props=%d stone=%d ice=%d deduped=%d held=%d escalated=%d scrapes=%d rivals events=%d hits=%d deduped=%d held=%d heard=%d budget_held=%d far=%d",
            h.events,h.episodes,h.hits,h.walls,h.karts,h.props,h.stone,h.ice,h.deduped,h.held,h.escalated,h.scrape_starts,rk.events,rk.hits,rk.deduped,rk.held,r.heard,r.held,r.far))
        local pc=state.pit_audio and state.pit_audio.counts
        if pc then print(string.format("AUDIO_PIT_COUNTS services=%d cues=%d heard=%d refused=%d masked=%d taken=%d late=%d unseen=%d far=%d requests=%d cancels=%d picks=%d",pc.services,pc.cues,pc.heard,pc.refused,pc.masked,pc.taken,pc.late,pc.unseen,pc.far,pc.requests,pc.cancels,pc.picks)) end
        local lc=state.pit_audio and state.pit_audio.limiter
        if lc then print(string.format("AUDIO_LIMITER_COUNTS on=%d off=%d silent=%d refused=%d joined=%d",lc.on,lc.off,lc.silent,lc.refused,lc.joined)) end
        local cc=state.crowd and state.crowd.counts
        if cc then print(string.format("AUDIO_CROWD_COUNTS go=%d final_lap=%d finish=%d played=%d held=%d merged=%d far=%d refused=%d silent=%d swells_peak=%d crowd_voices_peak=%d",cc.go,cc.final_lap,cc.finish,cc.played,cc.held,cc.merged,cc.far,cc.refused,cc.silent,cc.peak,state.crowd_voice_peak or 0)) end
        if state.feedback2 then local h2=state.feedback2.contacts.counts;print(string.format("AUDIO_HITS2 events=%d episodes=%d hits=%d walls=%d karts=%d deduped=%d held=%d",h2.events,h2.episodes,h2.hits,h2.walls,h2.karts,h2.deduped,h2.held)) end
        -- the drift loop (S4-17): how many drifts the model saw, how many of them were the same drift coming back inside the hold, how many voices the loop started, and the level now
        local sd=fb.slide
        print(string.format("AUDIO_DRIFT drifts=%d resumes=%d starts=%d level=%.2f tier=%.2f wet=%.2f active=%s loop=%s",sd.drifts,sd.resumes,fb.drift_starts,sd.level,sd.tier_level,fb.drift_wet or 1,tostring(sd.active),tostring(fb.loops.drift_loop~=nil)))
    end
end
function M.stop()
    -- (dev recorder, racing.audio_state=1: what is left of a pit stop when the race is torn down, S4-21)
    local record=require("game.core.build_info").dev_config("racing.audio_state","0")=="1"
    local function pit_voices() local n=0;for _,h in pairs(audio.voices.active) do if h.id:find("^pit_") then n=n+1 end end return n end
    local before=record and pit_voices() or 0
    audio.music_context={}
    audio.detach("race");if M.bank then audio.detach(M.bank);M.bank=nil end
    if record then print(string.format("AUDIO_STOP pit_voices before=%d after=%d voices_after=%d",before,pit_voices(),audio.voices.count())) end
    require("game.core.audio.life").snapshot("end")          -- (S4-37, development only)
end
function M.pause(paused)
    require("game.core.audio.music").pause(paused)
    audio.pause_bank("race",paused);if M.bank then audio.pause_bank(M.bank,paused) end
end
return M
