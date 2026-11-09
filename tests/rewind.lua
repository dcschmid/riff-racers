math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local recorder=require "game.core.rewind.recorder"
local detect=require "game.core.rewind.detect"
local snap=require "game.core.rewind.snapshot"
local playback=require "game.core.rewind.playback"
local storage=require "game.core.rewind.storage"
local events=require "game.core.audio.events"
local C=require "game.core.rewind.config"
local checks=0
local function check(v,msg) checks=checks+1;assert(v,msg) end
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
local normal=session(2);warm(normal);normal.race.drivers[1].progress=0;ticks(normal,.8)
check(#normal.rewind.clips==1 and normal.rewind.clips[1].kind=="pass","one ordinary stable overtake")
local last=session(2);warm(last)
last.race.drivers[1].finished=true;last.race.drivers[1].finish_time=last.race.elapsed+.01;last.race.drivers[1].progress=0;last.race.drivers[1].position=1
step(last,1/60)
check(last.rewind.clips[1].kind=="winning_pass","verified last-metre pass is not lost to the stability delay")
local spin=session(2);warm(spin);spin.karts[1].yaw=1.5;ticks(spin,.5);spin.karts[1].yaw=0;ticks(spin,.4)
check(spin.rewind.clips[1].kind=="save","loss of control followed by stable save")
local drift=session(2);warm(drift);drift.karts[1].yaw=.5;drift.karts[1].drifting=true;ticks(drift,2.4)
check(#drift.rewind.clips==0,"ordinary short drift filtered")
ticks(drift,.3);check(drift.rewind.clips[1].kind=="drift","long controlled fast drift")
ticks(drift,16);check(#drift.rewind.clips==1,"one continuous drift is never repeated")
local air=session(2);warm(air);events.emit(air.bus,"land",{driver_id=1,ramp_id="test",airtime=1.6,impact_speed=4})
check(air.rewind.clips[1].kind=="airtime" and air.rewind.clips[1].time<air.race.elapsed,"long jump peak comes from actual airtime")
local pile=session(3);warm(pile)
events.emit(pile.bus,"significant_collision",{driver_id=1,other_id=2,impact_speed=9})
events.emit(pile.bus,"significant_collision",{driver_id=1,other_id=3,impact_speed=8})
check(pile.rewind.clips[1].kind=="pileup","distinct close contacts become multi-kart contact")
local pit=session(2);warm(pit);pit.karts[1].pit={state="PIT_ENTRY"};pit.race.drivers[1].position=2;pit.race.drivers[2].position=1;step(pit,1/60)
pit.karts[1].pit={state="PIT_RELEASE",duration=3.8,fitted=true};events.emit(pit.bus,"pit_release",{driver_id=1})
check(pit.rewind.clips[1].provisional,"ordinary pit stop waits for real strategy evidence")
pit.karts[2].pit={state="PIT_ENTRY"};step(pit,1/60)
pit.karts[2].pit={state="PIT_RELEASE",duration=3.8,fitted=true};events.emit(pit.bus,"pit_release",{driver_id=2})
pit.karts[1].pit={state="RACING"};pit.karts[2].pit={state="RACING"};pit.race.drivers[1].position=1;pit.race.drivers[2].position=2
ticks(pit,1.2)
check(not pit.rewind.clips[1].provisional and pit.rewind.clips[1].strategy=="undercut","later opponent stop and stable real position gain confirm undercut")
local s=session();warm(s)
check(s.rewind.count==s.rewind.capacity,"ring fixed capacity")
local bound=s.rewind.bytes
for _=1,11 do ticks(s,50);check(s.rewind.bytes==bound,"long race memory stays flat") end
s.race.drivers[1].progress=0;ticks(s,.8)
check(#s.rewind.clips==1 and s.rewind.clips[1].kind=="multi_pass","multiple stable passes merged")
local c=s.rewind.clips[1];ticks(s,4.2)
check(c.frames[1].t<=c.time-2.9,"three seconds preroll")
check(c.frames[#c.frames].t>=c.time+3.9,"four seconds postroll")
local overlap=session(2);warm(overlap);detect.emit(overlap,"pass",1,2);ticks(overlap,3.8)
detect.emit(overlap,"photo",1,2);local merged=overlap.rewind.clips[1];ticks(overlap,4.2)
check(#overlap.rewind.clips==1 and merged.kind=="photo","stronger overlapping moment wins")
check(merged.frames[1].t>=merged.time-3.01 and merged.frames[#merged.frames].t>=merged.time+3.9,"merged clip recenters its pre/post capture")
local tail=session(2);warm(tail);detect.emit(tail,"pass",1,2);ticks(tail,5)
detect.emit(tail,"photo",1,2);local recent=tail.rewind.clips[1];ticks(tail,4.2)
check(#tail.rewind.clips==1 and recent.kind=="photo","overlapping pre/post intervals never repeat footage")
for i=2,#recent.frames do check(recent.frames[i].t-recent.frames[i-1].t<.051,"ring fills the gap after an older candidate stopped capturing") end
local f=session();warm(f)
for _=1,20 do f.race.drivers[1].progress=0;ticks(f,.1);f.race.drivers[1].progress=-20;ticks(f,.1) end
check(#f.rewind.clips==0,"position flicker rejected")
f.karts[1].pit={state="PIT_ENTRY"};f.race.drivers[1].progress=0;ticks(f,1)
check(#f.rewind.clips==0,"pit position changes rejected")
local function finish(gap)
    local x=session();warm(x)
    x.race.drivers[1].finished=true;x.race.drivers[1].finish_time=x.race.elapsed
    x.race.drivers[2].finished=true;x.race.drivers[2].finish_time=x.race.elapsed+gap
    step(x,1/60);return x
end
local photo=finish(.049)
check(photo.rewind.clips[1].kind=="photo","photo uses actual finish times")
check((not finish(.05).rewind.clips[1] or finish(.05).rewind.clips[1].kind~="photo"),"strict photo threshold")
check(#finish(2).rewind.clips==0,"ordinary finish never called photo")
local r=session();warm(r)
r.rivalry={rows={}};for i=1,12 do r.rivalry.rows[i]={} end
r.rivalry.rows[1][2]={v=60}
events.emit(r.bus,"rivalry_resolved",{holder=1,target=2})
check(r.rewind.clips[1].kind=="rivalry","existing rivalry event")
local coast=session(2);warm(coast);coast.race.drivers[1].finished=true
-- No post-flag coasting event may be promoted into an invented racing duel or landing.
events.emit(coast.bus,"jump_landing",{driver_id=1,quality="perfect"})
events.emit(coast.bus,"rivalry_resolved",{holder=1,target=2})
check(#coast.rewind.clips==0,"post-finish coasting is not racing footage")
local n=session();warm(n)
events.emit(n.bus,"significant_collision",{driver_id=1,impact_speed=1})
check(#n.rewind.clips==0,"ordinary contact filtered")
events.emit(n.bus,"jump_landing",{driver_id=1,quality="perfect"});ticks(n,4.2)
local clips=recorder.finish(n.rewind)
check(#clips==1,"final selection")
local original=n.karts[1].x;local elapsed=n.race.elapsed
local p=playback.new(n,clips)
for _=1,120 do playback.step(p,1/60) end
check(p.scene.karts[1].x==original,"replay transform matches recording")
check(n.karts[1].x==original and n.race.elapsed==elapsed,"playback leaves original simulation untouched")
check(p.scene.bus~=n.bus and p.scene.race~=n.race,"isolated event bus and race")
local a=snap.capture(n);n.karts[1].x=original+2;n.karts[1].yaw=2*math.pi-.1
n.race.elapsed=n.race.elapsed+.05;local b=snap.capture(n)
check(snap.apply(a,b,.5,p.scene),"interpolation valid")
check(math.abs(p.scene.karts[1].x-original-1)<1e-6,"linear translation")
check(math.abs(p.scene.karts[1].yaw+.05)<1e-6,"short yaw arc")
check(not snap.apply(nil,b,.5,p.scene),"missing snapshot safe fallback")
recorder.discard(n.rewind);check(n.rewind.bytes==0 and #n.rewind.clips==0,"discard frees buffers")
local variety=session(2);warm(variety)
for i=1,4 do recorder.event(variety.rewind,{kind="pass",driver=1,score=60,time=variety.race.elapsed,lap=1});ticks(variety,8) end
local passes=0;for _,c in ipairs(variety.rewind.clips) do if c.kind=="pass" then passes=passes+1 end end
check(passes==2,"candidate retention preserves variety before final editing")
local disabled=recorder.new(setmetatable({budget=1},{__index=C}))
check(disabled.closed and #recorder.finish(disabled)==0,"unusable memory budget disables capture safely")
local small=recorder.new(setmetatable({budget=8*C.frame_bytes},{__index=C}))
check(small.capacity==8,"smaller profiles also bound the history ring")
local limited=session();limited.rewind.config=setmetatable({budget=600000},{__index=C})
warm(limited);detect.emit(limited,"jump",1);ticks(limited,5)
check(limited.rewind.bytes<=limited.rewind.config.budget,"budget evicts clips")
local heap=session();warm(heap);collectgarbage("collect");local start=collectgarbage("count")
local begin=os.clock()
for i=1,600*60 do
    step(heap,1/60)
    if i%600==0 then detect.emit(heap,({"jump","shortcut","collision","rivalry","drift","pass"})[i/600%6+1],1) end
end
collectgarbage("collect")
local memory=collectgarbage("count")-start
check(#heap.rewind.clips<=6 and heap.rewind.bytes<=C.budget,"ten-minute sample has bounded clips and memory")
print(string.format("REWIND_PERF seconds=600 cpu_ms=%.3f retained_KiB=%.2f accounted_peak_KiB=%.2f",(os.clock()-begin)*1000,memory,heap.rewind.peak/1024))
check(memory<16384,"retained Lua heap below 16 MiB")
check(not storage.valid({version=999}),"incompatible save safely rejected")
print("Rewind: "..checks.." assertions passed")
