-- Weather in the kart model: grip, slides, braking and traction follow the road surface, identically for everyone,
-- and a dry road is exactly the old handling. Pure Lua: `python3 tools/validation/run_lua.py tests/weather_gameplay.lua`.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local runtime=require "game.main.runtime"
local weather=require "game.core.weather.manager"
local gameplay=require "game.core.weather.gameplay"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local DT=1/60
local flat=fixtures.flat()
local HANDLING={speed_multiplier=1,grip_multiplier=1}
local function state(name)
    if not name then return weather.disabled().gameplay end
    local track=name:find("snow") and "frostfire_run" or "machine_reign"
    return weather.new(track,{seed=1,laps=5,override={state=name}}).gameplay
end
local function new_kart() return controller.new{x=0,z=0,y=.28,yaw=0} end
local function step(k,g,input)
    k.grip_scale,k.yaw_scale=nil,nil
    gameplay.apply(k,g)
    controller.step(k,input,tuning,HANDLING,flat,DT,function() end)
end
local function slip(k)         -- angle between the nose and the direction of travel
    local forward=k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw)
    local side=k.vx*math.cos(k.yaw)-k.vz*math.sin(k.yaw)
    return math.abs(math.atan2(side,math.max(.1,forward)))
end
-- Accelerate to `speed`, then drift through a right-hander; returns mean / peak slip, speed kept and the time to straighten up.
local function drift_run(name,speed,steer)
    local g=state(name)
    local k=new_kart()
    local go={throttle=1,brake=0,steer=0,drift=false,jump=false}
    for _=1,600 do
        go.throttle=k.speed<speed and 1 or .25
        step(k,g,go)
    end
    go.steer,go.drift,go.throttle=steer,true,.6
    local sum,peak,n=0,0,0
    for _=1,80 do
        step(k,g,go)
        local a=slip(k);sum=sum+a;peak=math.max(peak,a);n=n+1
    end
    local exit_speed,charge=k.speed,k.charge
    go.drift,go.steer,go.throttle=false,0,.6
    local recover=0
    for tick=1,240 do
        step(k,g,go)
        recover=tick
        if slip(k)<.05 then break end
    end
    return {mean=sum/n,peak=peak,speed=exit_speed,recover=recover*DT,charge=charge}
end

-- A dry road is exactly the old handling, with or without a weather object.
do
    local a,b=new_kart(),new_kart()
    local dry=weather.new("machine_reign",{seed=3,laps=5,scenario="stable_clear"}).gameplay
    local go={throttle=1,brake=0,steer=0,drift=false,jump=false}
    for tick=1,1500 do
        go.steer=math.sin(tick*.02)*.8;go.drift=tick%400>250;go.brake=tick%500>470 and 1 or 0
        a.grip_scale,a.yaw_scale=nil,nil
        controller.step(a,go,tuning,HANDLING,flat,DT,function() end)
        step(b,dry,go)
        check(a.x==b.x and a.z==b.z and a.speed==b.speed and a.yaw==b.yaw and a.charge==b.charge,"a dry weather object changes nothing, bit for bit (tick "..tick..")")
    end
    -- a whole 12-kart race, with and without a (dry) weather option
    local function race(options)
        local track=fixtures.loop{laps=2}
        local session=runtime.new(world,track,fixtures.flat(),options)
        session.race.phase="racing"
        for _=1,1800 do runtime.step(session,nil,DT,true) end
        return session
    end
    local plain=race({difficulty="headliner",seed=99})
    local dry_weather=race({difficulty="headliner",seed=99,weather={scenario="stable_clear",seed=5}})
    for i,k in ipairs(plain.karts) do
        local o=dry_weather.karts[i]
        check(k.x==o.x and k.z==o.z and k.speed==o.speed and k.yaw==o.yaw,"a clear-sky race is the old race for driver "..i)
    end
end

