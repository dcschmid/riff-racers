-- Chooses which baked driver clip should play. Pure logic (no engine calls) so the rules are unit-tested.
-- A driver model with clips (`animated` in racers.json) steers between: steady clips that loop (idle and the two
-- steering poses), short one-shots triggered by real events (acceleration, braking, a hit) and the Garage and
-- result clips. The caller only restarts an animation when `step` says so: restarting every frame would freeze it.
local M={}
M.CLIP={idle="drive_idle",left="drive_left",right="drive_right",accel="drive_accel",brake="drive_brake",hit="drive_hit",
    garage="garage_idle",victory="victory",defeat="defeat",stand="stand_idle",start="start_anticipation",
    boost="drive_boost",airborne="drive_airborne",land="drive_land",
    left_hard="drive_left_hard",right_hard="drive_right_hard",spin="drive_spin",recover="drive_recover",
    -- Optional clips of a fully animated seat (Mika): drift poses with an exit, impacts that know their side, the reaction to a rival's bump,
    -- a harder brake, the hand brake and the graded result clips. A driver ships them through `motion_clips`; without them nothing changes.
    drift_left="drive_drift_left",drift_right="drive_drift_right",drift_end_left="drive_drift_left_exit",drift_end_right="drive_drift_right_exit",
    hit_left="drive_hit_left",hit_right="drive_hit_right",angry_left="drive_angry_left",angry_right="drive_angry_right",
    brake_hard="drive_brake_hard",handbrake="drive_handbrake",small_victory="victory_small",stand_victory="victory_stand",
    -- Defold shows the model's bind pose as soon as a once-played clip ends. A result clip therefore hands over to a looping hold of its last pose.
    victory_hold="victory_hold",defeat_hold="defeat_hold",small_victory_hold="victory_small_hold",stand_victory_hold="victory_stand_hold",
    -- Character reactions (game/core/reactions, docs/character-reactions.md): head, neck, chest and face gestures baked onto the seated idle pose. Optional per driver
    -- (`motion_clips` keys of the same names); they are the lowest-priority one-shots and only play while the hands are calm on the wheel.
    react_gaze_left="react_gaze_left",react_gaze_right="react_gaze_right",react_nod="react_nod",react_shake="react_shake",
    react_surprise="react_surprise",react_confident="react_confident",react_disappointed="react_disappointed"}
