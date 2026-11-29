-- S4-13: the rival engines of engine.lua placed by the listener model, with scripted rivals and a scripted camera (camera cut, camera rotation, an overtake that changes the side, zero
-- distance, a pass through the listener) on a real session. The audio service is a stand-in that records what is commanded (gain, pitch, pan of every loop).
-- SKIP_REAL_LAP=true skips this file's session part (second interpreter lane).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
local DT=1/60

local stub={voices={active={}},serial=0}
function stub.start_loop(id,owner) stub.serial=stub.serial+1;local h={serial=stub.serial,id=id,owner=owner,gain=0,pitch=1,pan=0};stub.voices.active[h.serial]=h;return h end
function stub.stop_loop(h) if h then stub.voices.active[h.serial]=nil end end
function stub.set_loop_gain(h,v) if h then h.gain=v end end
function stub.set_loop_pitch(h,v) if h then h.pitch=v end end
function stub.set_loop_pan(h,v) if h then h.pan=v end end
package.loaded["game.core.audio.service"]=stub
local engine=require "game.core.audio.engine"
local L=require "game.core.audio.listener"

if SKIP_REAL_LAP then print("AUDIO SPATIAL ENGINE PASS: 0 checks (no real session)");return end

-- a camera looking along the horizontal heading `heading` (the same independent construction as tests/audio_listener.lua)
local function orientation(heading)
    local fx,fz=math.sin(heading),math.cos(heading)
    local rx,rz=-fz,fx
    local m={{rx,0,-fx},{0,1,0},{rz,0,-fz}}               -- columns: right, up, back
    local trace=m[1][1]+m[2][2]+m[3][3]
    if trace>0 then local s=math.sqrt(trace+1)*2;return {w=s/4,x=(m[3][2]-m[2][3])/s,y=(m[1][3]-m[3][1])/s,z=(m[2][1]-m[1][2])/s} end
    if m[1][1]>m[2][2] and m[1][1]>m[3][3] then local s=math.sqrt(1+m[1][1]-m[2][2]-m[3][3])*2;return {w=(m[3][2]-m[2][3])/s,x=s/4,y=(m[1][2]+m[2][1])/s,z=(m[1][3]+m[3][1])/s} end
    if m[2][2]>m[3][3] then local s=math.sqrt(1+m[2][2]-m[1][1]-m[3][3])*2;return {w=(m[1][3]-m[3][1])/s,x=(m[1][2]+m[2][1])/s,y=s/4,z=(m[2][3]+m[3][2])/s} end
    local s=math.sqrt(1+m[3][3]-m[1][1]-m[2][2])*2;return {w=(m[2][1]-m[1][2])/s,x=(m[1][3]+m[3][1])/s,y=(m[2][3]+m[3][2])/s,z=s/4}
end
local camera={x=0,y=5,z=-10,heading=0}
go={get_world_position=function() return {x=camera.x,y=camera.y,z=camera.z} end,get_world_rotation=function() return orientation(camera.heading) end}

