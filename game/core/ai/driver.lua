local util=require "game.core.math"
local query=require "game.core.track.query"
local quality=require "game.core.ai.quality"
local path=require "game.core.ai.path"
local speed=require "game.core.ai.speed"
local nav=require "game.core.ai.navigation"
local traffic=require "game.core.ai.traffic"
local pace=require "game.core.ai.pace"
local mistakes=require "game.core.ai.mistakes"
local recovery=require "game.core.ai.recovery"
local special=require "game.core.ai.special"
local random=require "game.core.ai.random"
local response=require "game.core.weather.response"
local C=require "game.content.foundation.ai"
local tuning=require "game.core.kart.tuning"
local M={}
local defaults={look_ahead=6,speed_look=.34,steering=2,corner_caution=.65,avoidance=1.1}
local default_profile={tuning=tuning,handling={speed_multiplier=1,grip_multiplier=1}}
function M.new(id)
    return {id=id,lane=(((id-1)%5)-2)*.65,throttle=0,brake=0,steer=0,drift=false,
        plan={},near={},stats={},state="RACE_LINE",reason="grid",pass_side="NONE"}
end
function M.bind(session)
    if not session.ai_config.quality then return end
    local events=require "game.core.audio.events"
    events.on(session.bus,"significant_collision",function(data) session.ai[data.driver_id].contact_time=session.clock.time end)
    events.on(session.bus,"special_route_enter",function(data)
        local ai=session.ai[data.driver_id]
        local route=session.routes[data.driver_id].active
        -- Flared mouths can overlap the main road. An incidental crossing must
        -- not force an unprepared kart into a narrow alternative corridor.
        if ai.route or ai.route_candidate then
            ai.route=route;ai.route_state=session.routes[data.driver_id]
            ai.route_entered=true;ai.route_validated=true;ai.route_since=session.clock.time
        end
    end)
