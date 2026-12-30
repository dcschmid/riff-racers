-- Sprint 6 G06: the grip contract on all five tracks (docs/grip-contract.md). What reaches a kart in the real race step (read at the moment the controller reads
-- it) is track zone x road under the kart x tyre set, once each, the same for the player and an AI driver, and nothing else. Without weather the slots stay
-- empty. Paths: wet (rain tracks), cold (Frostfire: snow, and its ice zones under a clear sky), hot (there is no temperature: the burning places grip like any
-- other). The numbers themselves are pinned by weather_gameplay, grip_surfaces, tyre_model and zones.   GRIP_TABLE=1 prints the measured values.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local harness=require 'tests.lap_harness'
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local controller=require 'game.core.kart.controller'
local weather=require 'game.core.weather.manager'
local tyres=require 'game.core.pit.tyres'
local world=require 'game.worlds.metal.world'
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,why) check(math.abs((a or 1)-(b or 1))<1e-6,why..' ('..tostring(a)..' vs '..tostring(b)..')') end
local SLOTS={'grip_scale','yaw_scale','slide_scale','exit_scale','exit_time_scale','brake_scale','traction_scale','drift_steer_scale','lat_limit','speed_scale'}
local ROAD_ONLY={'slide_scale','exit_scale','exit_time_scale','brake_scale','traction_scale','drift_steer_scale','lat_limit','speed_scale'}

local seen={}
local step=controller.step
controller.step=function(k,...)
    local s={road={},condition=k.tyres and k.tyres.condition}
    for _,name in ipairs(SLOTS) do s[name]=k[name] end
    for key,value in pairs(k.road_gameplay) do s.road[key]=value end
    seen[k]=s
    return step(k,...)
end

local function race(track,state)
    local session=runtime.new(world,track,harness.environment(track),{seed=7,weather=state and {seed=1,override={state=state}} or nil})
    manager.start(session.race);manager.step(session.race,3.1)
    session.puddles={}          -- standing water is its own local loss on top (weather_hydro)
    return session
end
-- One race step with driver `id` standing on `node`, on a new set of `compound`; returns what the controller was handed.
local function feel(session,id,node,compound)
    local k,p=session.karts[id],session.track.points[node]
    k.x,k.y,k.z,k.yaw=p.x,(p.y or 0)+.28,p.z,p.yaw
    k.vx,k.vy,k.vz,k.speed,k.grounded,k.end_x=0,0,0,0,true,nil
    k.tyres=tyres.new(compound)
    session.race.drivers[id].node=node
    runtime.step(session,nil,1/60,true)
    return seen[k]
end
local function zone_at(track,node)
    for _,z in ipairs(track.grip_zones or {}) do if node>=z.from and node<=z.to then return z end end
end
local function composed(session,node,compound,label)
    local got,zone=feel(session,1,node,compound),zone_at(session.track,node)
    local road,set=got.road,{condition=got.condition,compound=compound,damage=0}
    local dry=road.dry
    local under=zone and zone.kind=='frost' and tyres.ICE or road
    near(got.grip_scale,(zone and zone.grip or 1)*(dry and 1 or road.grip)*tyres.scale(set,under),label..': grip is zone x road x tyre')
    near(got.yaw_scale,(zone and zone.steer or 1)*(dry and 1 or road.steer),label..': steering is zone x road')
    local fast=tyres.pace(set,road)
    local _,traction=tyres.pace(set,under)
    near(got.speed_scale,(dry and 1 or road.speed)*fast,label..': top speed is road x tyre, ice or not')
    near(got.traction_scale,(dry and 1 or road.traction)*traction,label..': traction is road x tyre')
    for _,name in ipairs({'slide','brake','drift_steer','exit'}) do near(got[name..'_scale'],not dry and road[name] or nil,label..': '..name..' is the road\'s') end
    check(got.lat_limit==(not dry and road.lat_limit or nil),label..': the cornering limit is the road\'s')
    local again,other=feel(session,1,node,compound),feel(session,2,node,compound)
    for _,name in ipairs(SLOTS) do
        check((got[name]==nil)==(again[name]==nil) and math.abs((got[name] or 0)-(again[name] or 0))<.002*math.max(1,got[name] or 0),label..': '..name..' does not pile up from tick to tick')
        check((other[name]==nil)==(again[name]==nil) and math.abs((other[name] or 0)-(again[name] or 0))<1e-9*math.max(1,again[name] or 0),label..': '..name..' is the same for an AI driver')
    end
    return got
end

local function best(session,node,label,wanted)
    local mine=composed(session,node,wanted,label).grip_scale or 1
    for _,other in ipairs(tyres.COMPOUNDS) do
        if other~=wanted then check(mine>(feel(session,1,node,other).grip_scale or 1),label..': the '..wanted..' set grips better than the '..other..' set') end
    end
