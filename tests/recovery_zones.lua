-- Recovery spots on all five tracks (Sprint 6 G03), with the game's own recovery and hazard code: every spot any of the 12 drivers can be put on is on the
-- road (never behind a barrier, where the crowd stands) and in no timed hazard at any moment of its cycle.
-- NOT covered: opponents. Recovery does not look for another kart on the spot, and drivers 7 to 12 share one spot.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local query=require 'game.core.track.query'
local manager=require 'game.core.race.manager'
local runtime=require 'game.main.runtime'
local events=require 'game.core.audio.events'
local gimmicks=require 'game.core.track.gimmicks'
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end

local function recovery_spots(track,s)
    local race=manager.new(track,12)
    local spots={}
    local function add(gate,kart,name)
        for id=1,12 do
            local d=race.drivers[id]
            d.last_gate,d.next_gate=gate,gate%#track.checkpoints+1
            local spot=manager.recovery_spawn(race,id,kart)
            check(query.surface(track,spot.x,spot.z,spot.y)=='road',track.id..': recovery spot off the road at '..name)
            spots[#spots+1]={p=spot,name=name..' driver '..id}
        end
    end
    for _,r in ipairs(track.respawns) do
        local gate=1
        for i,g in ipairs(track.checkpoints) do if g.node<=r.node then gate=i end end
        add(gate,query.spawn(track,r.node,0),'node '..r.node)
    end
    for _,r in ipairs(track.pitlane.respawns) do add(r.gate,{x=r.x,y=.28,z=r.z},'pit '..tostring(r.id)) end
    local hit
    events.on(s.bus,'hazard_hit',function(d) hit=d.hazard_id end)
    local k=s.karts[1]
    local function stand(p)
        k.x,k.z,k.y,k.yaw,k.vx,k.vz,k.speed,k.grounded=p.x,p.z,p.y,p.yaw,0,0,0,true
        for key in pairs(s.hazard_hits[1]) do s.hazard_hits[1][key]=nil end
        hit=nil;gimmicks.collide(s,1)
        return hit
    end
    local seen,bad={},nil
    for step=0,600 do
        s.clock.time=step*.1
        for _,spot in ipairs(spots) do local h=stand(spot.p);if h then bad=h..' hits '..spot.name end end
        -- control: the same call does report a kart that stands in a hazard
        for _,h in ipairs(track.timed_hazards) do
            local p=track.points[h.node]
            local lateral=h.kind=='swing' and h.lateral or h.side*((p.width or track.width)/2+(p.shoulder or track.shoulder)-.5)
            if stand(query.spawn(track,h.node,lateral)) then seen[h.id]=true end
        end
    end
    check(not bad,track.id..': '..tostring(bad))
    for _,h in ipairs(track.timed_hazards) do check(seen[h.id],track.id..': hazard control never hit '..h.id) end
end

for _,id in ipairs{'iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'} do
    local track=require('game.worlds.metal'..(id=='iron_chorus' and '' or '.'..id)..'.track')
    recovery_spots(track,runtime.new(world,track,harness.environment(track)))
end
print('RECOVERY ZONES PASS: '..checks..' checks on five tracks')
