-- Opt-in engine lap-time fixture (racing.lap_probe=<profile>): drives the player with the shared AI
-- module at a skill profile on real Bullet ground/walls while the rest of the field is parked.
-- Never enabled in normal play. Prints per-lap times and route/Groove telemetry.
local events=require "game.core.audio.events"
local ai_driver=require "game.core.ai.driver"
local M={}
local PROFILES={
    novice={speed=1.0},
    normal={speed=1.2},
    amp={speed=1.2,routes={amp_cut=1}},
    backstage={speed=1.2,routes={backstage_cut=1}},
    main_fast={speed=1.7},
    sloppy_backstage={speed=1.7,routes={backstage_cut=1},steering=.9,look_ahead=3},
}
-- Track-independent profiles: `expert` takes every route of the track, `route:<id>` / `sloppy:<id>` one route.
local function resolve(name,track)
    if PROFILES[name] then return PROFILES[name] end
    local routes={}
    for _,r in ipairs(track.shortcuts or {}) do routes[r.id]=1 end
    if name=="expert" then return {speed=1.7,drift=true,routes=routes} end
    -- `pit:<laps>` (for example pit:010): the AI takes the pit lane as its pit line on every lap marked 1 (nothing else changes), see the Razorline pit lane docs.
    local pit_laps=name:match("^pit:([01]+)$")
    if pit_laps and track.pitlane then return {speed=1.2,pit=pit_laps} end
    local kind,id=name:match("^(%a+):(.+)$")
    if kind=="route" then return {speed=1.2,routes={[id]=1}} end
    if kind=="sloppy" then return {speed=1.7,routes={[id]=1},steering=.9,look_ahead=3} end
