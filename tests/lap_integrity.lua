-- Lap integrity on all five tracks (Sprint 6 G03), with the game's own gate, recovery and hazard code:
--   every way round (road, each shortcut, pit lane; middle and both edges) credits every gate once, where the gate is;
--   a lap that misses any one gate, a backwards crossing and a straight cut never count;
--   a recovery stays in the validated gate interval, on the road, and does not move further ahead than it does today (FORWARD).
-- Where recovery spots lie: tests/recovery_zones.lua. NOT covered here: Bullet ground (./tools/defold cut-probe, pit-probe).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local query=require 'game.core.track.query'
local manager=require 'game.core.race.manager'
local tuning=require 'game.core.kart.tuning'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
-- Metres of lap a recovery may put a driver ahead of where it was pressed: measured 2026-12-07, rounded up. Raising one needs a reason.
local FORWARD={
    iron_chorus     ={road=6, pit=24,amp_cut=38,backstage_cut=20,backstage_step=5},     -- backstage_step: measured 4.9 m (Sprint 6 I01-T08)
    razorline_riot  ={road=23,pit=35,catwalk_cut=29,cutline_alley=31},     -- cutline_alley: measured 30.4 m (Sprint 6 R02-T05); catwalk_cut: measured 28.9 m (R02-T06, was 28 m): the deck joins the road
                                                                           -- 9 nodes later (about 170 m of route for 205 m of road), so a fall at the landing maps 0.9 m earlier in the lap
    cathedral_of_ash={road=8, pit=24,cloister_cut=26,broken_gallery=48},
    machine_reign   ={road=2, pit=29,broken_bridge=58,furnace_cut=2,maintenance_cut=6},
    frostfire_run   ={road=15,pit=24,high_road=14,hellfire_leap=14,glacier_cut=33,lava_vent_bypass=12},
}
local GATE_REACH=10      -- metres of lap between a gate's node and where a driver is credited (measured at most 8)

