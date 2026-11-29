-- S4-10: the read-only driving-state adapter (game/core/audio/drive_state.lua). Contract: docs/engineering/audio-sprint-4/audio-state-contract.md.
-- Pure contracts first (clamping, missing values, read-only proof, derived values, edges, pause/start/replay/teleport), then the real physics: a lap of the real controller drives
-- the adapter, and a second identical lap WITHOUT the adapter must end in exactly the same state (the adapter changes nothing of the driving).
-- Optional: RECORD_AUDIO_STATES="<path>" (a Lua global set before this file runs) writes the recorded fixture tests/fixtures/audio_drive_state_iron_chorus.csv and stops.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local drive=require "game.core.audio.drive_state"
local L=drive.LIMITS
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
local DT=1/60

local function base(over)
    local k={x=0,y=.28,z=0,yaw=0,vx=0,vy=0,vz=10,speed=10,throttle=1,brake=0,grounded=true,airtime=0,surface="road",drifting=false,drift_tier=0,charge=0,boost_time=0,boost_strength=0,groove=0}
    for key,v in pairs(over or {}) do k[key]=v end
    return k
end
-- A kart the adapter may not write to: every assignment is an error that names the field.
local function readonly(t)
    return setmetatable({},{__index=t,__newindex=function(_,key) error("adapter wrote to the kart: "..tostring(key),2) end})
end
local function snapshot_of(k) local c={};for key,v in pairs(k) do c[key]=v end;return c end
local function same(a,b) for key,v in pairs(a) do if b[key]~=v then return false end end;for key,v in pairs(b) do if a[key]~=v then return false end end;return true end

-- 1. a normal frame and the plausibility limits ----------------------------------------------------------------------------------------------------------------------------
do
    local a=drive.new()
    local s=drive.update(a,base(),{phase="racing",maximum=25},DT)
    check(s.valid and s.fresh and s.driving and not s.paused,"a complete kart gives a valid, fresh, driving snapshot")
    check(s.speed==10 and near(s.speed_norm,.4,1e-9) and s.throttle==1 and s.brake==0 and s.grounded and s.surface=="road","values pass through")
    check(near(s.slip,0,1e-9),"a kart moving straight ahead has no sideslip")
    check(near(drive.update(drive.new(),base{vx=10,vz=0,speed=10},{},DT).slip,10,1e-9),"sideways velocity is derived from the velocity and the yaw (vx 10 while facing +z: 10 m/s)")
    local wild=base{speed=1e9,throttle=5,brake=-2,airtime=50,drift_tier=7.6,charge=99,boost_time=-3,boost_strength=1e6,groove=5000,vx=1e9,vz=1e9}
    local clamped=drive.update(drive.new(),wild,{maximum=25},DT)
    check(clamped.speed==L.speed and clamped.throttle==1 and clamped.brake==0 and clamped.airtime==L.airtime,"out-of-range values are clamped")
    check(clamped.drift_tier==3 and clamped.charge==L.charge and clamped.boost_time==0 and not clamped.boost and clamped.boost_strength==L.boost_strength and clamped.groove==L.groove,"tier, charge, boost and groove are clamped")
    check(clamped.slip<=L.slip and clamped.speed_norm<=L.speed_norm,"slip and the normalised speed stay inside their limits")
    local nospeed=base{speed=-3};nospeed.vx=nil;nospeed.vz=nil
    local reverse=drive.update(drive.new(),nospeed,{maximum=25},DT)
    check(reverse.speed==3 and reverse.reverse and reverse.forward_speed==-3,"a negative speed (another source) is a reverse kart: magnitude plus a flag")
    local backing=drive.update(drive.new(),base{speed=4,vx=0,vz=-4},{maximum=25},DT)
    check(backing.speed==4 and backing.reverse and backing.forward_speed==-4,"the game stores speed as a magnitude: reverse is the velocity against the heading")
    local forward=drive.update(drive.new(),base(),{maximum=25},DT)
    check(not forward.reverse and forward.forward_speed==10,"a kart driving forward is not reversing")
    local odd=drive.update(drive.new(),base{surface="ice"},{maximum=25},DT)
    check(odd.surface=="ice","an unknown but well-formed surface name is kept (it is only read)")
    check(drive.update(drive.new(),base{surface=("x"):rep(80)},{},DT).surface=="road","a malformed surface name falls back to road")
    check(drive.update(drive.new(),base(),{maximum=-5},DT).speed_norm==.4 and drive.update(drive.new(),base(),nil,DT).speed_norm==.4,"a missing or silly maximum falls back to the default top speed")
