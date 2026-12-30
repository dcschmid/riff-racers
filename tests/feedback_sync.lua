-- Suspension reaction and gameplay feedback (Sprint 5 S5-10): the cosmetic reaction of the kart, the chase camera, and what ONE physical event asks of every consumer. Analytic (no engine): the engine
-- calls are recorded stubs, the kart, the race runtime, the view, the camera and the listeners are the real modules; the numbers are measured by tools/validation/feedback_probe.lua. It pins what the game
-- does today (docs/engineering/gameplay-sprint-5/02-driving-feel.md section 15): the visual reaction never feeds back into the physics and never stays, the camera has no shake and respects SPEED CAMERA,
-- and every event reaches every consumer once per transition.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
package.loaded["game.render.quality"]={current=function() return {sparks=1,smoke=1,particles=1,fire=1,rain=1} end}
local DEG=180/math.pi
local V={}
V.__index=V
local function vec(x,y,z) return setmetatable({x=x or 0,y=y or 0,z=z or 0},V) end
V.__add=function(a,b) return vec(a.x+b.x,a.y+b.y,a.z+b.z) end
V.__sub=function(a,b) return vec(a.x-b.x,a.y-b.y,a.z-b.z) end
V.__mul=function(a,b)
    if type(a)=="number" then return vec(a*b.x,a*b.y,a*b.z) end
    if type(b)=="number" then return vec(a.x*b,a.y*b,a.z*b) end
    return vec(a.x*b.x,a.y*b.y,a.z*b.z)
end
local camera={pos=nil,fov=nil}
local Q={__mul=function() return setmetatable({x=0,y=0,z=0,w=1},Q) end}
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end,length=function(v) return math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z) end,
    lerp=function(t,a,b) return a+(b-a)*t end,matrix4_look_at=function() return {} end,inv=function(m) return m end,quat_matrix4=function() return {} end,rad=math.rad,
    quat_rotation_x=function() return setmetatable({x=0,y=0,z=0,w=1},Q) end,quat_rotation_y=function() return setmetatable({x=0,y=0,z=0,w=1},Q) end,quat_rotation_z=function() return setmetatable({x=0,y=0,z=0,w=1},Q) end,
    quat=function() return {x=0,y=0,z=0,w=1} end}
msg={url=function(_,id,c) return tostring(id).."#"..tostring(c) end,post=function() end}
factory={create=function() return "go" end}
model={play_anim=function() end,get_go=function() return "bone" end}
physics={raycast=function() return nil end}
go={get_rotation=function() return {x=0,y=0,z=0,w=1} end,PLAYBACK_LOOP_FORWARD="loop",PLAYBACK_ONCE_FORWARD="once",set_parent=function() end,set_scale=function() end,set_rotation=function() end,
    set_position=function(p) camera.pos=p end,set=function(_,property,value) if property=="fov" then camera.fov=value end end}
local started=0
sound={set_group_gain=function() end,pause=function() end,play=function() started=started+1;return started end,stop=function() end,set_gain=function() end,set_pan=function() end}

local controller=require "game.core.kart.controller"
local tuning=require "game.core.kart.tuning"
local chase=require "game.core.camera.chase"
local view=require "game.core.racers.view"
local definitions=require "game.core.racers.definitions"
local events=require "game.core.audio.events"
local overlay=require "game.core.overlay"
local catalog=require "game.content.catalog"
local prefs=require "game.core.preferences.runtime"
local comfort=require "game.core.environment.comfort"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60
local WORLD={grip_multiplier=1,speed_multiplier=1}
local FLAT={surface=function() return "road" end,ground=function() return 0,0 end}
local function new_kart(speed) local k=controller.new({x=0,y=.28,z=0,yaw=0});k.vx,k.vz,k.speed=0,speed,speed;return k end
local function forward(k) return k.vx*math.sin(k.yaw)+k.vz*math.cos(k.yaw) end
local function step(k,input) controller.step(k,input,tuning,WORLD,FLAT,DT,function() end) end
local function cruise(k,v) return math.max(0,math.min(1,(v-forward(k))*.6)) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end

