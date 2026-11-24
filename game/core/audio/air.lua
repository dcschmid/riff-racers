-- Jumps, flight and landings, as the SOUND follows them (Sprint 4, S4-18). Presentation only: it reads the events and the karts and changes nothing in the simulation.
--
-- What the game has (all of it existed before this package):
--   `jump`   {driver_id, ramp_id}               game/main/runtime.lua: a kart that reaches the end of a ramp faster than 5 m/s. Nothing else sends it (the controller's own emit never fires:
--                                               the jump input is never true in the game).
--   `land`   {driver_id, airtime, impact_speed} game/core/kart/controller.lua: EVERY touch-down, whatever caused it; impact_speed is the vertical speed it had.
--   k.grounded / k.airtime                      the flight itself.
-- Sprint 3's tyre bursts and sparks use the same events through the cue gate (core/feedback/gate.lua, data in content/foundation/vfx.json). The sound shares THAT data, read, not copied:
--   * the floor of a landing (profile `landing`): a touch-down counts if the flight lasted 0.08 s or the impact was 2 m/s; a smaller one is an edge hop;
--   * the quiet gap of a landing (`cooldown`, 0.3 s per kart): a second touch-down this soon after the first is contact flutter, not a second landing; the gap of a take-off is 0.5 s (`jump_takeoff`);
--     the SOUND is stricter about a rough patch: see EPISODE below;
--   * the intensity (`jumps.landing`): nothing below `impact_from`, the full cue from `impact_full`, never below `floor` of it in between; the speed of a take-off the same way (`jumps.takeoff`).
-- What this module adds is what the sound needs and the bursts do not:
--   * the gain of a landing follows the impact CONTINUOUSLY (before: three steps, 0.5 / 0.75 / 1.0 at 4 and 7 m/s, and every ramp landing, which the census puts at 9 to 16 m/s, was the same 1.0); the sample
--     (light / medium / heavy) is still chosen by the class of the impact;
--   * the flight loop swells in and dies away (before: it began at once at 0.12 and was cut from up to 0.5 at the touch-down, a click under the landing);
--   * the nearest two rivals are heard too, positional and quieter, with a budget of two cues a second like the chirps of their tyres (tyres.lua).
local audio=require "game.core.audio.service"
local events=require "game.core.audio.events"
local listener_model=require "game.core.audio.listener"
local vfx=require "game.content.foundation.vfx"
local M={}
local land_profile,takeoff_profile=vfx.profiles.landing,vfx.profiles.jump_takeoff
local land,take=vfx.jumps.landing,vfx.jumps.takeoff
M.FLOOR_AIRTIME,M.FLOOR_IMPACT=land_profile.floor.airtime,land_profile.floor.impact_speed     -- an edge hop is below both
M.LAND_GAP,M.TAKEOFF_GAP=land_profile.cooldown,takeoff_profile.cooldown                         -- s, per kart
M.IMPACT_FROM,M.IMPACT_FULL,M.LAND_FLOOR=land.impact_from,land.impact_full,land.floor
M.SPEED_FROM,M.SPEED_FULL,M.TAKEOFF_FLOOR=take.speed_from,take.speed_full,take.floor
M.EPISODE=.6                                           -- s: touch-downs that follow each other closer than this are one episode of a rough patch (a washboard, a crest that is hopped): the first is heard, the rest not,
                                                       -- unless a HEAVY one (a real landing is never swallowed; the quiet gap above still holds). Measured: a kart on a washboard (period 0.1 s, 0.8 m deep, the real
                                                       -- controller) lands every 0.2 s: 34 landing sounds in 8 s before, one now.
M.LIGHT,M.HEAVY=4,7                                    -- m/s: the class of an impact (the sample): light below the first, heavy from the second (as contact.landing_class always had it)
M.START,M.RISE,M.LOUD=.4,.3,.7                         -- the flight loop: it begins after this many seconds of flight, at RISE per second of flight, to LOUD
M.FADE_UP,M.FADE_DOWN=.15,.06                          -- s: time constants of the flight loop (it swells; it dies away fast, the landing covers it)
M.SILENT=.01
M.RANGE,M.RIVALS,M.BUDGET,M.WINDOW=50,2,2,1.0          -- the rivals: heard within this many metres, the nearest RIVALS, at most BUDGET cues in WINDOW seconds. 50 m, not the 34 m of their tyres: a landing is louder than a
                                                       -- squeal, and the AI field's jumps within 34 m of the player are rare (0 to 8 in 100 s with the nearest two, 0 to 8 within 50 m: S4-18 follow-up)