-- Seconds of the one-shot clips (frames - 1 at the clip's frame rate: 24 fps for the older clips, 30 fps for the optional ones).
M.DURATION={drive_accel=19/24,drive_brake=19/24,drive_hit=17/24,victory=59/24,defeat=59/24,drive_boost=19/24,drive_land=19/24,drive_recover=23/24,
    drive_drift_left_exit=21/30,drive_drift_right_exit=21/30,drive_hit_left=23/30,drive_hit_right=23/30,drive_angry_left=94/30,drive_angry_right=94/30,
    drive_brake_hard=23/30,drive_handbrake=37/30,victory_small=53/30,victory_stand=110/30,
    react_gaze_left=39/30,react_gaze_right=39/30,react_nod=31/30,react_shake=37/30,react_surprise=33/30,react_confident=45/30,react_disappointed=57/30}
-- Length of the result clips of a driver that ships the hold clips (30 fps: frames - 1); the hold starts when the result clip has played out.
M.RESULT_LENGTH={victory=103/30,defeat=79/30,victory_small=53/30,victory_stand=110/30}
M.LOOPING={drive_idle=true,drive_left=true,drive_right=true,garage_idle=true,stand_idle=true,start_anticipation=true,drive_airborne=true,
    drive_left_hard=true,drive_right_hard=true,drive_spin=true,drive_drift_left=true,drive_drift_right=true,
    victory_hold=true,defeat_hold=true,victory_small_hold=true,victory_stand_hold=true}
-- Cross-fade seconds by the clip being entered: quick for impacts, slower for relaxed poses.
M.BLEND={drive_idle=.25,drive_left=.18,drive_right=.18,drive_accel=.10,drive_brake=.10,drive_hit=.06,garage_idle=.30,victory=.25,defeat=.30,
    stand_idle=.30,start_anticipation=.20,drive_boost=.08,drive_airborne=.12,drive_land=.06,
    drive_left_hard=.16,drive_right_hard=.16,drive_spin=.08,drive_recover=.22,
    drive_drift_left=.15,drive_drift_right=.15,drive_drift_left_exit=.20,drive_drift_right_exit=.20,drive_hit_left=.06,drive_hit_right=.06,
    drive_angry_left=.12,drive_angry_right=.12,drive_brake_hard=.08,drive_handbrake=.12,victory_small=.25,victory_stand=.25,
    victory_hold=.15,defeat_hold=.15,victory_small_hold=.15,victory_stand_hold=.15,
    react_gaze_left=.14,react_gaze_right=.14,react_nod=.12,react_shake=.10,react_surprise=.07,react_confident=.16,react_disappointed=.18}
M.STEER_ON,M.STEER_OFF,M.STEER_HOLD=.35,.18,.30   -- steering hysteresis and the minimum time in a steering clip
M.HARD_ON,M.HARD_OFF,M.DRIFT_HARD=.78,.55,.50    -- hard steering (optional clips): full lock, back to normal, and the lower limit while drifting
M.ACCEL_RATE,M.BRAKE_RATE=7.0,-9.0                -- smoothed m/s^2 that start the acceleration / braking one-shot
M.COOLDOWN=1.4                                    -- seconds before another acceleration or braking one-shot
M.WALL_IMPACT,M.KART_SEVERITY=2.5,2.0             -- impact speed (wall) and severity (kart) that count as a hit
M.SPIN_WALL,M.SPIN_KART,M.SPIN_TIME=8.0,8.0,.9    -- a heavier impact is a loss of control (optional spin clip), then the recover one-shot
-- Reaction to a rival's bump (optional angry clips). Only the driver who was *hit* gets angry: a kart contact event carries `severity` (how fast the
-- reporting driver drove into the other kart) and `impact_speed` (the closing speed), so the victim has a low severity at a high closing speed.
M.ANGRY_CLOSING,M.ANGRY_VICTIM=3.0,.5             -- minimum closing speed (m/s) and the share of it the victim may have contributed
M.ANGRY_COOLDOWN,M.ANGRY_WINDOW=7.0,1.2           -- seconds before the next outburst; how long a bump waits behind a heavier hit before it is dropped
M.ANGRY_STEER_BREAK=.65                           -- steering harder than this ends the outburst so the hands are back on the wheel
M.HARD_BRAKE_RATE=-16.0                           -- smoothed m/s^2 for the optional harder braking clip
-- The hand brake is the drift button: the lever is pulled when a drift starts. A request waits this long behind a hit or an outburst before it is dropped,
-- and the next pull is ignored for HANDBRAKE_WAIT seconds (the clip is 1.2 s), so a chain of short drifts does not keep the hand off the wheel.
M.HANDBRAKE_WINDOW,M.HANDBRAKE_WAIT=.3,2.5
-- Character reactions never compete with the driving: one only starts while the steering pose is the calm idle and the stick is almost centred, and it ends at
-- once (a short cross-fade back to the hands-on-wheel pose) when the player steers harder, drifts, leaves the ground, brakes or accelerates hard, or is hit.
-- A request waits at most REACT_WINDOW seconds (its own `window`) for such a moment and is dropped otherwise.
M.REACT_STEER_START,M.REACT_STEER_BREAK,M.REACT_WINDOW=.22,.5,1.5

function M.new(extra_clips)
    return {clip=M.CLIP.idle,steady=M.CLIP.idle,steady_since=0,time=0,speed=nil,accel=0,cooldown=0,oneshot=nil,left=0,hit=false,retrigger=false,
        spin=false,spin_left=0,extra_clips=extra_clips or {},result=nil,result_time=0,hit_side=nil,angry=nil,angry_window=0,angry_cooldown=0,drifting=false,drift_dir=1,
        drift_exit=nil,handbrake=false,handbrake_window=0,handbrake_wait=0,react=nil,react_active=nil,react_priority=0,play_rate=1}
end

-- Which side a rival is on: 1 = left of `own`'s heading, -1 = right, 0 = unknown. A kart faces (sin yaw, cos yaw); steering > 0 is a left turn,
-- which increases yaw, so the left-hand side is (cos yaw, -sin yaw).
function M.side_of(own,other)
    if not own or not other or own.x==nil or other.x==nil or own.yaw==nil then return 0 end
    local s=(other.x-own.x)*math.cos(own.yaw)-(other.z-own.z)*math.sin(own.yaw)
    if s>.05 then return 1 elseif s<-.05 then return -1 end
    return 0
end

