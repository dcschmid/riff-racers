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
-- AP-09: what the contact sparks cost per frame: the event listeners when nothing sparks (twelve karts, contacts every frame), a burst (12 sparks), and the pool's advance with a full pool of 18 flying sparks.
do
    local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
    local function quat(a) return setmetatable({a=a},{__mul=function(x,y) return x end}) end
    vmath.quat_rotation_y=function(a) return quat(a) end;vmath.quat_rotation_x=function(a) return quat(a) end
    go=go or {};go.set_rotation=function() end;go.set_scale=function() end;go.set_position=function() end;go.set=function() end
    msg=msg or {url=function(_,id) return id end}
    factory=factory or {create=function() return "g" end}
    package.loaded["game.render.quality"]={current=function() return {sparks=1,particles=1,rain=1} end}
    local effects=require "game.core.feedback.effects"
    local hits=require "game.core.feedback.hits"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local track=require(catalog.track("iron_chorus").runtime_module);query.prepare(track)
    local karts={}
    for i=1,12 do local p=track.points[20+i*10];karts[i]={x=p.x,y=0,z=p.z,vx=20,vz=0,yaw=p.yaw,speed=20,grounded=true,surface="road",track_node=20+i*10,track_lateral=0,ride=.28} end
    local session={bus=events.new(),karts=karts,track=track,race={drivers={},elapsed=1},humans={[1]={entrant_id=1}},tyres={},mode="solo"}
    for i=1,12 do session.race.drivers[i]={finished=false} end
    local state=effects.new(18)
    effects.bind(state,session)
    -- listeners: twelve light touches per frame (below every threshold): the cost of the filter
    local light=median(function()
        local clock=os.clock()
        for _=1,FRAMES do for i=1,12 do events.emit(session.bus,"significant_collision",{driver_id=i,other_id=i%12+1,kind="kart",contact_id="k",impact_speed=3,severity=3}) end end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","sparks: 12 light-touch events (filtered)","-",light))
    local req={x=0,y=1,z=0,dx=0,dz=1,vx=0,vz=0,up=3,speed=7,intensity=1,count=12,color={1,.8,.4},kind="collision_wall",metal=false}
    local burst=median(function()
        local clock=os.clock()
        for _=1,FRAMES do effects.burst(state,req) end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","sparks: one burst of 12 sparks","-",burst))
    local adv=median(function()
        for _=1,FRAMES do effects.burst(state,req);effects.burst(state,req) end
        local clock=os.clock()
        for i=1,FRAMES do
            effects.advance(state,1/60)
            if i%12==0 then effects.burst(state,req) end            -- keeps the pool full of flying sparks
        end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","sparks: advance of a pool full of sparks","-",adv))
end
-- AP-10: what the take-off and touch-down puffs cost the CPU per frame: tyres.step with a puff pending in every step against none (the worst case: twelve karts, every frame), and the listener of a landing
-- that the gate refuses (the usual one) against one it accepts.
do
    local effects_events=require "game.core.audio.events"
    local tyres=new_tyres
    local jumps=require "game.core.feedback.jumps"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local track=require(catalog.track("razorline_riot").runtime_module);query.prepare(track)
    local function bench_step(puff)
        return median(function()
            local karts=karts_of("road",0)
            local states={};for i=1,12 do states[i]=tyres.new() end
            local clock=os.clock()
            for _=1,FRAMES do
                for i=1,12 do
                    local k=karts[i];k.z=k.z+k.vz*DT
                    if puff then tyres.puff(states[i],.8) end
                    tyres.step(states[i],k,DT,1,"asphalt")
                end
            end
            return (os.clock()-clock)/FRAMES*1e6
        end)
    end
    local base,with=bench_step(false),bench_step(true)
    print(string.format("%-44s %10.2f %10.2f %7.2fx","tyres.step: a puff in every step (12 karts)",base,with,with/base))
    local karts={}
    for i=1,12 do local p=track.points[20+i*10];karts[i]={x=p.x,y=0,z=p.z,vx=20,vz=0,yaw=p.yaw,speed=20,grounded=true,surface="road",track_node=20+i*10,track_lateral=0,ride=.28} end
    local session={bus=effects_events.new(),karts=karts,track=track,race={drivers={},elapsed=1},humans={[1]={entrant_id=1}},tyres={},mode="solo"}
    for i=1,12 do session.race.drivers[i]={finished=false};session.tyres[i]=tyres.new() end
    jumps.bind(session)
    local refused=median(function()
        local clock=os.clock()
        for _=1,FRAMES do for i=1,12 do effects_events.emit(session.bus,"land",{driver_id=i,airtime=.02,impact_speed=.5}) end end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","jumps: 12 bump landings per frame (refused)","-",refused))
    local accepted=median(function()
        local clock=os.clock()
        for n=1,FRAMES do session.race.elapsed=n*.5;effects_events.emit(session.bus,"land",{driver_id=1,airtime=1.2,impact_speed=10,ramp_id="x"}) end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","jumps: one accepted landing (gate + puff)","-",accepted))
end
-- AP-11: what the relevance rank costs the CPU per call: hits.relevance for twelve karts, and gate.accept with a rank against without (an accepted cue and a refused one).
do
    local gate=require "game.core.feedback.gate"
    local hits=require "game.core.feedback.hits"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local track=require(catalog.track("razorline_riot").runtime_module);query.prepare(track)
    local karts={}
    for i=1,12 do local p=track.points[20+i*4];karts[i]={x=p.x,y=0,z=p.z} end
    local session={karts=karts,humans={[1]={entrant_id=1}}}
    local rel=median(function()
        local clock=os.clock()
        for _=1,FRAMES do for i=1,12 do hits.relevance(session,karts[i],60) end end
        return (os.clock()-clock)/FRAMES*1e6
    end)
    print(string.format("%-44s %10s %10.2f","hits.relevance, twelve karts","-",rel))
    local function accept_cost(rank,refuse)
        return median(function()
            local g=gate.new{track="razorline_riot"}
            local clock=os.clock()
            for n=1,FRAMES do
                local now=refuse and 10 or n*2
                gate.accept(g,"landing",{driver_id=(n%12)+1,airtime=1,impact_speed=10},now,"road",rank)
            end
            return (os.clock()-clock)/FRAMES*1e6
        end)
    end
    for _,case in ipairs({{"gate.accept: accepted cue",false},{"gate.accept: refused cue (kind full)",true}}) do
        local plain,ranked=accept_cost(nil,case[2]),accept_cost(2,case[2])
        print(string.format("%-44s %10.2f %10.2f %7.2fx",case[1].." (no rank / rank 2)",plain,ranked,ranked/plain))
    end
end
-- AP-12: what the Iron Chorus arena atmosphere costs the CPU per frame: the swell's step (an edge check of the race state and one decay), the energy read of presentation.values with and without a swell,
-- and the frame that throws the confetti (once per human finish).
do
    local cheer=require "game.core.environment.cheer"
    local presentation=require "game.core.audio.presentation"
    local function session_of(id)
        local drivers={};for i=1,12 do drivers[i]={laps=1,finished=false} end
        return {track={id=id,laps=3},race={phase="racing",paused=false,go_serial=1,drivers=drivers},humans={[1]={entrant_id=1}},
            world={environment={section_energy={chorus=.82},solo_energy={chorus=.7}},music={bpm=148}},section="chorus",karts={{remix_time=0}},clock={time=10}}
    end
    for _,id in ipairs({"razorline_riot","iron_chorus"}) do
        local s=session_of(id)
        local st=cheer.new()
        cheer.step(st,s,1/60)
        local cost=median(function()
            local clock=os.clock()
            for _=1,FRAMES*4 do cheer.step(st,s,1/60) end
            return (os.clock()-clock)/(FRAMES*4)*1e6
        end)
        print(string.format("%-44s %10s %10.3f","cheer.step ("..id..")","-",cost))
    end
    local s=session_of("iron_chorus");s.cheer=.5
    local plain=session_of("razorline_riot")
    local read=median(function() local clock=os.clock();for _=1,FRAMES*4 do presentation.values(s) end return (os.clock()-clock)/(FRAMES*4)*1e6 end)
    local base=median(function() local clock=os.clock();for _=1,FRAMES*4 do presentation.values(plain) end return (os.clock()-clock)/(FRAMES*4)*1e6 end)
    print(string.format("%-44s %10.3f %10.3f %7.2fx","presentation.values (no swell / swell)",base,read,read/base))
end

-- AP-13: what Razorline Riot's press strikes and the route landing cost the CPU per frame: strikes.step (six press hazards, the cycle count of each, the relevance of a strike that happens, the gate), against a track
-- without the profile (nothing to do), and cheer.step with the route landing watch on Razorline Riot. The clock runs, so every cycle edge of the six presses really happens (about 1.5 per second): the
-- figure is the mean over many frames including the frames with a strike; `strike frame` is the cost of a frame that does find one (gate, rank, two requests, no drawing).
do
    local strikes=require "game.core.feedback.strikes"
    local cheer=require "game.core.environment.cheer"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local item=catalog.track("razorline_riot")
    local track=require(item.runtime_module);query.prepare(track)
    local function session_of(tr,x,z)
        local karts={};for i=1,12 do karts[i]={x=5000+i*30,y=0,z=5000,grounded=true} end
        karts[1].x,karts[1].z=x,z
        local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false} end
        return {track=tr,race={phase="racing",paused=false,drivers=drivers,go_serial=1},humans={[1]={entrant_id=1}},karts=karts,clock={time=0},routes={{}}}
    end
    local fx,fz=strikes.face(track,track.timed_hazards[1])
    local other={};for k,v in pairs(track) do other[k]=v end;other.id="cathedral_of_ash"
    local function bench(tr,x,z)
        return median(function()
            local s=session_of(tr,x,z)
            local st=strikes.new(s)
            local found=0
            local clock=os.clock()
            for i=1,FRAMES*4 do s.clock.time=i*DT;found=found+strikes.step(st,s,function() end) end
            return (os.clock()-clock)/(FRAMES*4)*1e6,found
        end)
    end
    print(string.format("%-44s %10s %10.3f","strikes.step (no profile: Cathedral)","-",bench(other,fx,fz)))
    print(string.format("%-44s %10s %10.3f","strikes.step (Razorline, human near)","-",bench(track,fx+10,fz)))
    print(string.format("%-44s %10s %10.3f","strikes.step (Razorline, human far)","-",bench(track,fx+400,fz)))
    local one=session_of(track,fx+10,fz);local st1=strikes.new(one)
    one.clock.time=2.4;strikes.step(st1,one,function() end)
    local clock=os.clock();local n=0
    for r=1,2000 do
        strikes.reset(st1);one.clock.time=2.4;strikes.step(st1,one,function() end)
        one.clock.time=2.9;n=n+strikes.step(st1,one,function() end)
    end
    print(string.format("%-44s %10s %10.3f","strike frame (gate, rank, two requests)","-",(os.clock()-clock)/2000*1e6/2))
    -- the route landing watch of the swell (a human on the ground: the common frame)
    local s=session_of(track,0,0);local c=cheer.new()
    cheer.step(c,s,DT)
    local cost=median(function()
        local clock=os.clock()
        for _=1,FRAMES*4 do cheer.step(c,s,DT) end
        return (os.clock()-clock)/(FRAMES*4)*1e6
    end)
    print(string.format("%-44s %10s %10.3f","cheer.step (Razorline, with route landing)","-",cost))
end

-- AP-14: what the Cathedral's extra ember sources (game/core/environment/depth.lua -> fx.lua `extras`) cost the CPU per evaluation of fx.step: the world's 34 flames, with and without the 15 motes, a kart
-- inside the range (the evaluation runs every 0.35 s, so per frame it is a 21st of the figure), and the one-time resolving of the sources and pools. Mocked Defold API (nothing is drawn).
do
    local objects=0
    vmath.vector3=vmath.vector3 or function(x,y,z) return {x=x,y=y,z=z} end
    vmath.vector4=vmath.vector4 or function(x,y,z,w) return {x=x,y=y,z=z,w=w} end
    vmath.quat_rotation_y=vmath.quat_rotation_y or function(a) return {a=a} end
    msg=msg or {url=function(_,id) return id end}
    factory={create=function() objects=objects+1;return {} end}
    particlefx={play=function() end,stop=function() end,set_constant=function() end}
    package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1} end}
    package.loaded["game.core.preferences.runtime"]={get=function() return false end}
    local fx=require "game.core.environment.fx"
    local depth=require "game.core.environment.depth"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local item=catalog.track("cathedral_of_ash")
    local track=require(item.runtime_module);query.prepare(track)
    local life={}
    for i=1,34 do local p=track.points[(i*11)%#track.points+1];life[#life+1]={asset="flame-nave",position={p.x+8,p.y or 0,p.z},scale=1} end
    local function bench(extras)
        return median(function()
            local state=fx.new(life,nil,nil,extras)
            local p=track.points[8]
            local session={karts={{x=p.x,y=0,z=p.z}}}
            local clock=os.clock()
            for _=1,FRAMES do fx.step(state,session,.35) end
            return (os.clock()-clock)/FRAMES*1e6
        end)
    end
    local extras=depth.motes(track)
    print(string.format("%-44s %10s %10.3f","fx.step per evaluation (34 flames)","-",bench({})))
    print(string.format("%-44s %10s %10.3f","fx.step per evaluation (34 flames + "..#extras.." motes)","-",bench(extras)))
    local clock=os.clock()
    for _=1,2000 do depth.motes(track);depth.accents(track) end
    print(string.format("%-44s %10s %10.3f","depth.motes + depth.accents (once per race)","-",(os.clock()-clock)/2000*1e6))
end
-- AP-15: what Thunderforge's steam puffs (game/core/environment/steam.lua -> fx.lua `extras` of kind `puff`, checked EVERY frame against the vent hazards' cycle) and its hammer sparks (game/core/feedback/strikes.lua
-- with the profile's `ids`, polled every frame against the track's seven timed hazards) cost the CPU per FRAME: the real life entries of the track, a kart beside the vents, the race clock running across
-- the vents' bursts. Mocked Defold API (nothing is drawn); the hammer part runs the real strikes module with a no-op emit.
do
    local objects=0
    vmath.vector3=vmath.vector3 or function(x,y,z) return {x=x,y=y,z=z} end
    vmath.vector4=vmath.vector4 or function(x,y,z,w) return {x=x,y=y,z=z,w=w} end
    vmath.quat_rotation_y=vmath.quat_rotation_y or function(a) return {a=a} end
    msg=msg or {url=function(_,id) return id end}
    factory={create=function() objects=objects+1;return {} end}
    particlefx={play=function() end,stop=function() end,set_constant=function() end}
    package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1} end}
    package.loaded["game.core.preferences.runtime"]={get=function() return false end}
    package.loaded["game.core.environment.fx"]=nil
    local fx=require "game.core.environment.fx"
    local steam=require "game.core.environment.steam"
    local strikes=require "game.core.feedback.strikes"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local data=require "game.content.foundation.vfx"
    local item=catalog.track("machine_reign")
    local track=require(item.runtime_module);query.prepare(track)
    local life=require "game.worlds.metal.machine_reign.life"
    local vent=track.points[118]
    local function bench_fx(extras)
        return median(function()
            local state=fx.new(life,nil,nil,extras)
            local session={track=track,clock={time=30},karts={{x=vent.x,y=0,z=vent.z}}}
            local clock=os.clock()
            for i=1,FRAMES do session.clock.time=30+i*DT;fx.step(state,session,DT) end
            return (os.clock()-clock)/FRAMES*1e6
        end)
    end
    local puffs=steam.puffs(track)
    print(string.format("%-44s %10s %10.3f","fx.step per frame (the track's life)","-",bench_fx({})))
    print(string.format("%-44s %10s %10.3f","fx.step per frame (+ "..#puffs.." steam puffs)","-",bench_fx(puffs)))
    local function bench_strikes(profile)
        local saved=data.tracks.machine_reign.atmosphere
        if not profile then data.tracks.machine_reign.atmosphere=nil end
        local result=median(function()
            local state=strikes.new({track=track})
            local session={track=track,clock={time=50},karts={{x=0,z=0}},humans={},race={},mode="solo"}
            local clock=os.clock()
            for i=1,FRAMES do session.clock.time=50+i*DT;strikes.step(state,session,function() end) end
            return (os.clock()-clock)/FRAMES*1e6
        end)
        data.tracks.machine_reign.atmosphere=saved
        return result
    end
    print(string.format("%-44s %10s %10.3f","strikes.step per frame (no profile)","-",bench_strikes(false)))
    print(string.format("%-44s %10s %10.3f","strikes.step per frame (the hammers' ids)","-",bench_strikes(true)))
    local clock=os.clock()
    for _=1,2000 do steam.puffs(track) end
    print(string.format("%-44s %10s %10.3f","steam.puffs (once per race)","-",(os.clock()-clock)/2000*1e6))
end

-- AP-16: what Frostfire Run's four vent puffs (game/core/environment/steam.lua parts `steam` and `ash` -> fx.lua `extras` of kind `puff`, checked EVERY frame against the vent hazards' cycle) and the chips of its two
-- falling shelves of ice (game/core/feedback/strikes.lua with `ids` and `debris`) cost the CPU per FRAME: the real life entries of the track (22 flames, 20 sparks, 20 plumes ...), a kart beside the steam vents, the
-- race clock running across their bursts. Mocked Defold API (nothing is drawn).
do
    local objects=0
    package.loaded["game.core.environment.fx"]=nil
    factory={create=function() objects=objects+1;return {} end}
    particlefx={play=function() end,stop=function() end,set_constant=function() end}
    package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1} end}
    package.loaded["game.core.preferences.runtime"]={get=function() return false end}
    local fx=require "game.core.environment.fx"
    local steam=require "game.core.environment.steam"
    local strikes=require "game.core.feedback.strikes"
    local catalog=require "game.content.catalog"
    local query=require "game.core.track.query"
    local data=require "game.content.foundation.vfx"
    local item=catalog.track("frostfire_run")
    local track=require(item.runtime_module);query.prepare(track)
    local life=require "game.worlds.metal.frostfire_run.life"
    local vent=track.points[206]
    local function bench_fx(extras)
        return median(function()
            local state=fx.new(life,nil,nil,extras)
            local session={track=track,clock={time=30},karts={{x=vent.x,y=0,z=vent.z}}}
            local clock=os.clock()
            for i=1,FRAMES do session.clock.time=30+i*DT;fx.step(state,session,DT) end
            return (os.clock()-clock)/FRAMES*1e6
        end)
    end
    local puffs=steam.puffs(track)
    print(string.format("%-44s %10s %10.3f","fx.step per frame (the track's life)","-",bench_fx({})))
    print(string.format("%-44s %10s %10.3f","fx.step per frame (+ "..#puffs.." vent puffs)","-",bench_fx(puffs)))
    local function bench_strikes(profile)
        local saved=data.tracks.frostfire_run.atmosphere
        if not profile then data.tracks.frostfire_run.atmosphere=nil end
        local result=median(function()
            local state=strikes.new({track=track})
            local session={track=track,clock={time=50},karts={{x=0,z=0}},humans={},race={},mode="solo"}
            local clock=os.clock()
            for i=1,FRAMES do session.clock.time=50+i*DT;strikes.step(state,session,function() end) end
            return (os.clock()-clock)/FRAMES*1e6
        end)
        data.tracks.frostfire_run.atmosphere=saved
        return result
    end
    print(string.format("%-44s %10s %10.3f","strikes.step per frame (no profile)","-",bench_strikes(false)))
    print(string.format("%-44s %10s %10.3f","strikes.step per frame (the ice falls' ids)","-",bench_strikes(true)))
    local clock=os.clock()
    for _=1,2000 do steam.puffs(track) end
    print(string.format("%-44s %10s %10.3f","steam.puffs (once per race)","-",(os.clock()-clock)/2000*1e6))
end

-- AP-17: what the crowd's group reactions (game/core/environment/crowd.lua, applied by life.lua) cost the CPU: `crowd.step` per frame with no event (twelve karts, one human), per frame while an event goes on, the cost
-- of an event that reaches a tribune (`trigger`), and `crowd.boost` per block and frame (what life.lua calls for every crowd block). The real blocks of the Cathedral (19, the most) and of Iron Chorus (11, one tribune).
-- Mocked Defold API (nothing is drawn).
do
    package.loaded["game.core.preferences.runtime"]={get=function() return false end}
    local crowd=require "game.core.environment.crowd"
    local life=require "game.core.environment.life"
    local catalog=require "game.content.catalog"
    local data=require "game.content.foundation.vfx"
    local WORLD={cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",iron_chorus="game.worlds.metal.life"}
    for _,id in ipairs({"cathedral_of_ash","iron_chorus"}) do
        local items={}
        for _,e in ipairs(require(WORLD[id])) do if life.class(e.asset)=="crowd" then items[#items+1]={class="crowd",config=e,hidden=false} end end
        local track=require(catalog.track(id).runtime_module)
        local p=data.tracks[id].atmosphere.crowd
        local b=items[1].config.position
        local drivers={}
        for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
        local karts={}
        for i=1,12 do karts[i]={x=b[1]+i*6,z=b[3]+20,y=0,grounded=true} end
        local session={track=track,race={phase="racing",elapsed=30,paused=false,drivers=drivers},humans={{entrant_id=1}},karts=karts}
        local state=crowd.new(items)
        crowd.step(state,session,DT,0)
        local function step_cost(label,prepare)
            return median(function()
                local st=crowd.new(items);crowd.step(st,session,DT,0)
                if prepare then prepare(st) end
                local clock=os.clock()
                for i=1,FRAMES do crowd.step(st,session,DT,i*DT) end
                return (os.clock()-clock)/FRAMES*1e6
            end)
        end
        print(string.format("%-44s %10s %10.3f","crowd.step per frame, no event ("..#items.." blocks, "..id..")","-",step_cost()))
        print(string.format("%-44s %10s %10.3f","crowd.step per frame, a reaction going on","-",step_cost(nil,function(st) crowd.trigger(st,p,"finish",karts[1].x,karts[1].z,0,karts[1]) end)))
        local trig=median(function()
            local clock=os.clock()
            for i=1,2000 do local st=crowd.new(items);crowd.step(st,session,DT,0);crowd.trigger(st,p,"finish",karts[1].x,karts[1].z,5,karts[1]) end
            return (os.clock()-clock)/2000*1e6
        end)
        print(string.format("%-44s %10s %10.3f","crowd.new + one event that reaches a tribune","-",trig))
        local st=crowd.new(items);crowd.step(st,session,DT,0);crowd.trigger(st,p,"finish",karts[1].x,karts[1].z,5,karts[1])
        local clock=os.clock()
        for i=1,200000 do crowd.boost(st,items[(i%#items)+1],5+(i%300)*.01) end
        print(string.format("%-44s %10s %10.3f","crowd.boost per block and frame","-",(os.clock()-clock)/200000*1e6))
    end
end

-- AP-18: what the arena's swell with its pass detection and the banners' extra sway cost the CPU (game/core/environment/cheer.lua, passes.lua, life.lua `flutter_sway`): `cheer.step` per frame (Cathedral's profile, twelve
-- karts, one human, no pass going on), the same while a swell runs, `cheer.flutter`, and a whole `life.step` of the REAL Cathedral life data (every entry, mocked Defold API, nothing is drawn) with the arena quiet and
-- during the swell: the difference is what the 35 banners' pivot sway adds per frame. Lua 5.4: an upper bound, not the game's LuaJIT.
do
    local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
    vmath.quat_rotation_y=function(a) return quat(0,a) end;vmath.quat_rotation_x=function(a) return quat(a,0) end;vmath.quat_rotation_z=function(a) return quat(0,a) end
    vmath.quat=function() return quat(0,0) end;vmath.vector=function(t) return t end
    msg={url=function(_,id) return id end,post=function() end}
    go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,get=function() return 0 end,set=function() end,set_position=function() end,set_rotation=function() end,
        set_scale=function() end,set_parent=function() end,animate=function() end,cancel_animations=function() end}
    factory={create=function(url,pos) return {url=url} end}
    particlefx={play=function() end,stop=function() end,set_constant=function() end}
    sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
    -- (life.lua already holds the first quality mock of this file: its `current` is replaced, not the table)
    package.loaded["game.render.quality"].current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1} end
    package.loaded["game.core.preferences.runtime"]={get=function() return false end}
    local cheer=require "game.core.environment.cheer"
    local life=require "game.core.environment.life"
    local catalog=require "game.content.catalog"
    local id="cathedral_of_ash"
    local track=require(catalog.track(id).runtime_module)
    local spawn=track.points[track.spawns[1].node]
    local function session()
        local drivers={};for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
        local karts={};for i=1,12 do karts[i]={x=spawn.x+i*8,z=spawn.z,y=0,remix_time=0,grounded=true} end
        karts[1].x,karts[1].z=spawn.x,spawn.z
        return {track=track,race={phase="racing",elapsed=30,paused=false,drivers=drivers,go_serial=nil},humans={{entrant_id=1}},karts=karts,clock={time=0},
            world={environment={section_energy={chorus=.5},solo_energy={}},music={bpm=148}},section="chorus"}
    end
    local function per_frame(f) return median(function() local c=os.clock();for i=1,FRAMES do f(i) end;return (os.clock()-c)/FRAMES*1e6 end) end
    local s=session();local st=cheer.new()
    print(string.format("%-44s %10s %10.3f","cheer.step per frame, quiet (Cathedral)","-",per_frame(function() cheer.step(st,s,DT) end)))
    local s2=session();local st2=cheer.new()
    s2.race.go_serial=1;cheer.step(st2,s2,DT)
    print(string.format("%-44s %10s %10.3f","cheer.step per frame, a swell going on","-",per_frame(function(i) st2.target=1;cheer.step(st2,s2,DT) end)))
    print(string.format("%-44s %10s %10.3f","cheer.flutter per frame, a swell going on","-",per_frame(function() cheer.flutter(s2) end)))
    local entries=require("game.worlds.metal.cathedral_of_ash.life")
    local banners=0;for _,e in ipairs(entries) do if life.banner(e.asset) then banners=banners+1 end end
    local function life_cost(swell,list)
        local state=life.new(list or entries,vmath.vector4(.3,.3,.4,1),nil,{})
        local ss=session()
        for i=1,30 do ss.clock.time=ss.clock.time+DT;life.step(state,ss,DT) end
        return per_frame(function(i)
            ss.clock.time=ss.clock.time+DT
            if swell then ss.cheer=.5;state.cheer.value=.5;state.cheer.target=.5;ss.race.go_serial=1 end
            life.step(state,ss,DT)
        end)
    end
    local quiet,loud=life_cost(false),life_cost(true)
    print(string.format("%-44s %10.3f %10.3f","life.step, all "..#entries.." entries, quiet / a swell ("..banners.." banners)",quiet,loud))
    -- the banners alone (their entries only): what the extra sway adds per banner and frame
    local only={};for _,e in ipairs(entries) do if life.banner(e.asset) then only[#only+1]=e end end
    local bq,bl=life_cost(false,only),life_cost(true,only)
    print(string.format("%-44s %10.3f %10.3f","life.step, the "..#only.." banners only, quiet / a swell",bq,bl))
    print(string.format("%-44s %10s %10.3f","the extra sway, per banner and frame","-",(bl-bq)/#only))
end
