-- Registry-driven invariants for EVERY track: gates, grid, AI field races, route use and recovery,
-- lap-pace bands from foundation calibration. New tracks are covered by adding a registry entry.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local content=require 'game.content.catalog'
local overlay=require 'game.core.overlay'
local harness=require 'tests.lap_harness'
local runtime=require 'game.main.runtime'
local guard=require 'tests.step_guard'      -- no unannounced move in any step (G07)
local manager=require 'game.core.race.manager'
local query=require 'game.core.track.query'
local events=require 'game.core.audio.events'
local foundation=require 'game.content.foundation.tracks'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local PERSONALITY={speed=1.2}
-- Sharding for ./tools/validate (tools/validation/lua_suite.py runs one process per track): RIFF_TRACKS_ONLY=<track id> runs that track
-- only, RIFF_TRACKS_ONLY='cups' runs only the championship configuration checks at the end. Unset (the default) runs everything.
local shard=rawget(_G,'RIFF_TRACKS_ONLY')
-- RIFF_TRACKS_DEPTH='smoke' (what ./tools/validate sets unless --deep is given): the 12-kart AI field drives ONE lap instead of the track's
-- production length. The field race was 80 % of this module's run time (527 of 668 s on cathedral_of_ash); one lap still proves the whole
-- grid leaves, uses the road and the gates, finishes and needs few recoveries. 'deep' or unset: production length, as before.
local smoke=rawget(_G,'RIFF_TRACKS_DEPTH')=='smoke'
local selected={}
for _,entry in ipairs(content.tracks) do if shard==nil or shard==entry.id then selected[#selected+1]=entry end end

local function world_for(entry)
    return overlay.apply(content.world(entry.world_id).config,entry.overlay)
end
local function bots(world,personality)
    local c={}; for k,v in pairs(world.ai) do c[k]=v end
    c.personalities={personality,personality,personality,personality,personality}; return c
end
local function lap(world,track,personality,laps)
    local r=harness.run{world=world,track=track,ai=bots(world,personality),laps=laps or 2,max_time=260}
    assert(r.finished,track.id..': bot did not finish')
    return harness.flying(r),r
end

for _,entry in ipairs(selected) do
    local track,world=entry.runtime,world_for(entry)
    local id=entry.id
    query.prepare(track)
    local n=#track.points
    -- Gates: ascending, node 1 is the finish, every gate interval has a recovery point.
    check(track.checkpoints[1].node==1 and #track.checkpoints>=10,id..': a ten-gate course starting at the line')
    for i=2,#track.checkpoints do check(track.checkpoints[i].node>track.checkpoints[i-1].node,id..': gates ascend') end
    check(#track.spawns>=12 and track.max_grid_size==12,id..': twelve-slot grid')
    check(track.length>=900 and track.length<=2600,id..': lap length in the design range')
    -- Configurable grids: every difficulty grid size spawns on the road and apart from each other.
    for _,mode in ipairs({'warm_up','opening_act','headliner','encore','legendary_set'}) do
        local s=runtime.new(world,track,harness.environment(track),{difficulty=mode})
        local count=#s.karts
        for i=1,count do
            local node,_,distance=query.nearest(track,s.karts[i].x,s.karts[i].z)
            check(distance<=(track.points[node].width or track.width)/2,id..': '..mode..' slot '..i..' is on the road')
            for j=i+1,count do
                check(math.sqrt((s.karts[i].x-s.karts[j].x)^2+(s.karts[i].z-s.karts[j].z)^2)>2.6,id..': '..mode..' slots are apart')
            end
        end
    end
    -- AI field race: a full production Legendary grid/length (walls mimicked for every kart).
    local session=runtime.new(world,track,harness.environment(track),{difficulty='legendary_set',seed=7})
    -- The difficulty owns the race length (difficulty.track copies the track and sets laps), so shorten the session's own copy.
    if smoke then session.track.laps=1; session.race.track.laps=1 end
    manager.start(session.race)
    local recoveries=0
    events.on(session.bus,'recovery',function() recoveries=recoveries+1 end)
    local idle={throttle=0,brake=0,steer=0,drift=false,jump=false}
    for tick=1,session.track.laps*130*60 do
        runtime.step(session,idle,1/60,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
        if session.race.phase=='finished' then break end
    end
    local finished=0
    for _,d in ipairs(session.race.drivers) do if d.finished then finished=finished+1 end end
    check(finished==#session.karts,id..': the full AI field finishes ('..finished..'/'..#session.karts..')')
    check(recoveries<=#session.karts*session.track.laps/2,id..': the field needs few recoveries per lap ('..recoveries..')')
    -- Personalities: every legacy-style personality finishes and uses only routes of this track.
    local ids={}
    for _,r in ipairs(track.shortcuts or {}) do ids[#ids+1]=r.id end
    local every={}
    for _,rid in ipairs(ids) do every[rid]=1 end
    local clean,clean_run=lap(world,track,PERSONALITY)
    local expert=lap(world,track,{speed=1.7,drift=true,routes=every})
    check(clean_run.events.recovery==0,id..': a clean normal lap needs no recovery ('..clean_run.events.recovery..')')
    check(expert<clean,id..': the expert line is faster than the normal line')
    -- Alternate routes: taking each one counts every checkpoint and the lap still completes.
    for _,rid in ipairs(ids) do
        local only={}; only[rid]=1
        -- This calibration driver holds the middle of a route and reads no heat field on it (Frostfire Run's Lava Vent Bypass, Sprint 6 F05-T06): the fields stay cold for his lap. The race AI drives it with live fields: tests/frostfire_vents.lua.
        local cold={}
        for _,h in ipairs(track.timed_hazards or {}) do if h.route==rid and h.cue=='heat' then cold[h]=h.solid or false; h.solid=2 end end
        local t,run=lap(world,track,{speed=1.2,routes=only})
        for h,solid in pairs(cold) do h.solid=solid or nil end
        local done=(run.route_events[rid] or {}).special_route_complete or 0
        check(done>=1,id..': the AI completes route '..rid..' ('..done..')')
        check(run.finished,id..': a route lap still finishes with every checkpoint')
        -- Recovery on the route: mid-route recovery lands inside the validated gate interval, no credit.
        local route=nil; for _,r in ipairs(track.shortcuts) do if r.id==rid then route=r end end
        local s=runtime.new(world,track,harness.environment(track))
        manager.start(s.race); manager.step(s.race,3.1)
        local d,k=s.race.drivers[1],s.karts[1]
        d.next_gate=route.entry_gate; d.last_gate=route.entry_gate-1
        local mid=route.points[math.ceil(#route.points/2)]
        k.x,k.z,k.y=mid.x,mid.z,mid.y+.3
        s.routes[1].active=route; s.routes[1].time=0
        runtime.respawn(s,1)
        local node=query.nearest(track,k.x,k.z)
        local from=track.checkpoints[d.last_gate].node
        check(d.next_gate==route.entry_gate and s.routes[1].active==nil,id..': recovery on '..rid..' keeps gate state and ends the route')
        check((node-from)%n<(track.checkpoints[d.next_gate].node-from)%n,id..': recovery from '..rid..' stays inside its gate interval')
    end
    -- Pace bands (data: foundation calibration.lap_bands), when authored.
    local bands=(foundation[id] or {}).calibration and foundation[id].calibration.lap_bands
    if bands then
        local novice=lap(world,track,{speed=1.0})
        check(novice>=bands.novice[1] and novice<=bands.novice[2],string.format('%s: novice pace %.1fs outside %s',id,novice,table.concat(bands.novice,'-')))
        check(clean>=bands.normal[1] and clean<=bands.normal[2],string.format('%s: normal pace %.1fs outside %s',id,clean,table.concat(bands.normal,'-')))
        check(expert>=bands.expert[1] and expert<=bands.expert[2],string.format('%s: expert pace %.1fs outside %s',id,expert,table.concat(bands.expert,'-')))
        print(string.format('  %s pace: novice %.1f normal %.1f expert %.1f',id,novice,clean,expert))
    end
end
-- Championship configuration can reference every track of its world (data only; no championship mode yet).
local championship=require 'game.core.race.championship'
local cups=require 'game.content.foundation.championships'
for cid,cup in pairs((shard==nil or shard=='cups') and cups or {}) do
    local c=championship.new(cid)
    check(#cup.races==#content.for_world(cup.world_id),cid..': the cup lists every track of its world')
    for i,rid in ipairs(cup.races) do
        check(content.track(rid)~=nil,cid..': cup race '..rid..' is a registered track')
        check(championship.add(c,{race_id=cid..'_'..i,track_id=rid,standings={{entrant_id=1,driver_id='mika_blaze',status='finished',position=1,championship_points=25}}}),cid..': cup accepts '..rid)
    end
end
if #selected>0 then check(guard.steps>0,'the step guard watched the races') end
print(string.format('TRACKS PASS: %d registry-wide gate, grid, AI field, route, recovery and pace assertions over %d tracks; longest game step %.2f m in %d steps',checks,#selected,guard.worst,guard.steps))
return checks
