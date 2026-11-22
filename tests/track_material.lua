-- game/core/track/material.lua: what lies under a kart, from the track data the game already has. Read-only and additive: `query.surface` (the one the handling reads) is the reference and is never changed.
-- `python3 tools/validation/run_lua.py tests/track_material.lua`
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local material=require "game.core.track.material"
local pitlane=require "game.core.track.pitlane"
local overlay=require "game.core.overlay"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local ROAD={asphalt=true,pit=true,route=true,metal=true}
local OFF={kerb=true,deck=true,ground=true}
local ids={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local METAL_ROUTES={iron_chorus=0,razorline_riot=1,cathedral_of_ash=0,machine_reign=2,frostfire_run=1}      -- game/content/audio/worlds/*.json "metal_routes"
local function kart_at(track,node,lateral)
    local p=track.points[node]
    local k={x=p.x+math.cos(p.yaw)*lateral,z=p.z-math.sin(p.yaw)*lateral,y=p.y or 0,grounded=true,track_node=node,track_lateral=lateral}
    k.surface=query.surface(track,k.x,k.z,k.y)
    return k
end
for _,id in ipairs(ids) do
    local item=catalog.track(id)
    local track=require(item.runtime_module);query.prepare(track)
    local world=overlay.apply(catalog.world(item.world_id).config,item.overlay)          -- the world of the race, as bootstrap.script builds it (the per-track audio with `metal_routes`)
    local metal=material.metal_set(world)
    local seen={}
    for node=1,#track.points,3 do
        local p=track.points[node]
        local half=(p.width or track.width)/2
        local shoulder=p.shoulder or track.shoulder
        for _,lateral in ipairs({0,-half+.2,half-.1,half+.05,half+.3,half+.52,half+.7,half+shoulder*.5,half+shoulder-.2,-(half+.3),-(half+shoulder*.5)}) do
            local k=kart_at(track,node,lateral)
            local before={x=k.x,z=k.z,y=k.y,surface=k.surface,track_node=k.track_node,track_lateral=k.track_lateral,grounded=k.grounded}
            local m=material.of(track,k,nil,metal)
            for key,value in pairs(before) do if k[key]~=value then check(false,id..": material.of changed the kart ("..key..")") end end
            check(m~=nil,id..": a material for every place")
            seen[m]=(seen[m] or 0)+1
            -- the handling's own answer decides which family: road classes iff surface says road, the off-road classes iff it says offroad
            if k.surface=="road" then check(ROAD[m],id.." node "..node.." lateral "..lateral..": road surface, material "..tostring(m))
            else check(OFF[m],id.." node "..node.." lateral "..lateral..": offroad surface, material "..tostring(m)) end
            -- the bands of the builders: the road, then the kerb ribbon (.525 m), then the shoulder deck on an elevated run or the ground
            local out=math.abs(lateral)-half
            if k.surface=="offroad" and out>0 then
                if out<=.525 then check(m=="kerb",id.." node "..node..": "..out.." m beyond the road edge is kerb, not "..m)
                elseif material.elevated(track,node) then check(m=="deck",id.." node "..node..": beside the kerb on an elevated run is deck, not "..m)
                else check(m=="ground",id.." node "..node..": beside the kerb on a flat run is ground, not "..m) end
            end
            if lateral==0 and k.surface=="road" then check(m=="asphalt",id.." node "..node..": the middle of the road is asphalt, not "..m) end
        end
    end
    check((seen.asphalt or 0)>0 and (seen.kerb or 0)>0 and (seen.ground or 0)>0,id..": asphalt, kerb and ground all occur")
    check((seen.deck or 0)>0,id..": the track has elevated runs, so deck occurs")
    -- a flat segment never has a deck
    for node=1,#track.points do
        local p=track.points[node]
        local q=track.points[node%#track.points+1]
        if (p.y or 0)==0 and ((q.y or 0)-(p.y or 0))==0 then check(not material.elevated(track,node),id..": flat segment "..node.." is not elevated") end
    end
    -- the pit lane: a place on its segments, outside the racing road, is `pit`
    if track.pitlane then
        local pit=0
        for _,sg in ipairs(track.pitlane.segments) do
            local x,z=sg.x+sg.dx*sg.length*.5,sg.z+sg.dz*sg.length*.5
            local node,_,distance=query.nearest(track,x,z)
            local k={x=x,z=z,y=track.points[node].y or 0,grounded=true,track_node=node,track_lateral=distance,surface=query.surface(track,x,z,track.points[node].y or 0)}
            if k.surface=="road" and distance>(track.points[node].width or track.width)/2 and pitlane.contains(track,x,z) then
                pit=pit+1
                check(material.of(track,k,nil,metal)=="pit",id..": the pit lane is pit")
            end
        end
        check(pit>0,id..": the pit lane was checked ("..pit..")")
    end
    -- a shortcut route: metal when the audio world lists it, else route
    local metal_count=0
    for _ in pairs(metal) do metal_count=metal_count+1 end
    check(metal_count==METAL_ROUTES[id],id..": the metal routes of the race world ("..metal_count..")")
    for _,route in ipairs(track.shortcuts or {}) do
        local k=kart_at(track,10,0)
        check(material.of(track,k,route.id,metal)==(metal[route.id] and "metal" or "route"),id..": route "..route.id.." is "..(metal[route.id] and "metal" or "route"))
    end
    -- dust: the floor colour lifted (lighter than the floor it comes from, inside 0..1)
    local dust=material.dust_color(track)
    for i=1,3 do check(dust[i]>=track.palette.ground[i] and dust[i]<=1,id..": the dust is lighter than the floor it comes from") end
    print(string.format("%-18s asphalt %5d kerb %5d deck %5d ground %5d  metal routes %d  dust %.2f %.2f %.2f",id,seen.asphalt or 0,seen.kerb or 0,seen.deck or 0,seen.ground or 0,(function() local n=0 for _ in pairs(metal) do n=n+1 end return n end)(),dust[1],dust[2],dust[3]))
end
-- no off-road kart without a position (before the race manager has stepped) falls to the generic ground, and a track without palette gets the default dust
check(material.of({points={{x=0,z=0,yaw=0,dx=0,dz=1,length=1}},width=10,shoulder=3},{surface="offroad",x=0,z=0},nil,nil)=="ground","an off-road kart without a track position is on the ground")
-- the dust share per material: ground full, deck light, the rest none
check(material.dust_share("ground")==1 and material.dust_share("deck")>0 and material.dust_share("deck")<1,"ground full, deck a light grit")
for _,m in ipairs({"kerb","asphalt","pit","route","metal","nothing"}) do check(material.dust_share(m)==0,m..": no dust") end
check(material.dust_color({})[1]==material.DUST_DEFAULT[1] and material.dust_color(nil)[3]==material.DUST_DEFAULT[3],"a track without palette gets the default dust")

-- Isolation: the material is a pure read. The same twelve-kart race, seed 731, 14 s, is identical with and without the material being asked for every kart on every step.
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local item=catalog.track("razorline_riot")
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local function play(ask)
        local session=runtime.new(world,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        local metal=material.metal_set(overlay.apply(world,item.overlay))
        local asked,sum=0,0
        for _=1,14*60 do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do
                harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i)
                if ask then
                    local route=session.routes[i] and session.routes[i].active
                    local m=material.of(session.track,k,route and route.id,metal)
                    if m then asked=asked+1 end
                end
            end
        end
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw end
        return sum,asked
    end
    local a=play(false)
    local b,asked=play(true)
    check(asked>12*14*60-1,"the material was asked for every kart on every step ("..asked..")")
    check(a==b,"the race is the same with and without the material being read ("..a.." / "..b..")")
end

print("TRACK MATERIAL PASS: "..checks.." checks over five tracks (road, kerb, deck, ground, pit, route, metal, dust colour, the kart is left alone)")
