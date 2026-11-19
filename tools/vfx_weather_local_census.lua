-- Sprint 3 / AP-08: how far the GLOBAL weather numbers (what the wheel spray and the dry check of the tyre smoke read) are from the LOCAL road under each kart (k.road_local: roof, racing line, side), in a real race (analytic harness, twelve AI karts).
--   python3 tools/validation/run_lua.py tools/vfx_weather_local_census.lua [SECONDS] [WEATHER_STATE] [TRACK,TRACK]       (a state a track does not allow falls back to cloudy: snow only on frostfire_run). Read-only.
local saved={}
for _,name in ipairs({"vmath","render","buffer","resource","go","hash"}) do saved[name]=_G[name] end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end}
local tier={rain=1,particles=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local spray=require "game.render.weather_spray"
local tyres=require "game.core.racers.tyres"
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 100
local state_name=args[2] or "heavy_rain"
local wanted={};for name in tostring(args[3] or "iron_chorus,cathedral_of_ash"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local DT=1/60
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731,weather={seed=1,race_seed=731,override={state=state_name}}})
    manager.start(session.race)
    local n,local_ticks,diff,g_on_l_off,l_on_g_off,roof_ticks,roof_spray_g,roof_spray_l,dry_mis=0,0,0,0,0,0,0,0,0
    local sum_g,sum_l,dry_g_l=0,0,0
    local ticks=0
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,DT,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        ticks=ticks+1
        local w=session.weather
        for i,k in ipairs(session.karts) do
            if k.grounded and k.surface=="road" and k.speed>8 then
                n=n+1
                local standing=session.puddle_state and session.puddle_state[i] and session.puddle_state[i].depth or 0
                local road=k.road_local or w
                if k.road_local then local_ticks=local_ticks+1 end
                local pg=spray.power(k,w,standing)
                local pl=spray.power(k,road,standing)
                sum_g,sum_l=sum_g+pg,sum_l+pl
                if math.abs(pg-pl)>.15 then diff=diff+1 end
                if pg>.2 and pl<.05 then g_on_l_off=g_on_l_off+1 end
                if pl>.2 and pg<.05 then l_on_g_off=l_on_g_off+1 end
                local roofed=session.surface and require("game.core.weather.lines").state(session.surface,session.track,k.track_node or 1,k.track_distance or 0,k.track_lateral or 0,{}).roof or 0
                if roofed>.5 then roof_ticks=roof_ticks+1;if pg>.2 then roof_spray_g=roof_spray_g+1 end;if pl>.2 then roof_spray_l=roof_spray_l+1 end end
                -- the dry check of the tyre smoke: global (what it reads now) against the local road
                local dg=(w.enabled and 1-math.max(math.min(1,w.road_wetness/.3),math.min(1,w.snow_amount/.1))) or 1
                local dl=1-math.max(math.min(1,(road.road_wetness or 0)/.3),math.min(1,(road.snow_amount or 0)/.1))
                if (dg>=.5)~=(dl>=.5) then dry_mis=dry_mis+1 end
            end
        end
    end
    print(string.format("== %s %s: %d road kart-ticks (>8 m/s) over %.0f s; wetness now %.2f snow %.2f",id,state_name,n,session.race.elapsed,session.weather.road_wetness,session.weather.snow_amount))
    print(string.format("   local state differs from the global one on %.1f%% of them; spray power mean global %.3f local %.3f; |diff|>.15 on %.1f%%",100*local_ticks/math.max(1,n),sum_g/math.max(1,n),sum_l/math.max(1,n),100*diff/math.max(1,n)))
    print(string.format("   spray with a locally dry road (global >.2, local <.05): %.1f%%; the reverse: %.1f%%; dry-check decision differs: %.1f%%",100*g_on_l_off/math.max(1,n),100*l_on_g_off/math.max(1,n),100*dry_mis/math.max(1,n)))
    print(string.format("   under a roof: %d kart-ticks, spray power > .2 with the global numbers on %d, with the local ones on %d",roof_ticks,roof_spray_g,roof_spray_l))
end
for name,value in pairs(saved) do _G[name]=value end