local function is_hit(clip) return clip==M.CLIP.hit or clip==M.CLIP.hit_left or clip==M.CLIP.hit_right end
local function is_angry(clip) return clip~=nil and (clip==M.CLIP.angry_left or clip==M.CLIP.angry_right) end
local REACTION_CLIP={}
for _,name in ipairs({"react_gaze_left","react_gaze_right","react_nod","react_shake","react_surprise","react_confident","react_disappointed"}) do REACTION_CLIP[name]=true end
local function is_reaction(clip) return clip~=nil and REACTION_CLIP[clip]==true end
M.is_reaction=is_reaction

-- Event inputs. `hit` interrupts every other one-shot; a heavy impact is a spin-out for drivers that ship the spin clip.
-- `side` (optional, from M.side_of) picks the impact clip that leans away from the other kart.
function M.wall_contact(state,impact_speed,side)
    local v=impact_speed or 0
    if v>=M.SPIN_WALL and state.extra_clips.spin then state.spin=true
    elseif v>=M.WALL_IMPACT then state.hit=true;state.hit_side=side end
end
function M.kart_collision(state,severity,side)
    local v=severity or 0
    if v>=M.SPIN_KART and state.extra_clips.spin then state.spin=true
    elseif v>=M.KART_SEVERITY then state.hit=true;state.hit_side=side end
end

-- A rival rammed this driver: queue the angry outburst (it runs after a heavier hit, never during the start). Returns whether it was queued.
-- Walls, a head-on contact where both drove into each other, a scrape and a second bump inside the cooldown do not count.
function M.rival_bump(state,data,side)
    local extra=state.extra_clips
    if not (extra.angry_left or extra.angry_right) or not data or data.kind~="kart" or not data.other_id then return false end
    local closing,severity=data.impact_speed or 0,data.severity or 0
    if closing<M.ANGRY_CLOSING or severity>closing*M.ANGRY_VICTIM then return false end
    if state.angry or state.angry_cooldown>0 or is_angry(state.oneshot) then return false end
    state.angry=((side or 0)<0 and extra.angry_right or extra.angry_left) or extra.angry_right or extra.angry_left
    state.angry_window=M.ANGRY_WINDOW
    return true
end
-- Hand brake (the game drives it from the drift start): plays the optional lever clip unless a hit or an outburst owns the driver.
-- Returns whether the request was taken (no clip, a pull already running or still cooling down: no).
function M.handbrake(state)
    local clip=state.extra_clips.handbrake
    if not clip or state.handbrake_wait>0 or state.oneshot==clip then return false end
    state.handbrake,state.handbrake_window=true,M.HANDBRAKE_WINDOW
    return true
end

-- Queue a character reaction (see game/core/reactions). req = {clip = a CLIP name or the optional-clip key, rate, priority, window}. The driver must ship the clip;
-- a queued or playing reaction is only replaced by a higher priority. Returns accepted, seconds it will take at its playback rate.
function M.react(state,req)
    local clip=req and req.clip and (state.extra_clips[req.clip])
    if not clip or not M.DURATION[clip] then return false,0 end
    local priority=req.priority or 1
    if state.react and priority<=state.react.priority then return false,0 end
    if state.react_active and priority<=state.react_priority then return false,0 end
    local rate=math.max(.5,math.min(1.6,req.rate or 1))
    state.react={clip=clip,rate=rate,priority=priority,window=req.window or M.REACT_WINDOW}
    return true,M.DURATION[clip]/rate
end

local function start(state,clip)
    state.oneshot,state.left,state.play_rate=clip,M.DURATION[clip],1
    if not is_hit(clip) then state.cooldown=M.COOLDOWN end
    state.retrigger=true
end

