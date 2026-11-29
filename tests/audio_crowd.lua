-- S4-27: the crowd answers the race with a voice (game/core/audio/crowd.lua, the profile key `crowd_events` of the five worlds, the loop lift `crowd_reaction` of ambience.lua). The REAL voice service, the REAL
-- crowd module, the REAL ambience module, the REAL swell of Sprint 3 (game/core/environment/cheer.lua) and its REAL group reactions (game/core/environment/crowd.lua), and the REAL profiles run on stand-ins for the
-- Defold natives.
--   python3 tools/validation/run_lua.py tests/audio_crowd.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local next_id=100
local plays={}
sound={set_group_gain=function() end,pause=function() end,stop=function() end,set_gain=function() end,set_pan=function() end,
    play=function(url,props) next_id=next_id+1;plays[#plays+1]={url=url,gain=props and props.gain,id=next_id};return next_id end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local audio=require "game.core.audio.service"
local voices=audio.voices
local registry=require "game.content.audio.sounds"
local ambience=require "game.core.audio.ambience"
local crowd=require "game.core.audio.crowd"
local cheer=require "game.core.environment.cheer"
local s3crowd=require "game.core.environment.crowd"
local comfort=require "game.core.environment.comfort"
local data=require "game.content.foundation.vfx"
comfort.override({flashing=false,motion=false,brightness=false})

local WORLDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local function profile(name) return require("game.content.audio.worlds."..name) end
audio.attach("race","main:/main#")
local function attach(name) audio.attach(profile(name).bank,"main:/main#") end

local seed=731
local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
-- a session of a world: its own profile, its zones (the profile's, `pit` last), twelve drivers, the humans asked for
local function make(name,humans,over)
    local w=profile(name)
    local zones={};for z in pairs(w.zones) do if z~="pit" then zones[#zones+1]=z end end
    table.sort(zones);zones[#zones+1]="pit"
    local art={};for i,id in ipairs(zones) do art[i]={id=id} end
    local s={mode=#(humans or {1})>1 and "coop" or "solo",karts={},zone={#zones},clock={time=0},world={audio=w},
        track={id=name,laps=3,points={{x=0,z=0}},landmarks={},art_zones=art,timed_hazards={}},
        race={phase="ready",paused=false,elapsed=0,drivers={},go_serial=nil},humans={}}
    for i=1,12 do s.race.drivers[i]={laps=0,finished=false,position=i};s.karts[i]={x=(i-1)*8,y=.28,z=0,yaw=0,vx=0,vz=0,grounded=true} end
    for _,id in ipairs(humans or {1}) do s.humans[#s.humans+1]={entrant_id=id} end
    for k,v in pairs(over or {}) do s[k]=v end
    return s
end
local function swells()
    local list={}
    for _,p in ipairs(plays) do if p.url:find("a_crowd_",1,true) then list[#list+1]=p end end
    return list
end
local function swell_sound(p) return p.url:match("a_(crowd_[%a_]+_swell)_%d+_%d+") end
local function clear() plays={} end
local function release() for _,h in pairs(voices.active) do audio.stop_loop(h) end end
local function advance(state,s,seconds,extra)
    local dt=1/60
    for _=1,math.floor(seconds/dt+.5) do
        s.race.elapsed=s.race.elapsed+(s.race.phase=="racing" and dt or 0)
        if extra then extra(dt) end
        crowd.step(state,s,dt)
        audio.update(dt)
    end
end
local function start(s) s.race.phase="racing";s.race.go_serial=1 end

-- 1. the three edges, once each, with the registered one-shot of each, at the profile's gain ---------------------------------------------------------------------------------------------------------------
for _,name in ipairs(WORLDS) do
    attach(name)
    local s=make(name)
    local state=crowd.new(s);check(state~=nil,name..": a profile with `crowd_events` makes the module")
    advance(state,s,2)
    check(#swells()==0,name..": nothing before the start")
    start(s);advance(state,s,.1)
    local list=swells()
    check(#list==1 and swell_sound(list[1])=="crowd_start_swell",name..": the start plays the start swell, once")
    close(list[1].gain,registry.crowd_start_swell.gain*profile(name).crowd_events.go.gain,1e-9,name..": at the registry gain times the profile's")
    advance(state,s,30)
    s.race.drivers[1].laps=2;advance(state,s,.1)
    list=swells()
    check(#list==2 and swell_sound(list[2])=="crowd_last_lap_swell",name..": the last lap plays its swell")
    close(list[2].gain,registry.crowd_last_lap_swell.gain*profile(name).crowd_events.final_lap.gain,1e-9,name..": ... at the profile's gain")
    advance(state,s,30)
    s.race.drivers[1].finished=true;advance(state,s,.1)
    list=swells()
    check(#list==3 and swell_sound(list[3])=="crowd_finish_swell",name..": the flag plays the finish swell")
    close(list[3].gain,registry.crowd_finish_swell.gain*profile(name).crowd_events.finish.gain,1e-9,name..": ... at the profile's gain")
    advance(state,s,60)
    check(#swells()==3,name..": and nothing more, the state stays as it is")
    check(state.counts.go==1 and state.counts.final_lap==1 and state.counts.finish==1 and state.counts.played==3 and state.counts.held==0 and state.counts.merged==0,name..": the counts say the same")
    clear();release();audio.detach(profile(name).bank)
end

-- 2. the five worlds do not answer alike -----------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local seen={}
    for _,name in ipairs(WORLDS) do
        local e=profile(name).crowd_events
        local key=string.format("%.2f/%.2f/%.2f",e.go.gain,e.final_lap.gain,e.finish.gain)
        check(not seen[key],name..": its own numbers ("..key..")");seen[key]=true
        for kind,spec in pairs(e) do check(spec.gain>0 and spec.gain<=1 and crowd.KINDS[kind]~=nil,name..": "..kind.." is a known event with a gain in (0, 1]") end
    end
    local with,without={}, {}
    for _,name in ipairs(WORLDS) do if profile(name).crowd_reaction then with[#with+1]=name else without[#without+1]=name end end
    check(#with==3 and #without==2,"three worlds lift their crowd loop with the swell, two do not (their crowd is under the rest of the zone)")
    local lifts={};for _,name in ipairs(with) do local r=profile(name).crowd_reaction;lifts[string.format("%s/%.2f/%.2f",r.sound,r.gain,r.max)]=true end
    local n=0;for _ in pairs(lifts) do n=n+1 end
    check(n==3,"... and each with a number of its own")
end

-- 3. the edges are Sprint 3's own: a random race read by the real swell and the real group reactions and by this module gives the same edges frame by frame -----------------------------------------------------
do
    local frames,edges=0,{go=0,final_lap=0,finish=0}
    for round=1,12 do
        local name=WORLDS[(round-1)%#WORLDS+1]
        attach(name)
        local humans=round%3==0 and {1,2} or {1}
        local s=make(name,humans)
        local swell=cheer.new()
        local group=s3crowd.new({})
        local state=crowd.new(s)
        local seen={go=nil,final={},finished={}}
        local t=0
        for frame=1,60*240 do
            local dt=1/60;t=t+dt
            -- the script: countdown, go, laps at random times, flags, pauses; no playback (the group reactions reset on one, the swell and this module just do not read)
            if s.race.phase=="ready" and t>1 then s.race.phase="countdown" end
            if s.race.phase=="countdown" and t>4 then start(s) end
            if s.race.phase=="racing" then
                for _,h in ipairs(s.humans) do
                    local d=s.race.drivers[h.entrant_id]
                    if not d.finished and random()<1/1500 then d.laps=d.laps+1;if d.laps>=3 then d.finished=true end end
                end
                if random()<1/2400 then s.race.paused=not s.race.paused end
                if s.race.paused and random()<1/60 then s.race.paused=false end
            end
            if not s.race.paused then s.race.elapsed=s.race.elapsed+(s.race.phase=="racing" and dt or 0) end
            cheer.step(swell,s,dt)
            if not s.race.paused then s3crowd.step(group,s,dt,t) end            -- life.lua calls it only while the race runs
            crowd.step(state,s,dt)
            -- the state of the three modules is compared every frame
            check((swell.go==state.go),name..": the start is seen in the same frame as the swell sees it")
            check(group.go==state.go,name..": ... and as the group reactions see it")
            for _,h in ipairs(s.humans) do
                local id=h.entrant_id
                check((swell.final[id] and true or false)==(state.final[id] and true or false),name..": the last lap of "..id.." is seen in the same frame as the swell sees it")
                check((swell.finished[id] and true or false)==(state.finished[id] and true or false),name..": the flag of "..id.." is seen in the same frame as the swell sees it")
                check((group.final[id] and true or false)==(state.final[id] and true or false) and (group.finished[id] and true or false)==(state.finished[id] and true or false),name..": ... and as the group reactions see them")
            end
            frames=frames+1
            audio.update(dt)
        end
        edges.go=edges.go+state.counts.go;edges.final_lap=edges.final_lap+state.counts.final_lap;edges.finish=edges.finish+state.counts.finish
        check(state.counts.go==1,name..": one start in a race ("..state.counts.go..")")
        check(state.counts.go+state.counts.final_lap+state.counts.finish==state.counts.played+state.counts.held+state.counts.merged+state.counts.far+state.counts.refused+state.counts.silent,name..": every edge has one outcome")
        clear();release();audio.detach(profile(name).bank)
    end
    check(frames==12*60*240 and edges.final_lap>0 and edges.finish>0,"the random races reached the last lap and the flag ("..edges.final_lap.."/"..edges.finish..")")
end

-- 4. the rules: one voice, no duplicate, the distance, the priority, the cooldown ------------------------------------------------------------------------------------------------------------------------------
do
    attach("iron_chorus")
    local iron=profile("iron_chorus")
    -- a stuck flag for a minute is one event; a restart is a new session and starts afresh
    local s=make("iron_chorus");local state=crowd.new(s)
    start(s);advance(state,s,60)
    check(#swells()==1 and state.counts.go==1,"a start state that stays for a minute is one start")
    -- an event that happened before the module existed is not its to answer
    local late=make("iron_chorus");start(late);late.race.drivers[1].finished=true;late.race.drivers[1].laps=3
    local ls=crowd.new(late);clear();advance(ls,late,5)
    check(#swells()==0 and ls.counts.go==0 and ls.counts.finish==0,"a session built after the start and the flag answers neither")
    -- no profile, no event, no sound
    local bare=make("iron_chorus",nil,{world={audio={}}})
    check(crowd.new(bare)==nil,"a world without `crowd_events` has no module")
    local part=make("iron_chorus",nil,{world={audio={crowd_events={finish={gain=.5}}}}})
    local ps=crowd.new(part);clear();start(part);advance(ps,part,.2)
    check(#swells()==0 and ps.counts.silent==1 and ps.counts.go==1,"an event the profile does not name is counted and silent")
    part.race.drivers[1].finished=true;advance(ps,part,.2)
    check(#swells()==1 and swell_sound(swells()[1])=="crowd_finish_swell","... and one it names plays")
    clear();release()
    -- a paused race and a Riff Rewind playback have no events
    local p=make("iron_chorus");local ps2=crowd.new(p)
    p.race.paused=true;start(p);advance(ps2,p,2)
    check(#swells()==0 and ps2.counts.go==0,"nothing happens in a paused race")
    p.race.paused=false;advance(ps2,p,.1)
    check(#swells()==1,"... and the start is answered when the race goes on")
    clear();release()
    local pb=make("iron_chorus",nil,{rewind_playback=true});local pbs=crowd.new(pb);start(pb);pb.race.drivers[1].finished=true;advance(pbs,pb,2)
    check(#swells()==0 and pbs.counts.go==0,"a Riff Rewind playback has no events")
    -- the second human of a co-op race: the same cheer is not twice (cooldown), a far one is not heard (distance), a near one is quieter than the listener's own
    local co=make("iron_chorus",{1,2});local cs=crowd.new(co)
    start(co);advance(cs,co,.1);clear()
    co.race.drivers[1].finished=true;advance(cs,co,.1)
    check(#swells()==1,"the first flag plays")
    advance(cs,co,5);co.race.drivers[2].finished=true;advance(cs,co,.1)
    check(#swells()==1 and cs.counts.merged==1,"the second flag five seconds later is the same cheer (merged)")
    clear();release()
    local near=make("iron_chorus",{1,2});near.karts[2].x=near.karts[1].x+160;near.karts[2].z=near.karts[1].z
    local ns=crowd.new(near);start(near);advance(ns,near,.1);clear()
    near.race.drivers[2].finished=true;advance(ns,near,.1)
    local expect=registry.crowd_finish_swell.gain*iron.crowd_events.finish.gain*crowd.falloff(160)
    check(#swells()==1,"a flag 160 m from the listener is heard")
    close(swells()[1].gain,expect,1e-9,"... at the distance's share of the level")
    check(swells()[1].gain<registry.crowd_finish_swell.gain*iron.crowd_events.finish.gain and crowd.falloff(160)>crowd.FLOOR,"... which is less than the listener's own and more than the floor")
    clear();release()
    local far=make("iron_chorus",{1,2});far.karts[2].x=far.karts[1].x+400
    local fs=crowd.new(far);start(far);advance(fs,far,.1);clear()
    far.race.drivers[2].finished=true;advance(fs,far,.1)
    check(#swells()==0 and fs.counts.far==1,"a flag 400 m from the listener is not heard (the range of Sprint 3's crowd is 280 m)")
    clear();release()
    close(crowd.falloff(0),1,1e-12,"falloff at the listener");close(crowd.falloff(crowd.NEAR),1,1e-12,"falloff at NEAR");close(crowd.falloff(crowd.RANGE),crowd.FLOOR,1e-12,"falloff at RANGE")
    check(crowd.falloff(100)>crowd.falloff(200),"falloff falls with the distance")
    -- the priority: a lower or equal event never goes on top of a playing swell, a higher one does; never more than CAP at once
    local pr=make("iron_chorus",{1,2});local prs=crowd.new(pr)
    start(pr);advance(prs,pr,.1);clear()
    pr.race.drivers[1].laps=2;advance(prs,pr,.1)
    check(#swells()==1 and swell_sound(swells()[1])=="crowd_last_lap_swell","the last lap plays")
    pr.race.drivers[2].laps=2;advance(prs,pr,.1)
    check(#swells()==1,"the second human's last lap, while the first swell plays, is not a second one")
    pr.race.drivers[1].finished=true;advance(prs,pr,.1)
    check(#swells()==2 and swell_sound(swells()[2])=="crowd_finish_swell","the flag (priority 4) goes on top of the last lap (priority 1)")
    check(crowd.voice_count()<=crowd.CAP,"... and that is the most there is ("..crowd.voice_count()..")")
    advance(prs,pr,.1)
    local c=prs.counts
    check(c.peak<=crowd.CAP,"the peak of the swells stays at the cap")
    clear();release()
    -- the cap and the equal priority, driven directly (in a race the three events never meet like this: the start comes first and alone, a last lap and a flag are a lap apart; a co-op race is the only place
    -- where two of them can overlap): a last lap plays, the start (a higher priority) goes on top, and the flag finds the cap reached and is held; an event of the SAME priority is dropped
    local dr=make("iron_chorus");local drs=crowd.new(dr);clear();audio.update(1)         -- (a sound's own cooldown of half a second is over)
    check(crowd.fire(drs,dr,"final_lap",1)=="played","the last lap plays")
    check(crowd.fire(drs,dr,"go",1)=="played","a start (priority 2) goes on top of a last lap (priority 1)")
    check(crowd.fire(drs,dr,"finish",1)=="held","the flag (priority 4) finds CAP swells playing and is held")
    check(crowd.voice_count()==crowd.CAP and drs.counts.peak==crowd.CAP,"the swells are at the cap, not over it")
    clear();release()
    local eq=make("iron_chorus");local eqs=crowd.new(eq);audio.update(1)
    local was=crowd.KINDS.go.priority;crowd.KINDS.go.priority=crowd.KINDS.final_lap.priority
    check(crowd.fire(eqs,eq,"final_lap",1)=="played" and crowd.fire(eqs,eq,"go",1)=="held","an event of the same priority is not put on top of a playing swell")
    crowd.KINDS.go.priority=was
    clear();release()
    audio.detach("iron_chorus")
end

-- 5. an event simulation with many passes: the swell reacts, the voices do not grow --------------------------------------------------------------------------------------------------------------------------
-- A 600 s race of twelve karts; the human's rank improves at a pace of the script (a pass every `every` seconds, each one a rank gained and held, the passed kart at 12 m, not in the pit) and is lost again so the
-- next pass has something to take. The REAL swell (cheer.lua with passes.lua) reads the ranks, the REAL ambience lifts the crowd loop with it, this module reads the three edges. What is measured: the passes the
-- script made, the passes the swell took (its own cooldown is 6 s), the one-shots (the three edges only), the crowd voices and all voices at every frame.
local function simulate(name,every,seconds,humans,zone_walk)
    attach(name)
    local s=make(name,humans)
    local w=profile(name)
    local swell=cheer.new()
    local amb=ambience.new(s)
    local state=crowd.new(s)
    local trace={crowd_peak=0,voices_peak=0,total_peak=0,passes=0,kicks=0,lift_max=0,lift_over=false,starts=0,t=0}
    local zones={};for i,z in ipairs(s.track.art_zones) do zones[i]=z.id end
    local function human(id) return s.race.drivers[id] end
    -- the places: each human stands at the back of its own group of the field (human 1 twelfth, human 2 eighth), the karts in front of it are `ahead`; a pass swaps the human with the kart one place ahead, 0.7 s later
    -- the places swap back (the rank is lost) so that the next pass has a kart to take
    local lows={[1]=12,[2]=8}
    local taken={};for _,h in ipairs(s.humans) do taken[lows[h.entrant_id]]=h.entrant_id end
    local free={};for rank=1,12 do if not taken[rank] then free[#free+1]=rank end end
    local others={};for id=1,12 do local is_human=false;for _,h in ipairs(s.humans) do if h.entrant_id==id then is_human=true end end;if not is_human then others[#others+1]=id end end
    for _,h in ipairs(s.humans) do human(h.entrant_id).position=lows[h.entrant_id] end
    for i,id in ipairs(others) do human(id).position=free[i] end
    local function ahead_of(id) for j,dj in ipairs(s.race.drivers) do if dj.position==lows[id]-1 then return j end end end
    local function pass_script(id,t)
        local d=human(id);local j=ahead_of(id)
        if not d.passing and j then
            d.passing=true;d.pass_start=t;d.pass_with=j
            d.position,human(j).position=lows[id]-1,lows[id]
            s.karts[j].x,s.karts[j].z=s.karts[id].x+12,s.karts[id].z
            trace.passes=trace.passes+1
        end
    end
    local last_pass=-1e9
    local frame=0
    local dt=1/60
    local t=0
    while t<seconds do
        t=t+dt;frame=frame+1
        if s.race.phase=="ready" and t>=1 then s.race.phase="countdown" end
        if s.race.phase=="countdown" and t>=4 then start(s) end
        if s.race.phase=="racing" then
            s.race.elapsed=s.race.elapsed+dt
            if s.race.elapsed>10 then
                for _,h in ipairs(s.humans) do
                    local id=h.entrant_id
                    local d=human(id)
                    if d.passing and t-d.pass_start>=.7 then d.passing=false;d.position,human(d.pass_with).position=lows[id],lows[id]-1 end
                    if not d.passing and (t*1000)%(every*1000)<dt*1000 then pass_script(id,t) end
                end
            end
            -- laps and the flag at the end: the last lap at 60 % of the time, the flag at 95 %
            for _,h in ipairs(s.humans) do
                local d=human(h.entrant_id)
                if t>seconds*.6 and d.laps<2 then d.laps=2 end
                if t>seconds*.95 and not d.finished then d.finished=true;d.laps=3 end
            end
        end
        if zone_walk and frame%(60*20)==0 then s.zone[1]=(s.zone[1] % #zones)+1 end
        local before=swell.last_pass
        cheer.step(swell,s,dt)
        if swell.last_pass~=before and swell.last_pass>last_pass then last_pass=swell.last_pass;trace.kicks=trace.kicks+1 end
        ambience.step(amb,s,dt)
        crowd.step(state,s,dt)
        audio.update(dt)
        local c=crowd.voice_count()
        if c>trace.crowd_peak then trace.crowd_peak=c end
        if voices.count()>trace.total_peak then trace.total_peak=voices.count() end
        local r=w.crowd_reaction
        if r and amb.target[r.sound] and amb.target[r.sound]>r.max+1e-9 then trace.lift_over=true end
        if r and amb.target[r.sound] then local rest=0;for _,zone in ipairs({s.track.art_zones[s.zone[1]].id}) do rest=(w.zones[zone] or {})[r.sound] or 0 end;if rest>0 then trace.lift_max=math.max(trace.lift_max,amb.target[r.sound]/rest) end end
    end
    trace.state=state;trace.swell=swell
    trace.audit=voices.audit()
    for _,layer in pairs(amb.layers) do audio.stop_loop(layer.handle) end
    for _,list in pairs(amb.emitter_slots or {}) do for _,slot in ipairs(list) do audio.stop_loop(slot.handle) end end
    clear();release();audio.detach(w.bank)
    return trace
end
do
    for _,name in ipairs({"iron_chorus","razorline_riot","frostfire_run"}) do
        local few=simulate(name,30,600,{1},false)
        local many=simulate(name,3,600,{1},false)
        print(string.format("CROWD_SIM %s passes=%d/%d swell_kicks=%d/%d one_shots=%d swells_at_once=%d crowd_voices_peak=%d/%d all_voices_peak=%d/%d lift_max=%.3f",name,many.passes,few.passes,many.kicks,few.kicks,many.state.counts.played,many.state.counts.peak,many.crowd_peak,few.crowd_peak,many.total_peak,few.total_peak,many.lift_max))
        check(many.passes>=150 and few.passes<=25,name..": the script makes many passes and few ("..many.passes.." / "..few.passes..")")
        check(many.kicks>=30 and many.kicks<=100,name..": the swell takes the passes at its own pace, at most one per six seconds ("..many.kicks.." of "..many.passes..")")
        check(many.state.counts.go==1 and many.state.counts.final_lap==1 and many.state.counts.finish==1,name..": and the passes made no one-shot: the three edges only (go/final/finish = "..many.state.counts.go.."/"..many.state.counts.final_lap.."/"..many.state.counts.finish..")")
        check(many.state.counts.played==3 and many.state.counts.held==0 and many.state.counts.merged==0 and many.state.counts.refused==0,name..": three swells, none held, none merged, none refused")
        check(many.crowd_peak==few.crowd_peak and many.total_peak==few.total_peak,string.format("%s: ten times the passes, the same voices: crowd %d/%d, all %d/%d",name,many.crowd_peak,few.crowd_peak,many.total_peak,few.total_peak))
        check(many.crowd_peak<=1+crowd.CAP,name..": the crowd voices stay at one loop and the swells ("..many.crowd_peak..")")
        check(many.total_peak<=33,name..": all voices stay under the hard total ("..many.total_peak..")")
        check(not many.lift_over,name..": the lift never passes the profile's ceiling")
        check(many.audit.without_play_id==0 and many.audit.duplicate_components==0 and many.audit.duplicate_owners==0,name..": the voice registry is clean")
    end
    -- the worlds without a lift: the passes change nothing in the crowd loop at all
    for _,name in ipairs({"cathedral_of_ash","machine_reign"}) do
        local t=simulate(name,3,600,{1},false)
        check(t.crowd_peak<=1+crowd.CAP and t.state.counts.played==3,name..": passes without a lift: the crowd voices stay as they are ("..t.crowd_peak..")")
    end
    -- walking through the zones adds a second loop for the length of a fade, nothing else
    local walk=simulate("iron_chorus",3,600,{1},true)
    check(walk.crowd_peak<=2+crowd.CAP,"crossing zones while it all happens: two loops and the swells at most ("..walk.crowd_peak..")")
    -- two humans passing each other's field at once (co-op)
    local co=simulate("iron_chorus",3,600,{1,2},false)
    print(string.format("CROWD_SIM co-op passes=%d swell_kicks=%d counts go=%d final_lap=%d finish=%d played=%d merged=%d held=%d swells_at_once=%d crowd_voices_peak=%d all_voices_peak=%d",co.passes,co.kicks,co.state.counts.go,co.state.counts.final_lap,co.state.counts.finish,co.state.counts.played,co.state.counts.merged,co.state.counts.held,co.state.counts.peak,co.crowd_peak,co.total_peak))
    print(string.format("CROWD_SIM zone-walk passes=%d swell_kicks=%d crowd_voices_peak=%d all_voices_peak=%d",walk.passes,walk.kicks,walk.crowd_peak,walk.total_peak))
    check(co.crowd_peak<=1+crowd.CAP and co.state.counts.go==1,"co-op: one start, the same voices ("..co.crowd_peak..")")
    check(co.state.counts.final_lap==2 and co.state.counts.finish==2,"co-op: each human's last lap and flag is seen")
    check(co.state.counts.played+co.state.counts.merged+co.state.counts.held==co.state.counts.go+co.state.counts.final_lap+co.state.counts.finish,"co-op: every edge has an outcome, none is lost or doubled")
    check(co.state.counts.merged+co.state.counts.held>=2,"co-op: the second human's last lap and flag come in while the first one's swell is still alive or inside its cooldown ("..co.state.counts.merged.." merged, "..co.state.counts.held.." held)")
end

-- 6. the lift on top of the swell: every frame of a long run, the layer is lifted by the swell and by nothing else, one loop, no new voice ----------------------------------------------------------------------------
do
    attach("razorline_riot")
    local w=profile("razorline_riot")
    local s=make("razorline_riot");s.zone[1]=#s.track.art_zones         -- pit
    local amb=ambience.new(s)
    local rest=w.zones.pit.mw_crowd_stage
    s.cheer=nil;for _=1,60*3 do ambience.step(amb,s,1/60);audio.update(1/60) end
    close(amb.target.mw_crowd_stage,rest,1e-9,"Razorline Riot: the rest level without a swell")
    local before=voices.count()
    s.cheer=.9
    for _=1,60 do ambience.step(amb,s,1/60) end
    close(amb.target.mw_crowd_stage,math.min(w.crowd_reaction.max,rest*(1+w.crowd_reaction.gain*.9)),1e-9,"... and the lift by gain x the swell")
    check(voices.count()==before,"... without a voice more")
    crowd.set_switch("oneshot")
    for _=1,60 do ambience.step(amb,s,1/60) end
    close(amb.target.mw_crowd_stage,rest,1e-9,"the development switch `oneshot` leaves the lift out")
    crowd.set_switch("1")
    for _,l in pairs(amb.layers) do audio.stop_loop(l.handle) end
    release();audio.detach("metal_world_1")
    -- and the switch leaves the swells out
    audio.attach("iron_chorus","main:/main#")
    crowd.set_switch("loop")
    local sw=make("iron_chorus");local st=crowd.new(sw);start(sw);advance(st,sw,1)
    check(#swells()==0 and st.counts.go==0,"the development switch `loop` leaves the swells out")
    crowd.set_switch("0");local sw0=make("iron_chorus");local st0=crowd.new(sw0);start(sw0);advance(st0,sw0,1)
    check(#swells()==0,"... and `0` leaves out both")
    crowd.set_switch("1")
    clear();release();audio.detach("iron_chorus")
end

-- 7. a restart or a retry from the pause menu drops everything and starts afresh; the voices of a swell go with the bank ---------------------------------------------------------------------------------------------
do
    attach("iron_chorus")
    local s=make("iron_chorus");local st=crowd.new(s)
    start(s);advance(st,s,.2)
    check(#swells()==1 and crowd.voice_count()==1,"a swell is playing")
    audio.detach("race");audio.attach("race","main:/main#")           -- what session.stop and the next session.new do
    check(crowd.voice_count()==0,"leaving the race takes the swell's voice with the bank")
    local s2=make("iron_chorus");local st2=crowd.new(s2);clear()
    start(s2);advance(st2,s2,.2)
    check(#swells()==1,"the new race's start is answered again, nothing remembered")
    clear();release();audio.detach("iron_chorus")
end

-- 8. the swell file's own length is what the voice lives for: three to four seconds ------------------------------------------------------------------------------------------------------------------------------
for _,id in ipairs({"crowd_start_swell","crowd_last_lap_swell","crowd_finish_swell"}) do
    local def=registry[id]
    check(def.max_voices==1 and def.category=="sfx" and def.bank=="race" and not def.loop and #def.components==#def.variants,id..": one voice, sfx, race bank, a component per variant")
    check(def.duration>=3 and def.duration<=4.1,id..": three to four seconds ("..def.duration..")")
end

print("AUDIO CROWD PASS: "..checks.." checks")
