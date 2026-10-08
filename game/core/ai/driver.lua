local util = require "game.core.math"
local query = require "game.core.track.query"
local gimmicks = require "game.core.track.gimmicks"
local quality=require "game.core.ai.quality"
local M = {}
function M.new(id) return {id=id, lane=(((id-1)%5)-2)*0.65, throttle=0, brake=0, steer=0, drift=false, plan={}} end
local defaults={look_ahead=6,speed_look=.34,steering=2,corner_caution=.65,avoidance=1.1}
-- A personality is either a speed factor or {speed=,drift=,routes={route_id=chance}}.
local function personality(c,id)
    local p=c.personalities and c.personalities[id]
    if type(p)=="table" then return p.speed or 1,p.drift,p.routes or {} end
    return p or (0.91+id*0.015),false,{}
end
-- Deterministic per-lap choice: same driver, route and lap always decide the same way.
local function chance(id,lap,index)
    return ((id*7919+lap*104729+index*1299709)%1000)/1000
end
local function nearest_on_route(r,x,z)
    local best,index,u0=math.huge,1,0
    for i=1,#r.points-1 do
        local a,b=r.points[i],r.points[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local u=util.clamp(((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz),0,1)
        local d=(x-a.x-dx*u)^2+(z-a.z-dz*u)^2
        if d<best then best,index,u0=d,i,u end
    end
    return index,u0,math.sqrt(best)
end
-- Point `look` metres along a route polyline from (index,u); also interpolated point speed.
local function route_point(r,index,u,look)
    local i,remaining=index,look
    while true do
        local a,b=r.points[i],r.points[i+1]
        local len=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
        local left=len*(1-u)
        if left>=remaining or i>=#r.points-1 then
            local t=math.min(1,u+remaining/len)
            local speed=(a.speed or 18)+((b.speed or a.speed or 18)-(a.speed or 18))*t
            return a.x+(b.x-a.x)*t,a.z+(b.z-a.z)*t,speed
        end
        remaining=remaining-left; i=i+1; u=0
    end
end
-- Choose routes ahead of each fork. Safe drivers rarely commit; aggressive ones usually do.
local function plan_route(ai,kart,track,node,lap,routes,driver)
    if ai.route then return end
    for index,r in ipairs(track.shortcuts or {}) do
        local before=(r.node-node)%#track.points
        local p=routes[r.id]
        if p and before>=1 and before<=7 and (not driver or driver.next_gate==r.entry_gate) then
            local key=r.id..":"..lap
            if ai.plan[key]==nil then ai.plan[key]=chance(ai.id,lap,index)<p end
            if ai.plan[key] then ai.route=r end
        end
    end
end
-- Hazards run on a deterministic clock, so a driver can predict whether one will be extended on
-- arrival and move to the free lane only then. Without a clock it always keeps clear. When both
-- sides of one row are closing (doom gates) only the centre stays open. Legacy pistons keep their
-- node-count ETA; newer hazard kinds use the real distance along the lap.
local function hazard_lane(track,node,lane,speed,time)
    local function ahead(h) return (h.node-node)%#track.points end
    local function blocked(h,before)
        if time==nil then return true end
        local meters=before*4.8
        if h.kind then meters=(track.points[h.node].distance-track.points[node].distance)%track.length end
        local eta=meters/math.max(speed,12)
        for dt=-.35,.35,.175 do
            if gimmicks.extent(h,time+eta+dt)>0 then return true end
        end
        return false
    end
    local best,nearest,side=nil,99,nil
    for _,h in ipairs(track.timed_hazards or {}) do
        local before=ahead(h)
        if before<=11 and before<nearest and blocked(h,before) then best,nearest,side=-h.side*2.2,before,h.side end
    end
    if best then
        for _,h in ipairs(track.timed_hazards or {}) do
            local before=ahead(h)
            if h.side==-side and before<=11 and math.abs(before-nearest)<=1 and blocked(h,before) then return 0 end
        end
    end
    return best or lane
end
function M.step(ai, kart, track, karts, config, lap, time, driver)
    local c,wobble=quality.adjust(config or defaults,ai,time)
    local factor,drifts,routes=personality(c,ai.id)
    local node, along = query.nearest(track,kart.x,kart.z,kart.y)
    local current=node
    ai.plan=ai.plan or {}
    plan_route(ai,kart,track,current,lap or 0,routes,driver)
    local look = c.look_ahead+kart.speed*c.speed_look
    local x,z,target,p
    if ai.route then
        local r=ai.route
        local index,u,distance=nearest_on_route(r,kart.x,kart.z)
        local rx,rz,speed=route_point(r,index,u,math.max(3.5,2.5+kart.speed*.16))
        local past_exit=(current-r.exit_node)%#track.points
        if (index>=#r.points-1 and u>=.9) or distance>r.width/2+3
            or (past_exit>=1 and past_exit<#track.points/2) then ai.route=nil
        else x,z,target=rx,rz,speed*factor end
    end
    if not x then
        p = track.points[node]
        local remaining = p.length*(1-along)
        while remaining < look do
            node = node % #track.points+1
            p = track.points[node]
            remaining = remaining+p.length
        end
        local u = 1-(remaining-look)/p.length
        local lane = hazard_lane(track,current,ai.lane+wobble,kart.speed,time)
        for i, other in ipairs(karts) do
            if i ~= ai.id then
                local dx,dz = other.x-kart.x,other.z-kart.z
                local forward = dx*math.sin(kart.yaw)+dz*math.cos(kart.yaw)
                if forward > 0 and forward < 9 and dx*dx+dz*dz < 81 and math.abs(other.y-kart.y) < 3 then
                    lane = lane+(ai.id%2 == 0 and c.avoidance or -c.avoidance)
                end
            end
        end
        lane = util.clamp(lane,-(p.width or track.width)*0.25,(p.width or track.width)*0.25)
        x = p.x+p.dx*u+math.cos(p.yaw)*lane
        z = p.z+p.dz*u-math.sin(p.yaw)*lane
        target = p.speed*factor
    end
    local error = util.angle(util.atan2(x-kart.x,z-kart.z)-kart.yaw)
    ai.steer = util.clamp(error*c.steering,-1,1)
    if math.abs(error)>0.8 then target=target*c.corner_caution end
    if c.quality and driver then
        local gap=(karts[1] and karts[1].race_progress or 0)-(driver.progress or 0)
        target=target*(1+util.clamp(gap,-2,2)*(c.rubber_band or 0)/2)
    end
    kart.race_progress=driver and driver.progress or 0
    ai.throttle = kart.speed < target and 1 or 0
    ai.brake = kart.speed > target+(c.brake_margin or 3) and 0.35 or 0
    -- Optional tactical drift on authored sweepers; released at the end of the flagged zone.
    local here=track.points[current]
    if c.quality and drifts then
        local p=c.personalities[ai.id]
        drifts=ai.drift or chance(ai.id,lap or 0,math.floor(current/10))<p.drift_skill
    end
    ai.drift = (drifts and not ai.route and here.drift and kart.speed>11 and kart.grounded
        and (ai.drift or math.abs(ai.steer)>.25)) or false
    ai.jump = false
    return ai
end
return M
