-- S4-10 follow-up: engine.lua reads its driving inputs through the adapter snapshot and survives damaged karts.
-- 1. with COMPLETE data the sound (pitch, both layer gains) is bit-identical with and without the snapshot, on every frame of a real lap: the change is only protection, not a new voicing;
-- 2. a damaged kart (missing, NaN, inf, wrong type) never raises in parameters() or step(), with or without a snapshot, and the result stays finite and inside the old range;
-- 3. the opponent loop skips a broken opponent and keeps working for the others.
-- SKIP_REAL_LAP=true skips the slow real-lap section (second interpreter lane).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
local function finite(v) return type(v)=="number" and v==v and v~=math.huge and v~=-math.huge end

-- a stand-in for the audio service: remembers the last value per loop handle, plays nothing
local sets={gain=0,pitch=0,pan=0}
local stub={voices={active={}},serial=0}
function stub.start_loop(_name,_owner) stub.serial=stub.serial+1;local h={serial=stub.serial,gain=0,pitch=1,pan=0};stub.voices.active[h.serial]=h;return h end
function stub.stop_loop(h) if h then stub.voices.active[h.serial]=nil end end
function stub.set_loop_gain(h,v) if h then h.gain=v;sets.gain=sets.gain+1 end end
function stub.set_loop_pitch(h,v) if h then h.pitch=v;sets.pitch=sets.pitch+1 end end
function stub.set_loop_pan(h,v) if h then h.pan=v;sets.pan=sets.pan+1 end end
package.loaded["game.core.audio.service"]=stub
local engine=require "game.core.audio.engine"
local drive=require "game.core.audio.drive_state"
local DT=1/60

local function profile_of(session) local p=session.profiles[1];return p.tuning.maximum_speed*p.handling.speed_multiplier end

-- 1. the same sound with and without the snapshot, frame by frame ---------------------------------------------------------------------------------------------------
local frames=0
if not SKIP_REAL_LAP then
    local harness=require 'tests.lap_harness'
    local world=require 'game.worlds.metal.world'
    local track=require 'game.worlds.metal.track'
    local plain,guided,adapter,ctx,worst
    local differing=0
    local result=harness.run{world=world,track=track,laps=1,max_time=200,on_tick=function(session,k,_tick)
        if not plain then
            plain,guided=engine.new(session,1),engine.new(session,1)
            adapter,ctx=drive.new(),{}
        end
        local maximum=profile_of(session)
        drive.context(ctx,session,maximum)
        local snap=drive.update(adapter,k,ctx,DT)
        engine.step(plain,session,DT)
        engine.step(guided,session,DT,snap)
        frames=frames+1
        if plain.low~=guided.low or plain.high~=guided.high or plain.pitch~=guided.pitch or plain.speed~=guided.speed or plain.throttle~=guided.throttle then differing=differing+1 end
        if not (finite(guided.low) and finite(guided.high) and finite(guided.pitch)) then error("a non-finite engine value at frame "..frames) end
    end}
    check(result.finished and frames>3000,"the real lap ran with the engine on every tick ("..frames..")")
    check(differing==0,"the engine sound is bit-identical with and without the adapter snapshot on every frame of a real lap ("..differing.." differing frames)")
    check(guided.low_handle.gain==plain.low_handle.gain and guided.high_handle.pitch==plain.high_handle.pitch,"and so are the loop handles the service received")
    worst=guided
    check(worst.pitch>=worst.profile.base_pitch-1e-9 and worst.pitch<=worst.profile.high_speed_pitch+.06+.12*worst.profile.boost_pitch+(worst.profile.overspeed_pitch or 0)+1e-9,"the pitch stays in the profile's range")
end

-- the same equality on the recordings of the real engine (Bullet): no Lua physics, no harness
do
    local handle=assert(io.open("tests/fixtures/audio_drive_state_engine_iron_chorus.csv","r"))
    local a=drive.new()
    local plain,guided={id=1,profile=nil},nil
    local profile_standard=require("game.content.audio.engines").standard
    local function fresh() return {id=1,profile=profile_standard,speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},frame=0} end
    plain,guided=fresh(),fresh()
    local header,rows_seen,differing=nil,0,0
    for line in handle:lines() do
        if line:sub(1,1)~="#" then
            if not header then header=line else
                local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end
                local k={x=tonumber(f[2]),y=tonumber(f[3]),z=tonumber(f[4]),yaw=tonumber(f[5]),vx=tonumber(f[6]),vy=tonumber(f[7]),vz=tonumber(f[8]),speed=tonumber(f[9]),throttle=tonumber(f[10]),brake=tonumber(f[11]),
                    grounded=f[12]=="1",airtime=tonumber(f[13]),surface=f[14],drifting=f[15]=="1",drift_tier=tonumber(f[16]),charge=tonumber(f[17]),boost_time=tonumber(f[18]),boost_strength=tonumber(f[19]),groove=tonumber(f[20])}
                local snap=drive.update(a,k,{phase=f[21],maximum=25},.05)
                engine.parameters(plain,k,25,.05)
                engine.parameters(guided,k,25,.05,snap)
                rows_seen=rows_seen+1
                if plain.low~=guided.low or plain.high~=guided.high or plain.pitch~=guided.pitch then differing=differing+1 end
            end
        end
    end
    handle:close()
    check(rows_seen>1500 and differing==0,"real engine recording: the engine sound is identical with and without the snapshot on all "..rows_seen.." rows ("..differing.." differing)")
