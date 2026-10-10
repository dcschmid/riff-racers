-- Chooses which baked driver clip should play. Pure logic (no engine calls) so the rules are unit-tested.
-- A driver model with clips (`animated` in racers.json) steers between: steady clips that loop (idle and the two
-- steering poses), short one-shots triggered by real events (acceleration, braking, a hit) and the Garage and
-- result clips. The caller only restarts an animation when `step` says so: restarting every frame would freeze it.
local M={}
M.CLIP={idle="drive_idle",left="drive_left",right="drive_right",accel="drive_accel",brake="drive_brake",hit="drive_hit",
    garage="garage_idle",victory="victory",defeat="defeat",stand="stand_idle",start="start_anticipation",
    boost="drive_boost",airborne="drive_airborne",land="drive_land"}
-- Seconds of the one-shot clips (frames - 1 at 24 fps): the clip ends, then the steady clip resumes.
M.DURATION={drive_accel=19/24,drive_brake=19/24,drive_hit=17/24,victory=59/24,defeat=59/24,drive_boost=19/24,drive_land=19/24}
M.LOOPING={drive_idle=true,drive_left=true,drive_right=true,garage_idle=true,stand_idle=true,start_anticipation=true,drive_airborne=true}
-- Cross-fade seconds by the clip being entered: quick for impacts, slower for relaxed poses.
M.BLEND={drive_idle=.25,drive_left=.18,drive_right=.18,drive_accel=.10,drive_brake=.10,drive_hit=.06,garage_idle=.30,victory=.25,defeat=.30,
    stand_idle=.30,start_anticipation=.20,drive_boost=.08,drive_airborne=.12,drive_land=.06}
M.STEER_ON,M.STEER_OFF,M.STEER_HOLD=.35,.18,.30   -- steering hysteresis and the minimum time in a steering clip
M.ACCEL_RATE,M.BRAKE_RATE=7.0,-9.0                -- smoothed m/s^2 that start the acceleration / braking one-shot
M.COOLDOWN=1.4                                    -- seconds before another acceleration or braking one-shot
M.WALL_IMPACT,M.KART_SEVERITY=2.5,2.0             -- impact speed (wall) and severity (kart) that count as a hit

function M.new(extra_clips)
    return {clip=M.CLIP.idle,steady=M.CLIP.idle,steady_since=0,time=0,speed=nil,accel=0,cooldown=0,oneshot=nil,left=0,hit=false,retrigger=false,
        extra_clips=extra_clips or {}}
end

-- Event inputs. `hit` interrupts every other one-shot.
function M.wall_contact(state,impact_speed)
    if (impact_speed or 0)>=M.WALL_IMPACT then state.hit=true end
end
function M.kart_collision(state,severity)
    if (severity or 0)>=M.KART_SEVERITY then state.hit=true end
end

local function start(state,clip)
    state.oneshot,state.left=clip,M.DURATION[clip]
    if clip~=M.CLIP.hit then state.cooldown=M.COOLDOWN end
    state.retrigger=true
end

local function steady_clip(state,steer)
    local current,since=state.steady,state.time-state.steady_since
    if since>=M.STEER_HOLD then
        local want=current
        if current==M.CLIP.idle then
            if steer>M.STEER_ON then want=M.CLIP.left elseif steer<-M.STEER_ON then want=M.CLIP.right end
        elseif current==M.CLIP.left then
            if steer<M.STEER_OFF then want=M.CLIP.idle end
        elseif current==M.CLIP.right then
            if steer>-M.STEER_OFF then want=M.CLIP.idle end
        end
        if want~=current then state.steady,state.steady_since=want,state.time end
    end
    return state.steady
end

-- Advance one frame. speed in m/s, steer in -1..1 (positive = left). Returns clip id and whether to (re)start it.
function M.step(state,dt,speed,steer,context)
    context=context or {}
    local extra=state.extra_clips
    local starting=extra.start and (context.phase=="ready" or context.phase=="countdown")
    local landed=extra.land and state.grounded==false and context.grounded==true
    local boosting=extra.boost and context.boosted==true and state.boosted~=true
    state.grounded,state.boosted=context.grounded,context.boosted
    state.time=state.time+dt
    if state.speed and dt>0 then
        local rate=(speed-state.speed)/dt
        state.accel=state.accel+(rate-state.accel)*math.min(1,dt*6)
    end
    state.speed=speed
    if starting or state.starting then state.accel=0 end
    state.starting=starting
    state.cooldown=math.max(0,state.cooldown-dt)
    if state.oneshot then
        state.left=state.left-dt
        if state.left<=0 then state.oneshot=nil end
    end
    if state.hit then
        state.hit=false;start(state,M.CLIP.hit)
    elseif starting and state.oneshot~=M.CLIP.hit then
        state.oneshot=nil
    elseif state.oneshot~=M.CLIP.hit and landed then
        start(state,extra.land)
    elseif state.oneshot~=M.CLIP.hit and boosting then
        start(state,extra.boost)
    elseif extra.airborne and context.grounded==false and state.oneshot~=M.CLIP.hit then
        state.oneshot=nil
    elseif not starting and not state.oneshot and state.cooldown<=0 then
        if state.accel>M.ACCEL_RATE then start(state,M.CLIP.accel)
        elseif state.accel<M.BRAKE_RATE then start(state,M.CLIP.brake) end
    end
    local steady=starting and extra.start or (extra.airborne and context.grounded==false and extra.airborne) or steady_clip(state,steer or 0)
    local clip=state.oneshot or steady
    local restart=clip~=state.clip or state.retrigger
    state.clip,state.retrigger=clip,false
    return clip,restart
end

-- Fixed presentation clips (Garage idle, result clips): requested once, then left alone.
function M.present(state,clip)
    if state.clip==clip then return clip,false end
    state.clip,state.oneshot,state.retrigger=clip,nil,false
    return clip,true
end

-- Result clip for a finishing position: the podium celebrates, everyone else is disappointed.
function M.result_clip(position,podium)
    return (position or 99)<=(podium or 3) and M.CLIP.victory or M.CLIP.defeat
end

return M
