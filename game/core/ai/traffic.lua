-- Track-local proximity sensing and committed racecraft. Every entrant is treated equally.
local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local random=require "game.core.ai.random"
local nav=require "game.core.ai.navigation"
local M={}
local function count(ai,name) ai.stats[name]=(ai.stats[name] or 0)+1 end
function M.scan(ai,kart,karts,track,node,u)
    local p=track.points[node];local sx,sz=math.sin(p.yaw),math.cos(p.yaw)
    local rx,rz=sz,-sx;local origin_x,origin_z=p.x+p.dx*u,p.z+p.dz*u
    ai.lateral=(kart.x-origin_x)*rx+(kart.z-origin_z)*rz
    ai.front,ai.rear=nil,nil;ai.front_distance,ai.rear_distance=math.huge,math.huge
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
    ai.pressure=rear and util.clamp((12-rear.closing*2-ai.rear_distance)/12,0,1) or 0
    ai.follow_speed=nil
    if ai.state=="OVERTAKE" then
        local other=opponent(ai,ai.target)
        if other and other.forward < -4 then
            count(ai,"overtakes_completed");ai.cooldown=time+C.pass_cooldown;ai.state="RACE_LINE";ai.target=nil
        elseif not other or time>ai.commit_until+C.pass_timeout or math.abs(ai.target_lane)>edge
            or not M.clear(ai,ai.target_lane,math.max(8,kart.speed*.5),4,clearance,ai.target)
            or (time>ai.commit_until and other.closing<-.8 and other.forward>4) or ai.jump_approach then
            count(ai,"passes_aborted");ai.state="FOLLOW";ai.reason="pass unsafe";ai.cooldown=time+C.pass_cooldown;ai.target=nil
        else
            ai.reason="committed pass";return
        end
    elseif ai.state=="DEFEND" and time<ai.commit_until and not ai.jump_approach then
        if M.clear(ai,ai.target_lane,5,5,clearance) and M.crossing_clear(ai,ai.target_lane,clearance) then ai.reason="hold defensive line";return end
        ai.state="YIELD";ai.reason="overlap blocks defense";ai.cooldown=time+C.defend_cooldown
    end
    ai.state="RACE_LINE";ai.target_lane=util.clamp(ideal,-edge,edge);ai.target=nil;ai.reason="clear road"
    if front and front.forward < math.max(12,kart.speed*1.1) then
        ai.state="FOLLOW";ai.target=front.id;ai.reason="wait for passing room"
        ai.follow_speed=math.max(4,front.speed+(front.forward-p.following_distance)*1.6)
        local advantage=front.closing>.5 or kart.boost_ready or (math.abs(curve)>.01 and front.closing>-.2 and p.overtaking>.55)
        -- A patient driver weighs the chance: closing speed, a boost in hand or a corner to dive into. An impatient one attacks at any chance.
        local chance=util.clamp(front.closing/C.patience_opportunity,0,1)+(kart.boost_ready and .5 or 0)+(math.abs(curve)>.01 and .35 or 0)
        local patience=1-(p.patience or .3)*(1-util.clamp(chance,0,1))
        -- Ground lost recently is worth fighting for.
        local grit=1+(p.grit or .3)*(ai.lost_ground or 0)*.8
        if time>ai.cooldown and advantage and front.forward>2.5 and not ai.jump_approach
            and random.next(ai)<p.overtaking*(.3+.7*p.aggression)*p.decision_interval*.75*(1+C.final_attack*urgency*boldness)*(slippery and wx.pass_scale or 1)*drive*patience*grit then
            local left,right=front.lateral-clearance-.15,front.lateral+clearance+.15
            local look=math.max(10,kart.speed*.6)
            -- A pass lane may not run through the solid flanks of a stone ramp ahead (navigation.ramp_lane shifts it, too late at speed).
            local l=left>=-edge and M.clear(ai,left,look,5,clearance,front.id) and M.crossing_clear(ai,left,clearance) and nav.ramp_free(track,node,left,kart.speed)
            local r=right<=edge and M.clear(ai,right,look,5,clearance,front.id) and M.crossing_clear(ai,right,clearance) and nav.ramp_free(track,node,right,kart.speed)
            local lane
            if l and r then
                if math.abs(curve)>.008 then lane=curve>0 and right or left
                else lane=math.abs(left-ai.lateral)<math.abs(right-ai.lateral) and left or right end
            elseif l then lane=left elseif r then lane=right end
            if lane then
                ai.target_lane=lane;ai.pass_side=lane>front.lateral and "RIGHT" or "LEFT"
                ai.state="OVERTAKE";ai.reason=math.abs(curve)>.008 and "corner passing lane" or "speed opportunity"
                ai.commit_until=time+C.pass_commit*(.8+.4*p.overtaking);ai.follow_speed=nil
                count(ai,"overtakes_attempted")
            end
        end
    elseif rear and rear.forward > -18 and rear.closing<-.5 and time>ai.cooldown and time-(ai.rear_seen_at or time)>=(p.reaction or .1) and not ai.jump_approach
          and math.abs(curve)>.008 and random.next(ai)<p.defending*(.45+.55*p.aggression)*(p.decision_interval or .1)*.9*(1+C.final_defend*urgency)*(.6+.8*(p.stubborn or .3))*(1+ai.pressure*(p.aggression-.4)) then
        local lane=util.clamp((curve>0 and 1 or -1)*math.min(edge,1.5+p.aggression*.4),-edge,edge)
        if M.clear(ai,lane,6,6,clearance) and M.crossing_clear(ai,lane,clearance) then
            ai.state="DEFEND";ai.target=rear.id;ai.target_lane=lane;ai.commit_until=time+C.defend_commit*(.8+.5*(p.stubborn or .3))
            ai.cooldown=ai.commit_until+C.defend_cooldown;ai.reason="cover inside before corner";count(ai,"defensive_actions")
        end
    end
    -- Occupied side space overrides return to the ideal line, including an existing overlap.
    if not M.clear(ai,ai.target_lane,C.side_window,C.side_window,clearance) then
        ai.target_lane=ai.lateral;ai.reason="respect side overlap"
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
