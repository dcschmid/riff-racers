-- Existing routes/ramps supply entry, speed and landing geometry. Optional ai_hint refines risk.
local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local nav=require "game.core.ai.navigation"
local random=require "game.core.ai.random"
local traffic=require "game.core.ai.traffic"
local tuning=require "game.core.kart.tuning"
local speed=require "game.core.ai.speed"
local mistakes=require "game.core.ai.mistakes"
local route_cost=require "game.core.ai.route_cost"
local query=require "game.core.track.query"
local tyres=require "game.core.pit.tyres"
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
-- Authored solid scenery inside a ground corridor (the Backstage stage crates) is part of the route, like its walls. A route
-- driver detours around each box on the roomier side; the detour comes from the collision data alone and never reacts to a kart.
-- The margin includes the pure-pursuit tracking error: a kart cutting a bend runs about a metre inside its target line.
-- A heat field on a corridor (a hot grate with `route`, the Lava Vent Bypass, Sprint 6 F05-T06) is read the same way, hot or cold: the driver keeps to the half of the lane that is never hot.
-- It is a floor, not a wall: the kart needs less room beside it than beside a box, and a wider berth would press it against the wall of the corridor.
local OBSTACLE_MARGIN,HEAT_MARGIN=1.25,.6
local function route_obstacles(track,r)
    local list={}
    if r.kind~="corridor" then return list end
    local half=r.width/2
    local limit=half-tuning.radius-.3
    local stations,total={},0
    for i,leg in ipairs(r.ai_path) do stations[i]=total;total=total+leg.length end
    r.ai_station=stations
    local function add(cx,cz,bottom,yaw0,width,length,margin)          -- one box: its middle, its underside, its heading, its size across and along that heading, the room beside a kart
        local best,index,along=math.huge,1,0
        for i=1,#r.points-1 do
            local a,b=r.points[i],r.points[i+1]
            local dx,dz=b.x-a.x,b.z-a.z
            local u=util.clamp(((cx-a.x)*dx+(cz-a.z)*dz)/(dx*dx+dz*dz),0,1)
            local d=(cx-a.x-dx*u)^2+(cz-a.z-dz*u)^2
            if d<best then best,index,along=d,i,u end
        end
        local a,b=r.points[index],r.points[index+1]
        local yaw=util.atan2(b.x-a.x,b.z-a.z)
        local lateral=(cx-a.x)*math.cos(yaw)-(cz-a.z)*math.sin(yaw)
        -- Extents of the (yawed) box across and along this leg.
        local turn=yaw0-yaw
        local across=width/2*math.abs(math.cos(turn))+length/2*math.abs(math.sin(turn))
        local radius=width/2*math.abs(math.sin(turn))+length/2*math.abs(math.cos(turn))
        local clearance=across+tuning.radius+margin
        if along>0 and along<1 and math.abs(lateral)<clearance and bottom<(a.y or 0)+1.2 then
            local low,high=lateral-clearance,lateral+clearance
            local offset
            if math.abs(low)<=limit and (math.abs(high)>limit or math.abs(low)<=math.abs(high)) then offset=low
            elseif math.abs(high)<=limit then offset=high
            else offset=util.clamp(math.abs(low)<math.abs(high) and low or high,-limit,limit) end
            list[#list+1]={station=stations[index]+along*r.ai_path[index].length,radius=radius,offset=offset}
        end
    end
    for _,item in ipairs(track.landmarks or {}) do
        local s,c=math.sin(item.yaw or 0),math.cos(item.yaw or 0)
        for _,box in ipairs(item.collision_boxes or {}) do
            add(item.position.x+c*box.position.x+s*box.position.z,item.position.z-s*box.position.x+c*box.position.z,(box.position.y or 0)-(box.size[2] or 0)/2,item.yaw or 0,box.size[1],box.size[3],OBSTACLE_MARGIN)
        end
    end
    for _,h in ipairs(track.timed_hazards or {}) do
        if h.kind=="grate" and h.route==r.id and not h.carry then add(h.x,h.z,h.y,h.yaw,h.width,h.length,HEAT_MARGIN) end
    end
    table.sort(list,function(p,q) return p.station<q.station end)
    return list
end
-- Lateral target shift for a driver at route station `here` aiming `look` metres ahead. The detour starts early enough to turn
-- at the kart's lane rate, holds past the box and returns once the whole kart has cleared it.
local function obstacle_offset(r,here,look,speed)
    local offset=0
    local blend=math.max(9,speed*.9)
    for _,o in ipairs(r.ai_obstacles) do
        local ahead_target=o.station-(here+look)
        local ahead_kart=o.station-here
        local engage=util.clamp((blend-ahead_target)/(blend*.6),0,1)
        local release=util.clamp((ahead_kart+o.radius+1.2)/3,0,1)
        local weight=engage*release
        if weight>0 then offset=offset+(o.offset-offset)*weight end
    end
    return offset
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
            local turn=0
            if c then turn=util.angle(util.atan2(c.x-b.x,c.z-b.z)-util.atan2(b.x-a.x,b.z-a.z)) end
            r.ai_path[i]={length=leg,curvature=curve,turn=turn}
            length=length+leg
            if a.air then risk=math.max(risk,.85);air_start=air_start or i end
        end
        local hint=r.ai_hint or {}
        local launch=jump_speed(r,track)
        local gain,resource_gain=route_cost.estimate(track,r)
        r.ai_info={length=length,gain=hint.time_gain or gain,resource_gain=resource_gain,
            risk=hint.risk or risk,min_speed=math.max(hint.min_speed or r.ai_min_speed or 0,launch),jump_speed=launch,
            skill=hint.skill_requirement or 0,air_start=air_start}
        r.ai_obstacles=route_obstacles(track,r)
    end
end
-- The race expects the entry gate next while a driver is on the road between the gate before it and the route's mouth. When that earlier gate lies AT the mouth (the Maintenance Tunnel:
-- gate 16 on node 195, entry gate 17 eight metres inside) the road leaves the AI six metres before the mouth, so it must be ready one gate earlier. Every other route keeps the plain rule.
-- Sprint 5 S5-24, open issue O-78: a human crosses the gate at the mouth first and the route gate next, the AI now commits the same way.
local function entry_ready(driver,r,track)
    if not driver or driver.next_gate==r.entry_gate then return true end
    local mouth=track.checkpoints[r.entry_gate-1]
    return driver.next_gate==r.entry_gate-1 and mouth~=nil and math.abs(mouth.node-r.node)<=1
