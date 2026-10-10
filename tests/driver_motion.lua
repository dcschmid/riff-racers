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
print("DRIVER MOTION PASS: steering, one-shots, hits, results, optional start/boost/airborne/landing")
