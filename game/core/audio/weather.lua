-- Weather audio, driven by the same weather state as the visuals and the grip: rain (a light and a heavy loop that crossfade, quieter and duller under a
-- roof), the tyres on a wet road (a hiss that follows speed and wetness), the swish of a kart in snow, a splash where a kart drives into a puddle (the
-- player's own full, the others by distance), and the wind (the ambience mixer's own wind layers, louder in a snowfall or a storm: see ambience.lua).
-- Every loop starts at zero and fades in over a second or two and fades out again before it stops, so the weather never switches on or off with a click.
-- Presentation only: it reads the weather and the karts and changes nothing in the simulation.
local audio=require "game.core.audio.service"
local events=require "game.core.audio.events"
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
local function step(x,low,high) local t=clamp((x-low)/(high-low),0,1) return t*t*(3-2*t) end
-- Distance gain and pan of a sound at `position` for a listener (the same law as the ambience mixer's; not required from there, the mixer requires this module).
function M.spatial(player,position,radius)
    local dx,dz=position.x-player.x,position.z-player.z
    local d=math.sqrt(dx*dx+dz*dz)
    return (1-math.min(1,d/radius))^2,(dx*math.cos(player.yaw)-dz*math.sin(player.yaw))/math.max(8,d)
end
local LOOPS={"rain_light","rain_heavy","tire","snow"}
local SOUND={rain_light="wx_rain_light",rain_heavy="wx_rain_heavy",tire="wx_tire_wet",snow="wx_snow_swish"}
local FADE={rain_light=1.6,rain_heavy=1.6,tire=.5,snow=.5}
function M.new(session)
    local state={loops={},splash_gain=.9}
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
local function target_of(session)
    local w=session.weather
    local out={rain_light=0,rain_heavy=0,tire=0,snow=0,tire_pitch=1}
    if not (w and w.enabled) then return out end
    local k=session.karts[1]
    local roof=1-.65*(w.shelter or 0)                                  -- under a roof the rain is on the roof: quieter
    local rain=w.rain_intensity or 0
    out.rain_light=step(rain,.02,.30)*(1-step(rain,.45,.85))*.9*roof
    out.rain_heavy=step(rain,.30,.85)*roof
    local speed=clamp((k.speed-3)/24,0,1)
    local on_road=(k.grounded and k.surface~="offroad") and 1 or 0
    local snowy=w.snow_amount>.1
    out.tire=snowy and 0 or step(w.road_wetness,.12,.7)*speed*on_road*(1+.35*(k.drifting and 1 or 0))
    out.tire_pitch=.85+.45*speed
    out.snow=snowy and step(w.snow_amount,.1,.6)*speed*on_road*(1+.4*(k.drifting and 1 or 0)) or 0
    return out
end
function M.step(state,session,dt)
    local target=target_of(session)
    for _,id in ipairs(LOOPS) do
        local loop=state.loops[id]
        loop.gain=smooth(loop.gain,clamp(target[id],0,1.2),dt,FADE[id])
        if loop.gain>.01 then
            loop.handle=audio.start_loop(SOUND[id],loop) or loop.handle
            audio.set_loop_gain(loop.handle,loop.gain)
            if id=="tire" then audio.set_loop_pitch(loop.handle,target.tire_pitch) end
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
