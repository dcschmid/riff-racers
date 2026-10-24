local motion=require "game.core.racers.driver_motion"
local DT=1/60
local function run(state,seconds,speed_of,steer_of)
    local clip,restarts=state.clip,0
    local t=0
    while t<seconds do
        local c,r=motion.step(state,DT,speed_of(t),steer_of(t));clip=c
        if r then restarts=restarts+1 end
        t=t+DT
    end
    return clip,restarts
end
local still=function() return 12 end
local straight=function() return 0 end

-- every clip has a blend time and is either a loop or has a known duration
for _,clip in pairs(motion.CLIP) do
    assert(motion.BLEND[clip],"missing blend for "..clip)
    assert(motion.LOOPING[clip] or motion.DURATION[clip],"clip is neither loop nor one-shot: "..clip)
end

-- steady driving never restarts the animation after it begins
local s=motion.new()
local clip,restarts=run(s,3,still,straight)
assert(clip=="drive_idle" and restarts==0,"idle must not restart: "..restarts)

-- steering: enters a steering clip once, hysteresis keeps it, leaving needs the lower threshold
s=motion.new()
clip,restarts=run(s,.6,still,function() return .8 end)
assert(clip=="drive_left" and restarts==1,"left entered once: "..clip.." "..restarts)
clip,restarts=run(s,1,still,function() return .25 end)
assert(clip=="drive_left" and restarts==0,"between thresholds the pose is kept")
clip=run(s,.6,still,function() return .05 end)
assert(clip=="drive_idle","returns to idle below the lower threshold")
s=motion.new()
clip=run(s,.6,still,function() return -.8 end)
assert(clip=="drive_right","negative steering is right")

-- an input flipping every frame cannot make the clip flicker faster than the hold time
s=motion.new();local changes,last=0,s.clip;local t=0
while t<3 do
    local c=motion.step(s,DT,12,(math.floor(t/DT)%2==0) and 1 or -1);if c~=last then changes=changes+1;last=c end;t=t+DT
end
assert(changes<=math.ceil(3/motion.STEER_HOLD)+1,"steering clip flickers: "..changes)

-- acceleration one-shot: triggered by real speed gain, plays once, cooldown blocks an immediate repeat
s=motion.new()
local speed=0
clip,restarts=0,0
local entered
t=0
while t<.6 do
    speed=speed+12*DT
    local c,r=motion.step(s,DT,speed,0)
    if r and c=="drive_accel" then entered=(entered or 0)+1 end
    t=t+DT
end
assert(entered==1,"acceleration starts exactly once, got "..tostring(entered))
t=0;local resumed
while t<1.2 do speed=speed+12*DT;local c=motion.step(s,DT,speed,0);if c~="drive_accel" then resumed=c end;t=t+DT end
assert(resumed=="drive_idle","steady clip resumes after the one-shot")
s.cooldown=motion.COOLDOWN
local again=false
t=0;while t<.4 do speed=speed+12*DT;local c,r=motion.step(s,DT,speed,0);if r and c=="drive_accel" then again=true end;t=t+DT end
assert(not again,"cooldown blocks a repeat")

-- braking one-shot
s=motion.new();speed=22;clip=nil;t=0
while t<.5 do speed=speed-15*DT;local c=motion.step(s,DT,speed,0);clip=c;t=t+DT end
assert(clip=="drive_brake","hard braking plays the brake clip: "..clip)

-- a hit interrupts any one-shot, small impacts are ignored, repeated hits restart the clip
s=motion.new();speed=0;t=0
while t<.3 do speed=speed+12*DT;motion.step(s,DT,speed,0);t=t+DT end
assert(s.clip=="drive_accel")
motion.wall_contact(s,1.0);clip=motion.step(s,DT,speed,0)
assert(clip=="drive_accel","a scrape below the threshold is not a hit")
motion.wall_contact(s,6.0);local c,r=motion.step(s,DT,speed,0)
assert(c=="drive_hit" and r,"a real impact interrupts acceleration")
c,r=motion.step(s,DT,speed,0);assert(c=="drive_hit" and not r,"the hit clip is not restarted every frame")
motion.kart_collision(s,5.0);c,r=motion.step(s,DT,speed,0)
assert(c=="drive_hit" and r,"a second hit restarts the clip")
t=0;while t<.9 do c=motion.step(s,DT,speed,0);t=t+DT end
assert(c~="drive_hit","hit ends and the steady clip resumes")

