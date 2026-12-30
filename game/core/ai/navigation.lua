local util=require "game.core.math"
local gimmicks=require "game.core.track.gimmicks"
local tuning=require "game.core.kart.tuning"
local C=require "game.content.foundation.ai"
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
-- The calibration driver scales the pace of the road by its personality (up to 1.7) and brakes only `margin` above its target: it never slows for a bend that has to be braked for. A route that has one says so
-- (`brake_for={first point,last point,m/s}`, Sprint 6 T04-T05, the Anvil Passage). The race AI does not read this, it plans its own pace.
function M.brake_for(r,index,u,speed,target,margin)
    local b=r.brake_for;if not b or index>=b[2] or speed<=b[3] then return target end
    local ahead=-u*r.ai_path[index].length
    for i=index,b[1]-1 do ahead=ahead+r.ai_path[i].length end
    return ahead<(speed*speed-b[3]*b[3])/16+2 and math.min(target,b[3]-margin-.1) or target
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
-- node-count ETA; newer hazard kinds use the real distance along the lap. A hazard on a shortcut deck (`route`) is not on the road and a
-- practice zone (`verge`, F05-T11) only covers the shoulder: nobody dodges either of them.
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
        if not h.route and not h.verge and before<=11 and before<nearest and blocked(h,before) then best,nearest,side=-h.side*2.2,before,h.side end
    end
    if best then
        for _,h in ipairs(track.timed_hazards or {}) do
            local before=ahead(h)
            if not h.route and not h.verge and h.side==-side and before<=11 and math.abs(before-nearest)<=1 and blocked(h,before) then return 0 end
        end
    end
    return best or lane
end
-- A kart that cannot leave the road in time (traffic beside it, or too far from the free lane for the lane change to finish) must not simply drive into a
-- hazard that will be live when it arrives: it arrives just after the hazard has retracted. hazard_exposure answers for the earliest timed hazard that will
-- strike the road at `lateral` within C.hazard_wait_time seconds: the hazard, its distance, the seconds from now until it has retracted, and the metres
-- the kart would have to move sideways to be clear. The footprint is the one the lane choice uses (the reach from the wall while the hazard is live, plus
-- the kart radius); nil when nothing threatens the kart.
local function footprint_edge(track,h,reach)
    local p=track.points[h.node]
    return (p.width or track.width)/2+(p.shoulder or track.shoulder)-.25-reach-tuning.radius
end
function M.hazard_exposure(track,node,lateral,speed,time)
    if time==nil then return nil end
    local points=track.points
    local best,best_d,best_wait,best_shift
    for _,h in ipairs(track.timed_hazards or {}) do
        -- The solid reaches half its length plus the kart radius before its own centre: that leading edge is what the kart must reach after the hazard has retracted.
        local front=(points[h.node].distance-points[node].distance)%track.length-((h.length or 4)/2+tuning.radius)
        local eta=front/math.max(speed,C.hazard_wait_floor)
        if not h.route and front>0 and front<track.length/2 and eta<=C.hazard_wait_time and (not best_d or front<best_d) then
            -- Is the hazard live at any moment within a third of a second of the kart's arrival? Then the safe time is the end of that live window.
            local start,reach
            for dt=-.35,.35,.05 do
                local e=gimmicks.extent(h,time+eta+dt)
                if e>0 and h.side*lateral>footprint_edge(track,h,e) then start=start or eta+dt;reach=math.max(reach or 0,e) end
            end
            if start then
                local wait=start
                while wait<start+h.period and gimmicks.extent(h,time+wait)>0 do wait=wait+.05 end
                best,best_d,best_wait,best_shift=h,front,wait+C.hazard_wait_margin,h.side*lateral-footprint_edge(track,h,reach)
            end
        end
    end
    return best_d,best_wait,best_shift,best
