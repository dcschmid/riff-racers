-- Weather audio, driven by the same weather state as the visuals and the grip: rain (a light and a heavy loop that crossfade, quieter and duller under a
-- roof), the tyres on a wet road (a hiss that follows speed and wetness), the swish of a kart in snow, a splash where a kart drives into a puddle (the
-- player's own full, the others by distance), and the wind (the ambience mixer's own wind layers, louder in a snowfall or a storm: see ambience.lua).
-- Every loop starts at zero and fades in over a second or two and fades out again before it stops, so the weather never switches on or off with a click.
-- Presentation only: it reads the weather and the karts and changes nothing in the simulation.
local audio=require "game.core.audio.service"
local events=require "game.core.audio.events"
local listener=require "game.core.audio.listener"
local lines=require "game.core.weather.lines"
local classes=require "game.core.audio.ground"
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
local function step(x,low,high) local t=clamp((x-low)/(high-low),0,1) return t*t*(3-2*t) end
-- Distance gain and pan of a sound at `position` for a listener (the same law as the ambience mixer's; not required from there, the mixer requires this module).
function M.spatial(player,position,radius) return listener.ambient(player,position,radius) end
local LOOPS={"rain_light","rain_heavy","tire","snow"}
local SOUND={rain_light="wx_rain_light",rain_heavy="wx_rain_heavy",tire="wx_tire_wet",snow="wx_snow_swish"}
local FADE={rain_light=1.6,rain_heavy=1.6,tire=.5,snow=.5}
function M.new(session)
    local state={loops={},splash_gain=.9,local_road={}}
    for _,id in ipairs(LOOPS) do state.loops[id]={gain=0,pitch=1} end
    state.bound=function(data)
        local w=session.weather
        if not (w and w.enabled) then return end
        local player=session.karts[1]
        local strength=clamp(.25+.75*math.min(1,(data.speed or 0)/30)*math.min(1,(data.depth or .5)*1.4),0,1)
        if data.driver_id==1 then
            audio.play_sfx("wx_splash",{gain=state.splash_gain*strength,pitch=.9+.25*(1-strength)})
        else
            local gain,pan=M.spatial(player,data,42)
            if gain>.03 then audio.play_world("wx_splash",{gain=state.splash_gain*strength*gain*.8,pan=pan,pitch=.95}) end
        end
    end
    events.on(session.bus,"puddle_splash",state.bound)
    events.on(session.bus,"hydroplane",function(data) state.bound({driver_id=data.driver_id,x=data.x,y=data.y,z=data.z,speed=30,depth=1}) end)      -- aquaplaning is a full-strength splash
    return state
end
-- How wet and how snowy the road is under the player's kart. The local numbers of its section and band (weather/lines.lua: the very numbers the grip, the puddles and the HUD words DRY/DAMP/WET/SNOW/PACKED/ICE
-- are computed from: a roofed section stays drier, the racing line dries before its side, a spot of ice counts as snow like it does for the grip); the global weather when there is no local surface
-- (switched off, a locked developer weather, a kart that is not on the track data yet).
local function road_under(session,w,k,scratch)
    local z=session.surface
    scratch.used=false
    if z and not w.lock and k.track_node then
        scratch.used=true
        local s=lines.state(z,session.track,k.track_node,k.track_distance or 0,k.track_lateral or 0,scratch)
        return s.wet,math.min(1,s.snow+s.ice*.9),s.ice
    end
    return w.road_wetness or 0,w.snow_amount or 0,0
end
-- S4-26 (GM-DRF-08): the frozen surface. Frostfire Run has three frost zones (grip zones of kind "frost": a frozen lake, a shelf, a glaze) that are ice in any weather, and weather ice (shaded spots on a cold track). The
-- asset that exists is the swish of the snow; on ice it is as loud as the full snow swish and higher in pitch (a hard surface has less to crush). ICE_LEVEL is the share of the full snow swish, ICE_PITCH the rise of its pitch at full ice.
-- Nothing here is heard yet (the pair of numbers is mine). MEASURED in the engine (2026-11-26, the frozen lake, the same lap with and without the roll): at .7 and at 1.0 the roll changes no octave band of the mix by more than the
-- 0.5 dB by which two laps of the same race differ: it is a quiet detail (-44 LUFS at .7, -41 at 1.0, against an engine loop of -29), not a cue. 1.0 is the level of the full snow swish; louder means the registry gain of wx_snow_swish
-- (0.3, S4-16), which the snow uses as well, or a loop of its own: a question for a listening round.
local ICE_LEVEL,ICE_PITCH=1.0,.3
-- 1 while the player's kart is inside a frost zone of the track: game/core/track/zones.lua keeps `zone_state[id][zone.id]` for every grip zone and every icy shortcut (there is an enter event, no leave event: the state is the source). Read only.
local function frost_of(session)
    local track,inside=session.track,session.zone_state and session.zone_state[1]
    if not track or not inside then return 0 end
    for _,zone in ipairs(track.grip_zones or {}) do if zone.kind=="frost" and inside[zone.id] then return 1 end end
    for _,route in ipairs(track.shortcuts or {}) do if route.ice and inside[route.ice.id] then return 1 end end          -- the ice floor of a shortcut (zones.ice)
    return 0
