-- game/core/racers/driver_motion.lua: which of the 25 shared clips plays when (docs/forma-racers.md).
local motion=require "game.core.racers.driver_motion"
local definitions=require "game.core.racers.definitions"
local C=motion.CLIP
local DT=1/60
local reactions={}
for _,name in ipairs({"react_gaze_left","react_gaze_right","react_nod","react_shake","react_surprise","react_confident","react_disappointed"}) do reactions[name]=name end
local function new() return motion.new(reactions,definitions.driver("mika_blaze").clip_seconds,definitions.data.karts.hard_rock_kart.steer) end
-- Runs for `seconds`; speed and steer are numbers or functions of the time. Returns the last clip, the number of (re)starts and the clips entered in order.
local function run(state,seconds,speed,steer,context)
    local clip,restarts,seen=state.clip,0,{}
    local t=0
    while t<seconds-1e-9 do
        local c,r=motion.step(state,DT,type(speed)=="function" and speed(t) or speed,type(steer)=="function" and steer(t) or steer or 0,context);clip=c
        if r then restarts=restarts+1;seen[#seen+1]=c end
        t=t+DT
    end
    return clip,restarts,seen
end

-- every clip has a blend time and is a loop, guided by a cursor, or has a known length; every driver and kart ships what the module asks for
for _,clip in pairs(C) do
    assert(motion.BLEND[clip],"missing blend for "..clip)
    assert(motion.LOOPING[clip] or motion.GUIDED[clip] or motion.DURATION[clip],"clip is neither loop, guided nor one-shot: "..clip)
end
assert(motion.LEAD_BLEND<=motion.LEAD,"the hand-over fits into the lead")
for _,id in ipairs(definitions.order) do
    local d=definitions.driver(id)
    local n=0;for _ in pairs(d.clip_seconds) do n=n+1 end
    assert(n==25,"25 clips for "..id..", got "..n)
    for _,clip in pairs(C) do
        if motion.is_reaction(clip) then assert(d.motion_clips[clip]==clip,id.." ships "..clip) else assert((d.clip_seconds[clip] or 0)>motion.LEAD*2,id.." ships "..clip) end
    end
end

-- steady driving never restarts the animation after it begins
local s=new()
local clip,restarts=run(s,3,12,0)
assert(clip=="drive_idle" and restarts==0,"idle must not restart: "..restarts)

-- steering: one start, then the cursor follows the wheel; the idle loop returns only when the wheel has been centred for a moment
s=new()
clip,restarts=run(s,.6,12,.8)
assert(clip=="steer_left" and restarts==1,"left entered once: "..clip.." "..restarts)
local table_left=definitions.data.karts.hard_rock_kart.steer.left
assert(math.abs(s.cursor-motion.steer_cursor(table_left,.8))<1e-9 and s.play_rate==0,"the cursor stands where the front wheels reach 80 % of the lock")
clip,restarts=run(s,1,12,.25)
assert(clip=="steer_left" and restarts==0 and math.abs(s.cursor-motion.steer_cursor(table_left,.25))<1e-9,"less lock moves the cursor back without a restart")
clip=run(s,.6,12,.01);assert(clip=="drive_idle","a centred wheel returns to the idle loop: "..clip)
s=new();clip=run(s,.6,12,-.8);assert(clip=="steer_right","negative steering is right")
clip,restarts=run(s,1,12,.8);assert(clip=="steer_left" and restarts==1,"through the centre straight into the other side")
-- a key press is not a jump: the shown lock moves at STEER_RATE
s=new();motion.step(s,DT,12,1);assert(math.abs(s.steer-motion.STEER_RATE*DT)<1e-9)
-- the cursor is monotonic in the lock and never reaches 1 (that would wrap to the first frame)
for _,kart in pairs(definitions.data.karts) do
    for _,side in ipairs({"left","right"}) do
        local last=-1
        for i=0,40 do local v=motion.steer_cursor(kart.steer[side],i/40);assert(v>=last and v<1,"steer table of "..kart.id);last=v end
        assert(motion.steer_cursor(kart.steer[side],0)<.02 and last>=.49)
    end
end
-- an input flipping every frame cannot make the clip flicker
s=new();local changes,last_clip,t=0,s.clip,0
while t<3 do
    local c=motion.step(s,DT,12,(math.floor(t/DT+.5)%2==0) and 1 or -1);if c~=last_clip then changes=changes+1;last_clip=c end;t=t+DT
end
assert(changes<=2,"steering clip flickers: "..changes)

-- acceleration one-shot: triggered by real speed gain, plays once, hands over before its last frame, cooldown blocks an immediate repeat
s=new()
local seen
clip,restarts,seen=run(s,.6,function(at) return 12*at end,0)
assert(#seen==1 and seen[1]=="accelerate","acceleration starts exactly once: "..table.concat(seen,","))
local length=motion.seconds(s,"accelerate")
clip,restarts,seen=run(s,length,7.2,0)
assert(clip=="drive_idle" and seen[#seen]=="drive_idle" and s.blend==motion.LEAD_BLEND,"the steady clip takes over while the last frames still run")
s.cooldown=motion.COOLDOWN
clip,restarts,seen=run(s,.4,function(at) return 7.2+12*at end,0)
for _,c in ipairs(seen) do assert(c~="accelerate","cooldown blocks a repeat") end
-- braking one-shot; firm steering ends it at once
s=new();run(s,.2,22,0)
clip=run(s,.4,function(at) return 22-15*at end,0);assert(clip=="brake","hard braking plays the brake clip: "..clip)
clip=run(s,.2,16,.9);assert(clip=="steer_left","steering is never blocked by a one-shot: "..clip)

-- hits: priority over any one-shot, scrapes are ignored, repeated hits restart the clip, the side picks the clip
s=new();run(s,.4,function(at) return 12*at end,0);assert(s.clip=="accelerate")
motion.wall_contact(s,1.0);clip=motion.step(s,DT,5,0);assert(clip=="accelerate","a scrape below the threshold is not a hit")
motion.wall_contact(s,6.0,1);local c,r=motion.step(s,DT,5,0);assert(c=="bump_left" and r,"a wall on the left throws the driver with bump_left")
c,r=motion.step(s,DT,5,0);assert(c=="bump_left" and not r,"the hit clip is not restarted every frame")
motion.kart_collision(s,5.0,-1);c,r=motion.step(s,DT,5,0);assert(c=="bump_right" and r,"a second hit from the other side takes over")
c=run(s,1.2,5,0);assert(c=="drive_idle","the hit ends and the steady clip resumes: "..c)
s=new();run(s,.4,12,.5);motion.wall_contact(s,6.0);c=motion.step(s,DT,12,.5);assert(c=="bump_right","without a side the hit comes from the outside of the bend: "..c)
s=new();run(s,.2,12,0);motion.kart_collision(s,1.0,1);assert(motion.step(s,DT,12,0)=="drive_idle","a light touch is not a hit")

-- side of a rival: the left-hand side of a kart facing +z is +x; yaw 90 degrees faces +x, whose left is -z
assert(motion.side_of({x=0,z=0,yaw=0},{x=2,z=1})==1 and motion.side_of({x=0,z=0,yaw=0},{x=-2,z=1})==-1)
assert(motion.side_of({x=0,z=0,yaw=math.pi/2},{x=1,z=-2})==1,"turning left by 90 degrees keeps the left side consistent")
assert(motion.side_of({x=0,z=0,yaw=0},{x=0,z=5})==0 and motion.side_of(nil,{x=1,z=1})==0,"straight ahead or no data is unknown")

-- start: the driver waits in the pre-race pose until the lights are out
s=new()
c,r=motion.step(s,DT,0,0,{phase="countdown",grounded=true});assert(c=="seated_pre_race" and r)
c,r=motion.step(s,DT,0,0,{phase="countdown",grounded=true});assert(c=="seated_pre_race" and not r,"the countdown does not restart each frame")
assert(motion.step(s,DT,0,0,{phase="racing",grounded=true})=="drive_idle","the race start leaves the waiting pose")

-- boost: a pose for as long as the boost lasts, firm steering has priority
s=new();run(s,.2,15,0)
clip,restarts=run(s,1.5,15,0,{grounded=true,boosted=true});assert(clip=="boost" and restarts==1,"a sustained boost is one start")
clip=run(s,.4,15,.8,{grounded=true,boosted=true});assert(clip=="steer_left","firm steering in a boost keeps the hands on the line: "..clip)
clip=run(s,.6,15,0,{grounded=true,boosted=true});assert(clip=="boost","straight again: back to the boost pose: "..clip)
clip=run(s,.6,15,0,{grounded=true});assert(clip=="drive_idle")

-- jump: a kerb is not a jump, the take-off pose holds at its end, the landing plays once
s=new();run(s,.2,15,0)
clip=run(s,motion.AIR_DELAY-.03,15,0,{grounded=false});assert(clip=="drive_idle","a kerb is not a jump: "..clip)
s=new();run(s,.2,15,0)
clip,restarts=run(s,3,15,0,{grounded=false})
assert(clip=="jump_airborne" and restarts==1 and s.cursor>.99 and s.cursor<1,"the airborne pose is guided to its end and holds there")
c,r=motion.step(s,DT,15,0,{grounded=true});assert(c=="jump_landing" and r and s.cursor==nil,"touching down plays the landing")
clip,restarts,seen=run(s,motion.seconds(s,"jump_landing"),15,0,{grounded=true})
assert(clip=="drive_idle" and restarts==1 and s.blend==motion.LEAD_BLEND,"the landing ends in the seat")
assert(motion.step(new(),DT,0,0,{})=="drive_idle","missing physics context is not an airborne or landing event")

-- drift: the pose follows the side the drift started on
s=new();run(s,.4,15,0)
clip,restarts,seen=run(s,.6,15,.7,{drifting=true,grounded=true});assert(clip=="drift_left" and seen[#seen]=="drift_left","a left drift: "..clip)
clip,restarts=run(s,1,15,-.2,{drifting=true,grounded=true});assert(clip=="drift_left" and restarts==0,"counter-steering does not flip the drift side")
clip=run(s,.6,15,0,{drifting=false,grounded=true});assert(clip=="drive_idle","after the drift the steady clip resumes: "..clip)
s=new();run(s,.4,15,0);assert(run(s,.6,15,-.7,{drifting=true,grounded=true})=="drift_right")

-- reverse: with hysteresis, and never over firm steering
s=new();s.cooldown=99;assert(run(s,.6,-2,0)=="reverse");assert(run(s,.3,-.5,0)=="reverse","hysteresis");assert(run(s,.4,-2,.9)=="steer_left");assert(run(s,1,1,0)=="drive_idle")

-- a rival's bump: only the driver who was rammed gets angry, once, and never while a hit plays
local function ramming(i,j,closing,severity) return {driver_id=i,other_id=j,kind="kart",impact_speed=closing,severity=severity} end
s=new();run(s,.2,12,0)
assert(motion.rival_bump(s,ramming(1,2,6.0,.4)),"a hard bump queues the outburst")
c,r=motion.step(s,DT,12,0);assert(c=="seated_frustration" and r)
assert(run(s,.5,12,0)=="seated_frustration","the outburst plays on")
assert(run(s,.3,12,.9)=="steer_left","hard steering ends the outburst")
s=new();run(s,.2,12,0)
assert(not motion.rival_bump(s,ramming(1,2,6.0,5.5)),"the driver who rammed the other kart is not angry")
assert(not motion.rival_bump(s,ramming(1,2,2.0,.1)),"a scrape below the closing-speed limit is not an outburst")
assert(not motion.rival_bump(s,{driver_id=1,kind="barrier",impact_speed=9,severity=0}),"a wall is not a rival")
assert(not motion.rival_bump(s,{driver_id=1,kind="kart",impact_speed=9,severity=0}),"a contact without a source kart is not a rival")
motion.rival_bump(s,ramming(1,2,6.0,.4));run(s,.1,12,0)
assert(not motion.rival_bump(s,ramming(1,2,6.0,.4)),"no second outburst while one runs")
run(s,motion.seconds(s,"seated_frustration")+.2,12,0)
assert(not motion.rival_bump(s,ramming(1,3,6.0,.4)),"the cooldown holds after the clip ended")
run(s,motion.ANGRY_COOLDOWN,12,0)
assert(motion.rival_bump(s,ramming(1,3,6.0,.4)),"a later bump counts again")
s=new();run(s,.2,12,0)
motion.kart_collision(s,3.0,1);motion.rival_bump(s,ramming(1,2,6.0,.4))
assert(motion.step(s,DT,12,0)=="bump_left","the physical reaction plays first")
assert(run(s,motion.seconds(s,"bump_left")+.1,12,0)=="seated_frustration","the queued outburst follows the hit")
s=new();motion.rival_bump(s,ramming(1,2,6.0,.4))
assert(motion.step(s,DT,0,0,{phase="countdown"})=="seated_pre_race","the countdown is not interrupted by an outburst")

-- character reactions: only with calm hands, dropped by driving, and the kart stays in its idle loop under them
s=new();run(s,.2,12,0)
assert(motion.react(s,{clip="react_nod",rate=1.2}) and motion.step(s,DT,12,0)=="react_nod" and s.play_rate==1.2 and motion.kart_clip("react_nod")=="drive_idle")
assert(run(s,.2,12,.5)=="steer_left" and s.play_rate==0,"steering ends a reaction")
assert(motion.kart_clip("steer_left")=="steer_left" and not motion.react(motion.new(),{clip="react_nod"}),"a driver without the clip refuses")

-- results: the podium celebrates, the upper half stays calm, the lower half is disappointed; afterwards the driver goes on driving
assert(motion.result_clip(1)=="seated_victory" and motion.result_clip(3)=="seated_victory" and motion.result_clip(4)=="drive_idle" and motion.result_clip(6)=="drive_idle")
assert(motion.result_clip(7)=="seated_defeat" and motion.result_clip(nil)=="seated_defeat" and motion.result_clip(3,3,nil,4)=="seated_victory" and motion.result_clip(4,3,nil,4)=="seated_defeat")
s=new();run(s,.2,12,0)
c,r=motion.present_result(s,DT,"seated_victory");assert(c=="seated_victory" and r)
local starts,total=0,DT
while true do
    local cc,rr=motion.present_result(s,DT,"seated_victory")
    if not cc then break end
    assert(cc=="seated_victory");if rr then starts=starts+1 end
    total=total+DT;assert(total<30)
end
assert(starts==0 and total<motion.seconds(s,"seated_victory") and total>motion.seconds(s,"seated_victory")-motion.LEAD-.05,"the result plays once and ends before its last frame")
c,r=motion.step(s,DT,8,.5);assert(c=="steer_left" and r,"after the result the hands steer again: "..c)
assert(motion.present_result(s,DT,"seated_victory")==nil,"a result that has played stays over")
assert(motion.present_result(new(),DT,"drive_idle")==nil,"a calm finish just drives on")
-- a cross-fade away from a pose that is not near the wheel is never cut short, except by a hit or a landing (the engine would drop the rest of that pose in one picture)
s=new();run(s,1,0,0,{phase="countdown"});assert(s.clip=="seated_pre_race")
local entered={}
for i=1,40 do local cc,rr=motion.step(s,DT,i*.4,0,{phase="racing"});if rr then entered[#entered+1]={cc,i} end end
assert(entered[1][1]=="drive_idle" and entered[2][1]=="accelerate" and (entered[2][2]-entered[1][2])*DT>=motion.BLEND.drive_idle-1e-9,"the hands reach the wheel before the driver leans into the start")
s=new();run(s,.2,12,0);local v=12
local function pull(steer,drift) v=v+.25;return motion.step(s,DT,v,steer,{drifting=drift}) end
for _=1,30 do pull(0) end;assert(s.clip=="accelerate")
local stood,at=s.clip,nil
for i=1,20 do local cc=pull(-1,i>4);if cc=="steer_right" and not at then at=i elseif cc=="drift_right" then stood=i;break end end
assert(at and type(stood)=="number" and (stood-at)*DT>=motion.BLEND.steer_right-1e-9 and (stood-at)*DT<motion.BLEND.steer_right+3*DT,"a drift right after the steering waits for the fade and no longer")
s=new();run(s,.5,12,0);motion.step(s,DT,12,-1);motion.step(s,DT,12,-1);assert(s.clip=="steer_right");c=motion.step(s,DT,12,-1,{drifting=true});assert(c=="drift_right","from the neutral seat a drift does not wait: "..c)
local seed,checked,hits=7,0,0
local function dice(n) seed=(seed*16807)%2147483647;return seed%n end                      -- the same numbers in every Lua
for _,id in ipairs(definitions.order) do
    local d=definitions.driver(id)
    local m=motion.new(d.motion_clips,d.clip_seconds,definitions.data.karts[d.fixed_kart].steer)
    local speed,steer,boost,drift,air,left,away,clock=0,0,false,false,0,0,false,0
    for i=1,24000 do
        if dice(18)==0 then steer=({-1,0,0,1,.4})[dice(5)+1] end
        if dice(40)==0 then drift=not drift and steer~=0 end;if dice(60)==0 then boost=not boost end
        if dice(300)==0 then air=40 end;air=math.max(0,air-1)
        speed=math.max(-3,math.min(30,speed+(dice(3)-1)*.35))
        if dice(200)==0 then motion.kart_collision(m,5,dice(2)*2-1) elseif dice(200)==0 then motion.rival_bump(m,{kind="kart",other_id=2,impact_speed=6,severity=.5}) elseif dice(60)==0 then motion.react(m,{clip="react_nod"}) end
        local before=m.clip
        left=left-DT
        local cc,rr=motion.step(m,DT,speed,steer,{phase=i<60 and "countdown" or "racing",grounded=air==0,boosted=boost,drifting=drift and air==0})
        assert(not m.cursor or m.cursor>=0 and m.cursor<1)
        if rr then
            local forced=cc:find("^bump_") or cc=="jump_landing"
            if away and left>1e-6 then if forced then hits=hits+1 else error(id..": "..before.." > "..cc.." cuts a cross-fade with "..left.." s left") end end
            away=(away and left>1e-6) or not (before=="drive_idle" or before:find("^steer_") or before:find("^react_"));left=m.blend;checked=checked+1
        else clock=clock+1 end
    end
end
assert(checked>8000 and hits>20,"the random drive changes clips often enough: "..checked.." "..hits)
-- fixed presentation clips restart only on change
s=new();c,r=motion.present(s,"boost");assert(c=="boost" and r);c,r=motion.present(s,"boost");assert(not r)

print("DRIVER MOTION PASS: 25 shared clips, guided steering, one-shots and their hand-over, hits by side, start, boost, jump and landing, drift, reverse, rival bumps, reactions, results")
