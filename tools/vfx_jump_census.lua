-- Sprint 3 / AP-10: the jumps of a real race, without an engine (analytic harness, twelve AI karts): which ramps are used, how often, how long the karts fly, how hard they land and on what.
-- Every number comes from the game's own events (`jump` from game/main/runtime.lua, `land` from game/core/kart/controller.lua, `jump_landing` from game/core/track/landings.lua) and the kart state;
-- nothing is invented. The Bullet ground does not exist here (the harness clamps the karts to a corridor), so ramp take-offs come from the ramp trigger of runtime.lua, which is analytic, but a landing
-- that Bullet would turn into a bump is NOT seen: ground bumps (land events with a very short flight) are measured in the engine (tools/vfx_jump_capture.py), not here.
--   python3 tools/validation/run_lua.py tools/vfx_jump_census.lua [SECONDS] [TRACK,TRACK] [DIFFICULTY] [SEED]
-- Read-only: it listens and prints.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local events=require "game.core.audio.events"
local material=require "game.core.track.material"
local audio_contact=require "game.core.audio.contact"
local args=ARGS or {}
local SECONDS=tonumber(args[1]) or 200
local wanted={};for name in tostring(args[2] or "iron_chorus,razorline_riot,cathedral_of_ash,machine_reign,frostfire_run"):gmatch("[^,]+") do wanted[#wanted+1]=name end
local level,seed=args[3] or "headliner",tonumber(args[4]) or 731
local DT=1/60
local function q(a,f) table.sort(a) return a[math.max(1,math.min(#a,math.floor(#a*f+.5)))] or 0 end
local function fmt(a) if #a==0 then return "-" end return string.format("n=%d  min %.2f  median %.2f  p90 %.2f  max %.2f",#a,q(a,0),q(a,.5),q(a,.9),q(a,1)) end
print("AP-10 jump census: twelve AI karts, "..SECONDS.." s, difficulty "..level..", seed "..seed)
for _,id in ipairs(wanted) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed})
    manager.start(session.race)
    local metal=material.metal_set(world)
    local ramps={}
    for _,r in ipairs(track.ramps or {}) do ramps[r.id]={jumps=0,drivers={},air={},impact={},speed={},zone={},material={},takeoff_speed={}} end
    local ground={n=0,air={},impact={}}            -- a `land` that no ramp started: bumps of the ground
    local all_land,kinds=0,{}
    local zones={}
    local last_jump={}
    events.on(session.bus,"jump",function(d)
        local k=session.karts[d.driver_id]
        local r=ramps[d.ramp_id]
        if r then
            r.jumps=r.jumps+1;r.drivers[d.driver_id]=true
            r.takeoff_speed[#r.takeoff_speed+1]=k.speed
            local route=session.routes and session.routes[d.driver_id] and session.routes[d.driver_id].active and session.routes[d.driver_id].active.id
            local m=material.of(track,k,route,metal)
            r.material[m]=(r.material[m] or 0)+1
        else kinds.jump_without_ramp=(kinds.jump_without_ramp or 0)+1 end
        last_jump[d.driver_id]=session.race.elapsed
    end)
    events.on(session.bus,"land",function(d)
        all_land=all_land+1
        local r=d.ramp_id and ramps[d.ramp_id]
        if r then
            r.air[#r.air+1]=d.airtime or 0;r.impact[#r.impact+1]=d.impact_speed or 0
            local k=session.karts[d.driver_id];r.speed[#r.speed+1]=k.speed
        else
            ground.n=ground.n+1;ground.air[#ground.air+1]=d.airtime or 0;ground.impact[#ground.impact+1]=d.impact_speed or 0
        end
    end)
    events.on(session.bus,"jump_landing",function(d)
        local r=ramps[d.ramp_id]
        if r then r.zone[d.quality]=(r.zone[d.quality] or 0)+1 end
        zones[d.zone_id]=(zones[d.zone_id] or 0)+1
    end)
    local ticks=0
    while session.race.phase~="finished" and session.race.elapsed<SECONDS and ticks<(SECONDS+30)*60 do
        runtime.step(session,nil,DT,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        ticks=ticks+1
    end
    print(string.format("%s: %.0f s of racing, %d `land` events, %d without a ramp (ground), landing zones hit: %s",id,session.race.elapsed,all_land,ground.n,(function() local s={};for k,v in pairs(zones) do s[#s+1]=k.."="..v end;table.sort(s);return #s>0 and table.concat(s," ") or "none" end)()))
    for _,r in ipairs(track.ramps or {}) do
        local x=ramps[r.id]
        local mats={};for k,v in pairs(x.material) do mats[#mats+1]=k.."="..v end;table.sort(mats)
        local zs={};for k,v in pairs(x.zone) do zs[#zs+1]=k.."="..v end;table.sort(zs)
        local nd=0;for _ in pairs(x.drivers) do nd=nd+1 end
        print(string.format("   %-22s impulse %5.1f  jumps %3d by %2d karts  take-off %s  material %s  landing zone %s",r.id,r.impulse,x.jumps,nd,#x.takeoff_speed>0 and string.format("%.1f m/s median",q(x.takeoff_speed,.5)) or "-",table.concat(mats,","),#zs>0 and table.concat(zs,",") or "-"))
        if x.jumps>0 then
            print("      airtime s   "..fmt(x.air))
            print("      impact m/s  "..fmt(x.impact))
        end
    end
    if ground.n>0 then print("   ground bumps (land without ramp): airtime s "..fmt(ground.air).."   impact m/s "..fmt(ground.impact)) end
end