end
-- `ground` is the class the one ground emitter has committed for the kart (feedback.lua: road, metal or offroad); the wet and snow layers play on a road, never beside it.
local function target_of(session,state,ground,slide)
    local w=session.weather
    local out={rain_light=0,rain_heavy=0,tire=0,snow=0,tire_pitch=1,snow_pitch=1}
    local frost=frost_of(session)
    local enabled=w and w.enabled
    if not enabled and frost==0 then return out end             -- no weather and no ice: nothing of this module
    local k=session.karts[1]
    local speed=clamp((k.speed-3)/24,0,1)
    local on_road=(k.grounded and not classes.is_offroad(ground or k.surface)) and 1 or 0     -- the kerb is off the road like the floor: it has its own rolling sound, not its own weather
    -- a drift adds to the hiss and the swish by how hard the tyres slide (the level of slide.lua), not by the button; without the model (an old call, a probe) the button decides
    local drift=slide and slide.level or (k.drifting and 1 or 0)
    local wet,snow,ice=0,0,0
    if enabled then
        local roof=1-.65*(w.shelter or 0)                                  -- under a roof the rain is on the roof: quieter
        local rain=w.rain_intensity or 0
        out.rain_light=step(rain,.02,.30)*(1-step(rain,.45,.85))*.9*roof
        out.rain_heavy=step(rain,.30,.85)*roof
        wet,snow,ice=road_under(session,w,k,state.local_road)
    end
    state.wet,state.snow=wet,snow                                       -- what the layers follow now (the debug line AUDIO_GROUND prints them next to the global weather)
    local snowy=snow>.1
    out.tire=snowy and 0 or step(wet,.12,.7)*speed*on_road*(1+.35*drift)
    out.tire_pitch=.85+.45*speed
    out.snow=snowy and step(snow,.1,.6)*speed*on_road*(1+.4*drift) or 0
    -- the ice of a frost zone (or of a weather ice spot) is the same loop at a lower level and a higher pitch: the snow swish is never claimed where there is neither snow nor ice
    local frozen=math.max(frost,ice)
    state.frozen=frozen
    out.snow=math.max(out.snow,ICE_LEVEL*speed*on_road*frozen*(1+.4*drift))
    out.snow_pitch=1+ICE_PITCH*frozen
    return out
end
function M.step(state,session,dt,ground,slide)
    local target=target_of(session,state,ground,slide)
    state.snow_pitch=smooth(state.snow_pitch or 1,target.snow_pitch,dt,.4)       -- the pitch glides into and out of the ice: a step would click
    for _,id in ipairs(LOOPS) do
        local loop=state.loops[id]
        loop.gain=smooth(loop.gain,clamp(target[id],0,1.2),dt,FADE[id])
        if loop.gain>.01 then
            loop.handle=audio.start_loop(SOUND[id],loop) or loop.handle
            audio.set_loop_gain(loop.handle,loop.gain)
            if id=="tire" then audio.set_loop_pitch(loop.handle,target.tire_pitch) end
            if id=="snow" then audio.set_loop_pitch(loop.handle,state.snow_pitch) end
        elseif loop.handle then
            audio.stop_loop(loop.handle);loop.handle=nil
        end
    end
end
-- How much louder the wind layers get in this weather (0 in the dry); the ambience mixer applies it.
function M.wind(session)
    local w=session.weather
    if not (w and w.enabled) then return 0 end
    return clamp((w.snow_intensity or 0)*1.2+(w.rain_intensity or 0)*.55,0,1.4)
end
return M