-- Wet and snowy roads: more slide, longer drift exit, longer braking; never a slower top speed, never a dead steering wheel.
do
    local dry=drift_run(nil,22,.6)
    local rain=drift_run("heavy_rain",22,.6)
    local light=drift_run("light_rain",22,.6)
    local snow=drift_run("heavy_snow",22,.6)
    check(rain.mean>dry.mean*1.12,"heavy rain slides more than dry ("..rain.mean.." vs "..dry.mean..")")
    check(snow.mean>rain.mean*1.04,"snow drifts harder than rain ("..snow.mean.." vs "..rain.mean..")")
    check(light.mean>dry.mean and light.mean<rain.mean,"light rain is in between")
    check(rain.peak<1.0 and snow.peak<1.1,"the drift stays controllable (peak slip "..snow.peak.." rad)")
    check(rain.recover>dry.recover and snow.recover>=rain.recover,"the exit of a drift takes longer when it is slippery ("..dry.recover.." / "..rain.recover.." / "..snow.recover..")")
    check(rain.speed>dry.speed*.9 and snow.speed>dry.speed*.85,"a slide does not stop the kart")
    check(rain.charge>0 and dry.charge>0,"drifting still charges")

    local function braking(name)
        local g=state(name)
        local k=new_kart();local go={throttle=1,brake=0,steer=0,drift=false,jump=false}
        for _=1,900 do step(k,g,go) end
        local top=k.speed
        local start=k.z
        go.throttle,go.brake=0,1
        while k.speed>5 do step(k,g,go) end
        return k.z-start,top
    end
    local d_dry,top_dry=braking(nil)
    local d_light=braking("light_rain")
    local d_rain,top_rain=braking("heavy_rain")
    local d_snow,top_snow=braking("heavy_snow")
    check(d_light>d_dry and d_light<d_rain and d_rain>d_dry*1.05 and d_snow>d_rain,"braking distances grow with the slipperiness ("..d_dry.." / "..d_light.." / "..d_rain.." / "..d_snow..")")
    check(d_snow<d_dry*1.35,"... but only by a share, not by half")
    check(math.abs(top_rain-top_dry)<.01 and math.abs(top_snow-top_dry)<.01,"weather never lowers the top speed")

    local function launch(name)
        local g=state(name)
        local k=new_kart();local go={throttle=1,brake=0,steer=0,drift=false,jump=false}
        local ticks=0
        while k.speed<20 and ticks<2000 do step(k,g,go);ticks=ticks+1 end
        return ticks*DT
    end
    local t_dry,t_rain,t_snow=launch(nil),launch("heavy_rain"),launch("heavy_snow")
    check(t_rain>=t_dry and t_snow>t_rain and t_snow<t_dry*1.2,"traction costs a little acceleration ("..t_dry.." / "..t_rain.." / "..t_snow..")")

    local function yaw_rate(name)
        local g=state(name)
        local k=new_kart();local go={throttle=1,brake=0,steer=0,drift=false,jump=false}
        for _=1,500 do step(k,g,go) end
        go.steer=.5
        local start=k.yaw
        for _=1,30 do step(k,g,go) end
        return math.abs(k.yaw-start)
    end
    check(yaw_rate("heavy_snow")>yaw_rate(nil)*.9,"the steering still turns the kart in snow")
end

-- Fairness: every kart of a race gets the same multipliers, and the player is not special.
do
    local track=fixtures.loop{laps=2,id="machine_reign"}
    local session=runtime.new(world,track,fixtures.flat(),{difficulty="legendary_set",seed=7,weather={override={state="heavy_rain"}}})
    session.race.phase="racing"
    for _=1,120 do runtime.step(session,nil,DT,true) end
    local reference=session.karts[1]
    check(reference.grip_scale and reference.grip_scale<.9 and reference.brake_scale<1 and reference.slide_scale<1,"the weather reaches the karts")
    for i,k in ipairs(session.karts) do
        check(k.grip_scale==reference.grip_scale and k.slide_scale==reference.slide_scale and k.exit_scale==reference.exit_scale
            and k.brake_scale==reference.brake_scale and k.traction_scale==reference.traction_scale and k.yaw_scale==reference.yaw_scale,
            "kart "..i.." has the same weather multipliers as kart 1")
    end
    local files={"game/core/weather/gameplay.lua","game/core/ai/speed.lua","game/core/ai/driver.lua","game/core/ai/quality.lua","game/core/ai/traffic.lua","game/core/ai/mistakes.lua"}
    for _,name in ipairs(files) do
        local file=assert(io.open(name,"r"));local text=file:read("a");file:close()
        for _,banned in ipairs({"rain_grip_bonus","snow_grip_bonus","perfect_traction","weather_immunity","grip_bonus"}) do
            check(not text:find(banned,1,true),name.." has no "..banned)
        end
    end
    local g=session.weather.gameplay
    check(session.weather.enabled and session.weather.scenario=="forced" and not g.dry,"the session carries one shared weather")
end
print('WEATHER GAMEPLAY PASS: '..checks..' dry-identity, drift, braking, traction and fairness assertions')