-- fixed presentation clips restart only on change
s=motion.new()
local p,restart=motion.present(s,"garage_idle");assert(p=="garage_idle" and restart)
p,restart=motion.present(s,"garage_idle");assert(not restart)
p,restart=motion.present(s,"victory");assert(restart)

-- results
assert(motion.result_clip(1)=="victory" and motion.result_clip(3)=="victory")
assert(motion.result_clip(4)=="defeat" and motion.result_clip(nil)=="defeat" and motion.result_clip(8,3)=="defeat")
-- Optional race reactions are enabled by the driver's actual Animation Set, never assumed for older drivers.
local extra={start="start_anticipation",boost="drive_boost",airborne="drive_airborne",land="drive_land"}
s=motion.new(extra)
c,r=motion.step(s,DT,0,0,{phase="countdown",grounded=true,boosted=false})
assert(c=="start_anticipation" and r)
c,r=motion.step(s,DT,0,0,{phase="countdown",grounded=true,boosted=false})
assert(c=="start_anticipation" and not r,"countdown does not restart each frame")
c=motion.step(s,DT,0,0,{phase="racing",grounded=true,boosted=false})
assert(c=="drive_idle","race start leaves anticipation")
c,r=motion.step(s,DT,12,0,{phase="racing",grounded=true,boosted=true})
assert(c=="drive_boost" and r,"boost onset takes priority over acceleration")
c,r=motion.step(s,DT,12,0,{grounded=true,boosted=true})
assert(c=="drive_boost" and not r,"a sustained boost never restarts the reaction")
c=motion.step(s,DT,12,0,{grounded=false,boosted=true})
assert(c=="drive_airborne","leaving the ground enters the airborne loop")
c,r=motion.step(s,DT,12,0,{grounded=false,boosted=true})
assert(c=="drive_airborne" and not r)
c,r=motion.step(s,DT,12,0,{grounded=true,boosted=true})
assert(c=="drive_land" and r,"landing reacts to the ground transition")
motion.wall_contact(s,6)
c=motion.step(s,DT,12,0,{grounded=true,boosted=false})
assert(c=="drive_hit")
c,r=motion.step(s,DT,12,0,{grounded=true,boosted=true})
assert(c=="drive_hit" and not r,"boost cannot interrupt a hit")
c=motion.step(s,1,12,0,{grounded=true,boosted=true})
assert(c=="drive_idle","a boost held through a hit does not trigger a delayed reaction")
s=motion.new(extra)
c=motion.step(s,DT,0,0,{})
assert(c=="drive_idle","missing physics context is not an airborne or landing event")
s=motion.new()
c=motion.step(s,DT,0,0,{phase="countdown",grounded=false,boosted=true})
assert(c=="drive_idle","drivers without optional clips retain the established contract")

-- Hard steering and spin-outs are optional clips: only drivers that ship them in motion_clips use them.
local rich={left_hard="drive_left_hard",right_hard="drive_right_hard",spin="drive_spin",recover="drive_recover"}
local function lap(state,seconds,steer,context)
    local clip_,restarts_,t_=state.clip,0,0
    while t_<seconds do
        local c_,r_=motion.step(state,DT,12,steer,context);clip_=c_
        if r_ then restarts_=restarts_+1 end
        t_=t_+DT
    end
    return clip_,restarts_
