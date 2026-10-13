-- Existing routes/ramps supply entry, speed and landing geometry. Optional ai_hint refines risk.
local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local nav=require "game.core.ai.navigation"
local random=require "game.core.ai.random"
local traffic=require "game.core.ai.traffic"
local tuning=require "game.core.kart.tuning"
local speed=require "game.core.ai.speed"
local route_cost=require "game.core.ai.route_cost"
local query=require "game.core.track.query"
local M={}
local function jump_speed(route,track)
    local required=0
    for i=1,#route.points-1 do
        local a,b=route.points[i],route.points[i+1]
        if a.air and (i==1 or not route.points[i-1].air) then
            local landing=i+1
            while landing<#route.points and route.points[landing].air do landing=landing+1 end
            b=route.points[landing]
            local ramp,best=nil,math.huge
            for _,candidate in ipairs(track.ramps or {}) do
                local f=candidate.frame
                local distance=(f.x-a.x)^2+(f.z-a.z)^2
                if (candidate.route==route.id or distance<(candidate.length+route.width)^2) and distance<best then ramp,best=candidate,distance end
            end
            if ramp then
                -- Use the physical landing strip and road height, before the later route exit.
                for _,zone in ipairs(track.landing_zones or {}) do
                    if zone.ramp==ramp.id then
                        local p=track.points[zone.node];local forward=(zone.start+zone.finish)/2
                        local x=p.x+math.sin(p.yaw)*forward+math.cos(p.yaw)*zone.offset
                        local z=p.z+math.cos(p.yaw)*forward-math.sin(p.yaw)*zone.offset
                        local node,u,distance=query.nearest(track,x,z,b.y)
                        if distance<=(track.points[node].width or track.width)/2 then
                            b={x=x,z=z,y=query.height(track,node,u)};break
                        end
                    end
                end
                local gravity=9.81*tuning.gravity_multiplier
                local f=ramp.frame
                local launch_x=f.x+math.sin(f.yaw)*ramp.length/2+math.cos(f.yaw)*(ramp.offset or 0)
                local launch_z=f.z+math.cos(f.yaw)*ramp.length/2-math.sin(f.yaw)*(ramp.offset or 0)
                local discriminant=ramp.impulse^2+2*gravity*(f.y+(ramp.height or 0)-(b.y or 0))
                local flight=discriminant>=0 and (ramp.impulse+math.sqrt(discriminant))/gravity or 0
                local distance=math.sqrt((b.x-launch_x)^2+(b.z-launch_z)^2)
                required=math.max(required,flight>0 and distance/flight+C.jump_landing_speed_margin or math.huge)
            end
        end
    end
    return required
end
function M.prepare(track)
    for _,r in ipairs(track.shortcuts or {}) do
        local length,risk,air_start=0,r.kind=="drop" and .7 or r.kind=="bridge" and .55 or .25,nil
        r.ai_path={}
        for i=1,#r.points-1 do
            local a,b=r.points[i],r.points[i+1]
            local leg=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
            local curve=0;local c=r.points[i+2]
            if c then
                local next_length=math.sqrt((c.x-b.x)^2+(c.z-b.z)^2)
                local angle=util.angle(util.atan2(c.x-b.x,c.z-b.z)-util.atan2(b.x-a.x,b.z-a.z))
                curve=math.abs(angle)/math.max(1,(leg+next_length)/2)
            end
            r.ai_path[i]={length=leg,curvature=curve}
            length=length+leg
            if a.air then risk=math.max(risk,.85);air_start=air_start or i end
        end
        local hint=r.ai_hint or {}
        local launch=jump_speed(r,track)
        local gain,resource_gain=route_cost.estimate(track,r)
        r.ai_info={length=length,gain=hint.time_gain or gain,resource_gain=resource_gain,
            risk=hint.risk or risk,min_speed=math.max(hint.min_speed or r.ai_min_speed or 0,launch),jump_speed=launch,
            skill=hint.skill_requirement or 0,air_start=air_start}
    end