end
-- Authored numeric pace configs remain available to the existing track calibration probes.
local function legacy(ai,kart,track,karts,c,lap,time,driver)
    local personality=c.personalities and c.personalities[ai.id]
    local factor=type(personality)=="table" and (personality.speed or 1) or personality or (.91+ai.id*.015)
    local drifts=type(personality)=="table" and personality.drift or false
    local routes=type(personality)=="table" and personality.routes or {}
    local node,u=query.nearest(track,kart.x,kart.z,kart.y);local current=node
    nav.legacy_route(ai,kart,track,node,lap or 0,routes,driver)
    local x,z,target
    if ai.route then
        local r=ai.route;local index,along,distance=nav.nearest_on_route(r,kart.x,kart.z)
        local past=(current-r.exit_node)%#track.points
        local reach=(r.entry_width or r.width)/2+3
        if index<=2 then          -- the flared mouth: a route that starts in a lane beside the road centre line is that far from a bot that has just committed to it (and a bot on the other side of the centre line is the lane's offset further)
            local n,e=track.points[r.node],r.points[1]
            reach=reach+math.abs((e.x-n.x)*math.cos(n.yaw)-(e.z-n.z)*math.sin(n.yaw))
        end
        if (index>=#r.points-1 and along>=.9) or distance>reach or (past>=1 and past<#track.points/2) then ai.route=nil
        else x,z,target=nav.route_point(r,index,along,math.max(3.5,2.5+kart.speed*.16));target=target*factor;target=nav.brake_for(r,index,along,kart.speed,target,c.brake_margin or 3) end
    end
    if not x then
        local look=c.look_ahead+kart.speed*c.speed_look
        local lane=nav.ramp_lane(track,current,nav.hazard_lane(track,current,ai.lane,kart.speed,time),true,kart.speed)
        for id,k in ipairs(karts) do
            local dx,dz=k.x-kart.x,k.z-kart.z;local f=dx*math.sin(kart.yaw)+dz*math.cos(kart.yaw)
            if id~=ai.id and f>0 and f<9 and dx*dx+dz*dz<81 and math.abs(k.y-kart.y)<3 then lane=lane+(ai.id%2==0 and c.avoidance or -c.avoidance) end
        end
        local p=track.points[node];local left=p.length*(1-u)
        while left<look do node=node%#track.points+1;p=track.points[node];left=left+p.length end
        u=1-(left-look)/p.length;lane=util.clamp(lane,-(p.width or track.width)*.25,(p.width or track.width)*.25)
        x,z,target=p.x+p.dx*u+math.cos(p.yaw)*lane,p.z+p.dz*u-math.sin(p.yaw)*lane,p.speed*factor
    end
    local error=util.angle(util.atan2(x-kart.x,z-kart.z)-kart.yaw)
    ai.steer=util.clamp(error*c.steering,-1,1)
    if math.abs(error)>.8 then target=target*c.corner_caution end
    ai.throttle=kart.speed<target and 1 or 0;ai.brake=kart.speed>target+(c.brake_margin or 3) and .35 or 0
    ai.drift=(drifts and not ai.route and track.points[current].drift and kart.speed>11 and kart.grounded and (ai.drift or math.abs(ai.steer)>.25)) or false
    ai.jump=false;return ai
end
function M.step(ai,kart,track,karts,config,lap,time,driver,dt,profile)
    local c,wobble=quality.adjust(config or defaults,ai,time)
    if not c.quality then return legacy(ai,kart,track,karts,c,lap,time,driver) end
    dt=dt or 1/60;time=time or (ai.time or 0)+dt;profile=profile or default_profile;ai.time=time
    if not track.ai_path then path.prepare(track);special.prepare(track) end
    if not ai.random then
        ai.seed=c.seed;ai.key=c.identity or ai.id;ai.random=random.seed(c.seed,ai.key);ai.next_decision=time      -- the stream follows the driver's identity, not the grid slot
        local n,u=query.nearest(track,kart.x,kart.z,kart.y);ai.lane=path.lateral(track,n,u,kart)
        -- Reaction to the green light: seeded per entrant, quicker for sharp and eager drivers, slower on the forgiving difficulties.
        -- A human holding the throttle through the countdown still launches first.
        ai.launch_at=time+c.reaction*(C.launch_floor+C.launch_spread*random.next(ai))*(1.15-.3*c.aggression)
        -- Each entrant keeps its own small lane preference on open road, so the field does not all follow one line into the first corner.
        ai.line_bias=(random.next(ai)*2-1)*C.line_variety*(.55+.45*c.aggression)
    end
    local node,u,distance=path.locate(ai,kart,track);ai.node=node;ai.along=u
    ai.lap=lap or 0
    ai.final_lap=track.laps~=nil and (lap or 0)>=track.laps-1
    ai.last_stretch=ai.final_lap and track.length-track.points[node].distance<C.final_stretch
    local curve=path.corner(track,node,u,math.max(12,kart.speed*.75))
    if time>=ai.next_decision then
        response.update(ai,c.weather)         -- what this driver makes of the road today (a dry road: every term neutral)
        traffic.scan(ai,kart,karts,track,node,u)
        pace.sense(ai,kart,karts,track)
        pace.update(ai,c,c.decision_interval)         -- the gaps in the running order, followed with a short lag
        pace.apply(ai,c)                              -- a chasing driver drives nearer to its kart's limit (a no-op while the strength is 0)
        ai.following_distance=c.following_distance
        -- Race stage (0 start .. 1 flag) and the ground lost lately: a slow memory of the best position, in places lost (capped at three).
        ai.stage=track.laps and track.laps>0 and math.min(1,((lap or 0)+node/#track.points)/track.laps) or 0
        if driver and driver.position then
            local best=ai.best_position or driver.position
            if driver.position<best then best=driver.position else best=best+(driver.position-best)*math.min(1,c.decision_interval/C.grit_memory) end
            ai.best_position=best;ai.lost_ground=math.min(1,math.max(0,(driver.position-best)/3))
        end
        special.think(ai,kart,track,node,c,lap or 0,driver,time)
        local ideal=track.ai_path[node].lane*c.precision+wobble+(ai.line_bias or 0)/(1+math.abs(curve)*C.line_curve_fade)
        if track.points[node].speed<18 then ideal=0 end
        if ai.route_candidate then ideal=0 end
        traffic.think(ai,kart,track,node,c,time,ideal,curve)
        if ai.jump_approach and not ai.route then
            ai.target_lane=ai.jump_lane;ai.state=ai.safe_entry_blocked and "YIELD" or "JUMP_APPROACH"
            if ai.safe_entry_blocked then ai.reason="wait for safe jump bypass" end
        end
        mistakes.think(ai,kart,c,time,c.decision_interval,curve)
        ai.planned_speed=speed.plan(ai,kart,track,node,u,c,profile)
        ai.stats.decisions=(ai.stats.decisions or 0)+1
        ai.next_decision=time+c.decision_interval
        if not ai.staggered then ai.next_decision=ai.next_decision+c.decision_interval*ai.id/#karts;ai.staggered=true end
    end
    local target=ai.planned_speed or 12;local lane=ai.target_lane or ai.lane
    if ai.safe_entry_blocked then target=0 end
    if ai.route_candidate and not ai.route then
        local r=ai.route_candidate
        if r.ai_info.min_speed>(r.points[1].speed or target) then target=math.min(ai.base_cruise or ai.cruise_speed or target,r.ai_info.min_speed+1)
        else target=math.min(target,r.points[1].speed or target) end
    end
    lane=mistakes.line(ai,lane)
    local edge=math.max(0,track.ai_path[node].width/2-.85-.45)
    lane=response.puddle_lane(ai,track,node,lane,kart.speed,edge,curve)        -- standing water on the line: a driver that can leave it cheaply does (weather/response.lua)
    -- A held hazard-side line (ai/revenge.lua) is safe by construction and is not given up for the usual dodge toward the free lane.
    local before_dodge=lane
    local plan=ai.hazard_plan
    if plan and time>=plan.finish then ai.hazard_plan,plan=nil,nil end        -- an expired plan must not switch the usual dodge off in a later, ordinary defence
    if not (plan and (ai.state=="DEFEND" or ai.state=="OVERTAKE")) then lane=nav.hazard_lane(track,node,lane,kart.speed,time) end
    ai.hazard_dodging=lane~=before_dodge
    if not ai.jump_approach and not ai.route then lane=nav.ramp_lane(track,node,lane,false,kart.speed) end        -- a driver that does not take a ramp passes beside its stone cheeks
    lane=util.clamp(lane,-edge,edge)
    -- A kart that yields keeps its own place, clamped to the road: pushed wide, it used to hold the place it had drifted to, ran along the shoulder at 15 m/s and was set back after 3 s.
    local blocked=false
    if not traffic.clear(ai,lane,C.side_window,C.side_window,ai.clearance or C.kart_clearance)
        or not traffic.crossing_clear(ai,lane,ai.clearance or C.kart_clearance) then lane=util.clamp(ai.lateral or ai.lane,-edge,edge);blocked=true end
    -- A hazard dodge is a decision to leave the road's closing side now, so it uses the quick lane rate; the ordinary return to the racing line stays slow.
    local rate=((ai.state=="RACE_LINE" and not ai.hazard_dodging and not ai.puddle_dodging) and C.lane_return_rate or C.lane_rate)*dt
    -- A hazard that will be live where this kart cannot get out of in time (traffic beside it, or too far from the free lane) is not driven into: the kart
    -- arrives just after the hazard retracts (docs/rivalry.md section 7). It applies to every driver and every opponent alike, and it is what keeps a
    -- squeeze beside a hazard avoidable.
    ai.hazard_wait=nil
    if not ai.route and track.timed_hazards and #track.timed_hazards>0 then ai.hazard_wait=nav.hazard_gate(ai,track,node,ai.lateral or ai.lane,kart.speed,time,rate/dt,blocked) end
    ai.lane=ai.lane+util.clamp(lane-ai.lane,-rate,rate)
    if not ai.route and not ai.route_candidate and not ai.jump_approach then target=response.puddle_speed(ai,track,node,kart.speed,ai.lane,target) end       -- water it cannot avoid: lift before it, by temperament
    local look=util.clamp((c.look_ahead+kart.speed*c.speed_look)/(1+math.abs(curve)*C.look_curvature_reduction),C.look_min,C.look_max)
    if track.points[node].speed<18 then look=math.min(look,8) end
    local x,z=path.sample(track,node,u,look,ai.lane)
    local rx,rz,rt=special.route(ai,kart,track,node,c,ai.base_cruise or ai.cruise_speed or profile.tuning.maximum_speed,profile)
    if rx then x,z,target=rx,rz,rt end
    if not ai.route then local jx,jz=special.flight(kart,track);if jx then x,z=jx,jz end end
    -- Route planning must not erase timing errors; immediate traffic safety still wins.
    target=mistakes.speed(ai,target)
    if ai.ramp_speed then target=math.min(target,ai.ramp_speed) end
    target=traffic.actuate(ai,kart,karts,target)
    if ai.hazard_wait then target=math.min(target,ai.hazard_wait) end
    local error=util.angle(util.atan2(x-kart.x,z-kart.z)-kart.yaw)
    local wx=ai.wx
    local slippery=wx and not wx.dry
    -- A calmer hand on the wheel (fewer, smoother corrections) belongs to the open road. A route corridor is a chain of full-lock bends where a slower
    -- reaction costs the line and hits the wall, so there the wheel keeps its dry response.
    local calm=slippery and not (ai.route or ai.route_candidate)
    local steer=util.clamp(error*c.steering*(calm and wx.authority or 1)/(kart.drifting and profile.tuning.drift_steering or 1),-1,1)
    if not kart.grounded then steer=util.clamp(steer,-.3,.3) end
    ai.steer=ai.steer+(steer-ai.steer)*(1-math.exp(-C.steer_smoothing*(calm and wx.smoothing or 1)*dt))
    local cruise=(ai.route or ai.route_candidate) and ai.base_cruise or ai.cruise_speed       -- on a route or its approach the weather's cruise lift does not apply
    ai.speed_target=math.min(target,cruise or target);ai.target_x,ai.target_z=x,z
    -- A driver far ahead of the kart behind lifts a little on open road; a route, a jump approach and the air keep their authored pace.
    local hold=(not (ai.route or ai.route_candidate or ai.jump_approach) and kart.grounded) and pace.hold(ai,c,ai.speed_target) or nil
    ai.speed_hold=hold or ai.speed_target
    speed.controls(ai,kart,ai.speed_target,c,profile,error,hold)
    -- A bend is a decision taken once, when the driver reaches it: how well the driver reads the bend (drift execution) decides whether it
    -- drifts it at all and how late it commits, which sets how many boost tiers the drift can still reach.
    local bend=track.ai_path[node].run
    if bend~=ai.drift_bend then
        ai.drift_bend=bend;ai.drift_since=time
        ai.drift_take=bend~=nil and random.next(ai)<C.drift_take_floor+(1-C.drift_take_floor)*c.drift_exec      -- every driver takes some bends sideways; the skill adds the rest
    end
    local committed=ai.drift_take and time-(ai.drift_since or 0)>=c.drift_delay
    ai.drift=(c.drift and committed and not ai.route and not ai.jump_approach and (ai.state=="RACE_LINE" or (ai.state=="FOLLOW" and (ai.front_distance or 0)>C.drift_follow_gap)) and track.ai_path[node].drift and track.points[node].speed>=18
        and kart.speed>14 and kart.grounded and (kart.boost_time<=0 or C.drift_while_boosting>0) and math.abs(curve)>C.drift_curve_min and math.abs(curve)<C.drift_curve_max*(slippery and wx.drift_band or 1)
        and math.abs(error)<(ai.drift and .45 or .35) and (ai.near_count or 0)<4 and (ai.drift or math.abs(ai.steer)>.22*(slippery and wx.drift_entry or 1))) or false
    ai.jump=false
    local launch=ai.route_candidate or ai.route
    local jump_boost=launch and launch.ai_info.jump_speed>0 and kart.grounded and kart.boost_ready and kart.speed<launch.ai_info.min_speed+1
    -- An attack with the Remix in hand spends it at once and on a wider road than a free-running driver would: the pass is decided in the next seconds.
    local attacking=ai.state=="OVERTAKE" and kart.boost_ready
    local want_boost=kart.speed>12 and math.abs(error)<(attacking and C.attack_boost_error or .2) and (not ai.front or ai.state=="OVERTAKE" or (ai.front_distance or 0)>C.boost_follow_gap) and c.boost_skill>C.boost_gate and not ai.mistake
        and (jump_boost or (math.abs(curve)<C.boost_curve_max*(attacking and C.attack_boost_curve or 1) and ai.speed_hold>kart.speed-.5 and not ai.jump_approach and not launch and not ai.boost_reserve))
    -- A sharp driver spends an available Remix the moment the road allows it; others sit on it for a stretch (a jump launch never waits).
    if want_boost and not jump_boost then
        if not ai.boost_due then ai.boost_due=time+C.boost_latency*(1-c.boost_skill)^2*(.5+random.next(ai))*(attacking and C.attack_boost_latency or 1) end
        want_boost=time>=ai.boost_due
    elseif not want_boost then ai.boost_due=nil end
    ai.boost=want_boost
    recovery.step(ai,kart,error,distance,dt,c)
    if time<(ai.launch_at or 0) then ai.throttle,ai.brake,ai.drift,ai.boost=0,0,false,false end
    return ai
end
return M