local function setup(track)
    local points,L=track.points,track.length
    local function lap_s(x,z,y) local n,a=query.nearest(track,x,z,y);return points[n].distance+points[n].length*a end
    local function delta(a,b) local d=(a-b)%L;if d>L/2 then d=d-L end;return d end
    local function road(out,from,to)
        for n=from,to do
            local p=points[n];local w=(p.width or track.width)/2+(p.shoulder or track.shoulder)-tuning.radius
            out[#out+1]={x=p.x,z=p.z,y=p.y or 0,s=p.distance,l=w,r=w}
        end
    end
    local function route(out,r)
        local total,cum=0,{0}
        for i=2,#r.points do total=total+math.sqrt((r.points[i].x-r.points[i-1].x)^2+(r.points[i].z-r.points[i-1].z)^2);cum[i]=total end
        local a,b=r.points[1],r.points[#r.points]
        local from=lap_s(a.x,a.z,a.y);local span=(lap_s(b.x,b.z,b.y)-from)%L
        -- a route point counts as that share of the road stretch it replaces (the ranking does the same, routes.distance)
        for i,p in ipairs(r.points) do local w=r.width/2-tuning.radius;out[#out+1]={x=p.x,z=p.z,y=p.y or 0,s=(from+span*cum[i]/total)%L,l=w,r=w} end
    end
    local ways={{name='road',build=function(o) road(o,1,#points) end}}
    for _,r in ipairs(track.shortcuts) do
        ways[#ways+1]={name=r.id,build=function(o) road(o,1,r.node);route(o,r);road(o,r.exit_node,#points) end}
    end
    ways[#ways+1]={name='pit',build=function(o)
        road(o,track.pitlane.exit_node,track.pitlane.entry_node)
        for _,p in ipairs(track.pitlane.points) do o[#o+1]={x=p.x,z=p.z,y=0,s=lap_s(p.x,p.z,0),l=p.left-tuning.radius,r=p.right-tuning.radius} end
    end}
    -- half-metre steps along a way, `f` = -1 left edge, 0 middle, 1 right edge
    local function samples(way,f)
        local base,out={},{};way.build(base)
        for i=1,#base do
            local a,b=base[i],base[i%#base+1]
            local dx,dz=b.x-a.x,b.z-a.z;local len=math.sqrt(dx*dx+dz*dz)
            local steps=math.ceil(len/.5)
            for k=0,len>.01 and steps-1 or -1 do
                local t=k/steps
                local side=f*(f<0 and a.l+(b.l-a.l)*t or a.r+(b.r-a.r)*t)
                out[#out+1]={x=a.x+dx*t+dz/len*side,z=a.z+dz*t-dx/len*side,y=a.y+(b.y-a.y)*t,s=(a.s+delta(b.s,a.s)*t)%L}
            end
        end
        return out
    end
    -- a racing driver standing at lap distance `s`
    local function driver_at(s)
        local race=manager.new(track,1);race.phase='racing'
        local d,last=race.drivers[1],#track.checkpoints
        for i,g in ipairs(track.checkpoints) do if points[g.node].distance<=s+.01 then last=i end end
        d.last_gate,d.next_gate=last,last%#track.checkpoints+1
        return race,d
    end
    return {ways=ways,samples=samples,driver_at=driver_at,lap_s=lap_s,delta=delta}
end

local function ways_round(track,t)
    local points,L,gates=track.points,track.length,track.checkpoints
    for _,way in ipairs(t.ways) do
        local limit=assert(FORWARD[track.id][way.name],track.id..': no FORWARD entry for '..way.name)
        for _,f in ipairs{-1,0,1} do
            local list=t.samples(way,f)
            local race,d=t.driver_at(list[1].s)
            local where=track.id..' '..way.name..' side '..f
            local far,ahead,outside,offroad=0,0,0,0
            for i=1,#list do
                local a,b=list[i],list[i%#list+1]
                local before=d.passed
                manager.progress(race,1,a.x,a.z,b.x,b.z,b.y+.28)
                if d.passed>before then far=math.max(far,math.abs(t.delta(b.s,points[gates[d.last_gate].node].distance))) end
                if i%8==0 then
                    local spot=manager.recovery_spawn(race,1,{x=b.x,z=b.z,y=b.y+.28})
                    local s=t.lap_s(spot.x,spot.z,spot.y)
                    local from=points[gates[d.last_gate].node].distance
                    local span=(points[gates[d.next_gate].node].distance-from)%L
                    local into=t.delta(s,from)
                    if into<-3 or into>span+.5 then outside=outside+1 end
                    if query.surface(track,spot.x,spot.z,spot.y)~='road' then offroad=offroad+1 end
                    ahead=math.max(ahead,t.delta(s,b.s))
                end
            end
            check(d.passed==#gates and d.laps==1,where..': one lap must credit all '..#gates..' gates (got '..d.passed..', laps '..d.laps..')')
            check(far<=GATE_REACH,string.format('%s: a gate was credited %.1f m away from its node',where,far))
            check(outside==0,where..': '..outside..' recoveries left the validated gate interval')
            check(offroad==0,where..': '..offroad..' recoveries ended off the road')
            check(ahead<=limit,string.format('%s: a recovery moved %.1f m ahead (limit %d)',where,ahead,limit))
        end
    end
end

local function cheats(track,t)
    local gates=track.checkpoints
    local list=t.samples(t.ways[1],0)
    local function drive(race,from,to,shift,gate)
        for i=from,to do
            local a,b=list[(i-1)%#list+1],list[i%#list+1]
            local ax,az,bx,bz=a.x,a.z,b.x,b.z
            if gate and (a.x-gate.x)^2+(a.z-gate.z)^2<900 then
                ax,az,bx,bz=ax+gate.nz*shift,az-gate.nx*shift,bx+gate.nz*shift,bz-gate.nx*shift
            end
            manager.progress(race,1,ax,az,bx,bz,b.y+.28)
        end
    end
    -- passing just outside one gate (either side): the lap does not count and the same gate is still wanted
    for k,gate in ipairs(gates) do
        for _,shift in ipairs{gate.hi+1,gate.lo-1} do
            local race,d=t.driver_at(1)
            drive(race,1,#list,shift,gate)
            check(d.laps==0 and d.next_gate==k,track.id..': missing gate '..k..' still counted (laps '..d.laps..', wants '..d.next_gate..')')
        end
    end
    -- backwards over the finish line and forwards again, five times
    local finish=gates[1]
    local race,d=t.driver_at(1)
    for _=1,5 do
        for _,dir in ipairs{-1,1} do
            manager.progress(race,1,finish.x-finish.nx*2*dir,finish.z-finish.nz*2*dir,finish.x+finish.nx*2*dir,finish.z+finish.nz*2*dir,finish.y+.28)
        end
    end
    check(d.laps==0 and d.passed==0,track.id..': shuffling over the finish line counted')
    -- straight from the second gate to just before and over the finish line
    race,d=t.driver_at(1)
    manager.progress(race,1,gates[2].x,gates[2].z,finish.x-finish.nx*2,finish.z-finish.nz*2,finish.y+.28)
    manager.progress(race,1,finish.x-finish.nx*2,finish.z-finish.nz*2,finish.x+finish.nx*2,finish.z+finish.nz*2,finish.y+.28)
    check(d.laps==0,track.id..': a straight cut counted a lap')
    -- a jump cannot fly over a gate: only overpass gates look at the height, none may follow a ramp
    for _,ramp in ipairs(track.ramps) do
        if ramp.node then
            for k,gate in ipairs(gates) do
                local ahead=t.delta(track.points[gate.node].distance,track.points[ramp.node].distance)
                check(not (gate.layered and ahead>=0 and ahead<60),track.id..': ramp '..ramp.id..' can jump over overpass gate '..k)
            end
        end
    end
end

for _,id in ipairs{'iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'} do
    local track=require('game.worlds.metal'..(id=='iron_chorus' and '' or '.'..id)..'.track')
    query.prepare(track)
    local t=setup(track)
    ways_round(track,t)
    cheats(track,t)
end
print('LAP INTEGRITY PASS: '..checks..' checks on five tracks')