-- 1. The weight transfer of the body: bounded, first order (no swing past the limit), gone within 0.8 s of a steady speed, gone after a reset, and the physics never read it.
local session={race={paused=false,drivers={{finished=false,position=1}}},karts={},bus=events.new()}
local k=new_kart(25);session.karts[1]=k
local pv=view.new({1,1,1,1},{definitions.data.entries[1]},1)
local trace={};local hold
for n=1,60*10 do
    local t=n*DT
    local input={steer=0,throttle=0,brake=0,drift=false,jump=false}
    if t<1 then input.throttle=cruise(k,25) elseif t<1.5 then input.brake=1
    elseif t<5 then hold=hold or forward(k);input.throttle=cruise(k,hold) elseif t<6.5 then input.throttle=1 else input.throttle=0 end
    step(k,input);k.visual_steer=0;view.step(pv,session,DT)
    trace[n]={t=t,pitch=view.pitch(pv,1)}
end
local dive,squat,past=0,0,0
for _,p in ipairs(trace) do dive=math.max(dive,p.pitch);squat=math.max(squat,-p.pitch);past=math.max(past,math.abs(p.pitch)-view.PITCH_GAIN) end
check(near(dive,view.PITCH_GAIN,1e-3) and near(squat,view.PITCH_GAIN,1e-3),string.format("a hard brake and a full throttle reach the limit of the lean (%.2f / %.2f deg of %.2f)",dive*DEG,squat*DEG,view.PITCH_GAIN*DEG))
check(past<=1e-9,"and never swing past it")
local last_big=1.5
for _,p in ipairs(trace) do if p.t>=1.5 and p.t<5 and math.abs(p.pitch)>.003 then last_big=p.t end end
check(last_big-1.5<.8,string.format("after the brake the body is level within 0.8 s at a steady speed (%.2f s)",last_big-1.5))
check(view.PITCH_GAIN<.06 and view.PITCH_GAIN*DEG<3.2,"the lean is under 3.2 degrees: a hint of weight, not a motion that could be taken for the physics")
view.reset(pv);check(view.pitch(pv,1)==0,"a reset leaves no lean")
local bootstrap=read("game/main/bootstrap.script")
local pitch_uses=0
for _ in read("game/core/camera/chase.lua"):gmatch("racer_view") do pitch_uses=pitch_uses+1 end
check(pitch_uses==0 and not read("game/core/kart/controller.lua"):find("racer_view",1,true),"neither the controller nor the camera read the view's lean")
check(bootstrap:find("racer_view.pitch",1,true)~=nil,"only the node rotation of the model adds it (bootstrap.script)")

-- 2. The lean of the body from the physics: bounded, and gone after a landing (no permanent state).
local roll_k=new_kart(20)
for _=1,90 do step(roll_k,{steer=1,throttle=1,brake=0,drift=false,jump=false}) end
check(near(math.abs(roll_k.roll),.06,1e-3),"the lean for full lock is 0.06 rad (3.4 degrees)")
local drift_k=new_kart(20)
for _=1,90 do step(drift_k,{steer=1,throttle=1,brake=0,drift=true,jump=false}) end
check(near(math.abs(drift_k.roll),.13,1e-3),"and in a drift 0.13 rad (7.4 degrees)")
for _,case in ipairs({{"a hop",2.5,0},{"a ramp jump",0,7},{"a drop of 3 m",3,0}}) do
    local kk=new_kart(22);kk.y,kk.vy,kk.grounded=case[2]+.5,case[3],false
    local peak,landed,level=0,nil,nil
    for n=1,180 do
        local was=kk.grounded
        step(kk,{steer=0,throttle=1,brake=0,drift=false,jump=false})
        if not kk.grounded then peak=math.max(peak,math.abs(kk.pitch)) end
        if kk.grounded and not was and not landed then landed=n end
        if landed and not level and math.abs(kk.pitch)<.003 then level=(n-landed)*DT end
    end
    check(peak<=.2+1e-9,string.format("%s: the pitch in the air stays inside 0.2 rad (%.2f deg)",case[1],peak*DEG))
    check(level and level<.5,string.format("%s: the body is level again within 0.5 s of the landing (%.2f s)",case[1],level or 9))
    check(near(kk.pitch,0,1e-6) and near(kk.roll,0,1e-6),case[1]..": no lean is left")