end
function M.think(ai,kart,track,node,p,lap,driver,time)
    ai.jump_approach=nil
    ai.ramp_speed=nil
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
                    -- A driver trailing the leaders gambles a little more; the front is not penalised for being there.
                    local chase=driver and driver.position>3 and .15+stage*.2 or 0
                    local value=util.clamp(info.gain/C.route_value_scale+C.route_min_gain,0,1)
                    -- Appetite is the driver's own taste for this route (the personality trait, whatever the difficulty); competence only
                    -- scales how often that taste is acted on. A cautious driver stays cautious at Legendary, a hunter stays a hunter in Warm-Up.
                    local appetite=util.clamp((p.routes[r.id] or 0)/math.max(p.shortcut_skill,.05),0,1)
                    local want=util.clamp((appetite-C.route_appetite_floor)/(1-C.route_appetite_floor),0,1)^C.route_appetite_curve
                    local ability=util.clamp(C.route_ability_floor+C.route_ability_slope*p.shortcut_skill,0,1)
                    -- A clear, safe gain is taken by every competent driver: a corridor with no jump costs a careful driver nothing that its own
                    -- skill does not cover, so taste only moves the odds a little. The bold line over a gap stays a matter of taste and nerve.
                    local safe=info.risk<=.5
                    local chance
                    if safe then chance=(C.route_safe_floor+(1-C.route_safe_floor)*want)*ability*value*(1+chase)
                    else
                        -- The bold line over a gap is an expected-value decision. The driver knows how often it misses the launch (its jump skill) and
                        -- what a miss costs; a cautious driver weighs that cost heavier, a bold one lighter. Skill raises the odds for everyone, taste
                        -- decides the marginal calls: at Legendary every driver takes a gap it clears nearly every time, at Headliner only the bold do.
                        local miss=C.launch_fault*(1-p.jump_skill)
                        local cost=C.fault_cost*(1.6-p.risk)
                        local ev=info.gain*(1-miss)-miss*cost
                        chance=util.clamp(ev/(C.route_ev_scale*math.max(info.gain,.5)),0,1)*(.75+.25*want)*(1+chase)
                    end
                    chance=util.clamp(chance,0,1)
                    ai.plan[key]=p.shortcut_skill>=info.skill and random.choice(ai.seed,ai.key or ai.id,lap,index)<chance
                end
                if ai.plan[key] and distance<C.jump_boost_reserve_distance and distance>C.route_plan_distance and info.jump_speed>tuning.maximum_speed and not kart.boost_ready and kart.boost_time<distance/math.max(kart.speed,1) then ai.plan[key]=false end
                if ai.plan[key] and info.jump_speed>tuning.maximum_speed then ai.boost_reserve=true end
                -- Sprint 5 S5-26, open issue O-108: the speed a route needs is asked of what the driver's own tyre set can still hold, not of the speed of
                -- the boost it happens to be riding. A set worn below that line (the Frostfire Leap at about 0.22) never reaches the launch, so the
                -- driver keeps to the road for this lap: no new rule, the same pace formula (tyres.pace) every driver and the player already run on.
                if ai.plan[key] and info.min_speed>0 and kart.tyres and tuning.maximum_speed*(tyres.pace(kart.tyres,ai.weather))<info.min_speed-C.jump_landing_speed_margin then
                    ai.plan[key]=false;ai.reason="tyres cannot carry the route"
                end
                if distance<C.route_plan_distance and entry_ready(driver,r,track) then
                    local entry=r.points[1];local yaw=track.points[r.node].yaw
                    local lane=(entry.x-track.points[r.node].x)*math.cos(yaw)-(entry.z-track.points[r.node].z)*math.sin(yaw)
                    local safe=traffic.clear(ai,lane,math.min(C.route_entry_ahead,distance+5),C.route_entry_behind,ai.clearance or C.kart_clearance)
                    if ai.plan[key] and safe and ai.state~="OVERTAKE" then
                        ai.route_candidate=r
                        local heading=util.atan2(r.points[2].x-entry.x,r.points[2].z-entry.z)
                        if distance<C.route_abort_distance and (kart.speed<info.min_speed or math.abs(util.angle(heading-kart.yaw))>C.jump_entry_angle) then
                            ai.plan[key]=false;ai.route_candidate=nil;ai.reason="unsafe shortcut approach"
                        elseif distance<math.max(C.route_entry_look_min,kart.speed*C.route_entry_look_time) and kart.speed>=info.min_speed then
                            -- A launch over a gap can be misjudged, with the odds the driver's own jump skill implies (once per attempt: a pure function of the
                            -- seed, the driver, the lap and the route). The driver feels it before committing and backs out: no gain, a lost run-up. Skilled
                            -- drivers hardly ever; nobody never.
                            if info.jump_speed>0 and random.choice(ai.seed,ai.key or ai.id,lap,200+index)<C.launch_fault*(1-p.jump_skill) then
                                ai.plan[key]=false;ai.route_candidate=nil;ai.stats.launch_faults=(ai.stats.launch_faults or 0)+1;ai.reason="unsure of the launch"
                            else
                                ai.route=r;ai.route_state=nil;ai.route_entered=false;ai.route_validated=false;ai.route_since=time;ai.state="SHORTCUT";ai.reason="time gain and safe entry";break
                            end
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
    if track.palette and track.palette.masonry then plan=math.max(plan,kart.speed*C.ramp_plan_time) end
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
        if r.node==best.node and r.variant=="risk" and random.choice(ai.seed,ai.key or ai.id,lap,index+100)<p.jump_skill*p.risk*.45
            and (not driver or driver.position>1) then selected=r end
    end
    local hint=selected.ai_hint or {}
    local lane=hint.preferred_position or selected.offset or 0
    if p.jump_skill<(hint.skill_requirement or 0) or kart.speed<(hint.min_speed or 0) then
        for _,r in ipairs(track.ramps) do if r.node==selected.node and r.variant=="normal" then selected=r;lane=r.offset or 0 end end
    end
    -- Stone ramps have solid cheeks, so a kart that reaches one far from its plank, or over its flanks, meets them head-on. The driver
    -- compares the time a lane change needs (at the lane rate, plus the steering lag of the real kart) with the time left before the ramp:
    -- it commits to the plank if it can still line up, otherwise declines (sticky for the lap) and passes beside the ramp. Whatever it
    -- decided, a kart over the flanks of either ramp of the pair gets clear on the nearer side, or lines up, and eases off just enough to
    -- make it in time. Nothing here reacts to a particular kart.
    local committed=true
    local slack=math.max(0,(selected.width or 5)/2-C.ramp_cheek_margin)
    if track.palette and track.palette.masonry then
        ai.ramp_declined=ai.ramp_declined or {}
        local key=selected.id..":"..lap
        local here=ai.lateral or ai.lane
        local rate=C.lane_rate*C.ramp_lane_share
        local room=math.max(0,meters-(selected.length or 8)/2-C.ramp_settle)
        local available=math.max(.05,room/math.max(kart.speed,6))
        -- A kart already on the plank has no lane to change: the steering lag only counts when it still has to cross. (Counted always, it declined every
        -- kart inside the last 35 m, lined up or not, and sent them across the cheek to the open-road line.)
        local excess=math.max(0,math.abs(lane-here)-slack)
        local to_plank=excess>0 and excess/rate+C.ramp_lag or 0
        if not ai.ramp_declined[key] and to_plank>available then
            ai.ramp_declined[key]=true;ai.stats.ramps_declined=(ai.stats.ramps_declined or 0)+1
        end
        committed=not ai.ramp_declined[key]
        -- A lane change that only just fits needs a margin: the kart answers the wheel later than the plan assumes (measured on Machine Reign's hammer ramps: committed
        -- karts 1-2 m short of the plank, at 15-27 m/s). A tight approach eases off so that the time left exceeds the time needed by `ramp_late_margin`.
        if committed and to_plank*C.ramp_late_margin>available then
            ai.ramp_speed=math.min(ai.ramp_speed or math.huge,math.max(C.ramp_min_speed,room/(to_plank*C.ramp_late_margin)))
        end
        local edge=(track.points[node].width or track.width)/2-tuning.radius-.45
        for _,other in ipairs(track.ramps) do
            if other.node==selected.node then
                local offset,half=other.offset or 0,(other.width or 5)/2
                local error=math.abs(here-offset)
                -- Just outside the flank zone a neighbour can still push the kart in: hold a speed it can stop from there too.
                if error>=half+C.ramp_flank and error<half+C.ramp_flank+C.ramp_halo then
                    ai.ramp_speed=math.min(ai.ramp_speed or math.huge,math.max(C.ramp_min_speed,math.sqrt(2*C.ramp_stop_decel*room)))
                end
                if error<half+C.ramp_flank and error>math.max(0,half-C.ramp_cheek_margin) then
                    local needed
                    if other==selected and committed then needed=to_plank
                    elseif error<half then
                        -- Between the cheeks of a ramp the kart cannot leave sideways (they are solid walls): it can only straighten up and take the ramp.
                        ai.jump_approach=true;ai.jump_lane=offset;ai.jump_ramp=other;ai.reason="straighten up the ramp"
                        needed=error/rate+C.ramp_lag
                    else
                        -- Beside the ramp: leave on the side the kart is already on, as far as the road allows (never across the ramp).
                        local side=here>=offset and 1 or -1
                        local exit=util.clamp(offset+side*(half+C.ramp_exit_margin),-edge,edge)
                        ai.jump_approach=true;ai.jump_lane=exit;ai.jump_ramp=nil;ai.reason="clear the ramp cheeks"
                        needed=math.abs(exit-here)/rate+C.ramp_lag
                    end
                    if needed>available then ai.ramp_speed=math.min(ai.ramp_speed or math.huge,math.max(C.ramp_min_speed,room/needed)) end
                    -- A neighbour may block the way out, so a kart over the flanks never goes faster than it can still stop from.
                    ai.ramp_speed=math.min(ai.ramp_speed or math.huge,math.max(C.ramp_min_speed,math.sqrt(2*C.ramp_stop_decel*room)))
                end
            end
        end
        if not committed then return end
    end
    -- Once a driver is committed to a stone plank it stays committed: the time budget above is the only reason to give it up. A busy plank used to drop the lane
    -- target to the open-road line, which runs across the cheek (measured on Frostfire's Valhalla ramps: 32 hits above 12 m/s in 10 races, all at the same corner of the same
    -- cheek), and declining it for the lap sent the kart across the cheek instead. Traffic on the plank is handled where it belongs: the driver holds its lane while the
    -- target lane is occupied, and the speed follows the kart ahead.
    if (track.palette and track.palette.masonry) or traffic.clear(ai,lane,math.min(meters+5,18),5,ai.clearance or C.kart_clearance) then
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
    if r.kind=="pit" and r.service_bay and kart.pit and kart.pit.state=="PIT_APPROACH" then
        local bay=track.pitlane.bays[r.service_bay]
        if kart.pit.stop-kart.pit.s<7 then x,z=require("game.core.pit.bay_path").dock_aim(bay,kart,track.pitlane) end      -- docking: along the bay's axis, not at its centre
    end
    if r.ai_obstacles and #r.ai_obstacles>0 then
        local shift=obstacle_offset(r,r.ai_station[index]+u*r.ai_path[index].length,look,kart.speed)
        if shift~=0 then
            local a,b=r.points[index],r.points[index+1]
            local yaw=util.atan2(b.x-a.x,b.z-a.z)
            x,z=x+math.cos(yaw)*shift,z-math.sin(yaw)*shift
        end
    end
    -- Approaching a sharp kink in a narrow corridor, aim a little to its inside: a kart that holds the centre line swings wide and scrapes the outer wall.
    if r.kind=="corridor" and C.corridor_kink_aim>0 then
        local turn=r.ai_path[index].turn or 0
        if math.abs(turn)>=C.corridor_kink_angle and r.ai_path[index].length*(1-u)<look+C.corridor_kink_lead then
            local a,b=r.points[index],r.points[index+1]
            local yaw=util.atan2(b.x-a.x,b.z-a.z)
            local shift=(turn>0 and 1 or -1)*C.corridor_kink_aim*math.min(1,math.abs(turn)/.4)
            x,z=x+math.cos(yaw)*shift,z-math.sin(yaw)*shift
        end
    end
    -- A corridor or a bridge that opts in (`ai_line_mistakes`, Sprint 6 I01-T05: the Foundry Lane; I01-T06: the Backstage Bridge, where a slip can drop the kart off the open deck) lets the driver's own line slip reach it (ai/mistakes.lua: a missed
    -- apex, a severe overdrive), scaled by the value: in a chain of bends a slip compounds. Elsewhere a route keeps the exact line. An overdrive runs
    -- wide toward the outside of the bend ahead.
    if r.ai_line_mistakes and (r.kind=="corridor" or r.kind=="bridge") then
        local slip=mistakes.line(ai,0)*(tonumber(r.ai_line_mistakes) or 1)
        if slip~=0 then
            local turn=r.ai_path[index].turn or 0
            if ai.mistake=="overdrive" and math.abs(turn)>.05 then slip=(turn>0 and -1 or 1)*math.abs(slip) end
            local a,b=r.points[index],r.points[index+1]
            local yaw=util.atan2(b.x-a.x,b.z-a.z)
            x,z=x+math.cos(yaw)*slip,z-math.sin(yaw)*slip
        end
    end
    ai.state="SHORTCUT";ai.reason="follow committed route";ai.target=r.id
    target=speed.route(kart,r,index,u,p,profile,maximum,ai.wx)
    -- Entry-speed requirements do not prohibit braking for a tight bend inside a route.
    if r.ai_info.jump_speed>0 and r.points[index].air then target=math.max(target,math.min(maximum,r.ai_info.jump_speed+1)) end
    return x,z,target
end
return M