end
function M.think(ai,kart,track,node,p,lap,driver,time)
    ai.jump_approach=nil
    ai.route_candidate=nil
    ai.boost_reserve=false
    ai.safe_entry_blocked=nil
    if not ai.route then
        for index,r in ipairs(track.shortcuts or {}) do
            local distance=(track.points[r.node].distance-track.points[node].distance)%track.length;local info=r.ai_info
            if distance>0 and distance<(info.jump_speed>tuning.maximum_speed and track.length/2 or C.jump_boost_reserve_distance) then
                local key=r.id..":"..lap
                if ai.plan[key]==nil then
                    local stage=(lap or 0)/track.laps
                    local chase=driver and driver.position>3 and .15+stage*.2 or -.1
                    local value=util.clamp(info.gain/2+C.route_min_gain,0,1)
                    local chance=(p.routes[r.id] or 0)*value*(1+chase)*(.6+.4*p.risk)
                    if info.risk>.5 then chance=chance*(.3+.7*p.jump_skill) end
                    chance=util.clamp(chance,0,1)
                    -- Skilled drivers reliably exploit valuable safe routes; risk and personality still matter.
                    chance=chance+(1-chance)*value*p.shortcut_skill*p.shortcut_skill*(1-info.risk)
                    ai.plan[key]=p.shortcut_skill>=info.skill and random.choice(ai.seed,ai.id,lap,index)<chance
                end
                if ai.plan[key] and distance<C.jump_boost_reserve_distance and distance>C.route_plan_distance and info.jump_speed>tuning.maximum_speed and not kart.boost_ready and kart.boost_time<distance/math.max(kart.speed,1) then ai.plan[key]=false end
                if ai.plan[key] and info.jump_speed>tuning.maximum_speed then ai.boost_reserve=true end
                if distance<C.route_plan_distance and (not driver or driver.next_gate==r.entry_gate) then
                    local entry=r.points[1];local yaw=track.points[r.node].yaw
                    local lane=(entry.x-track.points[r.node].x)*math.cos(yaw)-(entry.z-track.points[r.node].z)*math.sin(yaw)
                    local safe=traffic.clear(ai,lane,math.min(20,distance+5),5,ai.clearance or C.kart_clearance)
                    if ai.plan[key] and safe and ai.state~="OVERTAKE" then
                        ai.route_candidate=r
                        local heading=util.atan2(r.points[2].x-entry.x,r.points[2].z-entry.z)
                        if distance<C.route_abort_distance and (kart.speed<info.min_speed or math.abs(util.angle(heading-kart.yaw))>C.jump_entry_angle) then
                            ai.plan[key]=false;ai.route_candidate=nil;ai.reason="unsafe shortcut approach"
                        elseif distance<math.max(C.route_entry_look_min,kart.speed*C.route_entry_look_time) and kart.speed>=info.min_speed then
                            ai.route=r;ai.route_state=nil;ai.route_entered=false;ai.route_validated=false;ai.route_since=time;ai.state="SHORTCUT";ai.reason="time gain and safe entry";break
                        end
                    elseif distance<C.route_abort_distance and (not safe or kart.speed<info.min_speed) then ai.plan[key]=false end
                end
            end
        end
    end
    if ai.route then
        local r=ai.route
        local distance=(track.points[r.node].distance-track.points[node].distance)%track.length
        if not ai.route_validated and distance<C.route_abort_distance and kart.speed<r.ai_info.min_speed then
            ai.plan[r.id..":"..lap]=false;ai.route=nil;ai.reason="lost required jump speed"
        else ai.jump_approach=r.ai_info.risk>.5;return end
    end
    if not ai.route_candidate then
        for _,r in ipairs(track.shortcuts or {}) do
            -- Choose a free safe corridor before upstream ramps restrict lane changes.
            local lane,side;if not ai.plan[r.id..":"..lap] then lane,side=nav.safe_entry_lane(r,kart,track,C.jump_boost_reserve_distance,C.kart_clearance) end
            if lane then
                local free=traffic.merge_lane(ai,lane,side,(track.points[node].width or track.width)/2-tuning.radius-.45,ai.clearance or C.kart_clearance)
                ai.safe_entry_blocked=side*((ai.lateral or ai.lane)-lane)<-.5 and not free;lane=free or lane
                ai.jump_approach=true;ai.jump_lane=lane;ai.jump_ramp=nil
                ai.reason="clear the declined jump entrance";return
            end
        end
    end
    -- Stone ramps have solid cheeks inside the plank edges: a kart that lines up late meets the end of one head-on. The lane changes at C.lane_rate, so the plan distance grows with the speed
    -- (a boosted approach at 35 m/s needs a 6 m shift over about 80 m).
    local plan=C.jump_plan_distance
    if track.palette and track.palette.masonry then plan=math.max(plan,kart.speed*3.4) end
    local best,meters=nil,plan
    for _,r in ipairs(track.ramps or {}) do
        if r.node then
            local paired=false
            for _,other in ipairs(track.ramps) do if other.node==r.node and other.variant=="normal" then paired=true end end
            local distance=(track.points[r.node].distance-track.points[node].distance)%track.length
            if not paired and r.variant=="risk" and not (r.ai_hint and r.ai_hint.required) and distance<30 and distance>0 then
                local lane=(r.offset or 0)-r.width/2-1.3
                if traffic.clear(ai,lane,12,5,ai.clearance or C.kart_clearance) then
                    ai.jump_approach=true;ai.jump_lane=lane;ai.jump_ramp=nil;ai.reason="stay clear of optional shortcut ramp"
                end
            elseif (paired or r.variant~="risk" or (r.ai_hint and r.ai_hint.required)) and distance<meters and distance>0 then best,meters=r,distance end
        end
    end
    if not best then return end
    -- Paired normal/risk ramps: choose once per lap, never switch during the approach.
    local selected=best
    for index,r in ipairs(track.ramps) do
        if r.node==best.node and r.variant=="risk" and random.choice(ai.seed,ai.id,lap,index+100)<p.jump_skill*p.risk*.45
            and (not driver or driver.position>1) then selected=r end
    end
    local hint=selected.ai_hint or {}
    local lane=hint.preferred_position or selected.offset or 0
    if p.jump_skill<(hint.skill_requirement or 0) or kart.speed<(hint.min_speed or 0) then
        for _,r in ipairs(track.ramps) do if r.node==selected.node and r.variant=="normal" then selected=r;lane=r.offset or 0 end end
    end
    if traffic.clear(ai,lane,math.min(meters+5,18),5,ai.clearance or C.kart_clearance) then
        ai.jump_approach=true;ai.jump_lane=lane;ai.jump_ramp=selected;ai.state="JUMP_APPROACH";ai.reason="align before ramp"
    end