end
function M.profile(name,track) return resolve(name,track or {}) end
function M.new(session,name)
    local profile=resolve(name,session.track)
    assert(profile,"Unknown lap probe profile: "..tostring(name))
    local music_probe=require("game.core.build_info").dev_config("racing.music_probe","0")=="1"
    if music_probe then
        local copy={};for key,value in pairs(profile) do copy[key]=value end
        copy.routes={};for _,route in ipairs(session.track.shortcuts or {}) do copy.routes[route.id]=1 end
        copy.drift=true;profile=copy
    end
    local config={}
    for k,v in pairs(session.world.ai) do config[k]=v end
    for _,key in ipairs({"steering","look_ahead"}) do if profile[key] then config[key]=profile[key] end end
    config.personalities={profile,profile,profile,profile,profile}
    local p={name=name,config=config,laps={},last=0,counts={},routes={},time=0,music_probe=music_probe,pit=profile.pit,pit_used=0}
    local rewind_probe=require("game.core.build_info").dev_config("racing.rewind_probe","0")=="1"
    local full_grid=rewind_probe or music_probe and require("game.core.build_info").dev_config("racing.music_full_grid","0")=="1"
    if not full_grid then
        for i=2,#session.karts do
            session.race.drivers[i].finished=true
            session.karts[i].x,session.karts[i].z=3000+i*20,3000
        end
    else
        assert(#session.karts==12,"Full-grid music QA requires twelve racers")
        for _,driver in ipairs(session.race.drivers) do assert(not driver.finished) end
        print("MUSIC_FULL_GRID racers="..#session.karts)
    end
    session.track.laps=tonumber(require("game.core.build_info").dev_config("racing.lap_probe_laps","3"))
    for _,name in ipairs({"boost_pad","jump","land","drift_boost","boost_lane","hazard_hit","recovery","jump_landing","remix_activated","remix_ended"}) do
        p.counts[name]=0
        events.on(session.bus,name,function(data) if data.driver_id==1 then p.counts[name]=p.counts[name]+1 end end)
    end
    events.on(session.bus,"wall_contact",function(data)
        if os.getenv and false then end
        if data.driver_id==1 and (data.impact_speed or 0)>4 then
            local k=session.karts[1]
            print(string.format("LAP_PROBE_WALL route=%s impact=%.1f x=%.1f z=%.1f speed=%.1f contact=%s",tostring(session.routes[1].active and session.routes[1].active.id),data.impact_speed,k.x,k.z,k.speed,tostring(data.contact_id)))
        end
    end)
    -- Why was the racer recovered? The previous frame's position, stuck time and off-track timers tell the stuck rule from the watchdog.
    events.on(session.bus,"recovery",function(data)
        if data.driver_id==1 and p.prev then
            print(string.format("LAP_PROBE_RECOVERY t=%.1f x=%.1f z=%.1f speed=%.1f stuck=%.1f off=%.1f outside=%.1f surface=%s route=%s",
                session.race.elapsed,p.prev.x,p.prev.z,p.prev.speed,p.prev.stuck,p.prev.off,p.prev.outside,tostring(p.prev.surface),tostring(p.prev.route)))
        end
    end)
    events.on(session.bus,"special_route_enter",function(data) if data.driver_id==1 then print(string.format("LAP_PROBE_ROUTE_ENTER %s t=%.1f",data.route_id,session.race.elapsed)) end end)
    for _,name in ipairs({"special_route_complete","special_route_failed"}) do
        events.on(session.bus,name,function(data)
            if data.driver_id==1 then
                if name=="special_route_failed" then print(string.format("LAP_PROBE_ROUTE_FAIL %s reason=%s t=%.1f x=%s z=%s y=%s impact=%s contact=%s",data.route_id,tostring(data.reason),session.race.elapsed,tostring(data.x),tostring(data.z),tostring(data.y),tostring(data.impact),tostring(data.contact))) end
                local r=p.routes[data.route_id] or {}; r[name]=(r[name] or 0)+1; p.routes[data.route_id]=r
            end
        end)
    end
    session.race.phase="countdown"; session.race.countdown=3
    return p
end
function M.controls(p,session,dt)
    local k,d=session.karts[1],session.race.drivers[1]
    if session.race.phase=="racing" then p.time=p.time+dt end
    if p.pit and session.track.pitlane then
        local pit,ai=session.track.pitlane,session.ai[1]
        local ahead=(pit.ai_route.node-(d.node or 1))%#session.track.points
        -- The route is taken up once the kart is at its first point (the AI drops a route that starts more than half a lane width + 3 m away: entering one node early is a coin flip on 7.2 m against 7.0 m).
        local first=pit.ai_route.points[1]
        local close=(first.x-k.x)^2+(first.z-k.z)^2<=4.5^2
        if not ai.route and p.pit:sub(d.laps+1,d.laps+1)=="1" and ahead<=2 and close and p.pit_lap~=d.laps then
            ai.route,ai.route_entered,ai.route_validated,ai.route_since=pit.ai_route,true,true,session.clock.time
            p.pit_used,p.pit_lap=p.pit_used+1,d.laps
            print(string.format("LAP_PROBE_PIT_ENTER lap=%d t=%.1f",d.laps+1,session.race.elapsed))
        end
    end
    local controls=ai_driver.step(session.ai[1],k,session.track,session.karts,p.config,d.laps,session.clock.time)
    if p.music_probe then
        controls.boost=k.groove>=session.world.remix.cost and k.speed>12
            and math.abs(controls.steer)<.3 and not controls.drift and not session.ai[1].route
    end
    return controls
end
function M.check(p,session)
    if p.done then return end
    local k,off=session.karts[1],session.offtrack and session.offtrack[1] or {off=0,outside=0}
    p.prev={x=k.x,z=k.z,speed=k.speed,stuck=k.stuck,off=off.off,outside=off.outside,surface=k.surface,route=session.routes[1].active and session.routes[1].active.id}
    local d=session.race.drivers[1]
    if d.passed~=p.last_passed then           -- gate telemetry: where and how fast every checkpoint of the lap was credited
        p.last_passed=d.passed
        print(string.format("LAP_PROBE_GATE passed=%d t=%.1f node=%s x=%.0f z=%.0f y=%.1f speed=%.1f surface=%s",d.passed or -1,session.race.elapsed,tostring(d.node),k.x,k.z,k.y,k.speed,tostring(k.surface)))
    end
    if d.laps~=p.last then
        p.laps[#p.laps+1]=session.race.elapsed-(p.laps_total or 0)
        p.laps_total=session.race.elapsed; p.last=d.laps
        print(string.format("LAP_PROBE_LAP %d %.2f",d.laps,p.laps[#p.laps]))
    end
    if d.finished then
        p.done=true
        local flying,n=0,0
        for i=2,#p.laps do flying=flying+p.laps[i]; n=n+1 end
        local route=""
        for id,r in pairs(p.routes) do route=route..string.format(" %s=%d/%d",id,r.special_route_complete or 0,r.special_route_failed or 0) end
        print(string.format("LAP_PROBE_PASS profile=%s flying=%.2f laps=%d groove=%d boosts=%d jumps=%d drifts=%d lanes=%d hits=%d recov=%d landings=%d riff=%d routes:%s",
            p.name,n>0 and flying/n or p.laps[1],#p.laps,session.karts[1].groove,p.counts.boost_pad,p.counts.jump,p.counts.drift_boost,
             p.counts.boost_lane,p.counts.hazard_hit,p.counts.recovery,p.counts.jump_landing,session.scoring[1].total,route))
        if p.pit then print(string.format("LAP_PROBE_PIT profile=%s used=%d laps=%d recov=%d",p.name,p.pit_used,#p.laps,p.counts.recovery)) end
        if p.music_probe then print(string.format("MUSIC_GAMEPLAY amplify_start=%d amplify_end=%d",p.counts.remix_activated,p.counts.remix_ended)) end
        if require("game.core.build_info").dev_config("racing.music_probe","0")~="1" and require("game.core.build_info").dev_config("racing.rewind_probe","0")~="1" then sys.exit(0) end
    elseif p.time>((p.music_probe or require("game.core.build_info").dev_config("racing.rewind_probe","0")=="1") and math.max(840,session.track.laps*300) or 360) then
        print("LAP_PROBE_FAIL timeout",session.karts[1].x,session.karts[1].z); sys.exit(1)
    end
end
return M