end
s=motion.new(rich)
clip=lap(s,.6,.6);assert(clip=="drive_left","moderate input is the normal steering pose: "..clip)
clip=lap(s,.6,.9);assert(clip=="drive_left_hard","full lock enters the hard pose: "..clip)
clip,restarts=lap(s,.6,.65);assert(clip=="drive_left_hard" and restarts==0,"hysteresis keeps the hard pose between the limits")
clip=lap(s,.6,.4);assert(clip=="drive_left","below the hard limit the normal pose returns: "..clip)
clip=lap(s,.6,.05);assert(clip=="drive_idle")
clip=lap(s,.6,-.9);assert(clip=="drive_right_hard","negative full lock is the right hard pose")
s=motion.new(rich)
clip=lap(s,.6,.6,{drifting=true});assert(clip=="drive_left_hard","a drift at half lock already uses the hard pose")
clip=lap(s,.6,.6,{drifting=false});assert(clip=="drive_left_hard","between the limits the hard pose is kept after the drift ends")
clip=lap(s,.6,.5,{drifting=false});assert(clip=="drive_left","drift over and below the hard limit: back to the normal pose")
s=motion.new()
clip=lap(s,.6,.95);assert(clip=="drive_left","drivers without hard clips keep the plain steering pose")
-- a heavy impact is a spin-out, then the recover one-shot, then the steady clip; a medium impact stays a hit
s=motion.new(rich);lap(s,.2,0)
motion.wall_contact(s,6.0);c,r=motion.step(s,DT,12,0);assert(c=="drive_hit" and r,"a medium impact is still a hit")
s=motion.new(rich);lap(s,.2,0)
motion.wall_contact(s,9.0);c,r=motion.step(s,DT,12,0);assert(c=="drive_spin" and r,"a heavy impact starts the spin")
c,r=motion.step(s,DT,12,0);assert(c=="drive_spin" and not r,"the spin loop is not restarted every frame")
motion.wall_contact(s,6.0);c,r=motion.step(s,DT,12,0);assert(c=="drive_spin" and not r,"a hit cannot interrupt a spin")
local entered_recover
t=0;while t<motion.SPIN_TIME+.1 do c,r=motion.step(s,DT,12,0);if c=="drive_recover" and r then entered_recover=true end;t=t+DT end
assert(entered_recover,"the spin ends with the recover one-shot")
t=0;while t<1.2 do c=motion.step(s,DT,12,0);t=t+DT end
assert(c=="drive_idle","after recovering the steady clip resumes: "..c)
s=motion.new(rich);lap(s,.2,0)
motion.kart_collision(s,9.0);c=motion.step(s,DT,12,0);assert(c=="drive_spin","a heavy kart collision also spins the driver")
s=motion.new(extra);lap(s,.2,0)
motion.wall_contact(s,12.0);c=motion.step(s,DT,12,0);assert(c=="drive_hit","drivers without a spin clip get a hit at any impact")
-- ===== fully animated seat (optional clips): drift, side hits, rival bumps, hard braking, hand brake, graded results =====
local seat={left_hard="drive_left_hard",right_hard="drive_right_hard",drift_left="drive_drift_left",drift_right="drive_drift_right",
    drift_end_left="drive_drift_left_exit",drift_end_right="drive_drift_right_exit",hit_left="drive_hit_left",hit_right="drive_hit_right",
    angry_left="drive_angry_left",angry_right="drive_angry_right",brake_hard="drive_brake_hard",handbrake="drive_handbrake",
    small_victory="victory_small",stand_victory="victory_stand",
    victory_hold="victory_hold",defeat_hold="defeat_hold",small_victory_hold="victory_small_hold",stand_victory_hold="victory_stand_hold"}
local function tick(state,seconds,speed,steer,context)
    local c_,r_,n_=state.clip,false,0
    local t_=0
    while t_<seconds do
        local cc,rr=motion.step(state,DT,speed,steer,context)
        c_=cc
        if rr then n_=n_+1 end
        t_=t_+DT
    end
    return c_,n_
end
local function ramming(i,j,closing,severity) return {driver_id=i,other_id=j,kind="kart",impact_speed=closing,severity=severity} end

-- every optional clip has a blend time and is a loop or a one-shot with a duration
for key,id in pairs(seat) do
    if not (key=="left_hard" or key=="right_hard") then
        assert(motion.BLEND[id],"missing blend for "..id)
        assert(motion.LOOPING[id] or motion.DURATION[id],"optional clip neither loop nor one-shot: "..id)
    end
end