M.RIVAL_LAND,M.RIVAL_JUMP=.7,.6                        -- how much quieter than the player's own they are before the distance
local function clamp(v,low,high) return v<low and low or v>high and high or v end
-- Is this touch-down a landing? An edge hop (a short flight AND a small impact) is not.
function M.is_landing(airtime,impact)
    return (airtime or 0)>=M.FLOOR_AIRTIME or (impact or 0)>=M.FLOOR_IMPACT
end
-- Which sample: light, medium or heavy (nil for an edge hop).
function M.class_of(airtime,impact)
    if not M.is_landing(airtime,impact) then return nil end
    impact=impact or 0
    return impact>=M.HEAVY and "heavy" or impact>=M.LIGHT and "medium" or "light"
end
-- How loud, 0..1: a fraction of the floor up to impact_from, then linear from the floor to the whole at impact_full (the numbers of the Sprint-3 burst).
function M.landing_gain(impact)
    impact=impact or 0
    if impact<M.IMPACT_FROM then return M.LAND_FLOOR*clamp(impact/M.IMPACT_FROM,0,1) end
    return M.LAND_FLOOR+(1-M.LAND_FLOOR)*clamp((impact-M.IMPACT_FROM)/(M.IMPACT_FULL-M.IMPACT_FROM),0,1)
end
function M.takeoff_gain(speed)
    return M.TAKEOFF_FLOOR+(1-M.TAKEOFF_FLOOR)*clamp(((speed or 0)-M.SPEED_FROM)/(M.SPEED_FULL-M.SPEED_FROM),0,1)
end
-- ---- the player's own cues: the quiet gap of a kart, remembered per kart ----------------------------------------------------------------------------------------------------------------------
function M.gate_new() return {last_land={},last_event={},last_jump={},debounced=0,dropped=0,landings=0,takeoffs=0,accents=0,splashes=0} end
-- A landing of kart `id` at time `now`: returns the sample class and the gain, or nil (an edge hop, contact flutter inside the quiet gap, or the tail of a rough patch).
function M.landing(gate,id,airtime,impact,now)
    local class=M.class_of(airtime,impact)
    if not class then gate.dropped=gate.dropped+1;return nil end
    local played,event=gate.last_land[id],gate.last_event[id]
    gate.last_event[id]=now                                  -- every touch-down above the floor extends an episode, heard or not
    if played and now-played<M.LAND_GAP then gate.debounced=gate.debounced+1;return nil end
    if class~="heavy" and event and now-event<M.EPISODE then gate.debounced=gate.debounced+1;return nil end
    gate.last_land[id]=now;gate.landings=gate.landings+1
    return class,M.landing_gain(impact)
end
-- A take-off of kart `id`: the gain of the cue, or nil inside the quiet gap of a take-off.
function M.takeoff(gate,id,speed,now)
    local last=gate.last_jump[id]
    if last and now-last<M.TAKEOFF_GAP then gate.debounced=gate.debounced+1;return nil end
    gate.last_jump[id]=now;gate.takeoffs=gate.takeoffs+1
    return M.takeoff_gain(speed)
end
-- ---- the road under the landing ------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Snow takes the edge off a landing (up to a quarter of its level); a wet road adds the splash the puddles already have (`wx_splash`, the sound of weather.lua) from a wetness of M.SPLASH_FROM, at a share
-- of the landing's own level. The wetness is what weather.lua reads for the road under the player (S4-16: the local road).
M.SNOW_DAMP,M.SPLASH_FROM,M.SPLASH_SHARE=.25,.5,.6
function M.snow_factor(snow) return 1-M.SNOW_DAMP*clamp(snow or 0,0,1) end
function M.splash_gain(wet,gain,impact)
    if (wet or 0)<M.SPLASH_FROM or (impact or 0)<M.IMPACT_FROM then return nil end
    return clamp(M.SPLASH_SHARE*wet*gain,0,1)