end

-- 3. The chase camera: no shake, the same follow in every SPEED CAMERA mode (only the lens changes), a cut after a respawn on a track with a snap distance, bounded acceleration.
local source=read("game/core/camera/chase.lua")
check(not source:find("random",1,true) and not source:find("noise",1,true) and not source:find("shake",1,true) and not source:find("os.clock",1,true) and not source:find("gettime",1,true),"the chase camera has no random or time-driven motion: no shake")
local entry=catalog.track("iron_chorus")
local CAMERA=overlay.apply(catalog.world(entry.world_id).config,entry.overlay).camera
local function run(drive,mode,seconds)
    prefs.use({preferences={gameplay={speed_effects=mode or "FULL"}}})
    local kk=new_kart(20);local state=chase.new()
    local out={positions={},fov={},worst_acc=0}
    local prev_vel
    for n=1,60*(seconds or 8) do
        drive(kk,n*DT);chase.step(state,kk,DT,CAMERA)
        local p=camera.pos
        out.positions[n]=vec(p.x,p.y,p.z);out.fov[n]=camera.fov
        local before=out.positions[n-1]
        if before then
            local v={x=(p.x-before.x)/DT,y=(p.y-before.y)/DT,z=(p.z-before.z)/DT}
            if prev_vel and n*DT>3 then out.worst_acc=math.max(out.worst_acc,math.sqrt((v.x-prev_vel.x)^2+(v.y-prev_vel.y)^2+(v.z-prev_vel.z)^2)/DT) end
            prev_vel=v
        end
    end
    prefs.use(nil)
    return out,kk
end
local function boost_plan(kk,t) if t>=3 and t<3.02 then controller.boost(kk,11,1.65) end step(kk,{steer=0,throttle=cruise(kk,20)+((t>=3) and 1 or 0),brake=0,drift=false,jump=false}) end
local full,off,low=run(boost_plan,"FULL"),run(boost_plan,"OFF"),run(boost_plan,"LOW")
local function range(out) local lo,hi=1e9,-1e9;for _,v in ipairs(out.fov) do lo=math.min(lo,v);hi=math.max(hi,v) end return hi-lo end
check(range(off)<1e-9,"SPEED CAMERA OFF keeps the base lens through a boost")
check(range(full)*DEG>4 and range(full)*DEG<8,string.format("FULL widens the lens by 4..8 degrees over a boost (%.2f)",range(full)*DEG))
check(near(range(low)/range(full),.5,.05),"LOW halves the expansion")
local same=true
for n=1,#full.positions do if not near(full.positions[n].x,off.positions[n].x,1e-9) or not near(full.positions[n].z,off.positions[n].z,1e-9) or not near(full.positions[n].y,off.positions[n].y,1e-9) then same=false end end
check(same,"the camera position is the same in every SPEED CAMERA mode: only the lens changes")
local scenes={
    {"a full brake from 20 m/s",function(kk,t) step(kk,{steer=0,throttle=t<3 and cruise(kk,20) or 0,brake=t>=3 and 1 or 0,drift=false,jump=false}) end,110},
    {"a drift",function(kk,t) step(kk,{steer=(t>=3 and t<6) and .7 or 0,throttle=1,brake=0,drift=t>=3 and t<6,jump=false}) end,160},
    {"left-right every 0.5 s",function(kk,t) step(kk,{steer=t<3 and 0 or (math.floor(t/.5)%2==0) and 1 or -1,throttle=cruise(kk,20),brake=0,drift=false,jump=false}) end,110},
    {"a jump",function(kk,t) step(kk,{steer=0,throttle=1,brake=0,drift=false,jump=t>3 and t<3.03}) end,110},
    {"a stop against a wall in one tick",function(kk,t) if t>=3 and t<3.02 then kk.vx,kk.vz,kk.speed=0,0,0 end step(kk,{steer=0,throttle=1,brake=0,drift=false,jump=false}) end,320},
}
for _,sc in ipairs(scenes) do
    local out=run(sc[2],"FULL")
    check(out.worst_acc<sc[3],string.format("the camera never accelerates more than %d m/s^2 in %s (%.0f)",sc[3],sc[1],out.worst_acc))
