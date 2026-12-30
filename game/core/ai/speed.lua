local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local tuning=require "game.core.kart.tuning"
local M={}
-- wx (optional, core/weather/response.lua): what this driver makes of a wet or snowy road. The kart's own grip and steering scales
-- already carry the real loss of the road; wx only decides how much of it the driver believes (grip_ratio) and how much room it leaves.
function M.limit(curve,profile,p,kart,wx)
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
    if wx and not wx.dry then grip=grip*wx.grip_ratio end
    local limit=math.min(yaw_speed,math.sqrt(grip/curvature))*p.cornering
    if wx and not wx.dry then limit=limit*wx.margin_scale end
    return limit
end
-- The speed a bend really allows on a wet or snowy road. The controller turns a kart no harder than the surface's lateral limit (weather/gameplay.lua `lat_limit`; a dry road has none), whatever the
-- driver believes, and it knows nothing of a wide line or of a drift that is over: a plan above it runs wide into the wall. `wx.hold` is that limit with the reserve every driver keeps.
function M.held(limit,curvature,wx)
    local hold=wx and not wx.dry and wx.hold
    return hold and math.min(limit,math.sqrt(hold/math.max(math.abs(curvature),C.corner_curvature_floor))) or limit
end
function M.plan(ai,kart,track,node,u,p,profile)
    profile=profile or {tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}}
    local t=profile.tuning
    local wx=ai.wx
    -- A fast kart's top-speed margin is only used up to ai.json kart_speed_share. Production fields never meet a fast kart (AI karts perform like the
    -- starter kart, see runtime.new), so this is a guard for hand-built sessions: it only ever lowers the target, never raises it.
    local multiplier=profile.handling.speed_multiplier or 1
    if multiplier>1 then multiplier=1+C.kart_speed_share*(multiplier-1) end
    local maximum=t.maximum_speed*multiplier
    if kart.boost_time>0 then maximum=math.min(t.maximum_boost_speed,maximum+kart.boost_strength) end
    -- On a slippery road every driver lifts a little off its cruise speed, the cautious most. Only on the road: a shortcut or a jump keeps its authored
    -- pace (base_cruise), because a ramp has a speed below which a kart does not clear it (the weather may not ask for the impossible).
    local base=maximum
    if wx and not wx.dry then maximum=maximum*wx.cruise_scale end
    local target=maximum;local distance=0;local i=node
    local decel=t.braking_force*p.braking*(wx and not wx.dry and wx.brake_factor or 1)       -- wet roads brake worse: the driver plans with what it believes the brakes do
    local buffer=C.braking_buffer+(wx and not wx.dry and wx.brake_buffer or 0)
    local horizon=math.min(C.braking_horizon,math.max(35,kart.speed*kart.speed/(2*math.max(decel,4))+12))
    for _=1,#track.points do
        local point,d=track.points[i],track.ai_path[i]
        -- Skilled outside/apex/exit positioning uses the available road to open the effective turn radius.
        local curve=d.curvature/(1+math.abs(d.curvature)*d.width*C.corner_width_radius*p.precision)
        local limit=M.limit(curve,profile,p,kart,wx)
        if ai.state=="DEFEND" or ai.state=="OVERTAKE" then limit=limit*(.94+.06*p.cornering) end
        if d.drift and p.drift and math.abs(d.curvature)<C.drift_curve_max*(wx and not wx.dry and wx.drift_band or 1) then limit=limit*math.min(1.12,t.drift_steering) end
        limit=M.held(limit,d.curvature,wx)
        -- Low authored speeds identify technical hazards/descent entries that curvature alone cannot describe.
        if point.speed<18 then
            local nextp=track.points[i%#track.points+1]
            local slope=math.abs((nextp.y or 0)-(point.y or 0))/math.max(point.length,1)
            local slope_margin=util.clamp((C.technical_slope_limit-slope)/(C.technical_slope_limit-C.technical_slope_start),0,1)
            local execution=1+C.technical_execution_gain*p.raw_skill*p.precision*p.braking*slope_margin
            limit=math.min(limit,point.speed*(.9+.1*p.raw_skill)*execution*(wx and not wx.dry and wx.speed_scale or 1))
        end
        local braking_distance=math.max(0,distance-buffer-kart.speed*p.reaction)
        target=math.min(target,math.sqrt(limit*limit+2*decel*braking_distance))
        distance=distance+point.length*(i==node and (1-u) or 1)
        if distance>horizon then break end
        i=i%#track.points+1
    end
    ai.braking_horizon=horizon;ai.cruise_speed=maximum;ai.base_cruise=base
    return math.max(8,target)
end
-- `hold` (optional, below `target`): the throttle target of a driver that lifts; the brakes keep the plan, so a lift never brakes on the straight.
function M.controls(ai,kart,target,p,profile,error,hold)
    local t=profile and profile.tuning or tuning
    local forward=kart.vx*math.sin(kart.yaw)+kart.vz*math.cos(kart.yaw)
    local delta=target-forward
    local reach=(hold or target)-forward
    local throttle,brake=0,0
    if reach>C.throttle_deadband then throttle=p.throttle
    elseif delta<-C.brake_deadband then
        local extra=kart.boost_time>0 and t.acceleration*1.5 or 0
        brake=util.clamp((-delta*5+extra)/(t.braking_force+extra),0,1)
    elseif kart.boost_time<=0 then throttle=util.clamp(.15+reach*.35,0,p.throttle) end
    if math.abs(error)>1.1 then throttle=math.min(throttle,.4) end
    ai.throttle,ai.brake=throttle,brake
end
-- Open routes can contain much tighter bends than the main road. Use the same
-- steering/braking capabilities before those bends rather than chasing their speeds.
function M.route(kart,r,index,u,p,profile,maximum,wx)
    profile=profile or {tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}}
    local target,distance=maximum,0
    local decel=profile.tuning.braking_force*p.braking*(wx and not wx.dry and wx.brake_factor or 1)
    local buffer=C.braking_buffer+(wx and not wx.dry and wx.brake_buffer or 0)
    for i=index,#r.points-1 do
        local point,d=r.points[i],r.ai_path[i]
        local curve=d.curvature/(1+d.curvature*r.width*C.corner_width_radius*p.precision)
        local desired=point.speed*(.88+.12*p.cornering)*(wx and not wx.dry and wx.speed_scale or 1)       -- wet: the authored pace of the route, scaled by sqrt(grip)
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
        local limit=M.held(math.min(desired,M.limit(curve,profile,p,kart,wx)),d.curvature,wx)
        if point.air then limit=math.max(point.speed,r.ai_info.jump_speed+1) end
        local braking=math.max(0,distance-buffer-kart.speed*p.reaction)
        target=math.min(target,math.sqrt(limit*limit+2*decel*braking))
        distance=distance+d.length*(i==index and (1-u) or 1)
        if distance>C.braking_horizon then break end
    end
    return target
end
return M
