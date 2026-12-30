-- Track-local proximity sensing and committed racecraft. Every entrant is treated equally.
local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local random=require "game.core.ai.random"
local nav=require "game.core.ai.navigation"
local revenge=require "game.core.ai.revenge"
local rivalry=require "game.core.ai.rivalry"
local M={}
local function count(ai,name) ai.stats[name]=(ai.stats[name] or 0)+1 end
function M.scan(ai,kart,karts,track,node,u)
    local p=track.points[node];local sx,sz=math.sin(p.yaw),math.cos(p.yaw)
    local rx,rz=sz,-sx;local origin_x,origin_z=p.x+p.dx*u,p.z+p.dz*u
    ai.lateral=(kart.x-origin_x)*rx+(kart.z-origin_z)*rz
    ai.front,ai.rear=nil,nil;ai.front_distance,ai.rear_distance=math.huge,math.huge
    ai.press_distance,ai.press_closing=math.huge,0       -- the kart on this driver's tail: a wider band than a pass lane
    local n=0
    for id,k in ipairs(karts) do
        if id~=ai.id and math.abs(k.y-kart.y)<1.5 then
            local dx,dz=k.x-kart.x,k.z-kart.z
            if dx*dx+dz*dz<C.sensor_range*C.sensor_range then
                n=n+1;local o=ai.near[n] or {};ai.near[n]=o
                o.id,o.forward,o.lateral=id,dx*sx+dz*sz,(k.x-origin_x)*rx+(k.z-origin_z)*rz
                if k.track_distance and kart.track_distance then
                    local progress=(k.track_distance-kart.track_distance+track.length/2)%track.length-track.length/2
                    if math.abs(progress)<C.sensor_range*1.5 then o.forward,o.lateral=progress,k.track_lateral or o.lateral end
                end
                o.speed=k.vx*sx+k.vz*sz;o.closing=kart.vx*sx+kart.vz*sz-o.speed
                o.same_heading=math.cos(k.yaw-(k.track_yaw or p.yaw))>.3
                if o.same_heading and o.forward<0 and math.abs(o.lateral-ai.lateral)<C.pressure_band and -o.forward<ai.press_distance then ai.press_distance,ai.press_closing=-o.forward,o.closing end
                if o.same_heading and math.abs(o.lateral-ai.lateral)<C.comfortable_clearance then
                    if o.forward>0 and o.forward<ai.front_distance then ai.front,ai.front_distance=id,o.forward end
                    if o.forward<0 and -o.forward<ai.rear_distance then ai.rear,ai.rear_distance=id,-o.forward end
                end
            end
        end
    end
    ai.near_count=n
end
function M.clear(ai,lane,ahead,behind,clearance,ignore)
    for i=1,ai.near_count or 0 do
        local o=ai.near[i]
        if o.id~=ignore and o.forward< ahead and o.forward> -behind and math.abs(o.lateral-lane)<clearance then return false end
    end
    return true
end
function M.crossing_clear(ai,lane,clearance)
    local from=ai.lateral or ai.lane
    for i=1,ai.near_count or 0 do
        local o=ai.near[i]
        if math.abs(o.forward)<clearance and (o.lateral-from)*(o.lateral-lane)<0 then return false end
    end
    return true
end
function M.merge_lane(ai,lane,side,edge,clearance)
    local previous=ai.jump_lane
    if previous and side*(previous-lane)>=0 and math.abs(previous)<=edge
        and M.clear(ai,previous,C.side_window,C.side_window,clearance) and M.crossing_clear(ai,previous,clearance) then return previous end
    for candidate=lane,edge*side,clearance*side do
        if M.clear(ai,candidate,C.side_window,C.side_window,clearance) and M.crossing_clear(ai,candidate,clearance) then return candidate end
    end
end
local function opponent(ai,id)
    for i=1,ai.near_count do if ai.near[i].id==id then return ai.near[i] end end