end
local TRACKS={{'iron_chorus','game.worlds.metal.track','heavy_rain'},{'razorline_riot','game.worlds.metal.razorline_riot.track','heavy_rain'},
    {'cathedral_of_ash','game.worlds.metal.cathedral_of_ash.track','rain'},{'machine_reign','game.worlds.metal.machine_reign.track','heavy_rain'},
    {'frostfire_run','game.worlds.metal.frostfire_run.track'}}
local rows={}
for _,entry in ipairs(TRACKS) do
    local id,track,rain=entry[1],require(entry[2]),entry[3]
    local cold=id=='frostfire_run'
    local clear=cold and 'clear_cold' or 'clear'
    local off=race(track)
    local plain,hot=20,track.timed_hazards[1].node
    for _,h in ipairs(track.timed_hazards) do if h.kind=='burst' then hot=h.node;break end end
    local spots={plain,hot}
    if track.grip_zones then spots[#spots+1]=math.floor((track.grip_zones[1].from+track.grip_zones[1].to)/2) end
    local dry=race(track,clear)
    for _,node in ipairs(spots) do
        local without=composed(off,node,'dry',id..' no weather node '..node)
        local with=composed(dry,node,'dry',id..' clear sky node '..node)
        for _,name in ipairs(SLOTS) do check(without[name]==with[name],id..': a clear sky changes nothing ('..name..', node '..node..')') end
        local ice=zone_at(track,node)
        for _,name in ipairs(ROAD_ONLY) do check(without[name]==nil or (ice and name=='traction_scale'),id..': without weather '..name..' stays empty at node '..node) end
        near(without.grip_scale,ice and ice.grip*tyres.scale(tyres.new('dry'),tyres.ICE) or 1,id..': dry grip is the zone\'s and the tyre\'s alone at node '..node)
    end
    best(off,plain,id..' dry','dry')
    if cold then
        best(off,spots[3],id..' ice, no weather','snow');best(dry,spots[3],id..' ice, clear sky','snow')
        check(feel(off,1,spots[3],'dry').speed_scale==nil,id..': the ice does not lower the top speed')
        check(feel(off,1,spots[3],'dry').grip_scale<=.75*feel(off,1,spots[3],'snow').grip_scale,id..': on the ice the speed set has at least a quarter less grip than the frost set')
        best(race(track,'flurries'),plain,id..' flurries','snow')          -- a thin cover is enough
    end
    if rain then
        local wet=race(track,rain)
        best(wet,plain,id..' wet','wet')
        check(composed(wet,plain,'wet',id..' wet').road.grip<1,id..': the wet road costs grip')
        check(race(track,'heavy_snow').weather.override.rejected=='heavy_snow',id..': a rain track takes no snow')
        rows[#rows+1]=string.format('| %s | %s | %.3f | %.3f | %.3f | %.3f |',id,rain,wet.weather.gameplay.grip,feel(wet,1,plain,'dry').grip_scale,feel(wet,1,plain,'wet').grip_scale,feel(wet,1,plain,'snow').grip_scale)
    else
        local snow=race(track,'heavy_snow')
        best(snow,plain,id..' snow','snow')
        composed(snow,spots[3],'snow',id..' snow on the ice')
        check(race(track,'heavy_rain').weather.override.rejected=='heavy_rain',id..': the snow track takes no rain')
        for _,spot in ipairs({{'heavy_snow',plain},{'heavy_snow on ice',spots[3],snow},{'clear_cold on ice',spots[3],dry}}) do
            local s=spot[3] or snow
            rows[#rows+1]=string.format('| %s | %s | %.3f | %.3f | %.3f | %.3f |',id,spot[1],s.weather.gameplay.grip or 1,feel(s,1,spot[2],'dry').grip_scale or 1,feel(s,1,spot[2],'wet').grip_scale or 1,feel(s,1,spot[2],'snow').grip_scale or 1)
        end
    end
end
-- Missing features stay neutral: no road table, a compound the data does not know, a track without a weather profile.
local w,s=tyres.road(nil)
check(w==0 and s==0,'no road table reads as a dry road')
near(tyres.fit('slicks',0,0),tyres.fit('dry',0,0),'an unknown compound is the dry one')
check(weather.new('no_such_track',{seed=1,laps=3}).enabled,'a track without its own profile gets the default one')
check(weather.disabled().gameplay==nil or weather.disabled().gameplay.dry,'weather switched off is a dry road')
if os.getenv('GRIP_TABLE') then print(table.concat(rows,'\n')) end
controller.step=step
print('GRIP CONTRACT PASS: '..checks..' checks on five tracks')