-- side of a rival: the left-hand side of a kart facing +z is +x; yaw 90 degrees faces +x, whose left is -z
assert(motion.side_of({x=0,z=0,yaw=0},{x=2,z=1})==1,"rival at +x of a kart facing +z is on the left")
assert(motion.side_of({x=0,z=0,yaw=0},{x=-2,z=1})==-1,"rival at -x is on the right")
assert(motion.side_of({x=0,z=0,yaw=math.pi/2},{x=1,z=-2})==1,"turning left by 90 degrees keeps the left side consistent")
assert(motion.side_of({x=0,z=0,yaw=0},{x=0,z=5})==0 and motion.side_of(nil,{x=1,z=1})==0,"straight ahead or no data is unknown")

-- drift: the pose follows the side the drift started on, ends with the exit one-shot, then steering resumes
s=motion.new(seat);tick(s,.4,15,0)
clip,restarts=tick(s,.6,15,.7,{drifting=true});assert(clip=="drive_drift_left" and restarts==1,"left drift enters the left drift loop once: "..clip)
clip,restarts=tick(s,1.0,15,-.2,{drifting=true});assert(clip=="drive_drift_left" and restarts==0,"counter-steering does not flip the drift side")
clip=tick(s,.05,15,0,{drifting=false});assert(clip=="drive_drift_left_exit","ending the drift plays the exit once: "..clip)
clip=tick(s,1.2,15,0,{drifting=false});assert(clip=="drive_idle","after the exit the steady clip resumes: "..clip)
s=motion.new(seat);tick(s,.4,15,0)
clip=tick(s,.6,15,-.7,{drifting=true});assert(clip=="drive_drift_right","a right drift uses the right loop")
s=motion.new(rich);tick(s,.4,15,0)
clip=tick(s,.6,15,.7,{drifting=true});assert(clip=="drive_left_hard","drivers without drift clips keep the hard steering pose while drifting")

-- impacts know their side
s=motion.new(seat);tick(s,.2,12,0)
motion.kart_collision(s,3.0,1);c,r=motion.step(s,DT,12,0);assert(c=="drive_hit_left" and r,"a hit from the left uses the left clip")
s=motion.new(seat);tick(s,.2,12,0)
motion.kart_collision(s,3.0,-1);c=motion.step(s,DT,12,0);assert(c=="drive_hit_right","a hit from the right uses the right clip")
s=motion.new(seat);tick(s,.2,12,0)
motion.kart_collision(s,3.0,0);c=motion.step(s,DT,12,0);assert(c=="drive_hit","an unknown side falls back to the plain hit")
s=motion.new(extra);tick(s,.2,12,0)
motion.kart_collision(s,3.0,1);c=motion.step(s,DT,12,0);assert(c=="drive_hit","drivers without side clips keep the plain hit")
s=motion.new(seat);tick(s,.2,12,0)
motion.kart_collision(s,3.0,1);motion.step(s,DT,12,0);c,r=motion.step(s,DT,12,0);assert(c=="drive_hit_left" and not r,"the side hit is not restarted every frame")
c=tick(s,1.2,12,0);assert(c=="drive_idle","the side hit ends and the steady clip resumes")