end
-- The kart closest to abreast of this one (same heading, within `window` metres along the road, `least`..`reach` metres to the side), or nil.
local function abreast(ai,window,least,reach)
    local best,gap
    for i=1,ai.near_count do
        local o=ai.near[i]
        if o.same_heading and math.abs(o.forward)<window then
            local g=math.abs(o.lateral-(ai.lateral or 0))
            if g>=least and g<reach and (not gap or g<gap) then best,gap=o,g end
        end
    end
    return best,gap
end
-- The hazard-side line (ai/revenge.lua) against the strongest rival, if one is alongside: the lane to hold, then the rival's id and record.
-- With `p` (the open-road call) a driver with no grudge still uses a hazard against whoever is abreast of it, by temperament (revenge.contest).
local function hazard_line(ai,kart,track,node,time,clearance,p)
    local rid=rivalry.strongest(ai.rivals,ai.id)
    local rival=rid and opponent(ai,rid)
    local side=rival and revenge.read(ai,kart,rid,time,"grudge_side")
    if not side and p then
        rival=abreast(ai,C.hazard_alongside_window,0,C.squeeze_reach)
        rid=rival and rival.id
        side=rival and revenge.contest(ai,kart,rid,p)
    end
    return side and revenge.hazard(ai,kart,track,node,side,rival,clearance,time),rid,rival
