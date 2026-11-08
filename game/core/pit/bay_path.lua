-- A private service detour over the existing drivable apron; no geometry/teleports.
local util=require "game.core.math"
local M={}
local function ease(a,b,t)
    local u=math.max(0,math.min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)
end
function M.route(track,index)
    local pit=track.pitlane
    pit.service_routes=pit.service_routes or {}
    if pit.service_routes[index] then return pit.service_routes[index] end
    local bay,source=pit.bays[index],pit.ai_route
    if not bay.x then return source end -- old/synthetic infrastructure has no apron target
    local yaw=bay.yaw or 0
    local lateral=(bay.x-bay.lane.x)*math.cos(yaw)-(bay.z-bay.lane.z)*math.sin(yaw)
    local start=bay.s-30
    for _,seg in ipairs(pit.segments) do
        local extent=lateral<0 and seg.left or seg.right
        if extent>=math.abs(lateral)+1 then start=math.max(start,seg.s);break end
    end
    local stations,keys={},{}
    local lengths={0}
    for i=2,#source.points do
        local a,b=source.points[i-1],source.points[i]
        lengths[i]=lengths[i-1]+util.distance(a.x,a.z,b.x,b.z)
    end
    local function add(v)
        local key=math.floor(v*1000+.5)
        if v>=0 and v<=lengths[#lengths] and not keys[key] then keys[key]=true;stations[#stations+1]=v end
    end
    for _,s in ipairs(lengths) do add(s) end
    for s=bay.s-32,bay.s+32,1.5 do add(s+source.lane_offset) end
    add(bay.s+source.lane_offset)
    table.sort(stations)
    local r={}
    for k,v in pairs(source) do r[k]=v end
    r.points,r.ai_path={},{};r.service_bay=index
    local leg=1
    for _,station in ipairs(stations) do
        while leg<#source.points-1 and lengths[leg+1]<station do leg=leg+1 end
        local a,b=source.points[leg],source.points[leg+1]
        local u=(station-lengths[leg])/math.max(.001,lengths[leg+1]-lengths[leg])
        local s=station-source.lane_offset
        local part=math.min(math.abs(lateral),2.5)
        local shift=(part*ease(bay.s-30,bay.s-14,s)
            +(math.abs(lateral)-part)*ease(start,math.max(start+5,bay.s-5),s))
            *(1-ease(bay.s+1,bay.s+10,s))*(lateral<0 and -1 or 1)
        r.points[#r.points+1]={x=a.x+(b.x-a.x)*u+math.cos(yaw)*shift,
            z=a.z+(b.z-a.z)*u-math.sin(yaw)*shift,
            speed=math.abs(s-bay.s)<25 and 6 or (a.speed or 15)}
    end
    local total=0
    for i=1,#r.points-1 do
        local a,b,c=r.points[i],r.points[i+1],r.points[i+2]
        local len=util.distance(a.x,a.z,b.x,b.z);local curve=0
        if c then curve=math.abs(util.angle(util.atan2(c.x-b.x,c.z-b.z)-util.atan2(b.x-a.x,b.z-a.z)))/math.max(1,len) end
        r.ai_path[i]={length=len,curvature=curve};total=total+len
    end
    r.ai_info={length=total,gain=0,risk=.25,min_speed=0,jump_speed=0,skill=0}
    pit.service_routes[index]=r
    return r
end
return M