-- Steady clip: idle, the two steering poses and, for drivers that ship them, the two hard-steering poses.
-- Hard steering needs the stronger input (or a drift) to enter and drops back to the normal pose below HARD_OFF.
local function steady_clip(state,steer,drifting)
    local current,since=state.steady,state.time-state.steady_since
    if since>=M.STEER_HOLD then
        local C,extra=M.CLIP,state.extra_clips
        local LH,RH=extra.left_hard,extra.right_hard
        local mag=math.abs(steer)
        local heavy=LH~=nil and RH~=nil and (mag>M.HARD_ON or (drifting and mag>M.DRIFT_HARD) or false)
        local want=current
        if current==C.idle then
            if steer>M.STEER_ON then want=heavy and LH or C.left elseif steer<-M.STEER_ON then want=heavy and RH or C.right end
        elseif current==C.left then
            if steer<M.STEER_OFF then want=C.idle elseif heavy and steer>0 then want=LH end
        elseif current==C.right then
            if steer>-M.STEER_OFF then want=C.idle elseif heavy and steer<0 then want=RH end
        elseif current==LH then
            if steer<M.STEER_OFF then want=C.idle elseif not heavy and steer<M.HARD_OFF then want=C.left end
        elseif current==RH then
            if steer>-M.STEER_OFF then want=C.idle elseif not heavy and steer>-M.HARD_OFF then want=C.right end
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
        state.rate=rate
        state.accel=state.accel+(rate-state.accel)*math.min(1,dt*6)
    end
    state.speed=speed
    if starting or state.starting then state.accel=0 end
    state.starting=starting
    state.cooldown=math.max(0,state.cooldown-dt)
    state.angry_cooldown=math.max(0,state.angry_cooldown-dt)
    state.handbrake_wait=math.max(0,state.handbrake_wait-dt)
    if state.handbrake then
        state.handbrake_window=state.handbrake_window-dt
        if state.handbrake_window<=0 then state.handbrake=false end
    end
    if state.angry then
        state.angry_window=state.angry_window-dt
        if state.angry_window<=0 then state.angry=nil end
    end
    if state.oneshot then
        state.left=state.left-dt
        if state.left<=0 then state.oneshot=nil end
    end
    -- Driving is never blocked: hard steering ends an outburst so the hands return to the wheel.
    if is_angry(state.oneshot) and math.abs(steer or 0)>M.ANGRY_STEER_BREAK then state.oneshot=nil end
    -- Drift: remember the side it started on; when it ends, the optional exit clip plays once.
    local drifting=context.drifting==true
    if drifting and not state.drifting then state.drift_dir=(steer or 0)<-.05 and -1 or 1;state.drift_exit=nil end
    if state.drifting and not drifting then
        state.drift_exit=(state.drift_dir>0 and extra.drift_end_left or extra.drift_end_right) or extra.drift_end_left or extra.drift_end_right
    end
    state.drifting=drifting
    -- A character reaction gives way to the driving at once: harder steering, a drift, leaving the ground, hard acceleration or braking, a hit or a spin.
    if state.react_active then
        if state.oneshot~=state.react_active then state.react_active=nil
        elseif math.abs(steer or 0)>M.REACT_STEER_BREAK or context.grounded==false or drifting or state.hit or state.spin or state.angry or state.handbrake
            or state.accel>M.ACCEL_RATE or state.accel<M.BRAKE_RATE then
            state.oneshot,state.react_active,state.left=nil,nil,0
        end
    end
    -- A spin-out (heavy impact, optional clip) owns the driver until it ends, then the recover one-shot plays.
    if state.spin then state.spin=false;state.hit=false;state.oneshot=nil;state.spin_left=M.SPIN_TIME end
    local spinning=state.spin_left>0
    if spinning then
        state.hit=false
        state.spin_left=state.spin_left-dt
        if state.spin_left<=0 then
            state.spin_left,spinning=0,false
            if extra.recover then start(state,extra.recover) end
        end
    end
    local drift_steady
    if drifting then drift_steady=(state.drift_dir>0 and extra.drift_left or extra.drift_right) or extra.drift_left or extra.drift_right end
    if spinning then
        state.oneshot=nil
    elseif state.hit then
        -- A heavy physical reaction has priority over everything else, including a queued or running outburst.
        local side,clip=state.hit_side,M.CLIP.hit
        if side and side>0 and extra.hit_left then clip=extra.hit_left elseif side and side<0 and extra.hit_right then clip=extra.hit_right end
        state.hit,state.hit_side,state.handbrake=false,nil,false
        start(state,clip)
    elseif starting and not is_hit(state.oneshot) and not is_reaction(state.oneshot) then
        state.oneshot=nil
    elseif state.angry and not is_hit(state.oneshot) then
        -- A queued outburst starts as soon as no hit is playing; the cooldown starts with it.
        local clip=state.angry
        state.angry=nil
        start(state,clip)
        state.angry_cooldown=M.ANGRY_COOLDOWN
    elseif state.handbrake and not is_hit(state.oneshot) and not is_angry(state.oneshot) then
        state.handbrake,state.handbrake_wait=false,M.HANDBRAKE_WAIT
        start(state,extra.handbrake)
    elseif state.drift_exit and not is_hit(state.oneshot) and not is_angry(state.oneshot) then
        local clip=state.drift_exit
        state.drift_exit=nil
        start(state,clip)
    elseif not is_hit(state.oneshot) and not is_angry(state.oneshot) and landed then
        start(state,extra.land)
    elseif not is_hit(state.oneshot) and not is_angry(state.oneshot) and boosting then
        start(state,extra.boost)
    elseif extra.airborne and context.grounded==false and not is_hit(state.oneshot) then
        state.oneshot=nil
    elseif not starting and not state.oneshot and state.cooldown<=0 then
        if state.accel>M.ACCEL_RATE then start(state,M.CLIP.accel)
        elseif state.accel<M.BRAKE_RATE then
            -- the smoothed rate crosses the brake threshold early; the raw rate tells how hard the stop really is
            start(state,(extra.brake_hard and (state.rate or 0)<M.HARD_BRAKE_RATE) and extra.brake_hard or M.CLIP.brake)
        end
    end
    if state.react then
        local r=state.react
        r.window=r.window-dt
        if r.window<=0 then state.react=nil
        elseif not state.oneshot and not spinning and not drifting and not state.hit and not state.angry and not state.handbrake and not state.drift_exit
            and context.grounded~=false and math.abs(steer or 0)<M.REACT_STEER_START and (starting or state.steady==M.CLIP.idle)
            and state.accel<=M.ACCEL_RATE and state.accel>=M.BRAKE_RATE then
            state.react=nil
            start(state,r.clip)
            state.left,state.play_rate,state.react_active,state.react_priority=M.DURATION[r.clip]/r.rate,r.rate,r.clip,r.priority
        end
    end
    local steady=starting and extra.start or (extra.airborne and context.grounded==false and extra.airborne) or drift_steady or steady_clip(state,steer or 0,context.drifting)
    local clip=(spinning and extra.spin) or state.oneshot or steady
    local restart=clip~=state.clip or state.retrigger
    state.clip,state.retrigger=clip,false
    return clip,restart
