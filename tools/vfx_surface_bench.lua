-- Sprint 3 / AP-08: what the surface effects cost the CPU per frame for twelve karts, the committed state before AP-08 (BASE_REF) against the working tree. Pure Lua, no engine: the Lua 5.4 of the
-- test runner, NOT LuaJIT of the game, so the absolute numbers are an upper bound and only the ratio and the worst case mean something.
--   tyres.step   (game/core/racers/tyres.lua)           twelve karts: rolling on the road, beside the road (dust), six drifting
--   spray.sample (game/render/weather_spray.lua)        twelve karts on a wet road and on a snowy road, and on a dry road (nothing to do)
--   python3 tools/validation/run_lua.py tools/vfx_surface_bench.lua [BASE_REF] [FRAMES]
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local args=ARGS or {}
local base_ref=args[1] or "HEAD"
local FRAMES=tonumber(args[2]) or 6000
local DT=1/60
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end}
package.loaded["game.render.quality"]={current=function() return {rain=1,particles=1} end}
local function from_git(path)
    local pipe=assert(io.popen("git show "..base_ref..":"..path.." 2>/dev/null"))
    local source=pipe:read("a");pipe:close()
    assert(#source>500,"cannot read "..path.." of "..base_ref)
    return assert(load(source,"old:"..path))()
end
local old_tyres=from_git("game/core/racers/tyres.lua")
local old_spray=from_git("game/render/weather_spray.lua")
local new_tyres=require "game.core.racers.tyres"
local new_spray=require "game.render.weather_spray"
local events=require "game.core.audio.events"
local function karts_of(surface,drifting)
    local ks={}
    for i=1,12 do ks[i]={x=i*5,y=.28,z=0,yaw=0,vx=24*.1,vz=24*math.sqrt(.99),vy=0,speed=24,grounded=true,surface=surface,brake=0,drifting=i<=drifting,drift_tier=2,ride=.28} end
    return ks
end
local function median(f)
    local runs={}
    for r=1,5 do runs[r]=f() end
    table.sort(runs)
    return runs[3]
end
local function bench_tyres(module,surface,drifting)
    return median(function()
        local karts=karts_of(surface,drifting)
        local states={};for i=1,12 do states[i]=module.new() end
        local clock=os.clock()
        for _=1,FRAMES do
            for i=1,12 do
                local k=karts[i]
                k.z=k.z+k.vz*DT
                module.step(states[i],k,DT,1)
            end
        end
        return (os.clock()-clock)/FRAMES*1e6
    end)
end
local function bench_spray(module,tyre_module,wet,snow)
    return median(function()
        local karts=karts_of("road",0)
        local states={};for i=1,12 do states[i]=tyre_module.new() end
        local drivers={};for i=1,12 do drivers[i]={finished=false} end
        local w={enabled=true,seed=1,rain_intensity=wet>0 and .8 or 0,snow_intensity=snow>0 and .8 or 0,road_wetness=wet,snow_amount=snow,snow_packed=0,spray_intensity=math.max(wet,snow)}
        local session={karts=karts,weather=w,race={paused=false,drivers=drivers},humans={[1]={entrant_id=1}},bus=events.new(),puddle_state={},puddles={},tyres=states}
        local state=module.new()
        local clock,spent=0,0
        for _=1,FRAMES do
            clock=clock+DT
            for i=1,12 do local k=karts[i];k.z=k.z+k.vz*DT;tyre_module.step(states[i],k,DT,1) end      -- the tyre state the renderer reads (not part of the cost measured here)
            local t0=os.clock()
            module.sample(state,session,clock)
            spent=spent+os.clock()-t0
        end
        return spent/FRAMES*1e6
    end)
end
print(string.format("%-44s %10s %10s %8s","12 karts, per frame","before us","now us","ratio"))
for _,case in ipairs({{"tyres.step: rolling on the road",'road',0},{"tyres.step: beside the road (dust)",'offroad',0},{"tyres.step: six drifting",'road',6}}) do
    local o,n=bench_tyres(old_tyres,case[2],case[3]),bench_tyres(new_tyres,case[2],case[3])
    print(string.format("%-44s %10.2f %10.2f %7.2fx",case[1],o,n,n/o))
end
for _,case in ipairs({{"spray.sample: dry road",0,0},{"spray.sample: wet road, all twelve spraying",.9,0},{"spray.sample: snowy road, all twelve spraying",0,.8}}) do
    local o,n=bench_spray(old_spray,old_tyres,case[2],case[3]),bench_spray(new_spray,new_tyres,case[2],case[3])
    print(string.format("%-44s %10.2f %10.2f %7.2fx",case[1],o,n,n/o))
end
print(string.format("frame budget at 60 Hz: 16667 us; Lua 5.4 runner, %d frames per run, median of 5 runs; BASE_REF %s",FRAMES,base_ref))
-- AP-08 material: what the track material (game/core/track/material.lua) costs for twelve karts per frame, on a real track (Iron Chorus: elevated runs, a pit lane, no metal route)
do
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local material=require "game.core.track.material"
    local track=require(catalog.track("iron_chorus").runtime_module);query.prepare(track)
    local metal={}
    local karts={}
    for i=1,12 do
        local node=20+i*25
        local p=track.points[node]
        local lateral=({0,3,8.2,9.5,12})[i%5+1]
        karts[i]={x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,y=p.y or 0,grounded=true,track_node=node,track_lateral=lateral,surface=lateral>(p.width or track.width)/2 and "offroad" or "road"}
    end
    local cost=median(function()
        local clock=os.clock()
        for _=1,FRAMES do for i=1,12 do material.of(track,karts[i],nil,metal) end end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","material.of, twelve karts (Iron Chorus)","-",cost))
end
