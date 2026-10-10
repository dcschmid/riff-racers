-- Cached route value: authored corner speeds and earned resources, never extra vehicle power.
local util=require "game.core.math"
local nav=require "game.core.ai.navigation"
local zones=require "game.core.track.zones"
local tuning=require "game.core.kart.tuning"
local M={}
local function pace(point)
    return math.max(8,math.min(tuning.maximum_speed,point.speed or tuning.maximum_speed))
end
local function main_pad(track,route,pad,x,z)
    local i=route.node
    repeat
        local a,b=track.points[i],track.points[i%#track.points+1]
        local u=util.clamp(((x-a.x)*a.dx+(z-a.z)*a.dz)/(a.length*a.length),0,1)
        if zones.pad_inside(track,pad,{x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u,grounded=true}) then return true end
        i=i%#track.points+1
    until i==route.exit_node
    return false
end
local function boost_value(track,route,times,total)
    local boosts={}
    for _,pad in ipairs(track.boost_pads or {}) do
        local p=track.points[pad.node] or {x=pad.x,z=pad.z,yaw=pad.yaw}
        local yaw=pad.yaw or p.yaw
        local x=(pad.x or p.x)+math.cos(yaw)*(pad.offset or 0)
        local z=(pad.z or p.z)-math.sin(yaw)*(pad.offset or 0)
        local i,u=nav.nearest_on_route(route,x,z)
        local a,b=route.points[i],route.points[i+1]
        local point={x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u,grounded=not a.air}
        if zones.pad_inside(track,pad,point) and not main_pad(track,route,pad,x,z) then
            boosts[#boosts+1]={time=times[i]+route.ai_path[i].length*u/pace(a),duration=pad.duration,strength=pad.strength}
        end
    end
    if (route.exit_strength or 0)>0 then
        boosts[#boosts+1]={time=total,duration=route.exit_duration,strength=route.exit_strength}
    end
    table.sort(boosts,function(a,b) return a.time<b.time end)
    local gain,covered=0,0
    for _,boost in ipairs(boosts) do
        -- Re-entering a nearby pad refreshes a boost; overlapping durations do not stack.
        local finish=boost.time+boost.duration
        local duration=math.max(0,finish-math.max(boost.time,covered))
        local strength=math.min(boost.strength,tuning.maximum_boost_speed-tuning.maximum_speed)
        gain=gain+duration*strength/(tuning.maximum_speed+strength)
        covered=math.max(covered,finish)
    end
    return gain
end
function M.estimate(track,route)
    local main,i=0,route.node
    repeat
        local p=track.points[i]
        main=main+p.length/pace(p)
        i=i%#track.points+1
    until i==route.exit_node
    local route_time,times=0,{}
    for index,leg in ipairs(route.ai_path) do
        times[index]=route_time
        route_time=route_time+leg.length/pace(route.points[index])
    end
    local bonus=boost_value(track,route,times,route_time)
    return main-route_time+bonus,bonus
end
return M
