local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local tuning=require "game.core.kart.tuning"
local M={}
function M.limit(curve,profile,p,kart)
    local t,w=profile.tuning,profile.handling
    local curvature=math.max(math.abs(curve),C.corner_curvature_floor)
    local steering=t.steering_strength*(kart.yaw_scale or 1)*C.corner_yaw_margin
    local yaw_speed=steering*t.steering_high_speed/curvature
    -- The shared controller can turn more sharply below top speed. Solve that
    -- speed-dependent steering curve rather than applying its high-speed limit everywhere.
    if yaw_speed<t.maximum_speed then
        yaw_speed=steering*t.steering_low_speed/(curvature+steering*(t.steering_low_speed-t.steering_high_speed)/t.maximum_speed)
    end
    local grip=C.corner_lateral_acceleration*(w.grip_multiplier or 1)*(kart.grip_scale or 1)
    return math.min(yaw_speed,math.sqrt(grip/curvature))*p.cornering
end
function M.plan(ai,kart,track,node,u,p,profile)
    profile=profile or {tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}}
    local t=profile.tuning
    -- Race pace: an AI driver uses only a share of the top-speed margin of a fast kart (never more than the kart can do), so the kart
    -- table does not decide the order of the field. A slow kart is simply slow. This only ever lowers the AI's target, never raises it.
    local multiplier=profile.handling.speed_multiplier or 1
    if multiplier>1 then multiplier=1+C.kart_speed_share*(multiplier-1) end
    local maximum=t.maximum_speed*multiplier
    if kart.boost_time>0 then maximum=math.min(t.maximum_boost_speed,maximum+kart.boost_strength) end
    local target=maximum;local distance=0;local i=node
    local decel=t.braking_force*p.braking
    local horizon=math.min(C.braking_horizon,math.max(35,kart.speed*kart.speed/(2*math.max(decel,4))+12))
    for _=1,#track.points do
        local point,d=track.points[i],track.ai_path[i]
        -- Skilled outside/apex/exit positioning uses the available road to open the effective turn radius.
        local curve=d.curvature/(1+math.abs(d.curvature)*d.width*C.corner_width_radius*p.precision)
        local limit=M.limit(curve,profile,p,kart)
        if ai.state=="DEFEND" or ai.state=="OVERTAKE" then limit=limit*(.94+.06*p.cornering) end
        if point.drift and p.drift and math.abs(d.curvature)<.045 then limit=limit*math.min(1.12,t.drift_steering) end
        -- Low authored speeds identify technical hazards/descent entries that curvature alone cannot describe.
        if point.speed<18 then
            local nextp=track.points[i%#track.points+1]
            local slope=math.abs((nextp.y or 0)-(point.y or 0))/math.max(point.length,1)
            local slope_margin=util.clamp((C.technical_slope_limit-slope)/(C.technical_slope_limit-C.technical_slope_start),0,1)
            local execution=1+C.technical_execution_gain*p.raw_skill*p.precision*p.braking*slope_margin
            limit=math.min(limit,point.speed*(.9+.1*p.raw_skill)*execution)
        end
        local braking_distance=math.max(0,distance-C.braking_buffer-kart.speed*p.reaction)
        target=math.min(target,math.sqrt(limit*limit+2*decel*braking_distance))
        distance=distance+point.length*(i==node and (1-u) or 1)
        if distance>horizon then break end
        i=i%#track.points+1
    end
    ai.braking_horizon=horizon;ai.cruise_speed=maximum
    return math.max(8,target)
end
function M.controls(ai,kart,target,p,profile,error)
    local t=profile and profile.tuning or tuning
    local forward=kart.vx*math.sin(kart.yaw)+kart.vz*math.cos(kart.yaw)
    local delta=target-forward
    local throttle,brake=0,0
    if delta>C.throttle_deadband then throttle=p.throttle
    elseif delta<-C.brake_deadband then
        local extra=kart.boost_time>0 and t.acceleration*1.5 or 0
        brake=util.clamp((-delta*5+extra)/(t.braking_force+extra),0,1)
    elseif kart.boost_time<=0 then throttle=util.clamp(.15+delta*.35,0,p.throttle) end
    if math.abs(error)>1.1 then throttle=math.min(throttle,.4) end
    ai.throttle,ai.brake=throttle,brake
end
-- Open routes can contain much tighter bends than the main road. Use the same
-- steering/braking capabilities before those bends rather than chasing their speeds.
function M.route(kart,r,index,u,p,profile,maximum)
    profile=profile or {tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}}
    local target,distance=maximum,0
    for i=index,#r.points-1 do
        local point,d=r.points[i],r.ai_path[i]
        local curve=d.curvature/(1+d.curvature*r.width*C.corner_width_radius*p.precision)
        local desired=point.speed*(.88+.12*p.cornering)
        -- Authored approach pace is a safety hint. Good execution can use earned
        -- speed on level road legs; bends, slopes and airborne entries retain limits.
        local nextp=r.points[i+1]
        local slope=math.abs((nextp.y or 0)-(point.y or 0))/math.max(d.length,1)
        if not point.air and not nextp.air then
            local confidence=util.clamp((C.technical_slope_limit-slope)/C.technical_slope_limit,0,1)
            confidence=confidence*util.clamp((C.route_execution_curvature_limit-d.curvature)/(C.route_execution_curvature_limit-C.route_execution_curvature_start),0,1)
            desired=desired*(1+C.technical_execution_gain*(p.raw_skill or p.cornering)*p.precision*p.braking*confidence)
        end
        if r.ai_info.air_start and i<=r.ai_info.air_start and distance<C.jump_plan_distance then desired=math.max(desired,r.ai_info.jump_speed+1) end
        local limit=math.min(desired,M.limit(curve,profile,p,kart))
        if point.air then limit=math.max(point.speed,r.ai_info.jump_speed+1) end
        local braking=math.max(0,distance-C.braking_buffer-kart.speed*p.reaction)
        target=math.min(target,math.sqrt(limit*limit+2*profile.tuning.braking_force*p.braking*braking))
        distance=distance+d.length*(i==index and (1-u) or 1)
        if distance>C.braking_horizon then break end
    end
    return target
end
return M