local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world';local track=require 'game.worlds.metal.track'
local session
harness.run{world=world,track=track,laps=1,max_time=2,on_tick=function(s,_k,tick) if not session and tick>=5 then session=s end end}
check(session and #session.karts>=3,"a real session with rivals")
session.intro=nil;session.mode="race"
local k=session.karts[1]
local rival=session.karts[2]

do
    local probe=L.new()
    check(L.sync(probe,{x=0,z=0,yaw=0},false)=="camera+kart","the stand-in camera is read (not the kart fallback)")
end
local function reset(yaw,rx,rz,rvx,rvz)
    for i=3,#session.karts do local o=session.karts[i];o.x,o.z,o.vx,o.vz,o.speed=1e5,1e5,0,0,0 end
    k.x,k.z,k.yaw,k.vx,k.vz,k.speed,k.throttle,k.boost_time,k.grounded=0,0,yaw,0,0,0,0,0,true
    rival.x,rival.z,rival.vx,rival.vz,rival.speed=rx,rz,rvx or 0,rvz or 0,math.sqrt((rvx or 0)^2+(rvz or 0)^2)
    camera.x,camera.z,camera.heading=-math.sin(yaw)*10,-math.cos(yaw)*10,yaw
    for id,h in pairs(stub.voices.active) do stub.voices.active[id]=nil end
    L.main=L.new()
end
local function run(state,frames,each)
    for i=1,frames do
        if each then each(i) end
        L.sync(L.main,k,false)                           -- what the audio session does once a frame
        engine.step(state,session,DT)
    end
    return state.opponents[2]
end

-- 1. left and right on the screen: the pan follows the camera, not the kart's x axis ----------------------------------------------------------------------------------------------
do
    reset(0,-20,10)                                      -- kart heading +z: the screen's right is -x, so a rival at x = -20 is on the right
    local state=engine.new(session,1)
    local h=run(state,120)
    check(h and h.pan>.7,string.format("a rival 20 m to the screen's right pans right (%.2f)",h and h.pan or 0))
    reset(0,20,10);state=engine.new(session,1);h=run(state,120)
    check(h.pan<-.7,string.format("a rival 20 m to the screen's left pans left (%.2f)",h.pan))
    reset(0,0,25);state=engine.new(session,1);h=run(state,120)
    check(near(h.pan,0,1e-9),"a rival dead ahead is in the middle")
    reset(0,0,-25);state=engine.new(session,1);h=run(state,120)
    local back_gain,back_pan=h.gain,h.pan
    reset(0,0,25);state=engine.new(session,1);h=run(state,120)
    check(near(back_pan,0,1e-9) and near(back_gain,h.gain*(1-L.BEHIND)*((1-25/42)^2/(1-25/42)^2),1e-9),string.format("straight behind is also in the middle and %.1f dB quieter than the same distance ahead",20*math.log(back_gain/h.gain)/math.log(10)))
end

-- 2. the camera's heading, not the kart's: a drift --------------------------------------------------------------------------------------------------------------------------------
do
    reset(0,0,20)
    local state=engine.new(session,1)
    camera.heading=.52                                   -- the camera has turned 30 degrees to the left of the kart's heading: a rival dead ahead of the kart is on the screen's right
    local h=run(state,180)
    check(h.pan>.4 and h.pan<.6,string.format("a rival dead ahead of the kart appears on the right when the camera looks 30 degrees to the left (pan %.2f; a kart-based pan would be 0)",h.pan))
end

-- 3. an overtake that changes the side: smooth, one change, no jump --------------------------------------------------------------------------------------------------------------
do
    reset(0,-8,-30,0,0)
    local state=engine.new(session,1)
    local previous,worst,changes,last_side
    run(state,1)
    for frame=1,600 do
        rival.x=-8+16*frame/600;rival.z=-30+60*frame/600       -- from behind-right to ahead-left, crossing the line of the kart
        L.sync(L.main,k,false);engine.step(state,session,DT)
        local h=state.opponents[2]
        if h then
            if previous then worst=math.max(worst or 0,math.abs(h.pan-previous)) end
            previous=h.pan
            local side=h.pan>0.001 and 1 or h.pan<-0.001 and -1 or nil
            if side and last_side and side~=last_side then changes=(changes or 0)+1 end
            last_side=side or last_side
        end
    end
    check(changes==1,"the rival that cuts from the right to the left changes the side once ("..tostring(changes)..")")
    check(worst and worst<.05,string.format("the pan moves by at most %.4f per frame through the whole overtake",worst or -1))
    check(state.opponents[2].pan<-.2,"and ends on the left")
end

-- 4. a camera cut: the heading jumps by 90 degrees in one frame ------------------------------------------------------------------------------------------------------------------
do
    reset(0,-20,10)
    local state=engine.new(session,1)
    local h=run(state,120)
    local before=h.pan
    camera.heading=math.pi/2                               -- a cut to a camera looking along +x: the rival at (-20, 10) is now behind-left
    L.sync(L.main,k,false);engine.step(state,session,DT)
    local jump=math.abs(h.pan-before)
    local target=L.pan(L.main,rival.x,rival.z)
    check(jump<=.3*math.abs(target-before)+1e-9,string.format("after a cut the pan has moved %.2f of the %.2f it has to (a short smoothing, not a click)",jump,math.abs(target-before)))
    run(state,60)
    check(near(h.pan,target,.01),"and has arrived within a second")
end

-- 5. the camera turns all the way round ----------------------------------------------------------------------------------------------------------------------------------------------
do
    reset(0,10,10)
    local state=engine.new(session,1)
    local worst,previous,lag=0,nil,0
    run(state,1)
    for frame=1,240 do
        camera.heading=2*math.pi*frame/240                  -- a full turn in 4 s
        L.sync(L.main,k,false);engine.step(state,session,DT)
        local h=state.opponents[2]
        if previous then worst=math.max(worst,math.abs(h.pan-previous)) end
        previous=h.pan
        lag=math.max(lag,math.abs(h.pan-L.pan(L.main,rival.x,rival.z)))
    end
    check(worst<.1,string.format("a full camera turn moves the pan by at most %.3f per frame",worst))
    check(lag<.15,string.format("and the smoothed pan stays within %.3f of the exact one",lag))
end

-- 6. zero distance and a pass through the listener ----------------------------------------------------------------------------------------------------------------------------------
do
    reset(0,0,0)
    local state=engine.new(session,1)
    local h=run(state,60)
    check(h and near(h.pan,0,1e-9) and h.gain==1 and h.gain==h.gain and h.pitch==h.pitch,"a rival exactly on the kart: centred, full level, no NaN")
    reset(0,-2,0,0,0)
    state=engine.new(session,1)
    run(state,1)
    local worst,previous=0
    for frame=1,300 do
        rival.x=-2;rival.z=-60+120*frame/300                -- driving through, 2 m to the right
        L.sync(L.main,k,false);engine.step(state,session,DT)
        local h2=state.opponents[2]
        if h2 then if previous then worst=math.max(worst,math.abs(h2.pan-previous)) end previous=h2.pan end
    end
    check(worst<.05,string.format("a rival driving through the listener at 24 m/s: the pan moves by at most %.4f per frame",worst))
end

-- 7. level and pitch: nothing exaggerated ---------------------------------------------------------------------------------------------------------------------------------------------
do
    reset(0,0,20,0,0)
    k.vz,k.speed=20,20
    local state=engine.new(session,1)
    local h=run(state,240)
    local ahead_closing_pitch=h.pitch
    reset(0,0,20,0,0);state=engine.new(session,1);h=run(state,240)
    local still_pitch=h.pitch
    check(ahead_closing_pitch>still_pitch and ahead_closing_pitch/still_pitch<1.026,string.format("closing in at 20 m/s raises the rival's pitch by %.1f %% (bounded by %.1f %%)",100*(ahead_closing_pitch/still_pitch-1),L.DOPPLER_MAX*100))
    reset(0,0,20,0,0);k.vz,k.speed=-20,20
    state=engine.new(session,1);h=run(state,240)
    check(h.pitch<still_pitch and still_pitch/h.pitch<1.026,"moving away lowers it by the same small amount")
    reset(0,0,20,0,0);state=engine.new(session,1);run(state,240)
    local gains=state.opponents[2].gain
    check(near(gains,(1-20/42)^2,1e-9),"in front the level is the law the game always used, (1 - d/42)^2 ("..string.format("%.3f",gains)..")")
end

-- 8. a scene that steps the engine on its own (the Riff Rewind replay): no shared listener, the camera object still gives the heading ---------------------------------------------------------
do
    reset(0,-20,10)
    local state=engine.new(session,1)
    L.main=L.new()                                          -- nobody keeps a shared listener
    for _=1,120 do engine.step(state,session,DT) end
    check(state.opponents[2] and state.opponents[2].pan>.7,"without a shared listener the engine reads the camera itself and pans the same way ("..string.format("%.2f",state.opponents[2].pan)..")")
    go.get_world_rotation=nil                               -- no camera object at all: the kart's heading, still the right side
    state=engine.new(session,1)
    for _=1,120 do engine.step(state,session,DT) end
    check(state.opponents[2].pan>.7,"and with no camera at all the kart's own heading puts the rival on the right side too")
end

print("AUDIO SPATIAL ENGINE PASS: "..checks.." checks (overtake, camera cut, camera turn, zero distance, pass-through, level and pitch, replay scene)")
