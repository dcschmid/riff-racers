-- Recovery spots on all five tracks (Sprint 6 G03), with the game's own recovery and hazard code: every spot any of the 12 drivers can be put on is on the
-- road (never behind a barrier, where the crowd stands) and in no timed hazard at any moment of its cycle. A spot another kart is on, or is about to
-- drive over, is left for a free one beside it (race/free_spot.lua), also never further ahead.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local query=require 'game.core.track.query'
local manager=require 'game.core.race.manager'
local free_spot=require 'game.core.race.free_spot'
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
    local function away() local field={} for i=1,12 do field[i]={x=9000+i*20,y=.28,z=9000,vx=0,vz=0} end return field end
    local function aside(a,b) return math.abs((a.x-b.x)*math.sin(b.yaw)+(a.z-b.z)*math.cos(b.yaw)) end     -- metres along the road between two spots
    -- drivers 7 to 11 share one usual spot: one after another they get `room` different ones, side by side
    local function crowd(gate,kart,name,room)
        local field,first=away(),nil
        for n=1,room do
            local id=6+n
            race.drivers[id].last_gate,race.drivers[id].next_gate=gate,gate%#track.checkpoints+1
            local spot=manager.recovery_spawn(race,id,kart,field)
            first=first or spot
            for other=7,id-1 do
                local o=field[other]
                check((spot.x-o.x)^2+(spot.z-o.z)^2>=free_spot.CLEAR^2,track.id..': drivers '..other..' and '..id..' share a spot at '..name)
            end
            check(query.surface(track,spot.x,spot.z,spot.y)=='road',track.id..': side spot off the road at '..name)
            check(aside(spot,first)<.01,track.id..': a side spot is further along than the usual one at '..name)
            field[id]={x=spot.x,y=spot.y,z=spot.z,vx=0,vz=0}
            spots[#spots+1]={p=spot,name=name..' crowded, driver '..id}
        end
    end
    local function taken(gate,kart,name)
        local d=race.drivers[1];d.last_gate,d.next_gate=gate,gate%#track.checkpoints+1
        local usual=manager.recovery_spawn(race,1,kart)
        local field=away()
        local function same(a) return math.abs(a.x-usual.x)<.01 and math.abs(a.z-usual.z)<.01 end
        check(same(manager.recovery_spawn(race,1,kart,field)),track.id..': a free spot must not move at '..name)
        -- 12 m behind at 30 m/s: it is on the spot within half a second
        local s,c=math.sin(usual.yaw),math.cos(usual.yaw)
        field[2]={x=usual.x-s*12,y=usual.y,z=usual.z-c*12,vx=s*30,vz=c*30}
        check(not same(manager.recovery_spawn(race,1,kart,field)),track.id..': a kart about to arrive is ignored at '..name)
        field[2]={x=usual.x,y=usual.y,z=usual.z,vx=0,vz=0}
        check(not same(manager.recovery_spawn(race,1,kart,field)),track.id..': a standing kart is ignored at '..name)
        race.drivers[2].finished=true
        check(same(manager.recovery_spawn(race,1,kart,field)),track.id..': a finished kart blocks nobody at '..name)
        race.drivers[2].finished=false
    end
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
        crowd(gate,query.spawn(track,r.node,0),'node '..r.node,5)
        taken(gate,query.spawn(track,r.node,0),'node '..r.node)
    end
    for _,r in ipairs(track.pitlane.respawns) do
        add(r.gate,{x=r.x,y=.28,z=r.z},'pit '..tostring(r.id))
        crowd(r.gate,{x=r.x,y=.28,z=r.z},'pit '..tostring(r.id),3)
    end
    local hit
    events.on(s.bus,'hazard_hit',function(d) hit=d.hazard_id end)
    local k=s.karts[1]
    -- a hot grate (I01-T10) is a surface: a recovery spot on a live one would start a kart without grip, so it counts like a hit
    local function stand(p)
        k.x,k.z,k.y,k.yaw,k.vx,k.vz,k.speed,k.grounded=p.x,p.z,p.y,p.yaw,0,0,0,true
        for key in pairs(s.hazard_hits[1]) do s.hazard_hits[1][key]=nil end
        hit=nil;gimmicks.collide(s,1)
        for _,h in ipairs(track.timed_hazards) do if h.kind=='grate' and gimmicks.on_grate(track,h,k,s.clock.time) then hit=h.id end end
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
            local spot=query.spawn(track,h.node,lateral)
            if h.kind=='sweep' then          -- a scaffold sweep (I01-T11): the kart stands under the truss where it stands out across the side lane (the wall side is its free gap)
                local _,_,dx,dz=gimmicks.sweep_state(h,(h.offset or 0)+h.period-h.retract-h.extended/2)
                local f,l=h.along+h.arm*.6*dx,h.lateral+h.arm*.6*dz
                spot={x=p.x+math.sin(p.yaw)*f+math.cos(p.yaw)*l,z=p.z+math.cos(p.yaw)*f-math.sin(p.yaw)*l,y=spot.y,yaw=spot.yaw}
            end
            if h.route then spot=h end          -- the wind of the Stormwalk Connector (T04-T06) stands on the deck of a shortcut, in its own frame
            if stand(spot) then seen[h.id]=true end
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
