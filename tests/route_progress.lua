-- S5-26 (O-107, O-108): the progress score has no step where a route starts or ends, and a driver whose tyres cannot carry a jump route keeps to the road.
-- Pure Lua on the real tracks; the 12-driver census (tools/validation/track_elements_probe.lua census, docs/engineering/gameplay-sprint-5/04 section 16) measures the same in races.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local query=require "game.core.track.query"
local routes=require "game.core.track.routes"
local special=require "game.core.ai.special"
local driver=require "game.core.ai.driver"
local controller=require "game.core.kart.controller"
local tyre_model=require "game.core.pit.tyres"
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local cathedral=require "game.worlds.metal.cathedral_of_ash.track"
local frost=require "game.worlds.metal.frostfire_run.track"
for _,t in ipairs{cathedral,frost} do query.prepare(t);routes.prepare(t);special.prepare(t) end
-- O-107: a driver that becomes active mid-route (the confirm gate of a flared mouth) keeps the road distance it had a tick before, and the last point
-- maps to where the road takes the driver back; the value is monotone in between.
for _,world_track in ipairs{cathedral,frost} do
    for _,r in ipairs(world_track.shortcuts) do
        local at=r.gates[r.confirm_gate or 1]
        local bn,ba=query.nearest(world_track,at.x,at.z,r.points[1].y)
        local before=world_track.points[bn].distance+world_track.points[bn].length*ba-1.5
        local state={active=r}
        local first=routes.distance(world_track,{x=at.x,z=at.z,y=r.points[1].y,track_distance=before},state)
        check(math.abs(first-before)<1.0,world_track.id..": "..r.id.." progress at activation continues the road value ("..string.format("%.2f",first-before)..")")
        local last=r.points[#r.points]
        local finish=routes.distance(world_track,{x=last.x,z=last.z,y=last.y},state)
        local node,along=query.nearest(world_track,last.x,last.z,last.y);local p=world_track.points[node]
        check(math.abs(finish-(p.distance+p.length*along))<1.5,world_track.id..": "..r.id.." progress at the last point matches the road ("..string.format("%.2f",finish-(p.distance+p.length*along))..")")
        local previous=first
        for i=1,#r.points do
            local q=r.points[i];local v=routes.distance(world_track,{x=q.x,z=q.z,y=q.y},state)
            if i>=(r.confirm_gate or 1) then check(v>=previous-1e-6,world_track.id..": "..r.id.." progress grows along the route (point "..i..")");previous=v end
        end
        check(routes.distance(world_track,{x=at.x,z=at.z},{})==nil,"no active route, no mapping")
    end
end
-- O-108: the Frostfire Leap needs 21 m/s on the deck. A driver asks what its own rubber can hold (tyres.pace), not the speed of the boost it rides now: a set
-- at 0.20 holds 20.9 m/s and keeps to the road even at 31 m/s; a set at 0.30 (22.0 m/s) or a fresh one commits as before.
local leap
for _,r in ipairs(frost.shortcuts) do if r.id=="hellfire_leap" then leap=r end end
local function leap_choice(condition,speed)
    local plan=driver.new(6);plan.plan["hellfire_leap:0"]=true
    local at=frost.points[leap.node-3]
    local k=controller.new{x=at.x,z=at.z,y=at.y+.28,yaw=at.yaw};k.speed=speed
    if condition then k.tyres=tyre_model.new("dry");k.tyres.condition=condition end
    special.think(plan,k,frost,leap.node-3,{routes={},risk=1,jump_skill=1,shortcut_skill=1},0,{next_gate=leap.entry_gate,position=4},1)
    return plan
end
local worn=leap_choice(.20,31)
check(worn.plan["hellfire_leap:0"]==false and not worn.route and not worn.route_candidate and worn.reason=="tyres cannot carry the route",
    "a driver on a set worn below the Frostfire Leap's line keeps to the road, boost or not")
check(leap_choice(.10,31).plan["hellfire_leap:0"]==false,"a dead set (0.10) keeps to the road as well")
for _,condition in ipairs{.30,.50,1} do
    local choice=leap_choice(condition,31)
    check(choice.route==leap or choice.route_candidate==leap,"a set that still carries the jump ("..condition..") commits to the Frostfire Leap as before")
end
local bare=leap_choice(nil,31)
check(bare.route==leap or bare.route_candidate==leap,"a kart without a tyre set (fixtures, legacy configs) is judged as before")
print("ROUTE PROGRESS PASS: "..checks.." progress-score and tyre-capability assertions")
return checks