end
-- ---- the accent of a landing zone ---------------------------------------------------------------------------------------------------------------------------------------------------------------
-- `jump_landing {zone_id, quality}` (core/track/landings.lua) follows a landing that hits an authored zone: a "perfect" zone of a risk lane (it boosts: the boost already sounds) and a "clean" one of
-- the normal lane (only points). The reward chime of a risk lane's success is the one the game has for a shortcut's success (`solo_success`): a perfect landing gets it, a little after the thud; a clean one
-- gets nothing (the points are on the HUD). An empty table switches the accent off.
M.ZONE_ACCENT={perfect={sound="solo_success",gain=.4,delay=.2}}
M.ACCENT_GAP=1.0
function M.zone(gate,quality,now)
    local spec=M.ZONE_ACCENT[quality]
    if not spec then return nil end
    if gate.last_accent and now-gate.last_accent<M.ACCENT_GAP then return nil end
    gate.last_accent=now
    gate.accent={at=now+spec.delay,sound=spec.sound,gain=spec.gain}
    return gate.accent
end
-- Called every frame: the accent that is due, or nil.
function M.accent_due(gate,now)
    local a=gate.accent
    if a and now>=a.at then gate.accent=nil;gate.accents=(gate.accents or 0)+1;return a end
end
-- ---- the flight loop ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
function M.flight_new() return {level=0,target=0,idle=0,started=0} end
-- One step: the level follows the target (a kart in the air for START seconds or more, louder with the flight), swells in and dies away. Returns the level.
function M.flight_step(f,dt,k,enabled)
    local target=0
    if enabled and not k.grounded and (k.airtime or 0)>M.START then target=clamp((k.airtime or 0)*M.RISE,0,M.LOUD) end
    f.target=target
    f.level=f.level+(target-f.level)*(1-math.exp(-dt/(target>f.level and M.FADE_UP or M.FADE_DOWN)))
    if f.level>M.SILENT or target>0 then f.idle=0 else f.idle=f.idle+dt end
    return f.level
end
-- Should the loop run: while it is audible. (A loop that has died away is stopped: the next flight begins after START seconds anyway.)
function M.flight_keep(f) return f.level>M.SILENT end
-- ---- the rivals --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- Binds the cues of the other karts to the race's bus: the nearest M.RIVALS within M.RANGE of the first human kart are heard, with a distance gain and a pan, M.BUDGET cues in M.WINDOW seconds.
function M.new(session)
    local humans=session.mode=="coop" and 2 or 1
    local state={humans=humans,gate=M.gate_new(),times={},heard=0,held=0,far=0,clock=0}
    local function pan_of(listener,k) local l=listener_model.of(listener);return l and listener_model.pan(l,k.x,k.z) or 0 end
    -- distance of the kart `id` to the first human kart, and its rank among the rivals (1 = the nearest)
    local function placed(id)
        local me,k=session.karts[1],session.karts[id]
        if not (me and k) then return nil end
        local d=math.sqrt((k.x-me.x)^2+(k.z-me.z)^2)
        if d>=M.RANGE then return nil end
        local rank=1
        for j,o in ipairs(session.karts) do
            if j>humans and j~=id and (o.x-me.x)^2+(o.z-me.z)^2<d*d then rank=rank+1 end
        end
        return d,rank
    end
    local function allowed(now)
        local times=state.times
        for n=#times,1,-1 do if now-times[n]>=M.WINDOW then table.remove(times,n) end end
        if #times>=M.BUDGET then return false end
        times[#times+1]=now;return true
    end
    local function cue(id,sound,scale,gain,class)
        local d,rank=placed(id)
        if not d then state.far=state.far+1;return end
        if rank>M.RIVALS or not allowed(session.race.elapsed) then state.held=state.held+1;return end
        local k=session.karts[id]
        audio.play_world(sound,{owner=id,gain=clamp(gain*scale*(1-d/M.RANGE)^2,0,1),pan=pan_of(session.karts[1],k)})
        state.heard=state.heard+1
    end
    events.on(session.bus,"jump",function(d)
        local id=d.driver_id
        if type(id)~="number" or id<=humans then return end
        local k=session.karts[id]
        local gain=M.takeoff(state.gate,id,k and k.speed or 0,session.race.elapsed)
        if gain then cue(id,"jump",M.RIVAL_JUMP,gain) end
    end)
    events.on(session.bus,"land",function(d)
        local id=d.driver_id
        if type(id)~="number" or id<=humans then return end
        local class,gain=M.landing(state.gate,id,d.airtime,d.impact_speed,session.race.elapsed)
        if class then cue(id,"landing_"..class,M.RIVAL_LAND,gain) end
    end)
    return state
end
return M