end

-- 2. missing and broken values: a safe fallback, no error, no spam -----------------------------------------------------------------------------------------------------------
do
    local messages={}
    local a=drive.new{log=function(m) messages[#messages+1]=m end}
    for _=1,2000 do
        local s=drive.update(a,{},{phase="racing"},DT)
        check(s.valid and not s.fresh,"an empty kart table is valid but not fresh")
    end
    local s=a.s
    check(s.speed==0 and s.throttle==0 and s.grounded and not s.drifting and s.surface=="road" and not s.boost and s.accel==0,"every field falls back to its neutral value")
    check(#messages>0 and #messages<=16,"one report per field at most, not one per frame ("..#messages..")")
    local counted=0;for _,n in pairs(a.health.missing) do counted=counted+n end
    check(counted>2000,"the occurrences are counted instead")
    local silent=drive.new()
    for _=1,100 do drive.update(silent,{},{},DT) end
    check(next(silent.health.missing)~=nil,"without a logger the adapter is silent and still counts")

    -- held for a quarter second, then neutral
    local h=drive.new()
    local k=base{speed=12};k.vx=nil;k.vz=nil                -- no velocity to fall back on: only the hold applies
    drive.update(h,k,{maximum=25},DT)
    k.speed=nil
    local held,after
    for i=1,30 do local snap=drive.update(h,k,{maximum=25},DT);if i==10 then held=snap.speed end;if i==30 then after=snap.speed end end
    check(held==12,"a value that goes missing is held at its last good value for a short time")
    check(after==0,"and falls back to neutral after "..L.hold.." s")
    -- the velocity is a second source for the speed
    local v=drive.update(drive.new(),{vx=3,vz=4,x=0,y=0,z=0,yaw=0},{maximum=25},DT)
    check(near(v.speed,5,1e-9),"without a speed field the speed comes from the velocity")
    -- broken types and numbers
    for _,bad in ipairs{0/0,math.huge,-math.huge,"fast",true,{},false} do
        local broken=base{speed=bad,throttle=bad,airtime=bad,groove=bad,boost_time=bad,charge=bad};broken.vx=nil;broken.vz=nil
        local ok,snap=pcall(drive.update,drive.new(),broken,{maximum=25},DT)
        check(ok and snap.speed==0 and snap.throttle==0 and snap.airtime==0 and snap.groove==0,"a "..type(bad).." ("..tostring(bad)..") in a number field is treated as missing")
    end
    for _,bad in ipairs{1,"yes",{},0/0} do
        local ok,snap=pcall(drive.update,drive.new(),base{grounded=bad,drifting=bad},{},DT)
        check(ok and snap.grounded==true and snap.drifting==false,"a non-boolean in a flag field is treated as missing")
    end
    for _,notakart in ipairs{false,true,3,"kart"} do
        local ok,snap=pcall(drive.update,drive.new(),notakart,{},DT)
        check(ok and not snap.valid and snap.speed==0 and not snap.boost,"a non-table kart ("..tostring(notakart)..") gives the neutral snapshot")
    end
    local ok,snap=pcall(drive.update,drive.new(),nil,nil,nil)
    check(ok and not snap.valid,"nil kart, nil context and nil dt do not raise")
end

-- 3. read-only: the adapter never writes to the kart -------------------------------------------------------------------------------------------------------------------------
do
    local raw=base()
    local k=readonly(raw)
    local a=drive.new()
    local ctx={phase="racing",maximum=25,paused=false,replay=false}
    local ctx_before=snapshot_of(ctx)
    local before=snapshot_of(raw)
    for i=1,600 do
        raw.speed=10+8*math.sin(i/30);raw.x=raw.x+.2;raw.z=raw.z+.2;raw.yaw=raw.yaw+.01
        raw.drifting=math.floor(i/90)%2==1 and true or false
        raw.grounded=(i%200)<150;raw.boost_time=math.max(0,(i%300)/100-1);raw.surface=(i%250<125) and "road" or "offroad"
        raw.vy=raw.grounded and 0 or -6
        if i%97==0 then raw.speed=nil end
        if i%101==0 then raw.throttle=0/0 end
        raw.throttle=raw.throttle==raw.throttle and raw.throttle or 1
        drive.update(a,k,ctx,DT)
    end
    check(same(ctx,ctx_before),"the context is read-only as well")
    check(raw.x>100,"the underlying kart kept moving as set by the test (nothing resets it)")
    local before_keys,after_keys=0,0
    for _ in pairs(before) do before_keys=before_keys+1 end
    for _ in pairs(raw) do after_keys=after_keys+1 end
    check(after_keys==before_keys,"the adapter added no field to the kart")
    local stored=drive.update(drive.new(),k,ctx,DT)
    check(stored~=raw and stored.edge~=raw,"the snapshot is the adapter's own table, never the kart's")
end

-- 4. derived values ------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local a,k={},base{speed=0,vx=0,vz=0}
    a=drive.new()
    local s
    for _=1,120 do                                          -- 2 s at a constant 5 m/s^2
        k.speed=k.speed+5*DT;k.vz=k.speed;k.z=k.z+k.speed*DT
        s=drive.update(a,k,{maximum=25},DT)
    end
    check(near(s.accel,5,.25),"acceleration is derived from the speed and converges to the real value ("..string.format("%.2f",s.accel)..")")
    local y=drive.new()
    local q=base{speed=5,vx=0,vz=5}
    local last
    for _=1,60 do
        q.yaw=q.yaw+1*DT
        if q.yaw>math.pi then q.yaw=q.yaw-2*math.pi end
        q.x=q.x+math.sin(q.yaw)*5*DT;q.z=q.z+math.cos(q.yaw)*5*DT
        last=drive.update(y,q,{},DT)
    end
    q.yaw=math.pi-.005
    drive.update(y,q,{},DT)
    q.yaw=-math.pi+.005                                      -- across the +-pi seam: a +.01 rad step, not a -6.27 rad one
    last=drive.update(y,q,{},DT)
    check(near(last.yaw_rate,.01/DT,.01),"the yaw rate wraps across +-pi")
    local steady=drive.new()
    local z=0
    local st
    for _=1,60 do z=z+3*DT;st=drive.update(steady,base{speed=3,z=z,vz=3},{},DT) end
    check(near(st.accel,0,1e-6) and near(st.yaw_rate,0,1e-6),"constant speed and heading: no acceleration, no yaw rate")
end

-- 5. edges --------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local a=drive.new()
    local k=base()
    local function tick() k.z=k.z+k.speed*DT;return drive.update(a,k,{maximum=25},DT).edge end
    tick();tick()
    k.drifting=true;local e=tick()
    check(e.drift_start and not e.drift_stop,"drift start is an edge on the frame it begins")
    check(not tick().drift_start,"and only on that frame")
    k.drifting=false;e=tick()
    check(e.drift_stop and not e.drift_start,"drift stop")
    k.grounded=false;k.vy=-7;e=tick()
    check(e.liftoff and not e.touchdown,"liftoff")
    check(not tick().liftoff,"liftoff is one frame")
    k.grounded=true;e=tick()
    check(e.touchdown,"touchdown")
    check(near(a.s.touchdown_speed,7,1e-9),"the touchdown carries the vertical speed of the frame before it (7 m/s)")
    check(a.s.touchdown_speed==7 and (tick() and a.s.touchdown_speed==0),"the touchdown speed is only set on the touchdown frame")
    k.boost_time=.4;e=tick()
    check(e.boost_start,"boost start")
    k.boost_time=0;e=tick()
    check(e.boost_stop,"boost stop")
    k.surface="offroad";e=tick()
    check(e.surface_change,"surface change")
    check(not tick().surface_change,"surface change is one frame")
end

-- 6. pause, race start, replay, teleport, bad steps ----------------------------------------------------------------------------------------------------------------------------
do
    local a=drive.new()
    local k=base()
    for _=1,30 do k.z=k.z+k.speed*DT;drive.update(a,k,{maximum=25},DT) end
    local frozen=snapshot_of(a.s)
    k.speed=3;k.drifting=true;k.grounded=false
    local s=drive.update(a,k,{paused=true,maximum=25},DT)
    check(s.paused and s.speed==frozen.speed and not s.edge.drift_start and not s.edge.liftoff,"a paused race freezes the snapshot and raises no edge")
    for _=1,50 do drive.update(a,k,{paused=true},DT) end
    check(a.s.speed==frozen.speed,"it stays frozen for as long as the pause lasts")
    k.z=k.z+k.speed*DT
    s=drive.update(a,k,{maximum=25},DT)
    check(not s.paused and s.speed==3,"the first frame after the pause reads the kart again")
    check(s.accel==0 and not s.edge.drift_start and not s.edge.liftoff,"and starts the derivatives afresh: no acceleration spike and no edge from the state that changed during the pause")
    -- race start: ready/countdown are not driving, the values are still read
    local c=drive.update(drive.new(),base{speed=0,throttle=0,vx=0,vz=0},{phase="countdown"},DT)
    check(not c.driving and c.phase=="countdown" and c.speed==0,"countdown: not driving, speed 0, nothing invented")
    check(not drive.update(drive.new(),base(),{phase="ready"},DT).driving and drive.update(drive.new(),base(),{phase="finished"},DT).driving and drive.update(drive.new(),base(),{phase=7},DT).driving,"ready is not driving, a finished kart still coasts, an unknown phase counts as racing")
    -- replay: a recorded clip is allowed to lack fields without a report
    local messages={}
    local r=drive.new{log=function(m) messages[#messages+1]=m end}
    for _=1,50 do drive.update(r,{x=0,y=0,z=0,yaw=0,speed=5},{replay=true,maximum=25},DT) end
    check(#messages==0 and r.s.replay and r.s.speed==5,"replay: missing fields are normal and are not reported")
    -- teleport / respawn / clip change
    local t=drive.new()
    local p=base{speed=20,vz=20}
    for _=1,20 do p.z=p.z+20*DT;drive.update(t,p,{maximum=25},DT) end
    p.z=p.z+400;p.yaw=2;p.drifting=true;p.grounded=false
    local j=drive.update(t,p,{maximum=25},DT)
    check(j.edge.discontinuity and j.accel==0 and j.yaw_rate==0,"a position jump is a discontinuity: no acceleration, no yaw rate")
    check(not j.edge.drift_start and not j.edge.liftoff,"and no edge is raised across it")
    p.z=p.z+20*DT
    local after=drive.update(t,p,{maximum=25},DT)
    check(not after.edge.discontinuity and not after.edge.drift_start,"the next frame is continuous again")
    check(t.health.discontinuities==1,"discontinuities are counted")
    -- bad step sizes
    local d=drive.new()
    local moving=base()
    drive.update(d,moving,{},DT)
    for _,bad in ipairs{0,-1,5,0/0,math.huge,"x"} do
        moving.z=moving.z+.1
        local ok,snap=pcall(drive.update,d,moving,{},bad)
        check(ok and snap.accel==0 and snap.yaw_rate==0,"a step of "..tostring(bad).." derives nothing and does not raise")
    end
    check(d.health.bad_dt>=5,"negative, huge and non-numeric steps are counted ("..d.health.bad_dt..")")
end

-- 7. the real physics: the adapter reads a real lap and changes nothing of it (SKIP_REAL_LAP=true skips this slow section, e.g. in the second interpreter lane) ----------------------------------------------------------------------------------------------
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'

local stats={frames=0}
if not SKIP_REAL_LAP then
local function lap(with_adapter,recorder)
    local adapter=with_adapter and drive.new() or nil
    local ctx={}
    local frames,stats={},{drift_start=0,drift_stop=0,liftoff=0,touchdown=0,boost_start=0,boost_stop=0,surface_change=0,discontinuity=0,frames=0,max_speed=0,max_accel=0,max_slip=0,max_yaw=0,out_of_range=0,mismatch=0}
    local truth={drifting=nil,grounded=nil,boost=nil,drift_start=0,liftoff=0,boost_start=0}
    local result=harness.run{world=world,track=track,laps=1,max_time=200,on_tick=function(session,k,tick)
        if recorder then recorder(session,k,tick) end
        -- what really happened (read straight from the kart), for comparison
        local boosting=(k.boost_time or 0)>0
        if truth.drifting~=nil then
            if k.drifting and not truth.drifting then truth.drift_start=truth.drift_start+1 end
            if truth.grounded and not k.grounded then truth.liftoff=truth.liftoff+1 end
            if boosting and not truth.boost then truth.boost_start=truth.boost_start+1 end
        end
        truth.drifting,truth.grounded,truth.boost=k.drifting,k.grounded,boosting
        if not adapter then return end
        local profile=session.profiles and session.profiles[1]
        local maximum=profile and profile.tuning.maximum_speed*profile.handling.speed_multiplier or nil
        drive.context(ctx,session,maximum)
        local s=drive.update(adapter,session.karts[1],ctx,DT)
        stats.frames=stats.frames+1
        for name,on in pairs(s.edge) do if on then stats[name]=stats[name]+1 end end
        stats.max_speed=math.max(stats.max_speed,s.speed);stats.max_accel=math.max(stats.max_accel,math.abs(s.accel))
        stats.max_slip=math.max(stats.max_slip,s.slip);stats.max_yaw=math.max(stats.max_yaw,math.abs(s.yaw_rate))
        if s.speed>L.speed or s.speed_norm>L.speed_norm or math.abs(s.accel)>L.accel or s.slip>L.slip or math.abs(s.yaw_rate)>L.yaw_rate or s.throttle<0 or s.throttle>1 or s.brake<0 or s.brake>1 then stats.out_of_range=stats.out_of_range+1 end
        if not s.fresh or math.abs(s.speed-math.abs(k.speed))>1e-9 or s.grounded~=k.grounded or s.drifting~=k.drifting then stats.mismatch=stats.mismatch+1 end
    end}
    return result,stats,truth,adapter
end
local with,truth,adapter
with,stats,truth,adapter=lap(true)
check(with.finished,"the bot finishes its lap")
check(stats.frames>3000,"the adapter ran on every tick of the lap ("..stats.frames..")")
check(stats.out_of_range==0,"no adapter value left its plausibility limits during a real lap")
check(stats.mismatch==0,"the snapshot matches the real kart on every frame (speed, grounded, drifting, freshness)")
local only_input=true
for field in pairs(adapter.health.missing) do if field~="throttle" and field~="brake" then only_input=false end end
check(only_input and next(adapter.health.clamped)==nil,"a real lap clamps nothing and misses only the controls ...")
check(adapter.health.missing.throttle and adapter.health.missing.throttle<=190 and adapter.health.missing.throttle==adapter.health.missing.brake,
    "... which a kart does not have before the first controller step: the "..tostring(adapter.health.missing.throttle).." frames of the 3 s countdown fall back to 0 without a report")
check(stats.drift_start==truth.drift_start and stats.liftoff==truth.liftoff and stats.boost_start==truth.boost_start,
    "the adapter's edges equal the transitions read straight from the kart (drift "..stats.drift_start.."/"..truth.drift_start..", liftoff "..stats.liftoff.."/"..truth.liftoff..", boost "..stats.boost_start.."/"..truth.boost_start..")")
check(stats.drift_start>0 and stats.boost_start>0,"the real lap contains drifts and boosts, so the edge test means something")
check(stats.discontinuity==with.events.recovery,"discontinuities equal the real respawns ("..stats.discontinuity.."/"..with.events.recovery..")")
-- gameplay diff: the same lap without the adapter ends in exactly the same state
local without=lap(false)
check(with.elapsed==without.elapsed and #with.lap_times==#without.lap_times and with.lap_times[1]==without.lap_times[1],"lap time and race clock are identical with and without the adapter")
local ka,kb=with.session.karts[1],without.session.karts[1]
local identical=true
for key,v in pairs(ka) do if type(v)~="table" and kb[key]~=v then identical=false end end
check(identical,"every field of the player's kart is identical with and without the adapter")
check(with.top_speed==without.top_speed and with.groove==without.groove,"top speed and groove are identical")

end

-- 8. a recorded fixture: the same checks on a sequence that no longer depends on the physics code ---------------------------------------------------------------------------
local FIXTURE="tests/fixtures/audio_drive_state_iron_chorus.csv"
local COLUMNS={"t","x","y","z","yaw","vx","vy","vz","speed","throttle","brake","grounded","airtime","surface","drifting","drift_tier","charge","boost_time","boost_strength","groove","phase"}
if RECORD_AUDIO_STATES then
    local out=assert(io.open(RECORD_AUDIO_STATES,"w"))
    local rows,truth2={}, {drift_start=0,liftoff=0,boost_start=0}
    local prev
    local recorded=harness.run{world=world,track=track,laps=1,max_time=200,on_tick=function(session,k,tick)
        if tick%3~=0 then return end
        local race=session.race
        local row={string.format("%.3f",tick/60),string.format("%.4f",k.x),string.format("%.4f",k.y or 0),string.format("%.4f",k.z),string.format("%.5f",k.yaw),string.format("%.4f",k.vx),string.format("%.4f",k.vy),string.format("%.4f",k.vz),
            string.format("%.4f",k.speed),string.format("%.3f",k.throttle or 0),string.format("%.3f",k.brake or 0),k.grounded and 1 or 0,string.format("%.3f",k.airtime or 0),k.surface,k.drifting and 1 or 0,k.drift_tier,
            string.format("%.3f",k.charge),string.format("%.3f",k.boost_time),string.format("%.3f",k.boost_strength),string.format("%.3f",k.groove),race.phase}
        rows[#rows+1]=table.concat(row,",")
    end}
    -- expected edge counts are computed from the recorded rows themselves (what a reader of the file would count), not from the adapter
    local d_prev,g_prev,b_prev
    for _,line in ipairs(rows) do
        local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end
        local drifting,grounded,boost=f[15]=="1",f[12]=="1",tonumber(f[18])>0
        if d_prev~=nil then
            if drifting and not d_prev then truth2.drift_start=truth2.drift_start+1 end
            if g_prev and not grounded then truth2.liftoff=truth2.liftoff+1 end
            if boost and not b_prev then truth2.boost_start=truth2.boost_start+1 end
        end
        d_prev,g_prev,b_prev=drifting,grounded,boost
    end
    out:write("# S4-10 recorded fixture: the real kart of the lap harness (tests/lap_harness.lua) on Iron Chorus, one lap, 20 Hz, state of the player's kart (kart controller fields), unprocessed.\n")
    out:write(string.format("# expect rows=%d drift_start=%d liftoff=%d boost_start=%d finished=%s elapsed=%.2f\n",#rows,truth2.drift_start,truth2.liftoff,truth2.boost_start,tostring(recorded.finished),recorded.elapsed))
    out:write(table.concat(COLUMNS,",").."\n")
    for _,line in ipairs(rows) do out:write(line.."\n") end
    out:close()
    print("AUDIO DRIVE STATE RECORDED: "..#rows.." rows -> "..RECORD_AUDIO_STATES)
    return
end

local fh=assert(io.open(FIXTURE,"r"),"the recorded fixture "..FIXTURE.." is missing (record it with RECORD_AUDIO_STATES)")
local expect,rows
local header
rows={}
for line in fh:lines() do
    if line:sub(1,1)=="#" then
        local e=line:match("^# expect (.+)$")
        if e then expect={};for key,v in e:gmatch("([%w_]+)=([^%s]+)") do expect[key]=v end end
    elseif not header then header=line
    else
        local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end
        rows[#rows+1]=f
    end
end
fh:close()
check(expect and #rows==tonumber(expect.rows) and #rows>400,"the fixture is complete ("..#rows.." rows)")
local function kart_of(f)
    return {x=tonumber(f[2]),y=tonumber(f[3]),z=tonumber(f[4]),yaw=tonumber(f[5]),vx=tonumber(f[6]),vy=tonumber(f[7]),vz=tonumber(f[8]),speed=tonumber(f[9]),throttle=tonumber(f[10]),brake=tonumber(f[11]),
        grounded=f[12]=="1",airtime=tonumber(f[13]),surface=f[14],drifting=f[15]=="1",drift_tier=tonumber(f[16]),charge=tonumber(f[17]),boost_time=tonumber(f[18]),boost_strength=tonumber(f[19]),groove=tonumber(f[20])}
end
do
    local a=drive.new()
    local n={drift_start=0,liftoff=0,boost_start=0,discontinuity=0}
    for _,f in ipairs(rows) do
        local s=drive.update(a,kart_of(f),{phase=f[21],maximum=25},.05)
        for name in pairs(n) do if s.edge[name] then n[name]=n[name]+1 end end
        assert(s.speed<=L.speed and math.abs(s.accel)<=L.accel)
    end
    check(n.drift_start==tonumber(expect.drift_start) and n.liftoff==tonumber(expect.liftoff) and n.boost_start==tonumber(expect.boost_start),
        "replaying the recording gives the edge counts that the file's own rows contain (drift "..n.drift_start..", liftoff "..n.liftoff..", boost "..n.boost_start..")")
    check(n.discontinuity==0,"a clean recording has no discontinuity")
    check(next(a.health.missing)==nil,"and nothing is missing")
end
-- the same recording, damaged: 6 % of the values blanked, 2 % broken numbers, deterministic
do
    local seed=12345
    local function rnd() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648 end
    local messages={}
    local a=drive.new{log=function(m) messages[#messages+1]=m end}
    local fields={"speed","throttle","brake","grounded","airtime","drifting","boost_time","surface","x","z","yaw"}
    local worst,bad_frames=0,0
    for _,f in ipairs(rows) do
        local k=kart_of(f)
        local truth_speed=k.speed
        for _,key in ipairs(fields) do
            local r=rnd()
            if r<.06 then k[key]=nil elseif r<.08 then k[key]=(rnd()<.5) and 0/0 or math.huge end
        end
        local ok,s=pcall(drive.update,a,k,{phase=f[21],maximum=25},.05)
        assert(ok,"the adapter raised on a damaged frame: "..tostring(s))
        if s.speed>L.speed or s.speed<0 or s.throttle<0 or s.throttle>1 or s.airtime>L.airtime then bad_frames=bad_frames+1 end
        worst=math.max(worst,math.abs(s.speed-truth_speed))
    end
    check(bad_frames==0,"a damaged recording never produces an out-of-range value")
    check(#messages<=16,"a damaged recording produces a handful of reports, not one per frame ("..#messages..")")
    check(a.health.updates==#rows,"every damaged frame was processed")
end

-- 9. recordings of the REAL ENGINE (Defold 1.14.1, Bullet 3D): the same checks on data that no Lua physics produced ---------------------------------------------------------
-- tests/fixtures/audio_drive_state_engine_*.csv come from ./tools/defold audio-smoke with RIFF_AUDIO_STATE=1 (racing.audio_state=1, the dev recorder in audio/session.lua).
local function load_fixture(path)
    local handle=assert(io.open(path,"r"),"missing fixture "..path)
    local expect,list,header={},{}
    for line in handle:lines() do
        if line:sub(1,1)=="#" then
            local e=line:match("^# expect (.+)$")
            if e then for key,v in e:gmatch("([%w_]+)=([^%s]+)") do expect[key]=v end end
        elseif not header then header=line
        else local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end;list[#list+1]=f end
    end
    handle:close()
    return list,expect
end
local function replay(list,dt)
    local a=drive.new()
    local n={drift_start=0,liftoff=0,boost_start=0,discontinuity=0}
    local worst={accel=0,yaw_rate=0,slip=0}
    local out_of_range,countdown_driving=0,0
    local frames={}
    for _,f in ipairs(list) do
        local s=drive.update(a,kart_of(f),{phase=f[21],maximum=25},dt)
        for key in pairs(n) do if s.edge[key] then n[key]=n[key]+1 end end
        worst.accel=math.max(worst.accel,math.abs(s.accel));worst.yaw_rate=math.max(worst.yaw_rate,math.abs(s.yaw_rate));worst.slip=math.max(worst.slip,s.slip)
        if s.speed>L.speed or s.speed_norm>L.speed_norm or math.abs(s.accel)>L.accel or s.slip>L.slip or math.abs(s.yaw_rate)>L.yaw_rate or s.throttle<0 or s.throttle>1 or s.brake<0 or s.brake>1 or s.airtime>L.airtime then out_of_range=out_of_range+1 end
        if f[21]=="countdown" and s.driving then countdown_driving=countdown_driving+1 end
        frames[#frames+1]={accel=s.accel,speed=s.speed,reverse=s.reverse}
    end
    return a,n,worst,out_of_range,countdown_driving,frames
end
local engine_rows,engine_expect=load_fixture("tests/fixtures/audio_drive_state_engine_iron_chorus.csv")
do
    check(#engine_rows==tonumber(engine_expect.rows) and #engine_rows>1500,"the real-engine lap fixture is complete ("..#engine_rows.." rows)")
    local a,n,worst,out_of_range,countdown_driving=replay(engine_rows,.05)
    check(n.drift_start==tonumber(engine_expect.drift_start) and n.liftoff==tonumber(engine_expect.liftoff) and n.boost_start==tonumber(engine_expect.boost_start),
        "real engine: the adapter's edges equal the transitions in the rows (drift "..n.drift_start..", liftoff "..n.liftoff..", boost "..n.boost_start..")")
    check(n.discontinuity==0 and a.health.discontinuities==0,"real engine: no respawn or teleport is invented in a clean lap")
    check(out_of_range==0,"real engine: no value outside its plausibility limit on any of the "..#engine_rows.." frames")
    check(next(a.health.clamped)==nil and next(a.health.missing)==nil,"real engine: nothing was clamped and nothing was missing in normal driving")
    check(worst.accel<=55 and worst.slip<20 and worst.yaw_rate<6,string.format("real engine: normal driving stays well inside the limits (|accel| %.1f of %d, slip %.1f of %d, yaw rate %.2f of %d)",worst.accel,L.accel,worst.slip,L.slip,worst.yaw_rate,L.yaw_rate))
    check(countdown_driving==0,"the countdown is never 'driving'")
    check(engine_rows[1][21]=="countdown" and engine_rows[#engine_rows][21]=="racing","the recording starts in the countdown and ends in the race")
end
-- a real wall impact: the speed falls from 14.7 to 7.5 m/s inside one 50 ms step (raw -143 m/s^2). The estimate is smoothed and saturates at the limit; that is counted, never hidden.
do
    local rows_hit,expect_hit=load_fixture("tests/fixtures/audio_drive_state_engine_wallhit.csv")
    check(#rows_hit==tonumber(expect_hit.rows),"the wall-impact fixture is complete ("..#rows_hit.." rows)")
    local a,n,worst,out_of_range,_,frames=replay(rows_hit,.05)
    check(out_of_range==0 and worst.accel<=L.accel,"a real wall impact never pushes a value outside its limit")
    check(a.health.clamped.accel and a.health.clamped.accel>=1 and a.health.clamped.accel<=4,"the impact saturates the acceleration estimate and the adapter counts it ("..tostring(a.health.clamped.accel).." frames)")
    check(n.discontinuity==0,"an impact is a deceleration, not a teleport")
    local last=frames[#frames]
    check(last.speed<1 and not last.reverse,"the kart ends the slice standing, not reversing")
end

print("AUDIO DRIVE STATE PASS: "..checks.." checks: clamping, missing values, read-only proof, derived values, edges, pause/start/replay/teleport/bad steps, "..(SKIP_REAL_LAP and "no real lap (skipped), " or ("a real lap ("..stats.frames.." frames) with a gameplay diff, "))..  "a recorded fixture ("..#rows.." rows), a real-engine lap ("..#engine_rows.." rows) and a wall impact, a damaged recording")