end
local cut_run,cut_k=run(function(kk,t) if t>=3 and t<3.02 then controller.reset(kk,{x=kk.x,z=kk.z-40,yaw=0}) end step(kk,{steer=0,throttle=1,brake=0,drift=false,jump=false}) end,"FULL")
local final=cut_run.positions[#cut_run.positions]
check(math.sqrt((final.x-cut_k.x)^2+(final.z-cut_k.z)^2)<12,"a respawn 40 m back is a cut (snap_distance 25): the camera is behind the kart again at once, it does not fly back")
check(CAMERA.snap_distance and CAMERA.snap_distance>=25,"every race track of the metal world opts into the cut after a recovery")
-- the drift frame (the camera leans out of a drift by the body's lean) is bounded
local lean=.13*CAMERA.drift_frame*5
check(lean<.55,string.format("the drift offset of the camera is at most %.2f m",lean))

-- 3b. REDUCED MOTION calms the lens (S5-10, O-43): a FULL speed camera runs as LOW, a chosen LOW or OFF is never raised, the position of the camera is the same, and the stored setting is untouched.
comfort.override({motion=true})
local rm_full,rm_low,rm_off=run(boost_plan,"FULL"),run(boost_plan,"LOW"),run(boost_plan,"OFF")
comfort.override(nil)
check(near(range(rm_full),range(low),1e-9),"REDUCED MOTION with SPEED CAMERA FULL widens the lens like LOW")
check(near(range(rm_low),range(low),1e-9) and range(rm_off)<1e-9,"a chosen LOW stays LOW and a chosen OFF stays OFF under REDUCED MOTION")
local same_rm=true
for n=1,#full.positions do if not near(full.positions[n].x,rm_full.positions[n].x,1e-9) or not near(full.positions[n].z,rm_full.positions[n].z,1e-9) or not near(full.positions[n].y,rm_full.positions[n].y,1e-9) then same_rm=false end end
check(same_rm,"the camera position does not change under REDUCED MOTION")
check(prefs.get("gameplay.speed_effects")=="FULL","the stored SPEED CAMERA choice is never rewritten")

-- 3c. The landing spring of the model (S5-10, O-42): the model keeps part of the snap as a height offset and a damped spring brings it back to zero: a little compression, then level. Cosmetic: it is
-- added to the model's height by bootstrap.script only (kart.y, the camera and the effects never see it); REDUCED MOTION lands the kart as before.
local function landing_run(vy0,height,reduced)
    comfort.override(reduced and {motion=true} or nil)
    local sess={race={paused=false,drivers={{finished=false,position=1}}},karts={},bus=events.new()}
    local kk=new_kart(22);kk.y,kk.vy,kk.grounded=height,vy0,false
    sess.karts[1]=kk
    local lv=view.new({1,1,1,1},{definitions.data.entries[1]},1)
    local out={peak=0,low=0,landed=nil,settled=nil,air_lift=0,ys={}}
    local sign_changes,last_sign=0,0
    for n=1,180 do
        step(kk,{steer=0,throttle=1,brake=0,drift=false,jump=false});kk.visual_steer=0
        view.step(lv,sess,DT)
        local lift=view.lift(lv,1)
        out.ys[n]=kk.y
        if not kk.grounded then out.air_lift=math.max(out.air_lift,math.abs(lift)) end
        if kk.grounded and not out.landed then out.landed=n end
        out.peak=math.max(out.peak,lift);out.low=math.min(out.low,lift)
        local sg=lift>3e-3 and 1 or lift<-3e-3 and -1 or 0
        if sg~=0 and last_sign~=0 and sg~=last_sign then sign_changes=sign_changes+1 end
        if sg~=0 then last_sign=sg end
        if out.landed and not out.settled and n>out.landed+3 and math.abs(lift)<.002 then out.settled=(n-out.landed)*DT end
    end
    out.sign_changes=sign_changes;out.final=view.lift(lv,1)
    view.reset(lv);out.reset=view.lift(lv,1)
    comfort.override(nil)
    return out
end
for _,case in ipairs({{"a ramp jump",7,.5},{"a hop",0,1.6},{"a drop of 3 m",0,3.5}}) do
    local r=landing_run(case[2],case[3],false)
    check(r.air_lift==0,case[1]..": no offset in the air")
    check(r.peak>.1 and r.peak<=view.LAND_LIMIT+1e-9,string.format("%s: the model keeps part of the drop (%.2f m, at most %.2f)",case[1],r.peak,view.LAND_LIMIT))
    check(r.low>=-.06,string.format("%s: the compression below the ride height stays under 6 cm (%.3f m)",case[1],r.low))
    check(r.sign_changes<=2 and r.settled and r.settled<.5 and r.final==0,string.format("%s: a compression and one small rebound at most, level within 0.5 s (%.2f s), nothing left (sign changes %d, final %g, peak %.3f, low %.3f)",case[1],r.settled or 9,r.sign_changes,r.final,r.peak,r.low))
    check(r.reset==0,case[1]..": a reset clears the offset")
    local rm=landing_run(case[2],case[3],true)
    check(rm.peak==0 and rm.low==0,case[1]..": REDUCED MOTION lands the kart as before (no offset)")
    for n=1,#r.ys do check(r.ys[n]==rm.ys[n],"the physics height is the same with and without the spring") end
end
do
    -- a hitch: frames of 0.25 s and 1 s must leave a finite offset inside the limit
    local sess={race={paused=false,drivers={{finished=false,position=1}}},karts={},bus=events.new()}
    local kk=new_kart(22);sess.karts[1]=kk
    local lv=view.new({1,1,1,1},{definitions.data.entries[1]},1)
    kk.y,kk.vy,kk.grounded=1.5,-9,false;view.step(lv,sess,.25)
    kk.y,kk.vy,kk.grounded=.28,0,true;view.step(lv,sess,1)
    local lift=view.lift(lv,1)
    check(lift==lift and math.abs(lift)<=view.LAND_LIMIT*1.5,"a one second frame leaves a finite offset inside the limit ("..tostring(lift)..")")
    for _=1,60 do view.step(lv,sess,.25) end
    check(view.lift(lv,1)==0,"and it settles")
end
check(view.LAND_LIMIT<.5 and view.LAND_LIMIT+.28+.6<1.4,"the offset keeps the kart's collision sphere centre below the 1.4 m top of the barrier boxes (the wall contact stays on the face)")
local bs=read("game/main/bootstrap.script")
check(bs:find("k.y+racer_view.lift",1,true)~=nil and not read("game/core/kart/controller.lua"):find("lift",1,true),"only the model's position adds the offset; the controller does not know it")

-- 4. One physical event, every consumer once: a real race session with the real listeners (the player's audio, the contact and the take-off/landing effects).
local audio=require "game.core.audio.service"
local feedback=require "game.core.audio.feedback"
local hits=require "game.core.feedback.hits"
local jumps=require "game.core.feedback.jumps"
local tyre_visual=require "game.core.racers.tyres"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local harness=require "tests.lap_harness"
local plays={}
local original=audio.play_sfx
audio.play_sfx=function(sound_name,options) plays[#plays+1]=sound_name;return original(sound_name,options) end
local function scene(seconds,plan,setup,fn)
    plays={}
    local world=overlay.apply(catalog.world(entry.world_id).config,entry.overlay)
    local s=runtime.new(world,entry.runtime,harness.environment(entry.runtime),{difficulty="headliner",seed=731,humans={{player_slot=1}}})
    for i=2,#s.karts do s.race.drivers[i].finished=true;s.karts[i].x=2000+i*20;s.karts[i].z=2000 end
    manager.start(s.race)
    s.tyres={};for i=1,#s.karts do s.tyres[i]=tyre_visual.new();s.tyres[i].material="asphalt" end
    local counts={};local sparks={}
    for _,name in ipairs({"jump","land","jump_landing","drift_start","drift_charge","drift_boost","wall_contact","significant_collision","recovery"}) do
        events.on(s.bus,name,function(d) if d.driver_id==1 then counts[name]=(counts[name] or 0)+1 end end)
    end
    local hs=hits.bind(s,function(request) sparks[#sparks+1]=request.kind or request.cue or "?" end)
    local js=jumps.bind(s);jumps.attach(js,hs)
    local audio_state=feedback.bind(s,1)
    local idle={steer=0,throttle=0,brake=0,drift=false,jump=false,recover=false}
    for _=1,60*4 do runtime.step(s,idle,DT,false) end
    local kk=s.karts[1]
    setup(s,kk)
    plays={}
    local worst=0
    for n=1,math.floor(seconds*60) do
        local controls=plan(n*DT,kk,s)
        local c0=os.clock()
        runtime.step(s,controls,DT,false);feedback.step(audio_state,s,DT,nil)
        worst=math.max(worst,os.clock()-c0)
    end
    local by={}
    for _,name in ipairs(plays) do if name~="go" then by[name]=(by[name] or 0)+1 end end
    local kinds={};for _,kind in ipairs(sparks) do kinds[kind]=(kinds[kind] or 0)+1 end
    fn({counts=counts,audio=by,sparks=kinds,puffs=js.requests,worst=worst,session=s})
end
local function place(s,kk,speed)
    local p=entry.runtime.points[2]
    kk.x,kk.z,kk.y,kk.yaw=p.x,p.z,.28,p.yaw
    kk.vx,kk.vz,kk.speed=math.sin(p.yaw)*speed,math.cos(p.yaw)*speed,speed
    s.race.drivers[1].node=2
end
local function sum(t) local n=0;for _,v in pairs(t) do n=n+v end return n end
scene(3,function(t,kk) return {steer=0,throttle=cruise(kk,22),brake=0,drift=false,jump=t>.5 and t<.52,recover=false} end,function(s,kk) place(s,kk,22) end,function(r)
    check(r.counts.jump==1 and r.counts.land==1,"a jump: one jump event and one land event")
    check(r.audio.jump==1 and sum(r.audio)==2 and (r.audio.landing_medium or r.audio.landing_light or r.audio.landing_heavy)==1,"the audio plays one take-off and one landing cue")
    check(r.puffs==2,"the effects ask for one take-off puff and one landing puff")
end)
scene(3.4,function(t,kk) return {steer=(t>.3 and t<.4) and .25 or 0,throttle=cruise(kk,22),brake=0,drift=t>.3 and t<2.5,jump=false,recover=false} end,function(s,kk) place(s,kk,22) end,function(r)
    check(r.counts.drift_start==1 and r.counts.drift_charge==2 and r.counts.drift_boost==1,"a drift held 2.2 s: one start, two tiers, one boost")
    check(r.audio.drift_start==1 and r.audio.drift_charge_1==1 and r.audio.drift_charge_2==1 and r.audio.drift_boost==1 and r.audio.drift_release==1,"and the audio answers each once: start, both tiers, boost, release")
    check(not r.counts.recovery,"without a recovery")
end)
for _,hz in ipairs({5,30}) do
    scene(3,function(t,kk) local on=t<2 and (math.floor(t*hz*2)%2==0);return {steer=on and .25 or 0,throttle=cruise(kk,22),brake=0,drift=on,jump=false,recover=false} end,function(s,kk) place(s,kk,22) end,function(r)
        check(r.counts.drift_start>=hz and r.audio.drift_start==1,string.format("a button toggled at %d Hz: %d starts, one start accent (the slide's hold treats a flickering button as one drift)",hz,r.counts.drift_start))
        check(r.audio.drift_release==r.counts.drift_start or r.audio.drift_release==r.counts.drift_start-1,string.format("and one release cue per release (%d for %d drifts)",r.audio.drift_release,r.counts.drift_start))
        check(r.worst<.05,string.format("the race step with all listeners stays under 50 ms in the worst tick (%.1f ms)",r.worst*1000))
    end)
end
scene(5,function(t,kk) return {steer=0,throttle=t>2 and 1 or 0,brake=(t>.3 and t<2) and 1 or 0,drift=false,jump=false,recover=false} end,function(s,kk) place(s,kk,22) end,function(r)
    check(next(r.counts)==nil and next(r.audio)==nil,"braking and driving off again is not an event: no cue, no event")
end)
scene(3,function(t,kk,s)
    local function contact(speed,tangent) events.emit(s.bus,"wall_contact",{driver_id=1,kind="barrier",contact_id="wall",impact_speed=speed,tangent_speed=tangent,px=kk.x,py=kk.y,pz=kk.z,nx=1,nz=0}) end
    local n=math.floor(t*60+.5)
    if n==30 then for _=1,3 do contact(12,6) end
        events.emit(s.bus,"significant_collision",{driver_id=1,kind="barrier",impact_speed=12,severity=12,px=kk.x,py=kk.y,pz=kk.z,nx=1,nz=0}) end
    if n>30 and n<=90 then contact(0,9);contact(0,9) end
    return {steer=0,throttle=0,brake=0,drift=false,jump=false,recover=false}
end,function(s,kk) place(s,kk,0) end,function(r)
    check(r.counts.wall_contact==123,"the physics sends 123 contact messages for one impact and a one second scrape")
    check(sum(r.audio)==1 and r.audio.collision_heavy==1,"the audio plays ONE knock for it")
    check(r.sparks.collision_wall==1 and r.sparks.wall_scrape==1 and sum(r.sparks)==2,"the effects ask for one impact burst and one scrape")
end)
scene(2,function(t,kk,s)
    local o=s.karts[2]
    if math.floor(t*60+.5)==20 then s.race.drivers[2].finished=false;o.x,o.z,o.y=kk.x+1.2,kk.z+.3,kk.y;o.vx,o.vz,o.speed=-12,0,12 end
    return {steer=0,throttle=0,brake=0,drift=false,jump=false,recover=false}
end,function(s,kk) place(s,kk,0) end,function(r)
    check(r.counts.significant_collision==1 and sum(r.audio)==1 and sum(r.sparks)==1,"a kart contact: one event for the player's kart, one knock, one burst")
end)
-- the listeners: how many consumers a bus carries for each event (a second bind of a consumer shows up here)
local s_listen=runtime.new(overlay.apply(catalog.world(entry.world_id).config,entry.overlay),entry.runtime,harness.environment(entry.runtime),{difficulty="headliner",seed=731,humans={{player_slot=1}}})
local before={};for name,list in pairs(s_listen.bus.listeners) do before[name]=#list end
check(before.land==4 and before.drift_boost==3,"the race itself listens to land with four consumers (scoring, groove, telemetry, damage) and to drift_boost with three (scoring, groove, telemetry): "..tostring(before.land).." / "..tostring(before.drift_boost))
hits.bind(s_listen,function() end);jumps.bind(s_listen);feedback.bind(s_listen,1)
local after={}
for name,list in pairs(s_listen.bus.listeners) do after[name]=#list end
check(after.land-before.land==3 and after.drift_start-(before.drift_start or 0)==1 and after.drift_boost-(before.drift_boost or 0)==1,string.format("the player's audio, the contact effects and the jump effects add 3 listeners to land (race: %d), 1 to drift_start and 1 to drift_boost",before.land))
print(string.format("FEEDBACK SYNC PASS: %d assertions (listeners on land: %d, drift_start: %d, drift_boost: %d, wall_contact: %d, significant_collision: %d)",count,after.land,after.drift_start or 0,after.drift_boost or 0,after.wall_contact or 0,after.significant_collision or 0))
