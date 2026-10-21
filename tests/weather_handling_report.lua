-- Handling report: the same scripted manoeuvres through the real kart controller (game/core/kart/controller.lua, the arcade handling itself) on every
-- road surface the weather can make, with the multipliers the weather gives every kart (core/weather/gameplay.lua). What a surface does to a kart is
-- measured, not guessed: how far a kart needs to stop, how quickly it accelerates, how it holds a corner, how a slide builds and ends, how it recovers
-- from a knock, and whether a hard slalom ever spins it. Run: python3 tools/validation/run_lua.py tests/weather_handling_report.lua
local controller=require "game.core.kart.controller"
local gameplay=require "game.core.weather.gameplay"
local tuning=require "game.core.kart.tuning"
local M={}
local DT=1/60
local WORLD={grip_multiplier=1,speed_multiplier=1}
local ENV={ground=function() return 0,0 end,surface=function() return "road" end}
local function emit() end
local function road(o)
    return {road_wetness=o.wet or 0,snow_amount=o.snow or 0,rain_intensity=0,snow_intensity=0,snow_packed=o.packed or 0,
        wet_cap=0,snow_cap=0,cloud_amount=.8,gameplay=gameplay.new()}
end
-- name, road definition. Rain saturates at the state's cap; the snow rows are a road with .75 of snow on it.
M.SURFACES={
    {"dry",{}},
    {"wet road (0.85)",{wet=.85}},
    {"heavy rain road (1.0)",{wet=1}},
    {"loose snow (0.75)",{snow=.75}},
    {"packed snow (0.75)",{snow=.75,packed=1}},
    {"slush (0.75 / 0.65)",{snow=.75,wet=.65}},
    {"heavy snow (1.0)",{snow=1}},
}
local function fresh(o)
    local w=road(o)
    gameplay.update(w)
    local k=controller.new({x=0,z=0,yaw=0})
    return k,w.gameplay
end
local function step(k,g,input)
    k.grip_scale,k.yaw_scale=nil,nil                  -- the zones set these every tick; the weather multiplies them (race step order)
    gameplay.apply(k,g)
    local before=k.yaw
    controller.step(k,input,tuning,WORLD,ENV,DT,emit)
    local d=k.yaw-before
    k.turned=(k.turned or 0)+math.atan(math.sin(d),math.cos(d))      -- the heading change, not wrapped
end
local function slip(k)
    if k.speed<2 then return 0 end
    local heading=math.atan(k.vx,k.vz)
    local d=heading-k.yaw
    return math.abs(math.atan(math.sin(d),math.cos(d)))
end
-- A: full throttle from standstill: seconds to 15 / 20 / 24 m/s and the distance covered in 8 s.
function M.acceleration(o)
    local k,g=fresh(o)
    local t15,t20,t24
    for i=1,60*8 do
        step(k,g,{throttle=1,brake=0,steer=0,drift=false})
        local t=i*DT
        if not t15 and k.speed>=15 then t15=t end
        if not t20 and k.speed>=20 then t20=t end
        if not t24 and k.speed>=24 then t24=t end
    end
    return {t15=t15,t20=t20,t24=t24,distance=k.z,top=k.speed}
end
-- B: full brake from 25 m/s.
function M.braking(o)
    local k,g=fresh(o)
    k.vz,k.speed=25,25
    local distance,time=0,0
    for _=1,60*6 do
        local z=k.z
        step(k,g,{throttle=0,brake=1,steer=0,drift=false})
        distance=distance+(k.z-z);time=time+DT
        if k.speed<.5 then break end
    end
    return {distance=distance,time=time}
end
-- C: a held corner (steer 1 at 20 m/s, throttle to hold the speed): turn radius, slip angle and the speed that is left after 3 seconds.
function M.corner(o)
    local k,g=fresh(o)
    k.vz,k.speed=20,20
    local peak_slip,x0,z0=0,0,0
    for i=1,60*3 do
        step(k,g,{throttle=.8,brake=0,steer=1,drift=false})
        peak_slip=math.max(peak_slip,slip(k))
    end
    return {slip=peak_slip,speed=k.speed,heading=math.abs(k.turned or 0)}
