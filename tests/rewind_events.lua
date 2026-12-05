-- Sprint 5 S5-33: the Riff Rewind highlight events against their sources (core/rewind/detect.lua, tactics.lua, strategy.lua, recorder.lua). Pure Lua, no engine. Read-only: it drives the
-- production modules with the same bus events the race sends and reads what they record. It builds no replay, no UI and no second event system.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local recorder=require "game.core.rewind.recorder"
local detect=require "game.core.rewind.detect"
local events=require "game.core.audio.events"
local C=require "game.core.rewind.config"
local checks=0
local function check(v,msg) checks=checks+1;assert(v,msg) end
local function read(path) local f=assert(io.open(path,"r"));local t=f:read("a");f:close();return t end
local function session(count)
    local s={race={elapsed=0,phase="racing",drivers={}},clock={time=0},karts={},participants={},entries={},track={id="test",laps=3},weather={enabled=false},bus=events.new()}
    for i=1,count or 12 do
        s.karts[i]={x=i*3,y=.3,z=0,yaw=0,pitch=0,roll=0,speed=20,vx=0,vz=20,grounded=true}
        s.participants[i]={type=i==1 and "human" or "ai"}
        s.entries[i]={driver="test",kart="test"};s.race.drivers[i]={progress=i==1 and -20 or -i,position=i,laps=0}
    end
    s.rewind=recorder.new();detect.bind(s)
    return s
end
local function step(s,dt)
    s.race.elapsed=s.race.elapsed+dt;s.clock.time=s.race.elapsed
    recorder.step(s.rewind,s);detect.step(s,dt)