end
-- The stateful side of the same rule, one gate per kart: once a kart has to wait for a hazard it keeps a single arrival time (so it does not slow down, see the
-- threat vanish at the lower speed, speed up again and arrive as the next cycle goes live) until it is clear of the footprint, at the hazard or on time.
-- Returns the speed to hold, or nil. `blocked` says traffic beside the kart stops the lane change; `rate` is the lane change speed in metres per second.
function M.hazard_gate(ai,track,node,lateral,speed,time,rate,blocked)
    local gate=ai.hazard_gate
    if gate then
        local h=gate.hazard
        local front=(track.points[h.node].distance-track.points[node].distance)%track.length-((h.length or 4)/2+tuning.radius)
        if front<=.5 or front>track.length/2 or time>=gate.t_safe or h.side*lateral<=footprint_edge(track,h,h.reach)-.1 then ai.hazard_gate=nil
        else return math.max(C.hazard_wait_floor,front/math.max(.15,gate.t_safe-time)) end
    end
    local front,wait,shift,h=M.hazard_exposure(track,node,lateral,speed,time)
    if not front then return nil end
    local eta=front/math.max(speed,C.hazard_wait_floor)
    if not blocked and shift/math.max(rate,.1)+.25<eta then return nil end         -- the lane change will be done in time
    ai.hazard_gate={hazard=h,t_safe=time+wait}
    ai.stats.hazard_yields=(ai.stats.hazard_yields or 0)+1
    return math.max(C.hazard_wait_floor,front/wait)
end
-- Launch ramps stand on the road as stone bodies with solid cheeks inside the plank edges (track_geometry.ramp_supports). A driver that does not line up for a ramp must not graze one: the
-- fixed lane of calibration driver 1 ran exactly along a plank edge and stopped dead on a cheek. From RAMP_REACH metres before the ramp (blended in over the last RAMP_BLEND of them) the lane
-- moves to the nearest lane that is a kart radius plus RAMP_MARGIN clear of every plank of that ramp group. `take` (the legacy calibration driver, which has no jump planning) instead takes
-- the safe ramp when its lane is already on the plank: it drives to the middle of the plank and jumps, as the old edge graze did by accident.
local RAMP_REACH,RAMP_BLEND,RAMP_MARGIN=36,22,1.7      -- the margin includes the lane-tracking error (about half a metre) beside a solid cheek
function M.ramp_lane(track,node,lane,take,speed)
    if not (track.palette and track.palette.masonry) then return lane end         -- only the stone ramps have cheeks
    local points=track.points
    local here,done=points[node].distance,{}
    for _,r in ipairs(track.ramps or {}) do
        if r.node and not r.route and not done[r.node] then
            done[r.node]=true
            local d=(points[r.node].distance-here)%track.length
            if d>track.length/2 then d=d-track.length end
            local reach=0
            for _,o in ipairs(track.ramps) do if o.node==r.node then reach=math.max(reach,o.length/2) end end
            local look=math.max(RAMP_REACH,(speed or 0)*3.4)            -- the lane changes at a fixed rate: a fast kart needs a longer run
            local blend=math.max(RAMP_BLEND,look*.6)
            if d<reach+look and d>-reach-2 then
                local w=d<=reach+look-blend and 1 or util.clamp((reach+look-d)/blend,0,1)
                local blocked={}
                for _,o in ipairs(track.ramps) do
                    if o.node==r.node then
                        local offset=o.offset or 0
                        if take and o.variant=="normal" and math.abs(lane-offset)<=o.width/2 then return lane+(offset-lane)*w end
                        blocked[#blocked+1]={offset-o.width/2-RAMP_MARGIN,offset+o.width/2+RAMP_MARGIN}
                    end
                end
                local function free(v) for _,b in ipairs(blocked) do if v>b[1]+1e-6 and v<b[2]-1e-6 then return false end end return true end
                if not free(lane) then
                    local edge=math.max(0,(points[node].width or track.width)/2-.85-.45)
                    local target,distance
                    for _,b in ipairs(blocked) do
                        for _,v in ipairs({b[1],b[2]}) do
                            if math.abs(v)<=edge and free(v) and (not distance or math.abs(v-lane)<distance) then target,distance=v,math.abs(v-lane) end
                        end
                    end
                    if target then return lane+(target-lane)*w end
                end
            end
        end
    end
    return lane
end
-- True when a lane is clear of every ramp body the kart is about to reach.
function M.ramp_free(track,node,lane,speed)
    return math.abs(M.ramp_lane(track,node,lane,false,speed)-lane)<.05
end
return M