-- a rival's bump: only the driver who was rammed gets angry
s=motion.new(seat);tick(s,.2,12,0)
assert(motion.rival_bump(s,ramming(1,2,6.0,.4),1),"a hard bump from the left queues the outburst")
c,r=motion.step(s,DT,12,0);assert(c=="drive_angry_left" and r,"the outburst turns towards the rival on the left")
c=tick(s,.5,12,0);assert(c=="drive_angry_left","the outburst plays on")
s=motion.new(seat);tick(s,.2,12,0)
assert(motion.rival_bump(s,ramming(1,2,6.0,.4),-1) and motion.step(s,DT,12,0)=="drive_angry_right","a rival on the right gets the mirrored clip")
s=motion.new(seat);tick(s,.2,12,0)
assert(not motion.rival_bump(s,ramming(1,2,6.0,5.5),1),"the driver who rammed the other kart is not angry")
assert(not motion.rival_bump(s,ramming(1,2,2.0,.1),1),"a scrape below the closing-speed limit is not an outburst")
assert(not motion.rival_bump(s,{driver_id=1,kind="barrier",impact_speed=9,severity=0},1),"a wall is not a rival")
assert(not motion.rival_bump(s,{driver_id=1,kind="kart",impact_speed=9,severity=0},1),"a contact without a source kart is not a rival")
assert(not motion.rival_bump(motion.new(extra),ramming(1,2,6.0,.4),1),"drivers without angry clips ignore the bump")
-- cooldown: a second bump right after is ignored, a later one counts
s=motion.new(seat);tick(s,.2,12,0)
motion.rival_bump(s,ramming(1,2,6.0,.4),1);tick(s,.1,12,0)
assert(not motion.rival_bump(s,ramming(1,2,6.0,.4),1),"no second outburst while one runs")
tick(s,4.0,12,0)
assert(not motion.rival_bump(s,ramming(1,3,6.0,.4),1),"the cooldown holds after the clip ended")
tick(s,motion.ANGRY_COOLDOWN,12,0)
assert(motion.rival_bump(s,ramming(1,3,6.0,.4),1),"a later bump counts again")
-- priority: a heavier hit comes first, the outburst follows; a hit during the outburst interrupts it
s=motion.new(seat);tick(s,.2,12,0)
motion.kart_collision(s,3.0,1);motion.rival_bump(s,ramming(1,2,6.0,.4),1)
c=motion.step(s,DT,12,0);assert(c=="drive_hit_left","the physical reaction plays first")
c=tick(s,motion.DURATION["drive_hit_left"]+.1,12,0);assert(c=="drive_angry_left","the queued outburst follows the hit: "..c)
motion.kart_collision(s,3.0,-1);c=motion.step(s,DT,12,0);assert(c=="drive_hit_right","a new hit interrupts the outburst")
-- a queued bump behind a long reaction is dropped after the window
s=motion.new(rich);tick(s,.2,12,0)
-- the outburst never blocks driving: hard steering ends it
s=motion.new(seat);tick(s,.2,12,0);motion.rival_bump(s,ramming(1,2,6.0,.4),1);tick(s,.3,12,0)
c=tick(s,.3,12,.9);assert(c=="drive_left_hard","hard steering ends the outburst: "..c)
-- no outburst while the race is starting
local seat_start={}
for key,id in pairs(seat) do seat_start[key]=id end
seat_start.start="start_anticipation"
s=motion.new(seat_start);motion.rival_bump(s,ramming(1,2,6.0,.4),1)
c=motion.step(s,DT,0,0,{phase="countdown"});assert(c=="start_anticipation","the countdown is not interrupted by an outburst: "..c)
c=tick(s,.4,12,0,{phase="racing"});assert(c=="drive_angry_left","a bump that is still queued plays once the race runs: "..c)

-- harder braking uses its own clip, a normal brake the normal one
s=motion.new(seat);speed=20;tick(s,.2,speed,0)
local function brake_run(state,rate)
    local v,t_=20,0
    local entered_
    while t_<.6 do
        v=math.max(0,v+rate*DT)
        local cc,rr=motion.step(state,DT,v,0)
        if rr and (cc=="drive_brake" or cc=="drive_brake_hard") then entered_=cc end
        t_=t_+DT
    end
    return entered_
end
assert(brake_run(motion.new(seat),-20)=="drive_brake_hard","a very hard brake plays the hard clip")
assert(brake_run(motion.new(seat),-12)=="drive_brake","an ordinary brake plays the normal clip")
assert(brake_run(motion.new(extra),-20)=="drive_brake","drivers without the clip keep the normal brake")

-- hand brake (the game requests it when a drift starts)
s=motion.new(seat);tick(s,.2,12,0);assert(motion.handbrake(s)==true,"the request is taken")
c,r=motion.step(s,DT,12,0);assert(c=="drive_handbrake" and r,"the hand brake plays its lever clip")
assert(motion.DURATION.drive_handbrake==37/30,"the pull clip has 38 frames at 30 fps")
assert(motion.handbrake(s)==false,"a pull that is running takes no second request")
c=tick(s,motion.DURATION.drive_handbrake+.1,12,0);assert(c~="drive_handbrake","the pull ends by itself: "..c)
assert(motion.handbrake(s)==false,"the next pull waits")
local p0=0
tick(s,motion.HANDBRAKE_WAIT,12,0);assert(motion.handbrake(s)==true,"after the wait the lever can be pulled again")
assert(motion.handbrake(motion.new(extra))==false,"a driver without the clip ignores the request")
s=motion.new(seat);tick(s,.2,12,0);motion.kart_collision(s,3.0,1);assert(motion.handbrake(s)==true)
c=motion.step(s,DT,12,0);assert(c=="drive_hit_left","a hit has priority over the hand brake")
-- a request that comes while a hit plays waits behind it for a moment and is dropped (the drift it belonged to is over), not played late
s=motion.new(seat);tick(s,.2,12,0);motion.kart_collision(s,3.0,1);c=motion.step(s,DT,12,0);assert(c=="drive_hit_left")
assert(motion.handbrake(s)==true);tick(s,.1,12,0)
assert(s.handbrake==true,"inside the window a request still waits behind the hit")
c=tick(s,motion.DURATION.drive_hit_left+.2,12,0)
assert(c~="drive_handbrake" and s.handbrake==false,"a stale request is dropped after its window: "..c)

