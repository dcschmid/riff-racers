-- GPU weather volumes: the constants of rain and snow (game/render/wx_rain.vp, wx_snow.vp). The two meshes are static clouds of quads in the
-- race collection; every drop and flake is placed, moved and faded in the vertex program from these few vectors, around the camera of each view.
-- Nothing here allocates per frame (vectors are created once and rewritten in place) and nothing reads or changes the simulation:
-- the weather state, the karts and the clock are only read.
--   wx_cam  xyz camera position (the view's own), w time           wx_a   x intensity, y wind x, z wind z, w exposure (s)
--   wx_b    xyz camera velocity, w opacity gain                    wx_c   x volume height, y near fade start, z near fade end, w drop size / width
--   wx_tint rgb colour, w base opacity
local data=require "game.content.foundation.weather"
local quality=require "game.render.quality"
local spray=require "game.render.weather_spray"
local V=data.visual
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local RAIN={height=22,near0=1.4,near1=4.5,width=.034,exposure=.020,tint={.80,.88,1.0,.62},wind=1.6,wind_gain=3.2,lean=.55}
local SNOW={height=20,near0=1.0,near1=3.2,size=.075,exposure=.012,tint={.96,.98,1.0,.95},wind=.7,wind_gain=2.0,lean=.4}
local function kind_state(spec)
    return {on=false,level=0,cam=vmath.vector4(0,0,0,0),a=vmath.vector4(0,0,0,spec.exposure),b=vmath.vector4(0,0,0,1),
        c=vmath.vector4(spec.height,spec.near0,spec.near1,spec.width or spec.size),tint=vmath.vector4(spec.tint[1],spec.tint[2],spec.tint[3],spec.tint[4])}
end
-- The state is one shared table (all scripts share one Lua state): the render script samples and draws it, the race script feeds it events.
M.shared=nil
function M.new()
    M.shared=M.shared or {time=0,rain=kind_state(RAIN),snow=kind_state(SNOW),wind_x=0,wind_z=0,gust=1,spray=spray.new()}
    return M.shared
end
-- A kart threw a splash (a puddle, a snowbank): the vertex program of the splashes draws it from now on.
function M.splash(data,snow)
    local state=M.shared
    if not state then return end
    local strength=math.min(1,.25+.75*math.min(1,(data.speed or 0)/30)*math.min(1,(data.depth or .5)*1.4))
    spray.burst(state.spray,state.time,data.x,(data.y or 0)-.28,data.z,data.vx or 0,data.vz or 0,strength,snow)
    if M.log==nil then M.log=require("game.core.build_info").dev_config("racing.weather_log","")=="1" end
    if M.log then print(string.format("RIFF_SPLASH kart=%s x=%.1f z=%.1f speed=%.1f depth=%.2f strength=%.2f %s",tostring(data.driver_id),data.x,data.z,data.speed or 0,data.depth or 0,strength,snow and "snow" or "water")) end
end
-- A kart aquaplaned (core/weather/puddles.lua "hydroplane": too fast through deep water): one big burst where the water lifted it, at full strength.
function M.hydroplane(data)
    local state=M.shared
    if not state then return end
    spray.burst(state.spray,state.time,data.x,(data.y or 0)-.28,data.z,data.vx or 0,data.vz or 0,1,false)
    if M.log==nil then M.log=require("game.core.build_info").dev_config("racing.weather_log","")=="1" end
    if M.log then print(string.format("RIFF_HYDRO kart=%s x=%.1f z=%.1f speed=%.1f depth=%.2f hydro=%.2f",tostring(data.driver_id),data.x,data.z,data.speed or 0,data.depth or 0,data.hydro or 0)) end
end
-- What is drawn right now (the debug overlay): visible rain streaks and snowflakes (the share of each mesh that exists at the current intensity), karts with
-- spray, splashes alive, puddles that hold water and tyre-mark segments written. Reads only; plain numbers.
function M.stats(session)
    local state=M.shared
    local out={rain=0,snow=0,spray=0,splashes=0,puddles=0,puddles_full=0,marks=0}
    if not state then return out end
    out.rain=state.rain.on and math.floor(6144*state.rain.level) or 0
    out.snow=state.snow.on and math.floor(5120*state.snow.level) or 0
    for i=1,spray.KARTS do if state.spray.power[i]>.01 then out.spray=out.spray+1 end end
    for i=1,spray.EVENTS do if state.time-state.spray.ev_a[i].w<1.0 then out.splashes=out.splashes+1 end end
    for _,p in ipairs(session and session.puddles or {}) do out.puddles=out.puddles+1;if p.fill>.05 then out.puddles_full=out.puddles_full+1 end end
    local marks=package.loaded["game.render.weather_marks"]
    out.marks=marks and marks.shared and math.min(marks.shared.written,marks.SEGMENTS) or 0
    return out
end
-- A new race: no splash of the previous one is left.
function M.reset()
    if M.shared then spray.reset(M.shared.spray);M.shared.time=0 end
end
-- Constant buffers of one view (rain and snow are drawn with their own, small buffers).
function M.buffers()
    return {rain=render.constant_buffer(),snow=render.constant_buffer(),spray=render.constant_buffer(),burst=render.constant_buffer()}
end
-- How much of the precipitation the player sees: the quality tier thins it out, but it is never gone (a lower tier shows less, not nothing).
local function share()
    local q=quality.current()
    return clamp(math.max(.4,q.rain or 1),.4,1.3)
end
-- Once per frame: advance the animation clock (stops while the game is paused) and read what falls now.
function M.sample(state,session,dt)
    local w=session and session.weather
    local paused=session and session.race and session.race.paused
    if session and session.rewind_playback then state.time=session.clock.time%20000
    elseif not paused then state.time=(state.time+dt)%20000 end
    local rain,snow=state.rain,state.snow
    rain.level,snow.level=0,0
    if w and w.enabled then
        local seen=share()
        local shelter=1-(w.shelter or 0)
        rain.level=clamp(w.rain_intensity^.85*seen,0,1)*shelter
        snow.level=clamp(w.snow_intensity^.85*seen,0,1)*shelter
        local a=w.atmosphere
        if a then
            state.wind_x,state.wind_z,state.gust=a.wind_x,a.wind_z,1+a.wind_gust_intensity
            rain.a.y,rain.a.z=a.wind_x*a.wind_strength,a.wind_z*a.wind_strength
            snow.a.y,snow.a.z=rain.a.y,rain.a.z
        else
            local t=state.time
            local angle=(w.seed%628)/100+.45*math.sin(t*.043)
            local gust=1+.30*math.sin(t*.37)+.18*math.sin(t*.91+1.3)
            state.gust=gust
            local rain_speed=(RAIN.wind+RAIN.wind_gain*w.rain_intensity)*gust
            local snow_speed=(SNOW.wind+SNOW.wind_gain*w.snow_intensity)*gust
            state.wind_x,state.wind_z=math.cos(angle),math.sin(angle)
            rain.a.y,rain.a.z=state.wind_x*rain_speed,state.wind_z*rain_speed
            snow.a.y,snow.a.z=state.wind_x*snow_speed,state.wind_z*snow_speed
        end
    end
    rain.on,snow.on=rain.level>.004,snow.level>.004
    spray.sample(state.spray,session,state.time)
end
local function fill(state,s,buffer,spec,cam,vx,vy,vz)
    if not s.on then return end
    s.cam.x,s.cam.y,s.cam.z,s.cam.w=cam.x,cam.y,cam.z,state.time
    s.a.x=s.level
    s.b.x,s.b.y,s.b.z,s.b.w=vx*spec.lean,vy*spec.lean,vz*spec.lean,1
    buffer.wx_cam=s.cam;buffer.wx_a=s.a;buffer.wx_b=s.b;buffer.wx_c=s.c;buffer.wx_tint=s.tint
end
-- Per view: the camera and the kart it follows. `constants` is the view's constant buffer (cam_world is its camera), `buffers` its two buffers.
-- Returns what has to be drawn for this view: rain, snow, wheel spray, splashes.
function M.apply(state,buffers,constants,kart,session)
    local rain,snow=state.rain,state.snow
    local cam=constants.cam_world
    local sprayed,splashed=spray.apply(state.spray,buffers,cam,state.time,kart,session)
    if not (rain.on or snow.on) then return false,false,sprayed,splashed end
    local vx,vy,vz=0,0,0
    if kart then vx,vy,vz=kart.vx or 0,kart.vy or 0,kart.vz or 0 end
    fill(state,rain,buffers.rain,RAIN,cam,vx,vy,vz)
    fill(state,snow,buffers.snow,SNOW,cam,vx,vy,vz)
    return rain.on,snow.on,sprayed,splashed
end
return M
