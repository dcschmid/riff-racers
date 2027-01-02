-- Chooses which baked clip the driver and the kart play. Pure logic (no engine calls) so the rules are unit-tested.
-- Every driver ships the same 25 clips and every kart the 17 seated ones under the same names (docs/forma-racers.md). The kart always plays the clip of its
-- driver from the same frame on, so hands, steering wheel, front wheels and chassis stay together. Three kinds of clips:
--   loops     drive_idle, drift_*, boost, reverse, seated_pre_race
--   once      accelerate, brake, bump_*, jump_landing, seated_*, react_*: they end in the neutral seat and are left just before their last frame
--   guided    steer_left/right (the cursor follows the steering) and jump_airborne (the cursor follows the time in the air, then holds): `state.cursor`
-- The caller only (re)starts an animation when `step` says so: restarting every frame would freeze it.
local M={}
M.CLIP={idle="drive_idle",left="steer_left",right="steer_right",accel="accelerate",brake="brake",hit_left="bump_left",hit_right="bump_right",
    drift_left="drift_left",drift_right="drift_right",boost="boost",reverse="reverse",airborne="jump_airborne",land="jump_landing",start="seated_pre_race",
    frustration="seated_frustration",victory="seated_victory",defeat="seated_defeat",
    -- Character reactions (game/core/reactions, docs/character-reactions.md): head, neck, chest and face gestures baked onto drive_idle. They are the
    -- lowest-priority one-shots and only play while the hands are calm on the wheel. The kart keeps its drive_idle under them.
    react_gaze_left="react_gaze_left",react_gaze_right="react_gaze_right",react_nod="react_nod",react_shake="react_shake",
    react_surprise="react_surprise",react_confident="react_confident",react_disappointed="react_disappointed"}
-- Seconds of the clips every driver shares (30 fps: frames - 1). The length of the 25 standard clips differs per driver: `clip_seconds` in racers.json.
M.DURATION={react_gaze_left=39/30,react_gaze_right=39/30,react_nod=31/30,react_shake=37/30,react_surprise=33/30,react_confident=45/30,react_disappointed=57/30,
    accelerate=.8,brake=.8,bump_left=.7,bump_right=.7,jump_airborne=1,jump_landing=.6,seated_frustration=2,seated_victory=3,seated_defeat=3}
M.LOOPING={drive_idle=true,drift_left=true,drift_right=true,boost=true,reverse=true,seated_pre_race=true}
M.GUIDED={steer_left=true,steer_right=true,jump_airborne=true}
-- Cross-fade seconds by the clip being entered: quick for impacts, slower for relaxed poses.
M.BLEND={drive_idle=.22,steer_left=.12,steer_right=.12,accelerate=.10,brake=.10,bump_left=.06,bump_right=.06,drift_left=.16,drift_right=.16,boost=.12,
    reverse=.30,seated_pre_race=.20,jump_airborne=.12,jump_landing=.05,seated_frustration=.15,seated_victory=.25,seated_defeat=.30,
    react_gaze_left=.14,react_gaze_right=.14,react_nod=.12,react_shake=.10,react_surprise=.07,react_confident=.16,react_disappointed=.18}
