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
print("DRIVER MOTION PASS: steering, hard steering, one-shots, hits, spin and recover, results, optional start/boost/airborne/landing")