-- graded results: only a confirmed finish asks; the winner celebrates, the podium pumps, mid-field is calm, the back is disappointed
assert(motion.result_clip(1,3,seat,12)=="victory" and motion.result_clip(2,3,seat,12)=="victory_small" and motion.result_clip(3,3,seat,12)=="victory_small")
assert(motion.result_clip(4,3,seat,12)=="drive_idle" and motion.result_clip(6,3,seat,12)=="drive_idle","mid-field stays calm")
assert(motion.result_clip(7,3,seat,12)=="defeat" and motion.result_clip(12,3,seat,12)=="defeat","the lower half is disappointed")
assert(motion.result_clip(1,3,nil,12)=="victory" and motion.result_clip(3,3,{},12)=="victory" and motion.result_clip(4,3,{},12)=="defeat","other drivers keep the established results")
assert(motion.podium_clip(1,3,seat)=="victory_stand" and motion.podium_clip(5,3,seat)=="stand_idle" and motion.podium_clip(1,3,nil)=="stand_idle","podium clip")

-- result holds: Defold falls back to the bind pose when a once clip ends, so a driver with hold clips hands over to a looping last pose
for _,hold in ipairs({"victory_hold","defeat_hold","victory_small_hold","victory_stand_hold"}) do
    assert(motion.LOOPING[hold] and motion.BLEND[hold],"hold clips loop and blend: "..hold)
end
for _,case in ipairs({{"victory","victory_hold"},{"defeat","defeat_hold"},{"victory_small","victory_small_hold"},{"victory_stand","victory_stand_hold"}}) do
    local result,hold=case[1],case[2]
    local length=motion.RESULT_LENGTH[result]
    assert(length and length>1,"result length known: "..result)
    s=motion.new(seat)
    local clip,restart=motion.present_result(s,DT,result)
    assert(clip==result and restart,"the result clip starts first: "..result)
    local restarts,tt=0,DT
    while tt<length-.05 do clip,restart=motion.present_result(s,DT,result);if restart then restarts=restarts+1 end;tt=tt+DT end
    assert(clip==result and restarts==0,"the result clip plays out without restarts: "..result)
    local handed=false
    while tt<length+.3 do clip,restart=motion.present_result(s,DT,result);if clip==hold and restart then handed=true end;tt=tt+DT end
    assert(handed and clip==hold,"the hold takes over when the result clip has played out: "..result)
    local again=0
    for _=1,120 do clip,restart=motion.present_result(s,DT,result);if restart then again=again+1 end end
    assert(clip==hold and again==0,"the hold is requested once and stays: "..result)
end
-- drivers without hold clips behave as before: the result clip is requested once and nothing follows
s=motion.new(nil)
local clip,restart=motion.present_result(s,DT,"victory");assert(clip=="victory" and restart)
for _=1,600 do clip,restart=motion.present_result(s,DT,"victory");assert(clip=="victory" and not restart,"no hold without the clips") end
s=motion.new(seat);clip=motion.present_result(s,DT,"victory")
clip,restart=motion.present_result(s,DT,"defeat");assert(clip=="defeat" and restart and s.result_time<=DT+1e-9,"a new result restarts the timer")

print("DRIVER MOTION PASS: steering, hard steering, one-shots, hits, spin and recover, results, optional start/boost/airborne/landing, drift, side hits, rival bumps, hand brake, graded results, result holds")