-- Every one-shot hands over this long before its last frame, with a cross-fade that fits in.
M.LEAD,M.LEAD_BLEND=.08,.06
M.STEER_ON,M.STEER_OFF,M.STEER_HOLD=.06,.03,.30   -- steering hysteresis and how long the wheel must be centred before the idle loop takes over again
M.STEER_RATE=8                                    -- the shown steering follows the input at this many full locks a second (a key press is not a jump)
M.STEER_FIRM,M.STEER_LOOSE=.28,.15                -- poses with a centred wheel (boost, reverse, one-shots) give way to steering above FIRM and may return below LOOSE
M.ACCEL_RATE,M.BRAKE_RATE=7.0,-9.0                -- smoothed m/s^2 that start the acceleration / braking one-shot
M.COOLDOWN=1.4                                    -- seconds before another acceleration or braking one-shot
M.WALL_IMPACT,M.KART_SEVERITY=2.5,2.0             -- impact speed (wall) and severity (kart) that count as a hit
M.HIT_HOLD=.35                                    -- a hit owns the driver this long before firm steering may end it
M.AIR_DELAY=.10                                   -- seconds off the ground before the jump pose starts (a kerb is not a jump)
M.REVERSE_ON,M.REVERSE_OFF=-.8,-.2                -- m/s
-- Reaction to a rival's bump (seated_frustration). Only the driver who was *hit* gets angry: a kart contact event carries `severity` (how fast the
-- reporting driver drove into the other kart) and `impact_speed` (the closing speed), so the victim has a low severity at a high closing speed.
M.ANGRY_CLOSING,M.ANGRY_VICTIM=3.0,.5             -- minimum closing speed (m/s) and the share of it the victim may have contributed
M.ANGRY_COOLDOWN,M.ANGRY_WINDOW=7.0,1.2           -- seconds before the next outburst; how long a bump waits behind a heavier hit before it is dropped
-- Defold fades between two clips only: a third one that starts before the fade is over drops what was left of the first one in a single picture. That is hardly seen between poses at
-- the wheel (NEAR), but a head that leans forward jumped by up to 58 mm and a hand on its way back to the wheel by 15 cm (Nia Solara at every start). So while such a fade runs
-- (BLEND, at most .30 s) the next pose, the steering and the next one-shot wait for its end. A hit and a landing do not wait.
M.NEAR={drive_idle=true,steer_left=true,steer_right=true}
-- Character reactions never compete with the driving: one only starts while the wheel is centred, and it ends at once (a short cross-fade back to the
-- hands-on-wheel pose) when the player steers, drifts, leaves the ground, brakes or accelerates hard, or is hit.
-- A request waits at most REACT_WINDOW seconds (its own `window`) for such a moment and is dropped otherwise.
M.REACT_WINDOW=1.5

local C=M.CLIP
-- extra_clips: `motion_clips` of the driver asset (which reactions it ships); seconds: its `clip_seconds`; steer: the kart's `steer` table (docs/forma-racers.md).
function M.new(extra_clips,seconds,steer)
    return {clip=C.idle,time=0,speed=nil,accel=0,cooldown=0,oneshot=nil,left=0,played=0,hit=false,hit_side=nil,retrigger=false,extra_clips=extra_clips or {},
        seconds=seconds or {},steer_table=steer,steer=0,steering=false,firm=false,calm=0,air=0,flying=false,reversing=false,result=nil,result_time=0,angry=false,angry_window=0,
        angry_cooldown=0,drifting=false,drift_dir=1,react=nil,react_active=nil,react_priority=0,play_rate=1,cursor=nil,blend=nil,fade=0,away=false}
end
function M.seconds(state,clip) return state.seconds[clip] or M.DURATION[clip] or 1 end

-- Which side a rival is on: 1 = left of `own`'s heading, -1 = right, 0 = unknown. A kart faces (sin yaw, cos yaw); steering > 0 is a left turn,
-- which increases yaw, so the left-hand side is (cos yaw, -sin yaw).
function M.side_of(own,other)
    if not own or not other or own.x==nil or other.x==nil or own.yaw==nil then return 0 end
    local s=(other.x-own.x)*math.cos(own.yaw)-(other.z-own.z)*math.sin(own.yaw)
    if s>.05 then return 1 elseif s<-.05 then return -1 end
    return 0
end

local function is_hit(clip) return clip==C.hit_left or clip==C.hit_right end
local REACTION_CLIP={}
for _,name in ipairs({"react_gaze_left","react_gaze_right","react_nod","react_shake","react_surprise","react_confident","react_disappointed"}) do REACTION_CLIP[name]=true end
local function is_reaction(clip) return clip~=nil and REACTION_CLIP[clip]==true end
M.is_reaction=is_reaction
-- The kart's clip under a driver clip: the same one, and the idle under a reaction (which is drive_idle with a gesture on top, from its first frame).
function M.kart_clip(clip) return is_reaction(clip) and C.idle or clip end

-- Event inputs. `side` (optional, 1 = from the left, -1 = from the right, as M.side_of) picks the clip: bump_left is a hit from the left. A hit without a side
-- comes from the outside of the bend the kart is in.
function M.wall_contact(state,impact_speed,side)
    if (impact_speed or 0)>=M.WALL_IMPACT then state.hit=true;state.hit_side=side end
end
function M.kart_collision(state,severity,side)
    if (severity or 0)>=M.KART_SEVERITY then state.hit=true;state.hit_side=side end