end

-- 2. damaged karts ---------------------------------------------------------------------------------------------------------------------------------------------------
local profile=require("game.content.audio.engines").standard
local function state() return {id=1,profile=profile,speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},frame=0} end
local nan,inf=0/0,math.huge
local damaged={
    {name="no kart at all",kart=nil},
    {name="not a table",kart=7},
    {name="empty table",kart={}},
    {name="speed missing",kart={throttle=1,boost_time=0,grounded=true}},
    {name="boost_time missing",kart={speed=20,throttle=1,grounded=true}},
    {name="grounded missing",kart={speed=20,throttle=1,boost_time=0}},
    {name="throttle missing",kart={speed=20,boost_time=0,grounded=true}},
    {name="speed NaN",kart={speed=nan,throttle=1,boost_time=0,grounded=true}},
    {name="speed inf",kart={speed=inf,throttle=1,boost_time=0,grounded=true}},
    {name="throttle NaN",kart={speed=20,throttle=nan,boost_time=0,grounded=true}},
    {name="boost_time NaN",kart={speed=20,throttle=1,boost_time=nan,grounded=true}},
    {name="speed is a string",kart={speed="fast",throttle=1,boost_time=0,grounded=true}},
    {name="boost_time is a string",kart={speed=20,throttle=1,boost_time="1",grounded=true}},
}
local maxima={25,0,-3,nan,inf,"x",nil}
local dts={DT,0,-1,nan,inf,"x",nil}
local calls=0
for _,case in ipairs(damaged) do
    for mi=1,7 do
        for di=1,7 do
            local s=state()
            local ok,err=pcall(engine.parameters,s,case.kart,maxima[mi],dts[di])
            calls=calls+1
            assert(ok,"parameters raised for '"..case.name.."' maximum#"..mi.." dt#"..di..": "..tostring(err))
            assert(finite(s.low) and finite(s.high) and finite(s.pitch) and finite(s.speed) and finite(s.throttle),"non-finite engine state for '"..case.name.."' maximum#"..mi.." dt#"..di)
            assert(s.low>=0 and s.high>=0,"negative layer gain for '"..case.name.."'")
        end
    end
