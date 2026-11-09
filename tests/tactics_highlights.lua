-- Riff Rewind strategy highlights (game/core/rewind/tactics.lua): events + a few scalars decide the scene; nothing is recorded
-- beyond the existing bounded buffer; every new kind has a label and a score so the clip can be shown and, on request, saved.
local events=require "game.core.audio.events"
local tactics=require "game.core.rewind.tactics"
local C=require "game.core.rewind.config"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

local function session()
    local s={bus=events.new(),track={laps=9},pit_log={},rivalry={rows={}},
        race={phase="racing",elapsed=100,track={checkpoints={{},{},{},{}},laps=9},drivers={}},karts={}}
    for i=1,4 do
        s.race.drivers[i]={laps=2,progress=30-i,position=i,finished=false}
        s.karts[i]={tyres={condition=.5}}
        s.rivalry.rows[i]={}
    end
    local r={closed=false}
    s.got={}
    s.emit=function(_,kind,id,other) s.got[#s.got+1]={kind=kind,id=id,other=other} end
    tactics.bind(s,r,s.emit)
    return s,r
end
local function kinds(s) local k={};for _,e in ipairs(s.got) do k[#k+1]=e.kind end return table.concat(k,",") end

-- 1. undercut: the first stopper is ahead of a rival that was ahead of it before both stops
local s,r=session()
local a={id=1,lap=2,place=4,time=80,merged_at=95,place_merge=6}
local b={id=2,lap=2,place=3,time=100,merged_at=110,place_merge=5,expected_loss=2,compound_from="dry",compound_to="dry"}
s.pit_log={a,b}
s.race.drivers[1].progress,s.race.drivers[2].progress=31,30
events.emit(s.bus,"pit_stop_done",{driver_id=2,entry=b})
check(kinds(s)=="undercut" and s.got[1].id==1 and s.got[1].other==2,"the early stopper that now leads the rival it trailed is an undercut: "..kinds(s))
-- 2. the order did not change: nothing
s,r=session();a={id=1,lap=2,place=4,time=80,merged_at=95,place_merge=6};b={id=2,lap=2,place=3,time=100,merged_at=110,place_merge=5,expected_loss=2}
s.pit_log={a,b};s.race.drivers[1].progress,s.race.drivers[2].progress=29,30
events.emit(s.bus,"pit_stop_done",{driver_id=2,entry=b})
check(kinds(s)=="","no change of order, no highlight")
-- 3. overcut: the driver that stayed out is ahead of the one that was ahead and stopped first
s,r=session();a={id=1,lap=2,place=3,time=80,merged_at=95,place_merge=5};b={id=2,lap=2,place=4,time=100,merged_at=110,place_merge=4,expected_loss=0}
s.pit_log={a,b};s.race.drivers[1].progress,s.race.drivers[2].progress=29,30
events.emit(s.bus,"pit_stop_done",{driver_id=2,entry=b})
check(kinds(s)=="overcut" and s.got[1].id==2,"the later stopper that comes out ahead of the earlier one is an overcut: "..kinds(s))
-- 4. a stop that cost far more places than the estimate
s,r=session();b={id=2,lap=2,place=2,time=100,merged_at=110,place_merge=7,expected_loss=1}
s.pit_log={b};events.emit(s.bus,"pit_stop_done",{driver_id=2,entry=b})
check(kinds(s)=="bad_stop","five places lost where the estimate said one is a bad stop")
s,r=session();b={id=2,lap=2,place=2,time=100,merged_at=110,place_merge=4,expected_loss=2}
s.pit_log={b};events.emit(s.bus,"pit_stop_done",{driver_id=2,entry=b})
check(kinds(s)=="","a stop that cost what was expected is not a story")
-- 5. the weather call needs time: only a gain 30 s later counts
s,r=session();b={id=3,lap=2,place=3,time=100,merged_at=110,place_merge=6,expected_loss=3,compound_from="dry",compound_to="wet"}
s.pit_log={b};events.emit(s.bus,"pit_stop_done",{driver_id=3,entry=b})
check(kinds(s)=="" and #r.tactics==1,"the outcome of a weather call is not known at the rejoin")
s.race.elapsed=s.race.elapsed+31;s.race.drivers[3].position=4
tactics.step(s,r,s.emit)
check(kinds(s)=="gamble" and #r.tactics==0,"RAIN on a road that turned that way and two places gained is a gamble that paid")
s,r=session();s.pit_log={b};events.emit(s.bus,"pit_stop_done",{driver_id=3,entry=b})
s.race.elapsed=s.race.elapsed+31;s.race.drivers[3].position=6;tactics.step(s,r,s.emit)
check(kinds(s)=="","no gain, no highlight")
-- 6. serious damage that cost places
s,r=session()
events.emit(s.bus,"tyre_damage",{driver_id=2,serious=true,total=.5})
s.race.elapsed=s.race.elapsed+26;s.race.drivers[2].position=5;tactics.step(s,r,s.emit)
check(kinds(s)=="damage_loss","serious damage and three places lost within 25 s")
s,r=session();events.emit(s.bus,"tyre_damage",{driver_id=2,serious=false,total=.2})
check(r.tactics==nil or #r.tactics==0,"minor damage creates no pending highlight")
-- 7. the final-lap pass on fresher rubber
s,r=session();s.pit_log={{id=1}};s.race.drivers[1].laps=8
s.karts[1].tyres.condition=.9;s.karts[2].tyres.condition=.4
tactics.pass(s,1,2,s.emit)
check(kinds(s)=="tyre_pass","a last-lap pass on 50 % fresher rubber")
s,r=session();s.pit_log={{id=1}};s.race.drivers[1].laps=4;s.karts[1].tyres.condition=.9;s.karts[2].tyres.condition=.4
tactics.pass(s,1,2,s.emit)
check(kinds(s)=="","a mid-race pass is not a tyre story")
s,r=session();s.race.drivers[1].laps=8;s.karts[1].tyres.condition=.9;s.karts[2].tyres.condition=.4
tactics.pass(s,1,2,s.emit)
check(kinds(s)=="","without any stop in the race there is no strategy to credit")
-- 8. rivals who chose differently
s,r=session();s.rivalry.rows[2][3]={v=40}
b={id=2,lap=2,place=3,time=100,merged_at=110,place_merge=5,expected_loss=2}
s.pit_log={b};s.race.drivers[2].progress,s.race.drivers[3].progress=30,28.5
events.emit(s.bus,"pit_stop_done",{driver_id=2,entry=b})
check(#r.tactics>=1,"a stop next to a rival opens a comparison")
s.race.elapsed=s.race.elapsed+26;s.race.drivers[2].progress,s.race.drivers[3].progress=28,30      -- the stopper now trails the rival who stayed out
tactics.step(s,r,s.emit)
check(kinds(s)=="rival_split","the rival who stayed out is now ahead: a rival split")
-- 9. nothing outside racing, nothing after the replay closed
s,r=session();s.race.phase="finished"
events.emit(s.bus,"tyre_damage",{driver_id=2,serious=true})
check(r.tactics==nil,"events after the flag are ignored")
-- 10. every kind can be labelled, scored and therefore shown (and saved only on request)
for _,kind in ipairs({"undercut","overcut","gamble","bad_stop","damage_loss","tyre_pass","rival_split"}) do
    check(C.labels[kind] and C.scores[kind] and C.scores[kind]>=C.minimum,"kind "..kind.." has a label and a score above the minimum")
end
for _,kind in ipairs({"undercut","overcut","gamble","bad_stop","damage_loss","tyre_pass","rival_split"}) do
    check(#C.labels[kind]<=19,"label of "..kind.." fits the replay card like the existing ones ("..#C.labels[kind]..")")
end
check(C.max_clips<=6 and C.budget<=16*1024*1024,"the replay stays bounded: few clips, a hard memory budget, no whole-race replay")
print(string.format("TACTICS HIGHLIGHTS PASS: %d assertions",count))