end
-- A rival rammed this driver: queue the outburst (it runs after a heavier hit, never during the start). Returns whether it was queued.
-- Walls, a head-on contact where both drove into each other, a scrape and a second bump inside the cooldown do not count.
function M.rival_bump(state,data)
    if not data or data.kind~="kart" or not data.other_id then return false end
    local closing,severity=data.impact_speed or 0,data.severity or 0
    if closing<M.ANGRY_CLOSING or severity>closing*M.ANGRY_VICTIM then return false end
    if state.angry or state.angry_cooldown>0 or state.oneshot==C.frustration then return false end
    state.angry,state.angry_window=true,M.ANGRY_WINDOW
    return true
end
-- Queue a character reaction (see game/core/reactions). req = {clip = a CLIP name, rate, priority, window}. The driver must ship the clip;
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

local function start(state,clip,rate)
    state.oneshot,state.play_rate,state.played=clip,rate or 1,0
    state.left=M.seconds(state,clip)/state.play_rate-M.LEAD
    if not is_hit(clip) then state.cooldown=M.COOLDOWN end
    state.retrigger,state.react_active=true,nil
end

-- Cursor (0..1) of a steering clip at which the front wheels stand at `amount` (0..1) of the full lock: linear between the samples of the kart's table.
function M.steer_cursor(curve,amount)
    amount=math.max(0,math.min(1,amount))
    if not curve then return math.min(.9999,amount) end
    local at=amount*(#curve-1)
    local k=math.min(#curve-1,math.floor(at)+1)
    return math.min(.9999,curve[k]+(curve[k+1]-curve[k])*(at-(k-1)))
end

-- The pose the driver is in when no one-shot plays, and the cursor of a guided one.
local function pose(state,starting,context)
    if starting then return C.start end
    if state.flying then return C.airborne,math.min(.9999,(state.air-M.AIR_DELAY)/M.seconds(state,C.airborne)) end
    if state.drifting then return state.drift_dir>0 and C.drift_left or C.drift_right end
    if not state.firm then
        if context.boosted==true then return C.boost end
        if state.reversing then return C.reverse end
    end
    if state.steering then
        local curves,left=state.steer_table,state.steer>=0
        return left and C.left or C.right,M.steer_cursor(curves and (left and curves.left or curves.right),math.abs(state.steer))
    end
    return C.idle
end

-- Advance one frame. speed in m/s, steer in -1..1 (positive = left). Returns the clip id and whether to (re)start it; `state.cursor` guides a guided clip.
function M.step(state,dt,speed,steer,context)
    context=context or {}
    local starting=context.phase=="ready" or context.phase=="countdown"
    state.time=state.time+dt
    state.fade=math.max(0,state.fade-dt)
    local held=state.away and state.fade>0                     -- a fade away from a pose that is not NEAR still runs
    if state.speed and dt>0 then state.accel=state.accel+((speed-state.speed)/dt-state.accel)*math.min(1,dt*6) end
    state.speed=speed
    if starting or state.starting then state.accel=0 end
    state.starting=starting
    state.cooldown=math.max(0,state.cooldown-dt)
    state.angry_cooldown=math.max(0,state.angry_cooldown-dt)
    if state.angry then
        state.angry_window=state.angry_window-dt
        if state.angry_window<=0 then state.angry=false end
    end
    -- the shown steering
    local change=math.max(-M.STEER_RATE*dt,math.min(M.STEER_RATE*dt,(steer or 0)-state.steer))
    state.steer=state.steer+change
    local amount=math.abs(state.steer)
    if amount>M.STEER_ON then state.steering,state.calm=true,0
    elseif state.steering then
        state.calm=amount<M.STEER_OFF and state.calm+dt or 0
        if state.calm>=M.STEER_HOLD then state.steering=false end
    end
    if amount>M.STEER_FIRM then state.firm=true elseif amount<M.STEER_LOOSE then state.firm=false end
    if speed<M.REVERSE_ON then state.reversing=true elseif speed>M.REVERSE_OFF then state.reversing=false end
    -- the air: a jump starts after AIR_DELAY, the landing plays when it touches down
    local landed=false
    if context.grounded==false then
        state.air=state.air+dt
        if state.air>=M.AIR_DELAY then state.flying=true end
    else
        landed,state.flying,state.air=state.flying,false,0
    end
    -- a drift keeps the side it started on
    local drifting=context.drifting==true
    if drifting and not state.drifting then state.drift_dir=(steer or 0)<-.05 and -1 or 1 end
    state.drifting=drifting
    local ended=false
    if state.oneshot then
        state.left,state.played=state.left-dt,state.played+dt
        local clip=state.oneshot
        -- Driving is never blocked: steering, a drift or a jump ends a one-shot, so the hands and the front wheels are back on the player's line.
        local driving=state.firm or drifting
        if state.left<=0 then state.oneshot,ended=nil,true
        elseif is_hit(clip) or clip==C.land then if driving and state.played>=M.HIT_HOLD then state.oneshot=nil end
        elseif driving or state.flying then state.oneshot=nil
        elseif is_reaction(clip) and (state.hit or state.angry or state.accel>M.ACCEL_RATE or state.accel<M.BRAKE_RATE) then state.oneshot=nil end
        if not state.oneshot then state.react_active,state.play_rate=nil,1 end
    end
    local calm=not state.firm and not drifting and not state.flying
    if state.hit then
        -- A physical hit has priority over everything else, including a queued or running outburst.
        local side=state.hit_side
        if not side or side==0 then side=state.steer>0 and -1 or 1 end
        state.hit,state.hit_side=false,nil
        start(state,side>0 and C.hit_left or C.hit_right)
    elseif landed and not is_hit(state.oneshot) then start(state,C.land)
    elseif starting then
        if state.oneshot and not is_hit(state.oneshot) and not is_reaction(state.oneshot) then state.oneshot=nil end
    elseif state.angry and calm and not held and not is_hit(state.oneshot) then
        -- A queued outburst starts as soon as no hit is playing; the cooldown starts with it.
        state.angry=false
        start(state,C.frustration)
        state.angry_cooldown=M.ANGRY_COOLDOWN
    elseif calm and not held and not state.oneshot and state.cooldown<=0 and context.boosted~=true then
        if state.accel>M.ACCEL_RATE then start(state,C.accel) elseif state.accel<M.BRAKE_RATE then start(state,C.brake) end
    end
    if state.react then
        local r=state.react
        r.window=r.window-dt
        if r.window<=0 then state.react=nil
        elseif not state.oneshot and calm and not held and (starting or not (state.steering or state.reversing or context.boosted==true)) and not state.angry
            and state.accel<=M.ACCEL_RATE and state.accel>=M.BRAKE_RATE then
            state.react=nil
            start(state,r.clip,r.rate)
            state.react_active,state.react_priority=r.clip,r.priority
        end
    end
    local clip,cursor=state.oneshot,nil
    if not clip then
        clip,cursor=pose(state,starting,context)
        if held and clip~=state.clip then
            clip,cursor=state.clip,state.cursor
            if clip==C.left or clip==C.right then                       -- the wheel goes on following the steering, as far as this clip turns to that side
                cursor=M.steer_cursor(state.steer_table and (clip==C.left and state.steer_table.left or state.steer_table.right),clip==C.left and state.steer or -state.steer)
            end
        end
        state.play_rate=cursor and 0 or 1
    end
    local restart=clip~=state.clip or state.retrigger
    -- a one-shot that played out hands over while its last frames still run
    if restart then
        state.blend=ended and M.LEAD_BLEND or M.BLEND[clip]
        state.away=held or not (M.NEAR[state.clip] or is_reaction(state.clip))
        state.fade=state.blend or 0
    end
    state.clip,state.cursor,state.retrigger=clip,cursor,false
    return clip,restart
end

-- Fixed presentation clips (the review option): requested once, then left alone.
function M.present(state,clip)
    if state.clip==clip then return clip,false end
    state.clip,state.oneshot,state.retrigger,state.play_rate,state.cursor,state.blend=clip,nil,false,1,nil,M.BLEND[clip]
    state.speed,state.accel,state.fade=nil,0,0
    return clip,true
end
-- Presents a result clip once; nil when it has played out (or the driver stays calm): the caller goes on with `step`, so hands and wheels steer the kart home.
-- Asked every frame while the driver is finished: `dt` advances the clip's own time.
function M.present_result(state,dt,clip)
    if state.result~=clip then state.result,state.result_time=clip,0 end
    if clip==C.idle or state.result_time>=M.seconds(state,clip)-M.LEAD then return nil end
    state.result_time=state.result_time+dt
    return M.present(state,clip)
end
-- Result clip for a finishing position: the podium celebrates, the upper half of the field stays calm and the lower half is disappointed. The caller only asks once
-- the race itself has confirmed the finish.
function M.result_clip(position,podium,_,field)
    local p=position or 99
    if p<=(podium or 3) then return C.victory end
    if p<=math.ceil((field or 12)/2) then return C.idle end
    return C.defeat
end
return M
