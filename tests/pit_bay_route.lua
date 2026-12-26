-- PIT BAY ROUTE CLEARANCE (Alpha 02): the route an AI kart follows into a service bay (game/core/pit/bay_path.lua) must leave the kart's body
-- on the drivable lane. Found in a full-distance Thunderforge race (seed 303 / 304, Headliner, 7 laps): the route moved the kart 2.5 m off the lane
-- centre while the lane is 4.0 m wide and the pit wall's face sits 4.0 m out, so a kart (half width 1.95 m) touched the wall, slowed to a stop, was reset
-- by the stuck rule 20 s later, drove the same route and stopped at the same place again, for ever (FOUNDATION_RECOVERY ... reason=AI stuck, route=forge_pit).
-- Pure Lua on the real track data of all five tracks: for every bay of every pit lane, no point of the route lies in the narrow lane (entry and way out) may come closer to a
-- pit wall than the kart's half width (a kart resting against the wall is 2.05 m from the wall's centre line, plus a 0.3 m margin), and the route must still end on the bay.
hash=hash or function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
package.path='./?.lua;'..package.path
local pitlane=require "game.core.track.pitlane"
local bay_path=require "game.core.pit.bay_path"
local manager=require "game.core.pit.manager"
local checks=0
local function check(ok,message) checks=checks+1;assert(ok,message) end
local TRACKS={
    iron_chorus='game.worlds.metal.track',
    razorline_riot='game.worlds.metal.razorline_riot.track',
    cathedral_of_ash='game.worlds.metal.cathedral_of_ash.track',
    machine_reign='game.worlds.metal.machine_reign.track',
    frostfire_run='game.worlds.metal.frostfire_run.track',
}
local CONTACT=2.05      -- a kart pressed against a pit wall rests this far from the wall's centre line (measured in the Thunderforge race: x -46.40 .. -46.51 against a wall line at -48.45)
local HALF=CONTACT+.3   -- plus the steering margin the test demands
local function distance_to_wall(wall,x,z)
    local best=math.huge
    for i=1,#wall.points-1 do
        local a,b=wall.points[i],wall.points[i+1]
        local ax,az,bx,bz=a[1] or a.x,a[2] or a.z,b[1] or b.x,b[2] or b.z
        local dx,dz=bx-ax,bz-az
        local len2=dx*dx+dz*dz
        local u=len2>0 and math.max(0,math.min(1,((x-ax)*dx+(z-az)*dz)/len2)) or 0
        best=math.min(best,math.sqrt((x-(ax+dx*u))^2+(z-(az+dz*u))^2))
    end
    return best
end
local ids={}
for id in pairs(TRACKS) do ids[#ids+1]=id end
table.sort(ids)
local report={}
for _,id in ipairs(ids) do
    local track=require(TRACKS[id])
    local pit=track.pitlane
    check(pit and pit.walls and #pit.walls>0 and #pit.bays>0,id..' has a pit lane with walls and bays')
    pitlane.prepare(track)
    -- (Sprint 6 P09) The route of a bay used to be built at its first docking (1.3-18 ms per bay in the reference Lua: one slow tick in the middle of a race). The session builds all of them
    -- now, and each is the route the first use would have built (a pure function of the track data).
    pit.service_routes=nil
    local lazy={}
    for index=1,#pit.bays do lazy[index]=bay_path.route(track,index) end
    pit.service_routes=nil
    manager.session(track)
    for index=1,#pit.bays do
        local built,first=pit.service_routes and pit.service_routes[index],lazy[index]
        check(built,id..' bay '..index..': the session builds the route in advance')
        check(#built.points==#first.points,id..' bay '..index..': the pre-built route has the points of the first-use route')
        for k,p in ipairs(built.points) do
            local q=first.points[k]
            check(p.x==q.x and p.z==q.z and p.speed==q.speed,id..' bay '..index..' point '..k..': the pre-built route differs from the first-use route')
        end
    end
    local worst,worst_bay=math.huge,nil
    for index,bay in ipairs(pit.bays) do
        local route=bay_path.route(track,index)
        check(#route.points>10,id..' bay '..index..' has a route')
        local last=route.points[#route.points]
        local inside=0
        for _,p in ipairs(route.points) do
            local si,_,lat=pitlane.locate(track,p.x,p.z)
            local seg=pit.segments[si]
            -- the narrow lane only: the widened garage openings are meant to be entered (the route's last metres run into the garage pocket)
            if pitlane.contains(track,p.x,p.z,0) then inside=inside+1 end
            if pitlane.contains(track,p.x,p.z,0) and (lat<0 and seg.left or seg.right)<=4.5 then
                for _,wall in ipairs(pit.walls) do
                    local d=distance_to_wall(wall,p.x,p.z)
                    if d<worst then worst,worst_bay=d,index end
                    check(d>=HALF-0.05,string.format('%s bay %d: a route point (%.2f, %.2f) is %.2f m from %s, closer than a kart half width (%.2f m): the kart would wedge against the wall',id,index,p.x,p.z,d,wall.id or '?',HALF))
                end
            end
        end
        check(inside>10,id..' bay '..index..' route runs through the lane')
        -- the route still serves the bay: somewhere along it the point is within the bay's stop zone of the bay centre
        local nearest=math.huge
        for _,p in ipairs(route.points) do nearest=math.min(nearest,math.sqrt((p.x-bay.x)^2+(p.z-bay.z)^2)) end
        check(nearest<=1.5,string.format('%s bay %d: the route passes %.2f m from the bay centre',id,index,nearest))
        -- (Sprint 6 P09) the bay in front may hold a kart: no point of the route that is level with that kart (within two radii along the lane) comes nearer to its stop point than NEIGHBOUR_CLEAR
        local prev=pit.bays[index-1]
        if prev and prev.x then
            local near=math.huge
            for _,p in ipairs(route.points) do
                local d=math.sqrt((p.x-prev.x)^2+(p.z-prev.z)^2)
                local along=(p.x-prev.x)*math.sin(prev.yaw or 0)+(p.z-prev.z)*math.cos(prev.yaw or 0)
                if along>-1.7 and along<1.7 then near=math.min(near,d) end
            end
            check(near>=bay_path.NEIGHBOUR_CLEAR-.2,string.format('%s bay %d: the route passes the kart in bay %d at %.2f m (needs %.1f m)',id,index,index-1,near,bay_path.NEIGHBOUR_CLEAR))
        end
    end
    report[#report+1]=string.format('%s %d bays, closest route point to a pit wall %.2f m (bay %s)',id,#pit.bays,worst,tostring(worst_bay))
end
for _,line in ipairs(report) do print(line) end
print("PIT BAY ROUTE PASS: "..checks.." checks, five tracks")
