local util=require "game.core.math"
local gimmicks=require "game.core.track.gimmicks"
local M={}
local function chance(id,lap,index) return ((id*7919+lap*104729+index*1299709)%1000)/1000 end
function M.nearest_on_route(r,x,z,next_gate)
    local best,index,u0=math.huge,1,0
    local first,last=1,#r.points-1
    if next_gate then first=math.min(last,math.max(1,next_gate-1));last=first end
    for i=first,last do
        local a,b=r.points[i],r.points[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local u=util.clamp(((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz),0,1)
        local d=(x-a.x-dx*u)^2+(z-a.z-dz*u)^2
        if d<best then best,index,u0=d,i,u end
    end
    return index,u0,math.sqrt(best)
end
-- Point `look` metres along a route polyline from (index,u); also interpolated point speed.
function M.route_point(r,index,u,look)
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
-- An airborne shortcut mouth may overlap the main line. A driver declining it
-- must clear that finite gate and the launch lip before returning to the line.
function M.safe_entry_lane(r,kart,track,range,margin)
    local air=r.ai_info and r.ai_info.air_start;local g=r.gates and r.gates[1]
    if not air or air>2 or not g then return end
    local dx,dz=kart.x-g.x,kart.z-g.z
    local forward=dx*g.nx+dz*g.nz
    local a=r.points[air];local finish=(a.x-g.x)*g.nx+(a.z-g.z)*g.nz+3
    if forward < -range or forward>finish or dx*dx+dz*dz>(range+finish)^2 then return end
    local p=track.points[r.node]
    local center=(g.x-p.x)*math.cos(p.yaw)-(g.z-p.z)*math.sin(p.yaw)
    local left,right=center-g.width/2-margin,center+g.width/2+margin
    local edge=(p.width or track.width)/2-margin
    if left>=-edge and left<=edge and (right>edge or math.abs(left)<math.abs(right)) then return left,-1 end
    if right>=-edge and right<=edge then return right,1 end
end
-- Choose routes ahead of each fork. Safe drivers rarely commit; aggressive ones usually do.
-- A route with a jump declares `ai_min_speed`: a driver that is too slow at the fork (traffic, a wall hit) stays on the main road
-- instead of falling short of the gap, and may still commit later inside the same 7-node window.
function M.legacy_route(ai,kart,track,node,lap,routes,driver)
    if ai.route then return end
    for index,r in ipairs(track.shortcuts or {}) do
        local before=(r.node-node)%#track.points
        local p=routes[r.id]
        if p and before>=1 and before<=7 and (not driver or driver.next_gate==r.entry_gate) then
            local key=r.id..":"..lap
            if ai.plan[key]==nil then ai.plan[key]=chance(ai.id,lap,index)<p end
            if ai.plan[key] and kart.speed>=(r.ai_min_speed or 0) then ai.route=r end
        end
    end
end
-- Hazards run on a deterministic clock, so a driver can predict whether one will be extended on
-- arrival and move to the free lane only then. Without a clock it always keeps clear. When both
-- sides of one row are closing (doom gates) only the centre stays open. Legacy pistons keep their
-- node-count ETA; newer hazard kinds use the real distance along the lap.
function M.hazard_lane(track,node,lane,speed,time)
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
return M