end
local function ticks(s,seconds) for _=1,math.floor(seconds*60+.5) do step(s,1/60) end end
local function warm(s) ticks(s,4) end
local function kinds(s) local t={} for _,c in ipairs(s.rewind.clips) do t[#t+1]=c.kind end return table.concat(t,",") end

-- ---- 1. a risky shortcut gives a highlight only with its event -----------------------------------------------------------------------------------------------
do
    local s=session(3);warm(s);ticks(s,1)
    check(#s.rewind.clips==0,"1: no event, no highlight")
    events.emit(s.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    check(#s.rewind.clips==1 and s.rewind.clips[1].kind=="shortcut" and s.rewind.clips[1].driver==1,"1: a completed special route is one shortcut highlight of that driver")
    local f=session(3);warm(f)
    events.emit(f.bus,"special_route_failed",{driver_id=1,route_id="a",reason="recovery"})
    check(#f.rewind.clips==0,"1: a route that ended in a recovery is no close call")
    f.karts[1].speed=2
    events.emit(f.bus,"special_route_failed",{driver_id=1,route_id="a",reason="wall"})
    check(#f.rewind.clips==0,"1: a failed route of a slow, grounded kart is no close call")
    f.karts[1].speed=25
    events.emit(f.bus,"special_route_failed",{driver_id=1,route_id="a",reason="wall"})
    check(#f.rewind.clips==1 and f.rewind.clips[1].kind=="close","1: a failed route at speed is a close call")
    local g=session(3);warm(g);g.race.drivers[1].finished=true
    events.emit(g.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    check(#g.rewind.clips==0,"1: a driver who has finished makes no new highlight from a late event")
end
-- ---- 2. jump, airtime and pit refer to the real position and time of the driver --------------------------------------------------------------------------------
do
    local s=session(3);warm(s)
    s.karts[1].x,s.karts[1].z=41.5,-77.25
    local t=s.race.elapsed
    events.emit(s.bus,"jump_landing",{driver_id=1,ramp_id="r1",quality="perfect"})
    check(#s.rewind.clips==1 and s.rewind.clips[1].kind=="jump","2: a perfect landing is a jump highlight")
    local c=s.rewind.clips[1]
    check(c.driver==1 and math.abs(c.time-t)<1e-9 and c.lap==1,"2: it names the driver, the moment of the event and a lap inside the race")
    ticks(s,5)
    local list=recorder.finish(s.rewind,s)
    local best,bestdt
    for _,f in ipairs(list[1].frames) do local dt=math.abs(f.t-t);if not bestdt or dt<bestdt then best,bestdt=f,dt end end
    check(bestdt<=1/20+1e-6,"2: the clip holds a frame at the moment of the event ("..bestdt..")")
    check(math.abs(best.k[1][1]-41.5)<1e-6 and math.abs(best.k[1][3]+77.25)<1e-6,"2: and the focus kart in that frame is where it was at the event")
    local g=session(3);warm(g)
    events.emit(g.bus,"jump_landing",{driver_id=1,ramp_id="r1",quality="good"})
    check(#g.rewind.clips==0,"2: a landing that is not perfect is no highlight")
    -- air time: the moment is the middle of the flight, never later than the landing
    local a=session(3);warm(a)
    events.emit(a.bus,"land",{driver_id=1,ramp_id="r1",airtime=2.0,impact_speed=3})
    check(#a.rewind.clips==1 and a.rewind.clips[1].kind=="airtime" and math.abs(a.rewind.clips[1].time-(a.race.elapsed-1.0))<1e-9,"2: an air time over 1.2 s is a highlight at the middle of the flight")
    local b=session(3);warm(b)
    events.emit(b.bus,"land",{driver_id=1,airtime=2.0,impact_speed=3});events.emit(b.bus,"land",{driver_id=1,ramp_id="r1",airtime=.8,impact_speed=3});events.emit(b.bus,"land",{driver_id=1,ramp_id="r1",airtime=2.0,impact_speed=9})
    check(#b.rewind.clips==0,"2: no ramp, a short flight or a hard landing is no highlight")
    -- pit
    local p=session(3);warm(p)
    p.karts[1].pit={fitted=true,duration=2.5,state="RACING"}
    events.emit(p.bus,"pit_release",{driver_id=1,bay=1})
    check(#p.rewind.clips==1 and p.rewind.clips[1].kind=="pit" and p.rewind.clips[1].driver==1 and not p.rewind.clips[1].provisional,"2: a fast stop (<= 3 s) is a pit highlight")
    local q=session(3);warm(q)
    q.karts[1].pit={fitted=true,duration=6,state="RACING"}
    events.emit(q.bus,"pit_release",{driver_id=1,bay=1})
    check(#q.rewind.clips==1 and q.rewind.clips[1].provisional==true,"2: an ordinary stop is provisional until it has gained places")
    ticks(q,6)
    check(#recorder.finish(q.rewind,q)==0,"2: and a provisional stop that gained nothing never reaches the list")
    local n=session(3);warm(n)
    n.karts[1].pit={fitted=false,duration=2.5,state="RACING"}
    events.emit(n.bus,"pit_release",{driver_id=1,bay=1})
    check(#n.rewind.clips==0,"2: a release without a fitted set (a drive-through) is no highlight")
end
-- ---- 3. one event is one highlight --------------------------------------------------------------------------------------------------------------------------
do
    local s=session(3);warm(s)
    events.emit(s.bus,"special_route_complete",{driver_id=2,route_id="a",reward="a"});events.emit(s.bus,"special_route_complete",{driver_id=2,route_id="a",reward="a"})
    check(#s.rewind.clips==1,"3: the same event twice in the same step is one highlight ("..#s.rewind.clips..")")
    ticks(s,1)
    events.emit(s.bus,"special_route_complete",{driver_id=2,route_id="a",reward="a"})
    check(#s.rewind.clips==1,"3: and again a second later (the cooldown and the overlapping window) still one highlight")
    events.emit(s.bus,"special_route_complete",{driver_id=3,route_id="a",reward="a"})
    check(#s.rewind.clips==1,"3: two drivers in one window share one scene (the stronger moment wins)")
    ticks(s,10)
    events.emit(s.bus,"special_route_complete",{driver_id=2,route_id="a",reward="a"})
    check(#s.rewind.clips==2,"3: ten seconds later it is a new moment and a second clip")
    ticks(s,10)
    events.emit(s.bus,"special_route_complete",{driver_id=2,route_id="a",reward="a"})
    check(#s.rewind.clips<=C.max_per_kind,"3: a third of one kind never exceeds the limit of "..C.max_per_kind.." per kind ("..#s.rewind.clips..")")
    -- a heavy contact: one clip also when both karts report the same contact
    local c=session(3);warm(c)
    events.emit(c.bus,"significant_collision",{driver_id=1,other_id=2,impact_speed=12});events.emit(c.bus,"significant_collision",{driver_id=2,other_id=1,impact_speed=12})
    check(#c.rewind.clips==1,"3: the two sides of one contact are one highlight ("..#c.rewind.clips..")")
    local d=session(3);warm(d)
    events.emit(d.bus,"significant_collision",{driver_id=1,other_id=2,impact_speed=5})
    check(#d.rewind.clips==0,"3: a light contact is none")
end
-- ---- 4. the end of a race, an abort and a new race mix nothing -----------------------------------------------------------------------------------------------
do
    local s=session(3);warm(s)
    events.emit(s.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    ticks(s,5)
    local list=recorder.finish(s.rewind,s)
    check(#list==1 and s.rewind.closed and s.rewind.count==0 and #s.rewind.ring==0,"4: the finish closes the recorder and empties the ring buffer")
    check(detect.emit(s,"collision",1,2)==nil and #s.rewind.clips==1,"4: after the finish no event is accepted")
    events.emit(s.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    check(#s.rewind.clips==1,"4: nor a bus event")
    local a=session(3);warm(a)
    events.emit(a.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    recorder.discard(a.rewind)
    check(#a.rewind.clips==0 and a.rewind.closed and a.rewind.count==0,"4: an abort (discard) drops every clip and closes the recorder")
    events.emit(a.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    check(#a.rewind.clips==0,"4: an event after the abort adds nothing")
    local r=session(3);warm(r);r.race.phase="finished"
    events.emit(r.bus,"special_route_complete",{driver_id=1,route_id="a",reward="a"})
    check(#r.rewind.clips==0,"4: an event after the chequered flag (phase finished) is ignored")
    local new=session(3)
    check(#new.rewind.clips==0 and not new.rewind.closed and next(new.rewind.cooldown)==nil and next(new.rewind.pitmarks)==nil,"4: a new race starts with an empty recorder (no old clips, cooldowns or pit marks)")
    local b=read("game/main/bootstrap.script");local body=b:match("local function restart%(self%)(.-)\nend\n") or ""
    check(body:find(".discard(previous.rewind)",1,true) and body:find("bridge.current=runtime.new(",1,true),"4: a restart discards the old recorder and builds a new session")
    local flow=read("game/app/rewind_flow.lua")
    check(flow:find("function M.leaving",1,true) and flow:match("function M%.leaving.-discard%(%)") ~= nil,"4: leaving the highlight pages discards the pending recorder")
end
-- ---- 4b. two moments that depend on what happens next --------------------------------------------------------------------------------------------------------
do
    -- a winning pass is only a winning pass for the driver who wins: the final list calls any other one an ordinary pass
    local s=session(3);warm(s)
    check(detect.emit(s,"winning_pass",1,2),"4b: a winning pass of the human is accepted")
    ticks(s,5);s.race.drivers[1].position=2
    local list=recorder.finish(s.rewind,s)
    check(#list==1 and list[1].kind=="pass" and list[1].score==C.scores.pass,"4b: and it is demoted to an ordinary pass when the driver does not win")
    local w=session(3);warm(w)
    detect.emit(w,"winning_pass",1,2);ticks(w,5);w.race.drivers[1].position=1
    check(recorder.finish(w.rewind,w)[1].kind=="winning_pass","4b: it stays a winning pass for the winner")
    -- a great save: the kart was thrown sideways at speed and is straight again
    local v=session(3);warm(v)
    v.karts[1].vx,v.karts[1].vz=20,0           -- travelling sideways: heading 90 degrees against yaw 0
    ticks(v,.6)
    v.karts[1].vx,v.karts[1].vz=0,20           -- straight again
    ticks(v,.6)
    check(#v.rewind.clips==1 and v.rewind.clips[1].kind=="save" and v.rewind.clips[1].driver==1,"4b: a kart that lost the car at speed and caught it is a save highlight")
    local u=session(3);warm(u);u.karts[1].vx,u.karts[1].vz=0,20;ticks(u,2)
    check(#u.rewind.clips==0,"4b: a kart that never lost the car is none")
end
-- ---- 5. nothing is stored without the player's own action ---------------------------------------------------------------------------------------------------
do
    local users={}
    for _,path in ipairs({"game/app/rewind_flow.lua","game/app/flow.lua","game/app/results_flow.lua","game/main/rewind.lua","game/main/runtime.lua","game/main/bootstrap.script","game/main/shell.lua"}) do
        local text=read(path)
        for line in text:gmatch("[^\n]+") do if line:find("storage.save",1,true) then users[#users+1]=path..": "..line:gsub("^%s+","") end end
    end
    check(#users==1 and users[1]:find("rewind_flow.lua",1,true),"5: storage.save has exactly one caller (rewind_flow.lua), found "..#users)
    local flow=read("game/app/rewind_flow.lua")
    check(flow:find('command=="rewind_save" and current=="REWIND_SAVE" then%s*local ok,err=storage.save')~=nil,"5: that call sits in the command rewind_save, which only counts on the SAVE HIGHLIGHTS page")
    for _,name in ipairs({"recorder","detect","strategy","tactics","snapshot","director","playback","audio"}) do
        local text=read("game/core/rewind/"..name..".lua")
        check(not text:find("io.open",1,true) and not text:find("os.remove",1,true) and not text:find("os.rename",1,true) and not text:find("rewind.storage",1,true),"5: game/core/rewind/"..name..".lua writes no file and does not use the storage module")
    end
end
-- ---- 6. the matrix: every kind a producer sends has a score and a label ----------------------------------------------------------------------------------------
do
    local emitted={}
    for _,name in ipairs({"detect","tactics","strategy"}) do
        for kind in read("game/core/rewind/"..name..".lua"):gmatch('emit%(s,"([%a_]+)"') do emitted[kind]=true end
    end
    for _,kind in ipairs({"pass","multi_pass","winning_pass","pileup","collision","tyre_pass"}) do emitted[kind]=true end
    local n=0
    for kind in pairs(emitted) do
        n=n+1
        check(C.scores[kind]~=nil and C.labels[kind]~=nil,"6: kind "..kind.." has a score and a label")
    end
    local count=0;for _ in pairs(C.scores) do count=count+1 end
    check(count==22 and n>=20,"6: 22 kinds in the score table; producers found: "..n)
    local labels=0;for _ in pairs(C.labels) do labels=labels+1 end
    check(labels==count,"6: as many labels as scores")
    for kind in pairs(C.scores) do check(emitted[kind],"6: the score of "..kind.." belongs to a producer") end
end
print("REWIND EVENTS PASS: "..checks.." assertions")