end
function M.flight(kart,track)
    if kart.grounded or not kart.ramp then return end
    for _,zone in ipairs(track.landing_zones or {}) do
        if zone.ramp==kart.ramp then
            local p=track.points[zone.node];local forward=(zone.start+zone.finish)/2
            return p.x+math.sin(p.yaw)*forward+math.cos(p.yaw)*zone.offset,
                p.z+math.cos(p.yaw)*forward-math.sin(p.yaw)*zone.offset
        end
    end
end
function M.route(ai,kart,track,node,p,maximum,profile)
    local r=ai.route;if not r then return end
    local state=ai.route_state
    if state and state.active~=r then
        -- The route failed (a crate or wall hit, a contact). A kart that is still between the walls of a corridor drives out along the corridor;
        -- steering at the main line from there only pins it against the corridor wall until the stuck rule resets it (12-kart fields lost ~15 s a time).
        local fi,fu,fd=nav.nearest_on_route(r,kart.x,kart.z)
        if r.kind~="corridor" or fd>r.width/2+.5 or (fi>=#r.points-1 and fu>=.9) then ai.route=nil;ai.route_state=nil;return end
        state=nil;ai.route_state=nil
    end
    local index,u,distance=nav.nearest_on_route(r,kart.x,kart.z,state and state.next)
    if index>1 or u>.15 then ai.route_entered=true end
    -- On layered jumps the nearest main-road node may already be beyond the exit.
    -- Route projection, not that unrelated nearest node, determines completion.
    if (index>=#r.points-1 and u>=.9) or (distance>r.width/2+3 and (ai.route_entered or ai.time-(ai.route_since or 0)>2.5)) then
        ai.route=nil;return
    end
    local approach=r.ai_info.jump_speed>tuning.maximum_speed and r.points[index+1].air and not r.points[index].air
    local look=math.max(approach and math.min(C.look_max,kart.speed*C.route_entry_look_time) or C.route_look_min,(C.route_look_base+kart.speed*C.route_look_speed)/(1+r.ai_path[index].curvature*C.look_curvature_reduction))
    -- The progress projection remains gate-ordered. Steering can preview the next
    -- bend within the corridor width, instead of reacting at a tiny leg's endpoint.
    if state and not approach then look=math.min(look,r.ai_path[index].length*(1-u)+r.width/2) end
    local x,z,target=nav.route_point(r,index,u,look)
    ai.state="SHORTCUT";ai.reason="follow committed route";ai.target=r.id
    target=speed.route(kart,r,index,u,p,profile,maximum)
    -- Entry-speed requirements do not prohibit braking for a tight bend inside a route.
    if r.ai_info.jump_speed>0 and r.points[index].air then target=math.max(target,math.min(maximum,r.ai_info.jump_speed+1)) end
    return x,z,target
end
return M
