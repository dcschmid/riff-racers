local audio=require "game.core.audio.service"
local events=require "game.core.audio.events"
local contact=require "game.core.audio.contact"
local surfaces=require "game.content.audio.surfaces"
local ground=require "game.core.audio.ground"
local slide=require "game.core.audio.slide"
local air=require "game.core.audio.air"
local track_material=require "game.core.track.material"
local profile=require "game.core.progression.profile"
local M={}
local participants=require "game.core.race.participants"
function M.bind(session,id,shared)
    id=id or 1;shared=shared or {discovered={},remix={},routes={}}
    local mix=session.mode=="coop" and require("game.content.foundation.coop").vehicle_mix_gain or 1
    local state={id=id,mix=mix,shared=shared,contacts=contact.new(id,mix,{style=contact.style_resolver(session,id)}),loops={},drifting=false,boosting=false,phase="ready",laps=0,groove=0,discovered={},
        ground=ground.new(),slide=slide.new(),air=air.gate_new(),flight=air.flight_new(),drift_starts=0,metal=track_material.metal_set(session.world),rolling={},starts={},changes=0,raw=0}
    local function on(event,callback)
        events.on(session.bus,event,function(data) if data.driver_id==id then callback(data) end end)
    end
    local function play(sound,options)
        options=options or {};options.owner=id;options.gain=(options.gain or 1)*mix
        audio.play_sfx(sound,options)
    end
    state.play=play
    local function cue(event,id) on(event,function() play(id) end) end
    -- the accent of a drift that begins; a drift that comes back inside the hold of the slide model (the button flickered) is the same drift: no second accent
    on("drift_start",function() if not state.slide.active then play("drift_start") end end)
    on("drift_charge",function(d) play("drift_charge_"..d.tier) end)
    cue("drift_boost","drift_boost")
    -- a take-off from a ramp: one cue, as loud as the speed it was taken at (air.lua: the numbers of the Sprint-3 burst), none inside the quiet gap of a take-off
    on("jump",function() local k=session.karts[id];local gain=air.takeoff(state.air,id,k and k.speed or 0,session.race.elapsed);if gain then play("jump",{gain=gain}) end end)
    -- the bay lets go: one chime for the driver's own release (the machine, not a timer, crosses the line)
    on("pit_release",function() play("groove_ready",{gain=.6}) end)
    on("grate_enter",function(e) if not (e and e.cue) or e.cue=="heat" or e.cue=="thermal" or e.cue=="cinder" then play("grate_sizzle") end end)          -- Sprint 6 I01-T10: the tyres hiss as the kart drives onto a glowing hot grate (zones.grates); a shaking Forge Grate (I01-T12, `cue`) does not hiss
    -- Sprint 6 F05-T11: the kart smashes the fallen ice of an icefall (gimmicks.shatter): the crunch of an ice wall, by the speed of the kart
    on("hazard_break",function(d) play("wall_ice_hit",{gain=.7+.4*math.min(1,(d.speed or 0)/30),pitch=.92}) end)
    -- a touch-down: the sample by the class of the impact, the gain by the impact itself; an edge hop and contact flutter inside the quiet gap play nothing (air.lua)
    on("land",function(d)
        local class,gain=air.landing(state.air,id,d.airtime,d.impact_speed,session.race.elapsed)
        if not class then return end
        -- the road under the kart (the local numbers of weather.lua, last frame's): snow takes the edge off, a wet road adds the splash of a puddle
        play("landing_"..class,{gain=gain*air.snow_factor(state.snow_now)})
        local splash=air.splash_gain(state.wet_now,gain,d.impact_speed)
        if splash then play("wx_splash",{gain=splash,pitch=.9});state.air.splashes=state.air.splashes+1 end
    end)
    -- a landing that hits an authored zone: the accent of a perfect one, a little after the thud
    on("jump_landing",function(d) air.zone(state.air,d.quality,session.race.elapsed) end)
    -- a press against a wall or a collision with a kart: contact.lua records it (one press is one knock, whatever the contact id, however many events the physics sends); `contact.step` plays it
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
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function loop(state,id,enabled,gain,pitch)
    if enabled then
        local h=audio.start_loop(id,state) or state.loops[id];state.loops[id]=h
        audio.set_loop_gain(h,(gain or 1)*state.mix);if pitch then audio.set_loop_pitch(h,pitch) end
    else audio.stop_loop(state.loops[id]);state.loops[id]=nil end
end
function M.step(state,session,dt,wx)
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
    -- What the kart drives on is Sprint 3's own classification (track/material.lua: asphalt, pit, route, metal, kerb, deck, ground); ground.lua maps it onto the three rolling sounds and keeps the
    -- sound steady at the borders (a graze of the kerb is not a change of ground, a weave over an edge does not restart a voice). One emitter: the weather's wet and snow layers (weather.lua)
    -- only ask which ground this is. A session without a track or a material falls back to the handling's own word (ground.class_of).
    local routes=session.routes and session.routes[state.id]
    local track=session.track
    state.material=track and track.points and track_material.of(track,k,routes and routes.active and routes.active.id,state.metal) or nil
    local step=dt or 1/60
    local before,raw_before=state.surface,state.last_material
    state.last_material=state.material
    if raw_before~=nil and raw_before~=state.material then state.raw=state.raw+1 end             -- every change of material the kart goes through, whether the sound follows or not
    state.surface=ground.commit(state.ground,ground.class_of(state.material,k.surface),step)
    if before and before~=state.surface then state.changes=state.changes+1 end      -- counters for the debug line only (AUDIO_GROUND)
    for id,config in pairs(surfaces) do
        local target=driving and k.grounded and state.surface==id and math.min(1,k.speed/35)*config.gain or 0
        local gain=ground.follow(state.ground,id,target,step);state.rolling[id]=gain
        local running=state.loops[config.sound]~=nil
        loop(state,config.sound,ground.keep(state.ground,id,running),gain,config.pitch+math.min(.25,k.speed/160))
        if not running and state.loops[config.sound] then state.starts[id]=(state.starts[id] or 0)+1 end
    end
    -- The drift loop follows the slide (slide.lua): one continuous level from the slide, the boost tier and the speed, a memory for a flickering button, a swell in and a decay out, never a switch.
    -- The ground sets how loud a hard slide is (the S4-16 class), a wet or snowy road under the kart takes the scrub out of it (the wet hiss and the snow swish of weather.lua take over).
    local surface_gain=ground.is_offroad(state.surface) and .25 or state.surface=="metal" and .65 or .4
    local level=slide.step(state.slide,step,k,driving)
    local wet=wx and clamp(1-.45*(wx.wet or 0)-.35*(wx.snow or 0),.35,1) or 1
    state.drift_wet=wet
    local running=state.loops.drift_loop~=nil
    loop(state,"drift_loop",slide.keep(state.slide,running),(surface_gain+.1*state.slide.tier_level)*level*wet,.98+.2*level)
    if not running and state.loops.drift_loop then state.drift_starts=state.drift_starts+1 end
    loop(state,"boost_loop",boosting,.8)
    -- the flight: the loop begins after .4 s in the air, swells with the flight and dies away at the touch-down (it was switched on at 0.12 and cut from up to 0.5)
    state.wet_now,state.snow_now=wx and wx.wet or 0,wx and wx.snow or 0
    local due=air.accent_due(state.air,session.race.elapsed)
    if due then state.play(due.sound,{gain=due.gain}) end
    local flight=air.flight_step(state.flight,step,k,driving)
    local flying=state.loops.airtime~=nil
    loop(state,"airtime",air.flight_keep(state.flight),flight)
    if not flying and state.loops.airtime then state.flight.started=state.flight.started+1 end
    local ready=session.world.remix.cost;local full=session.world.groove.maximum
    if k.groove>=ready and state.groove<ready then state.play("groove_ready") end
    if k.groove>=full and state.groove<full then state.play("groove_full") end
    local high=k.groove>=ready and driving
    if high~=state.groove_high then audio.music_hook("groove_high",{driver_id=state.id,active=high});state.groove_high=high end
    state.groove=k.groove
    contact.step(state.contacts,race.elapsed,step)
end
return M