end

-- Fixed presentation clips (Garage idle, result clips): requested once, then left alone.
function M.present(state,clip)
    if state.clip==clip then return clip,false end
    state.clip,state.oneshot,state.retrigger,state.play_rate=clip,nil,false,1
    return clip,true
end

-- Presents a result clip and, for a driver that ships the matching hold clip, hands over to the hold once the result clip has played out.
-- Asked every frame while the driver is finished: `dt` advances the clip's own time, the hold is chosen from it (no restart of the result clip).
function M.present_result(state,dt,clip)
    if state.result~=clip then state.result,state.result_time=clip,0 end
    state.result_time=state.result_time+dt
    local extra,hold=state.extra_clips,nil
    if clip==M.CLIP.victory then hold=extra.victory_hold
    elseif clip==M.CLIP.defeat then hold=extra.defeat_hold
    elseif clip==extra.small_victory then hold=extra.small_victory_hold
    elseif clip==extra.stand_victory then hold=extra.stand_victory_hold end
    local length=M.RESULT_LENGTH[clip]
    -- a finish reaction (head-only gesture on the idle pose) plays once and hands over to the idle loop
    if is_reaction(clip) then hold,length=M.CLIP.idle,M.DURATION[clip] end
    if hold and length and state.result_time>=length then return M.present(state,hold) end
    return M.present(state,clip)
end

-- Result clip for a finishing position: the podium celebrates, everyone else is disappointed. The caller only asks once the race itself has
-- confirmed the finish. A driver that ships the optional `small_victory` clip gets graded results instead: only the winner celebrates fully,
-- the rest of the podium pumps a fist, the upper half of the field stays calm and only the lower half is disappointed.
function M.result_clip(position,podium,extra,field)
    local p,top=position or 99,podium or 3
    if extra and extra.small_victory then
        if p==1 then return M.CLIP.victory end
        if p<=top then return extra.small_victory end
        if p<=math.ceil((field or 12)/2) then return M.CLIP.idle end
        return M.CLIP.defeat
    end
    return p<=top and M.CLIP.victory or M.CLIP.defeat
end

-- Clip for a driver standing on the results podium (Garage and result screens): the winner celebrates standing, the others stand proud.
function M.podium_clip(position,podium,extra)
    if extra and extra.stand_victory and (position or 99)<=(podium or 3) then return extra.stand_victory end
    return M.CLIP.stand
end

return M