end
-- C2: the turn radius with the steering at full lock at 15 / 20 / 25 m/s (speed held by the throttle): the metres of the circle the kart runs.
function M.radius(o)
    local out={}
    for _,speed in ipairs({15,20,25}) do
        local k,g=fresh(o)
        k.vz,k.speed=speed,speed
        local yaw_rate=0
        for i=1,60*3 do
            local forward=k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw)
            local error=speed-forward                           -- a cruise control: the speed is held, the circle is measured
            step(k,g,{throttle=math.max(0,math.min(1,error*.6)),brake=math.max(0,math.min(1,-error*.6)),steer=1,drift=false})
            if i==60*2 then k.turned=0 end
        end
        out[#out+1]=k.speed/math.max(k.turned,1e-6)          -- speed / (heading change over the last second)
    end
    return {r15=out[1],r20=out[2],r25=out[3]}
end
-- D: a drift (drift button, steer .7, 22 m/s for 1.5 s): how fast it turns, how sideways it runs, what it costs in speed, and how long the exit lasts.
function M.drift(o)
    local k,g=fresh(o)
    k.vz,k.speed=22,22
    local peak_slip=0
    k.turned=0
    for _=1,90 do
        step(k,g,{throttle=1,brake=0,steer=.7,drift=true})
        peak_slip=math.max(peak_slip,slip(k))
    end
    local turned=math.abs(k.turned)
    local speed=k.speed
    local exit_time=0
    for i=1,60*2 do
        step(k,g,{throttle=1,brake=0,steer=0,drift=false})
        if slip(k)>.12 then exit_time=i*DT end
    end
    return {slip=peak_slip,turned=turned,speed=speed,settle=exit_time}
end
-- E: a knock (3 m/s sideways at 20 m/s): the time the sideways speed takes to fall to a tenth.
function M.knock(o)
    local k,g=fresh(o)
    k.vz,k.speed=20,20
    k.vx=3
    local t
    for i=1,60*3 do
        step(k,g,{throttle=.8,brake=0,steer=0,drift=false})
        local sideways=math.abs(k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw))
        if not t and sideways<.3 then t=i*DT end
    end
    return {recover=t or 3}
end
-- F: a hard slalom (steer +-1 every 0.5 s at 22 m/s): the worst slip angle (a spin is beyond 1.15 rad) and the lateral distance covered.
function M.slalom(o)
    local k,g=fresh(o)
    k.vz,k.speed=22,22
    local worst,x_min,x_max=0,0,0
    for i=1,60*6 do
        local steer=(math.floor((i-1)/30)%2==0) and 1 or -1
        step(k,g,{throttle=.9,brake=0,steer=steer,drift=false})
        worst=math.max(worst,slip(k))
        x_min=math.min(x_min,k.x);x_max=math.max(x_max,k.x)
    end
    return {slip=worst,width=x_max-x_min}
end
function M.all(o)
    return {accel=M.acceleration(o),brake=M.braking(o),corner=M.corner(o),radius=M.radius(o),drift=M.drift(o),knock=M.knock(o),slalom=M.slalom(o),
        gameplay=(function() local k,g=fresh(o);return {grip=g.grip,slide=g.slide,brake=g.brake,traction=g.traction,steer=g.steer,severity=g.severity} end)()}
end
if ARGS and ARGS[1] then
    local dry=M.all({})
    print(string.format("%-24s | %5s %5s %5s | %6s %5s | %5s %5s %5s | %5s %5s %5s %5s | %5s | %5s %5s",
        "surface","t15","t20","t24","stop m","time","r15","r20","r25","drift","slip","speed","settle","knock","slal","width"))
    for _,s in ipairs(M.SURFACES) do
        local r=M.all(s[2])
        print(string.format("%-24s | %5.2f %5.2f %5.2f | %6.1f %5.2f | %5.1f %5.1f %5.1f | %5.2f %5.2f %5.1f %5.2f | %5.2f | %5.2f %5.1f",
            s[1],r.accel.t15 or 99,r.accel.t20 or 99,r.accel.t24 or 99,r.brake.distance,r.brake.time,r.radius.r15,r.radius.r20,r.radius.r25,r.drift.turned,r.drift.slip,r.drift.speed,r.drift.settle,r.knock.recover,r.slalom.slip,r.slalom.width))
    end
    print("(t15/t20/t24: seconds to that speed from standstill; stop: metres from 25 m/s; r15/r20/r25: turn radius in metres at full lock at that speed; drift: heading change in 1.5 s, peak slip, speed, seconds to run straight again after; knock: seconds for a 3 m/s knock to die away; slalom: worst slip, width)")
end
return M
