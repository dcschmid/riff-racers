-- game/core/track/query.lua `nearest`: the lookup by squares gives the result of a search over every node of the lap, to the last bit, for any place and height on the five tracks: on the road, beside it, on
-- both levels of a crossing, far away and outside the map. And game/core/track/pitlane.lua `close`: outside the lane's box nobody is within the distance the pit machine asks for.
local query=require "game.core.track.query"
local pitlane=require "game.core.track.pitlane"
local util=require "game.core.math"
local catalog=require "game.content.catalog"
local function every_node(track,x,z,y)
    local best,index,along,plan=math.huge,1,0,0
    local points=track.points
    local layered=y and track.layered
    for i,p in ipairs(points) do
        local u=util.clamp(((x-p.x)*p.dx+(z-p.z)*p.dz)/(p.length*p.length),0,1)
        local d=(x-p.x-p.dx*u)^2+(z-p.z-p.dz*u)^2
        local score=d
        if layered and p.layered then
            local q=points[i%#points+1]
            local off=math.abs(y-((p.y or 0)+((q.y or 0)-(p.y or 0))*u))-query.LAYER_TOLERANCE
            if off>0 then score=d+(off*query.LAYER_WEIGHT)^2 end
        end
        if score<best then best,index,along,plan=score,i,u,d end
    end
    return index,along,math.sqrt(plan)
end
local seed=20261223
local function random() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648 end
local checks,lanes=0,0
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local track=query.prepare(require(catalog.track(id).runtime_module))
    local function same(x,z,y)
        local a,b,c=query.nearest(track,x,z,y);local d,e,f=every_node(track,x,z,y)
        assert(a==d and b==e and c==f,string.format("%s (%.3f, %.3f, %s): node %d %.9f %.9f instead of %d %.9f %.9f",id,x,z,tostring(y),a,b,c,d,e,f))
        checks=checks+1
    end
    for i,p in ipairs(track.points) do
        local base=p.y or 0
        for _=1,6 do
            local side,ahead=(random()-.5)*60,(random()-.5)*8
            local x,z=p.x+math.cos(p.yaw)*side+math.sin(p.yaw)*ahead,p.z-math.sin(p.yaw)*side+math.cos(p.yaw)*ahead
            same(x,z,base+random()*2);same(x,z,nil);same(x,z,base+(random()-.5)*30)
        end
        same(p.x,p.z,base)
        -- the corner of a square and the end of a segment: ties are decided by the order of the nodes
        same(math.floor(p.x/8)*8,math.floor(p.z/8)*8,base)
    end
    for _=1,400 do same((random()-.5)*4000,(random()-.5)*4000,(random()-.5)*60) end
    same(1e7,-1e7,0);same(0,0,-50)
    if track.pitlane then
        for _=1,4000 do
            local s=track.pitlane.points[1+math.floor(random()*#track.pitlane.points)]
            local x,z=s.x+(random()-.5)*160,s.z+(random()-.5)*160
            if not pitlane.close(track,x,z) then
                local _,_,_,outside=pitlane.locate(track,x,z)
                assert(outside>pitlane.EDGE+1,id..": a kart on the lane outside its box");lanes=lanes+1
            end
        end
    end
end
assert(lanes>1000,"the box is tested from outside")
print(string.format("TRACK NEAREST PASS: %d places on five tracks, %d places outside a pit lane box",checks,lanes))