end
check(calls==#damaged*49,"every damaged kart x maximum x step combination returned without an error ("..calls..")")
-- a snapshot that is not valid (adapter without a kart) is ignored and the kart is read defensively
do
    local s=state()
    engine.parameters(s,{speed=10,throttle=1,boost_time=0,grounded=true},25,DT,{valid=false,speed=99,throttle=0,boost=true,grounded=false})
    local ref=state();engine.parameters(ref,{speed=10,throttle=1,boost_time=0,grounded=true},25,DT)
    check(s.low==ref.low and s.high==ref.high and s.pitch==ref.pitch,"an invalid snapshot is ignored")
    local g=state();engine.parameters(g,nil,25,DT,{valid=true,speed=10,throttle=1,boost=false,grounded=true})
    check(near(g.pitch,ref.pitch,1e-12) and near(g.low,ref.low,1e-12),"a valid snapshot replaces the kart entirely (a missing kart does not matter then)")
end
-- the old, unprotected result for a complete kart is unchanged (same numbers as before the change; the values are the formulas of the previous engine.lua written out)
do
    local s=state()
    for _=1,240 do engine.parameters(s,{speed=45,throttle=1,boost_time=0,grounded=true},45,DT) end
    local blend=math.max(0,math.min(1,(s.speed-.28)/.65))
    check(near(s.pitch,profile.base_pitch+(profile.high_speed_pitch-profile.base_pitch)*math.min(1,s.speed)+.06*s.throttle,1e-12),"the pitch formula is the previous one")
    check(near(s.low,(.24+.7*s.throttle+profile.exhaust_gain)*math.sqrt(1-blend)*profile.low_balance,1e-12) and near(s.high,(.30+.20*math.min(1,s.speed)+.44*s.throttle)*math.sqrt(blend),1e-12),"the layer gains are the previous formulas")
    local air=state();for _=1,240 do engine.parameters(air,{speed=45,throttle=1,boost_time=0,grounded=false},45,DT) end
    check(near(air.low,s.low*.8,1e-9) and near(air.high,s.high*.8,1e-9),"in the air both layers are 0.8 of the ground value")
    local boost=state();for _=1,240 do engine.parameters(boost,{speed=45,throttle=1,boost_time=1,grounded=true},45,DT) end
    check(near(boost.pitch-s.pitch,.12*profile.boost_pitch,1e-9),"a boost raises the pitch by 0.12 x boost_pitch")
end

-- 3. step() on a session with broken parts ---------------------------------------------------------------------------------------------------------------------------
if not SKIP_REAL_LAP then
    -- use a real session for the entries, then damage copies of its parts one at a time
    local harness=require 'tests.lap_harness'
    local world=require 'game.worlds.metal.world'
    local track=require 'game.worlds.metal.track'
    local grabbed
    harness.run{world=world,track=track,laps=1,max_time=2,on_tick=function(session,_k,tick) if not grabbed and tick>=5 then grabbed=session end end}
    check(grabbed and grabbed.entries and #grabbed.karts>=3,"a real session with opponents is available for the step() tests")
    local session=grabbed
    local e=engine.new(session,1)
    local function run(label,mutate,restore)
        mutate()
        local ok,err=pcall(engine.step,e,session,DT)
        restore()
        assert(ok,"step raised for "..label..": "..tostring(err))
        check(ok,label)
    end
    local k1=session.karts[1]
    local saved={speed=k1.speed,boost_time=k1.boost_time,grounded=k1.grounded,throttle=k1.throttle,x=k1.x,z=k1.z,yaw=k1.yaw}
    for _,field in ipairs{"speed","boost_time","grounded","throttle","x","z","yaw"} do
        run("the player kart has no '"..field.."'",function() k1[field]=nil end,function() k1[field]=saved[field] end)
        if field~="grounded" then run("the player kart's '"..field.."' is NaN",function() k1[field]=nan end,function() k1[field]=saved[field] end) end
    end
    local o=session.karts[2]
    local osaved={x=o.x,z=o.z,speed=o.speed}
    run("an opponent has no position",function() o.x=nil;o.z=nil end,function() o.x=osaved.x;o.z=osaved.z end)
    run("an opponent has no speed",function() o.speed=nil end,function() o.speed=osaved.speed end)
    run("an opponent position is NaN",function() o.x=nan end,function() o.x=osaved.x end)
    local savedkart=session.karts[3]
    run("an opponent entry is not a table",function() session.karts[3]=false end,function() session.karts[3]=savedkart end)
    local profiles=session.profiles
    run("the profile list is gone",function() session.profiles=nil end,function() session.profiles=profiles end)
    run("the tuning is gone",function() session.profiles={{}} end,function() session.profiles=profiles end)
    run("the top speed is NaN",function() session.profiles={{tuning={maximum_speed=nan},handling={speed_multiplier=1}}} end,function() session.profiles=profiles end)
    local list=session.karts
    run("the kart list is gone",function() session.karts=nil end,function() session.karts=list end)
    run("player kart missing",function() session.karts={} end,function() session.karts=list end)
    -- a broken opponent does not stop the others: put one at the player's position and one far away, then break the first
    k1.x,k1.z,k1.yaw=0,0,0
    local a,b=session.karts[2],session.karts[3]
    local ax,az,bx,bz=a.x,a.z,b.x,b.z
    a.x,a.z,b.x,b.z=5,0,0,8
    local e3=engine.new(session,1)
    engine.step(e3,session,DT)
    check(e3.opponents[2] and e3.opponents[3],"two opponents in range get a loop each")
    a.x=nan
    local ok=pcall(engine.step,e3,session,DT)
    check(ok and e3.opponents[3] and not e3.opponents[2],"a broken opponent loses its loop, the other keeps its own")
    a.x,a.z,b.x,b.z=ax,az,bx,bz
    k1.x,k1.z,k1.yaw=saved.x,saved.z,saved.yaw
end

print("AUDIO ENGINE INPUTS PASS: "..checks.." checks + "..calls.." damaged-input combinations; "..(SKIP_REAL_LAP and "no real lap (skipped)" or ("bit-identical sound on "..frames.." real frames")))