end
function M.think(ai,kart,track,node,p,time,ideal,curve)
    local width=track.ai_path[node].width
    local edge=math.max(0,width/2-.85-.45)
    local clearance=C.comfortable_clearance-(C.comfortable_clearance-C.aggressive_clearance)*p.aggression
    local wx=ai.wx
    local slippery=wx and not wx.dry
    if slippery then clearance=clearance+wx.clearance_add end        -- a long braking distance and a loose kart: the cautious leave more room
    -- The final lap, and above all its last stretch, raises the appetite to attack and defend; the risk trait decides how far a driver goes.
    local urgency=((ai.final_lap and .5 or 0)+(ai.last_stretch and .5 or 0))*(1+math.max(0,p.closer or 0))
    local stage=ai.stage or 0
    local drive=1-(p.closer or 0)*.35*(1-stage)        -- a closer (> 0) holds back early, when a position is worth little; an opener (< 0) goes for it from the start
    local boldness=p.risk or .5
    -- A clean driver (composed and consistent) leaves a little more room beside other karts, a rough one a little less; the final lap trims it for the bold.
    clearance=clearance+C.clean_margin*(((p.composure or .5)+(p.consistency or .75))/2-.75)
    clearance=math.max(1.8,clearance-C.final_clearance*urgency*boldness)
    ai.clearance=clearance;ai.cooldown=ai.cooldown or 0
    local front=opponent(ai,ai.front);local rear=opponent(ai,ai.rear)
    if ai.sensed_rear~=ai.rear then ai.sensed_rear=ai.rear;ai.rear_seen_at=time end
    -- Pressure: a kart on the tail, closer and closing faster means more. The driver AHEAD of a chaser is the one that slips (ai/mistakes.lua).
    ai.pressure=ai.press_distance<math.huge and util.clamp((C.pressure_range-ai.press_closing*2-ai.press_distance)/C.pressure_range,0,1) or 0
    ai.follow_speed=nil
    -- A grudge (ai/revenge.lua) biases the decisions below toward a rival the sensing already finds ahead or behind; it never adds a chase.
    local gf=front and revenge.read(ai,kart,front.id,time,"grudge_front") or nil
    local gr=rear and revenge.read(ai,kart,rear.id,time,"grudge_rear") or nil
    ai.rival_demand=math.min(.3,(gf and revenge.jitter(gf) or 0)+(gr and revenge.jitter(gr) or 0))
    local defend_odds,defend_curve,defend_hold=1,.008,1
    if gr then defend_odds,defend_curve,defend_hold=revenge.defend(gr) end
    if ai.state=="OVERTAKE" then
        local other=opponent(ai,ai.target)
        if other and other.forward < -4 then
            count(ai,"overtakes_completed");if ai.pass_kind then count(ai,"pk_"..ai.pass_kind.."_ok") end;ai.cooldown=time+C.pass_cooldown;ai.state="RACE_LINE";ai.target=nil
        else
            -- Why a pass ends without completing (counted per reason for the telemetry): the kart ahead left the sensor, the time ran out, the lane left the road,
            -- the lane was taken, the kart ahead pulled away, or a jump approach began.
            local why
            if not other then why="gone"
            elseif time>ai.commit_until+C.pass_timeout then why="timeout"
            elseif math.abs(ai.target_lane)>edge then why="edge"
            elseif not M.clear(ai,ai.target_lane,math.max(8,kart.speed*.5),4,clearance,ai.target) then why="blocked"
            elseif time>ai.commit_until and other.closing<-.8 and other.forward>4 then why="pulled_away"
            elseif ai.jump_approach then why="jump" end
            if why then
                count(ai,"passes_aborted");count(ai,"abort_"..why);ai.state="FOLLOW";ai.reason="pass unsafe"
                ai.cooldown=time+C.pass_cooldown;ai.target=nil
            else
                -- Alongside the rival in a committed pass is the most common moment for a hazard-side line: the holder keeps ITS side of the rival (never crosses
                -- over) and the pass stays committed while the hazard goes by.
                if ai.rivals and ai.target==rivalry.strongest(ai.rivals,ai.id) then
                    local lane,_,rival=hazard_line(ai,kart,track,node,time,clearance)
                    if lane and rival and (lane-rival.lateral)*((ai.lateral or lane)-rival.lateral)>0 then
                        ai.target_lane=util.clamp(lane,-edge,edge);ai.commit_until=math.max(ai.commit_until,ai.hazard_plan.finish);ai.reason="pass and hold the free lane at a hazard"
                    elseif lane then ai.hazard_plan=nil end
                end
                if ai.reason~="pass and hold the free lane at a hazard" then ai.reason="committed pass" end
                return
            end
        end
    elseif ai.state=="DEFEND" and time<ai.commit_until and not ai.jump_approach then
        local room=ai.reason=="close the door" and C.squeeze_gap or clearance        -- closing the door keeps the gap it chose, not the usual one
        if M.clear(ai,ai.target_lane,5,5,room) and M.crossing_clear(ai,ai.target_lane,room) then ai.clearance=room;if ai.reason~="close the door" then ai.reason="hold defensive line" end;return end
        ai.state="YIELD";ai.reason="overlap blocks defense";ai.cooldown=time+C.defend_cooldown
    end
    ai.state="RACE_LINE";ai.target_lane=util.clamp(ideal,-edge,edge);ai.target=nil;ai.reason="clear road"
    if not (front and front.forward < math.max(12,kart.speed*1.1)) or ai.stuck_id~=front.id then ai.stuck_since=nil end
    if front and front.forward < math.max(12,kart.speed*1.1) then
        ai.state="FOLLOW";ai.target=front.id;ai.reason="wait for passing room"
        if not ai.stuck_since then ai.stuck_since,ai.stuck_id=time,front.id end
        -- Impatience: the longer a driver is stuck behind the same kart, the more it wants to try something. A patient driver waits much longer.
        local impatience=C.impatience_gain>0 and util.clamp((time-ai.stuck_since-C.impatience_delay*(1+(p.patience or .3)*C.impatience_patience))/C.impatience_ramp,0,1) or 0
        ai.follow_speed=math.max(4,front.speed+(front.forward-p.following_distance)*1.6)
        local advantage=front.closing>.5 or kart.boost_ready or impatience>0 or (math.abs(curve)>.01 and front.closing>-.2 and p.overtaking>.55)
        -- A patient driver weighs the chance: closing speed, a boost in hand or a corner to dive into. An impatient one attacks at any chance.
        local chance=util.clamp(front.closing/C.patience_opportunity,0,1)+(kart.boost_ready and .5 or 0)+(math.abs(curve)>.01 and .35 or 0)
        chance=util.clamp(chance,0,1)
        local bias,relief,pass_clearance,alongside=1,0,clearance,1
        if gf then
            local ctx=ai.rctx or {};ai.rctx=ctx
            ctx.time,ctx.chance,ctx.closing,ctx.stage,ctx.urgency,ctx.near=time,chance,front.closing,stage,urgency,front.forward<9
            bias,relief,pass_clearance,alongside=revenge.attack(gf,ctx),revenge.relief(gf,ctx),revenge.clearance(gf,clearance),revenge.alongside(gf)
            if relief>0 and front.closing>-.3 then advantage=true end
        end
        local patience=1-(p.patience or .3)*(1-chance)*(1-relief)
        -- Ground lost recently is worth fighting for.
        local grit=(1+(p.grit or .3)*(ai.lost_ground or 0)*.8)*(1+C.impatience_gain*impatience)
        if time>ai.cooldown and advantage and front.forward>2.5 and not ai.jump_approach
            and random.next(ai)<p.overtaking*(.3+.7*p.aggression)*p.decision_interval*.75*(1+C.final_attack*urgency*boldness)*(slippery and wx.pass_scale or 1)*drive*patience*grit*bias then
            local left,right=front.lateral-pass_clearance-.15,front.lateral+pass_clearance+.15
            local look=math.max(10,kart.speed*.6)
            -- A pass lane may not run through the solid flanks of a stone ramp ahead (navigation.ramp_lane shifts it, too late at speed).
            local l=left>=-edge and M.clear(ai,left,look,5,pass_clearance,front.id) and M.crossing_clear(ai,left,pass_clearance) and nav.ramp_free(track,node,left,kart.speed)
            local r=right<=edge and M.clear(ai,right,look,5,pass_clearance,front.id) and M.crossing_clear(ai,right,pass_clearance) and nav.ramp_free(track,node,right,kart.speed)
            local lane
            if l and r then
                if math.abs(curve)>.008 then lane=curve>0 and right or left
                else lane=math.abs(left-ai.lateral)<math.abs(right-ai.lateral) and left or right end
            elseif l then lane=left elseif r then lane=right end
            if lane then
                ai.target_lane=lane;ai.pass_side=lane>front.lateral and "RIGHT" or "LEFT"
                ai.state="OVERTAKE";ai.reason=math.abs(curve)>.008 and "corner passing lane" or "speed opportunity"
                ai.commit_until=time+C.pass_commit*(.8+.4*p.overtaking)*alongside;ai.follow_speed=nil
                count(ai,"overtakes_attempted")
                -- what made this attack look worth it (telemetry only): a Remix in hand, a real speed advantage, or a corner to dive into
                ai.pass_kind=kart.boost_ready and "boost" or front.closing>.5 and "closing" or "corner";count(ai,"pk_"..ai.pass_kind)
                if gf then count(ai,"revenge_attempts");ai.revenge_target=front.id end
            end
        end
        if ai.state=="FOLLOW" and C.weave>0 and not gf and not ai.jump_approach and math.abs(curve)<C.weave_curve_max then
            if not ai.weave_side or time>(ai.weave_until or 0) then
                ai.weave_side=math.abs(curve)>.004 and (curve>0 and 1 or -1) or (front.lateral>ideal and -1 or 1)
                ai.weave_until=time+C.weave_hold*(.6+.8*random.next(ai))
            end
            ai.target_lane=util.clamp(ideal+ai.weave_side*C.weave*(.4+.6*p.aggression),-edge,edge);ai.reason="shade the line to look for a pass"
        end
        if gf and ai.state=="FOLLOW" then       -- a tactical driver prepares the pass: it shades its follow lane toward the side with more room
            local lane=revenge.setup(gf,front,ai.target_lane,edge)
            if lane then ai.target_lane=lane;ai.reason="set up a pass" end
        end
    elseif rear and rear.forward > -18 and rear.closing<-.5 and time>ai.cooldown and time-(ai.rear_seen_at or time)>=(p.reaction or .1) and not ai.jump_approach
          and math.abs(curve)>defend_curve and random.next(ai)<p.defending*(.45+.55*p.aggression)*(p.decision_interval or .1)*.9*(1+C.final_defend*urgency)*(.6+.8*(p.stubborn or .3))*(1+ai.pressure*(p.aggression-.4))*defend_odds then
        local lane=util.clamp((curve>0 and 1 or -1)*math.min(edge,1.5+p.aggression*.4),-edge,edge)
        if M.clear(ai,lane,6,6,clearance) and M.crossing_clear(ai,lane,clearance) then
            ai.state="DEFEND";ai.target=rear.id;ai.target_lane=lane;ai.commit_until=time+C.defend_commit*(.8+.5*(p.stubborn or .3))*defend_hold
            ai.cooldown=ai.commit_until+C.defend_cooldown;ai.reason="cover inside before corner";count(ai,"defensive_actions")
            if gr then count(ai,"revenge_defences") end
        end
    end
    -- Closing the door: abreast of a kart on the OUTSIDE of a bend, a bold driver that holds the inside keeps its line and edges toward the other kart, to a gap just
    -- outside contact. The other kart's own side check then holds its lane; the road decides the rest (it is pushed wide, or the two touch, which the blame rules judge
    -- like any other contact). Corners only, a little per race, never near a jump, a route or a pass of its own.
    if C.squeeze>0 and (ai.state=="RACE_LINE" or ai.state=="FOLLOW") and not ai.jump_approach and not ai.route and not ai.mistake and time>(ai.squeeze_next or 0)
        and (ai.stats.squeezes or 0)<C.squeeze_per_race and math.abs(curve)>C.squeeze_curve and kart.speed>C.squeeze_min_speed then
        local other,gap=abreast(ai,C.squeeze_window,C.squeeze_least,C.squeeze_reach)
        if other and (other.lateral-(ai.lateral or 0))*curve<0 and random.next(ai)<C.squeeze*p.aggression*(.5+(p.stubborn or .3))*p.decision_interval*(wx and not wx.dry and .5 or 1) then
            local side=other.lateral>(ai.lateral or 0) and 1 or -1
            local lane=util.clamp((ai.lateral or 0)+side*(gap-C.squeeze_gap),-edge,edge)
            if M.clear(ai,lane,6,6,C.squeeze_gap-.05,other.id) then
                ai.state="DEFEND";ai.target=other.id;ai.target_lane=lane;ai.commit_until=time+C.squeeze_hold;ai.reason="close the door";ai.clearance=C.squeeze_gap
                ai.squeeze_next=ai.commit_until+C.squeeze_cooldown;count(ai,"squeezes")
                return
            end
        end
    end
    -- Hazard-side pressure: the boldest styles on the hardest difficulties, against a rival alongside whose side of the road a hazard is about to close.
    if ai.rivals and (ai.state=="RACE_LINE" or ai.state=="FOLLOW") then
        local lane,rid=hazard_line(ai,kart,track,node,time,clearance,p)
        if lane then
            ai.state="DEFEND";ai.target=rid;ai.target_lane=util.clamp(lane,-edge,edge);ai.commit_until=ai.hazard_plan.finish
            ai.reason="hold the free lane at a hazard"
        end
    end
    -- Occupied side space overrides return to the ideal line, including an existing overlap.
    if not M.clear(ai,ai.target_lane,C.side_window,C.side_window,clearance) then
        ai.target_lane=util.clamp(ai.lateral,-edge,edge);ai.reason="respect side overlap"        -- its own place, but never one off the road
        if ai.state~="OVERTAKE" then ai.state="YIELD" end
    end
    if ai.state~="OVERTAKE" then ai.pass_side="NONE" end
end
function M.actuate(ai,kart,karts,target)
    -- Recheck the cached front kart every physics tick; strategic sensing stays staggered.
    if ai.front then
        local k=karts[ai.front];local sx,sz=math.sin(kart.yaw),math.cos(kart.yaw)
        local dx,dz=k.x-kart.x,k.z-kart.z
        local distance=dx*sx+dz*sz;local lateral=dx*sz-dz*sx
        if distance>0 and distance<math.max(10,kart.speed*.65) and math.abs(lateral)<1.8 then
            local ahead_speed=k.vx*sx+k.vz*sz
            target=math.min(target,math.max(0,ahead_speed+(distance-ai.following_distance)*2))
        end
    end
    return target
end
return M
