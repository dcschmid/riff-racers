local audio=require "game.core.audio.service"
local events=require "game.core.audio.events"
local contact=require "game.core.audio.contact"
local surfaces=require "game.content.audio.surfaces"
local profile=require "game.core.progression.profile"
local M={}
local participants=require "game.core.race.participants"
function M.bind(session,id,shared)
    id=id or 1;shared=shared or {discovered={},remix={},routes={}}
    local mix=session.mode=="coop" and require("game.content.foundation.coop").vehicle_mix_gain or 1
    local state={id=id,mix=mix,shared=shared,contacts=contact.new(id,mix),loops={},drifting=false,boosting=false,phase="ready",laps=0,groove=0,discovered={}}
    local function on(event,callback)
        events.on(session.bus,event,function(data) if data.driver_id==id then callback(data) end end)
    end
    local function play(sound,options)
        options=options or {};options.owner=id;options.gain=(options.gain or 1)*mix
        audio.play_sfx(sound,options)
    end
    state.play=play
    local function cue(event,id) on(event,function() play(id) end) end
    cue("drift_start","drift_start")
    on("drift_charge",function(d) play("drift_charge_"..d.tier) end)
    cue("drift_boost","drift_boost")
    cue("jump","jump")
    -- the bay lets go: one chime for the driver's own release (the machine, not a timer, crosses the line)
    on("pit_release",function() play("groove_ready",{gain=.6}) end)
    on("land",function(d) local weight=contact.landing_class(d);if weight then play("landing_"..weight,{gain=weight=="heavy" and 1 or weight=="medium" and .75 or .5}) end end)
    on("wall_contact",function(d) contact.hit(state.contacts,d,session.race.elapsed) end)
    on("significant_collision",function(d) if d.kind~="barrier" then contact.hit(state.contacts,d,session.race.elapsed) end end)
    on("remix_activated",function() play("amplify_start");shared.remix[id]=true;audio.music_hook("amplify",{active=true}) end)
    on("remix_ended",function() play("amplify_end");shared.remix[id]=nil;audio.music_hook("amplify",{active=next(shared.remix)~=nil}) end)
    on("special_route_enter",function(d) play("solo_entry",{gain=.55});shared.routes[id]=d.route_id;audio.music_hook("solo",{route=d.route_id,active=true}) end)
    on("special_route_failed",function(d) shared.routes[id]=nil;audio.music_hook("solo",{route=d.route_id,active=next(shared.routes)~=nil}) end)
    on("special_route_complete",function(d)
        play("solo_success",{gain=.55});shared.routes[id]=nil;audio.music_hook("solo",{route=d.route_id,active=next(shared.routes)~=nil})
        local known=profile.current and (profile.current.discoveries[session.track.id] or {}) or {}
        if not known[d.route_id] and not shared.discovered[d.route_id] then
            shared.discovered[d.route_id]=true;play("shortcut_discovery",{gain=.65})
        end
    end)
    return state
end
local function loop(state,id,enabled,gain,pitch)
    if enabled then
        local h=audio.start_loop(id,state) or state.loops[id];state.loops[id]=h
        audio.set_loop_gain(h,(gain or 1)*state.mix);if pitch then audio.set_loop_pitch(h,pitch) end
    else audio.stop_loop(state.loops[id]);state.loops[id]=nil end
end
function M.step(state,session,dt)
    local race,k= session.race,session.karts[state.id];local d=race.drivers[state.id]
    local count=race.phase=="countdown" and math.ceil(race.countdown) or nil
    if state.id==1 and count and count~=state.countdown then audio.play_sfx("countdown");audio.music_hook("duck",{seconds=.3});state.countdown=count end
    if state.id==1 and race.phase=="racing" and state.phase~="racing" then audio.play_sfx("go");audio.music_hook("duck",{seconds=.6});audio.music_hook("race") end
    if d.laps>state.laps and not d.finished then
        local final=d.laps==session.track.laps-1
        state.play(final and "final_lap" or "new_lap");if final and not state.shared.final_lap then state.shared.final_lap=true;audio.music_hook("duck",{seconds=.6});audio.music_hook("final_lap") end
    end
    if d.finished and not state.finished then state.play("finish") end
    if not state.shared.results and (not session.humans and d.finished or session.humans and participants.finished(session)) then
        state.shared.results=true;audio.music_hook("results");audio.music_hook("duck",{seconds=.8})
    end
    state.finished,state.phase,state.laps=d.finished,race.phase,d.laps
    local driving=race.phase=="racing" and not d.finished
    if state.drifting and not k.drifting then state.play("drift_release",{gain=.6}) end
    state.drifting=k.drifting
    local boosting=driving and k.boost_time>0
    if boosting~=state.boosting then state.play(boosting and "boost_start" or "boost_end");state.boosting=boosting end
    state.surface=k.surface
    for _,route in ipairs(session.track.shortcuts or {}) do
        if (session.routes[state.id].active or {}).id==route.id then
            for _,id in ipairs((session.world.audio or {}).metal_routes or {}) do if id==route.id then state.surface="metal" end end
        end
    end
    state.rolling=state.rolling or {}
    for id,config in pairs(surfaces) do
        local old=state.rolling[id] or 0
        local target=driving and k.grounded and state.surface==id and math.min(1,k.speed/35)*config.gain or 0
        local gain=old+(target-old)*(1-math.exp(-(dt or 1/60)/.15));state.rolling[id]=gain
        loop(state,config.sound,gain>.01,gain,config.pitch+math.min(.25,k.speed/160))
    end
    local surface_gain=state.surface=="offroad" and .25 or state.surface=="metal" and .65 or .4
    loop(state,"drift_loop",driving and k.drifting,surface_gain+.1*k.drift_tier,1+.06*k.drift_tier)
    loop(state,"boost_loop",boosting,.8)
    loop(state,"airtime",driving and not k.grounded and k.airtime>.4,math.min(.7,k.airtime*.3))
    local ready=session.world.remix.cost;local full=session.world.groove.maximum
    if k.groove>=ready and state.groove<ready then state.play("groove_ready") end
    if k.groove>=full and state.groove<full then state.play("groove_full") end
    local high=k.groove>=ready and driving
    if high~=state.groove_high then audio.music_hook("groove_high",{driver_id=state.id,active=high});state.groove_high=high end
    state.groove=k.groove
    contact.step(state.contacts,race.elapsed)
end
return M
