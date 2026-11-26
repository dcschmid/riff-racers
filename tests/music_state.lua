-- S4-28: the music state plan (game/core/audio/music_state.lua): the states, their priorities, the debounce, the pause, the determinism, the reading of a race session, the routes with their fallbacks and the plan
-- against the REAL soundtrack coordinator (music.lua) on all five tracks. The REAL modules run on stand-ins for the Defold natives.
--   python3 tools/validation/run_lua.py tests/music_state.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
local controls,callbacks,created,paused={},{},0,{}
local scope='race'
local function shell_only() assert(scope=='shell','native shell object accessed from race collection') end
go={set=function(url,key,value) shell_only();controls[url]=controls[url] or {};controls[url][key]=value end,delete=shell_only}
local play_id=0
sound={set_group_gain=function() end,play=function(url,options) play_id=play_id+1;controls[url]={options=options};return play_id end,stop=function() end,pause=function(url,value) paused[url]=value end}
collectionfactory={load=function(url,callback) callbacks[#callbacks+1]={url,callback} end,create=function() shell_only();created=created+1;return {['/music']='object'..created} end,unload=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local states=require "game.core.audio.music_state"
local registry=require "game.content.audio.music"
local P=states.PRIORITY
local DT=1/60

-- a race as inputs: the running totals the adapter would read (a plain table, no session)
local function race(over)
    local r={race=true,phase="ready",final=false,finished=0,humans=1,winner=false,duel=false,paused=false}
    for k,v in pairs(over or {}) do r[k]=v end
    return r
end
local function run(s,input,seconds)
    for _=1,math.floor(seconds/DT+.5) do states.step(s,input,DT) end
end
local function names(s) local list={};for _,e in ipairs(s.log) do list[#list+1]=e.from.."->"..e.to end return table.concat(list,",") end

-- 1. the story of a race, with the times -------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=states.new()
    local input=race()
    check(s.name=="PRE_RACE","a race scene starts in PRE_RACE")
    run(s,input,3);check(s.name=="PRE_RACE","ready and the count are PRE_RACE");input.phase="countdown";run(s,input,3);check(s.name=="PRE_RACE" and s.transitions==0,"... without a transition")
    input.phase="racing";states.step(s,input,DT);check(s.name=="RACE","the start is RACE in the very step of the start")
    local t0=s.time
    -- a duel that holds 1.9 s is not a chase; two seconds is
    input.duel=true;run(s,input,1.9);check(s.name=="RACE","a duel of 1.9 s is not CHASE")
    run(s,input,.15);check(s.name=="CHASE","a duel of 2 s is CHASE")
    close(s.log[#s.log].t-t0,2.0,.03,"CHASE starts after CHASE_IN")
    local chase_at=s.time
    -- the duel is gone: 3.9 s is not the end; the dwell of 6 s keeps it anyway
    input.duel=false;run(s,input,3.9);check(s.name=="CHASE","a duel gone for 3.9 s is still CHASE")
    run(s,input,.3);check(s.name=="CHASE","... the dwell of 6 s is not over (4.2 s since it started)")
    run(s,input,2);check(s.name=="RACE" and s.time-chase_at>=states.CHASE_DWELL,"CHASE ends when the duel has been gone for 4 s AND it has lasted 6 s")
    -- the duel that leaves and comes back (the engine run of Razorline Riot: a CHASE ended and the next began 2.9 s later) is one CHASE, then a pause of CHASE_REARM before the next
    check(s.rearm>0 and s.rearm<=states.CHASE_REARM,"the end of a CHASE arms the pause between two")
    input.duel=true;run(s,input,states.CHASE_REARM-.5);check(s.name=="RACE","a duel that is back 2 s after CHASE ended is no CHASE during the pause of "..states.CHASE_REARM.." s")
    run(s,input,.5+states.CHASE_IN-.4);check(s.name=="RACE","... and not before it has held CHASE_IN seconds after the pause")
    run(s,input,.5);check(s.name=="CHASE","... then it is")
    -- a duel that comes back for a moment starts the count of its absence again: 3 s gone, 0.1 s back, 3 s gone is not 4 s
    input.duel=false;run(s,input,3.0);input.duel=true;run(s,input,.1);input.duel=false;run(s,input,3.0)
    check(s.name=="CHASE" and s.chase_dwell>=states.CHASE_DWELL,"a duel that returns for a moment: 3 s + 3 s of absence is not 4 s in a row")
    run(s,input,1.1);check(s.name=="RACE","the second CHASE ends 4 s after the duel left for good")
    -- the last lap, with a duel on, is FINAL_LAP and the duel stays known
    input.duel=true;run(s,input,states.CHASE_REARM+states.CHASE_IN+.3);check(s.name=="CHASE","a third duel, after the pause")
    input.final=true;states.step(s,input,DT)
    check(s.name=="FINAL_LAP" and s.chase,"the last lap outranks the duel; the duel stays an overlay")
    input.final=false;run(s,input,5);check(s.name=="FINAL_LAP","the last lap is latched: the fact `final` going away changes nothing")
    -- the flag
    input.winner=true;input.finished=1;states.step(s,input,DT)                      -- (the winner is read in the step of the last flag: the rank of a kart with the flag is final)
    check(s.name=="FINISH" and not s.chase,"the flag is FINISH and ends the duel overlay")
    local flag_at=s.time
    run(s,input,1.4);check(s.name=="FINISH","FINISH lasts FINISH_HOLD (1.5 s)")
    run(s,input,.2);check(s.name=="VICTORY","... then the winner is VICTORY")
    check(names(s)=="PRE_RACE->RACE,RACE->CHASE,CHASE->RACE,RACE->CHASE,CHASE->RACE,RACE->CHASE,CHASE->FINAL_LAP,FINAL_LAP->FINISH,FINISH->VICTORY","the whole story: "..names(s))
    close(s.log[#s.log].t-flag_at,states.FINISH_HOLD,.03,"VICTORY comes FINISH_HOLD after the flag")
    -- a loser's race ends in RESULTS
    local l=states.new();local li=race({phase="racing"});run(l,li,1);li.finished=1;li.winner=false;run(l,li,2)
    check(l.name=="RESULTS","not first: RESULTS")
    -- the sibling states keep their order
    check(P.VICTORY>P.RESULTS and P.RESULTS>P.FINISH and P.FINISH>P.FINAL_LAP and P.FINAL_LAP>P.CHASE and P.CHASE>P.RACE and P.RACE>P.PRE_RACE,"the priority order")
end

-- 2. the order of simultaneous facts: the higher state wins, none is lost ------------------------------------------------------------------------------------------------------------------------------------
do
    local s=states.new();local input=race({phase="racing"});run(s,input,.1)
    input.final=true;input.finished=1;states.step(s,input,DT)
    check(s.name=="FINISH" and s.final_seen,"the last lap and the flag in one step: FINISH (the last lap is still remembered)")
    -- a stuck `final` or `finished` does not make a second transition
    local before=s.transitions;run(s,input,30);check(s.transitions==before+1 or s.transitions==before+2,"nothing flutters after it ("..s.transitions..")")
    check(s.name=="RESULTS","30 s later: RESULTS (a single human is done)")
    -- co-op: the first flag is FINISH, the race is still on for the other; the results come when the last human is done
    local c=states.new();local ci=race({phase="racing",humans=2});run(c,ci,5)
    ci.final=true;states.step(c,ci,DT);check(c.name=="FINAL_LAP","co-op: the first human's last lap")
    ci.finished=1;states.step(c,ci,DT);check(c.name=="FINISH","co-op: the first flag")
    run(c,ci,60);check(c.name=="FINISH","co-op: a minute later the other human is still racing: still FINISH, no results")
    ci.finished=2;ci.winner=true;run(c,ci,1.4);check(c.name=="FINISH","co-op: the last flag, FINISH_HOLD still running")
    run(c,ci,.2);check(c.name=="VICTORY","co-op: then the results")
    -- no humans (a race without a player) never reaches the results by itself; the end of the race is FINISH
    local n=states.new();local ni=race({phase="racing",humans=0});run(n,ni,3);ni.phase="finished";run(n,ni,3)
    check(n.name=="FINISH","a race with no human ends in FINISH")
end

-- 3. the pause stands still: no timer runs, nothing is lost ------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=states.new();local input=race({phase="racing"});run(s,input,.1)
    input.duel=true;run(s,input,1.9)
    input.paused=true;run(s,input,600);check(s.name=="RACE" and s.chase_in<2.0,"a duel that has held 1.9 s waits through ten minutes of pause")
    input.paused=false;run(s,input,.15);check(s.name=="CHASE","... and counts on where it stopped")
    input.duel=false;run(s,input,3.9);input.paused=true;run(s,input,600);input.paused=false
    check(s.name=="CHASE","the same for the way out")
    run(s,input,2.3);check(s.name=="RACE","... it ends 4 s after the duel left, pause not counted")
    close(s.frozen,1200,.5,"the frozen time is counted, not used")
    -- the results are final and the shell pauses the race (the time step is 0): the hold of FINISH runs on the wall clock and the plan reaches the results anyway
    local r=states.new();local ri=race({phase="racing"});run(r,ri,1);ri.winner=true;ri.finished=1;states.step(r,ri,DT)
    ri.paused=true
    for _=1,60 do states.step(r,ri,DT) end
    check(r.name=="FINISH","a paused race with the flag: one second is not the hold")
    for _=1,40 do states.step(r,ri,DT) end
    check(r.name=="VICTORY","... 1.5 s is, with no race time passing")
    check(r.time<1.1,"... the race clock of the plan did not move in the pause ("..r.time..")")
    -- and a pause before the last flag is not counted toward it
    local q=states.new();local qi=race({phase="racing",humans=2});run(q,qi,1);qi.finished=1;states.step(q,qi,DT);qi.paused=true
    for _=1,600 do states.step(q,qi,DT) end
    check(q.name=="FINISH" and q.results_wait==0,"co-op: a pause with one human still racing does not count toward the results")
    -- a pause before the start and during the final lap
    local f=states.new();local fi=race({phase="racing",final=true});run(f,fi,1);fi.paused=true;run(f,fi,100);fi.paused=false;states.step(f,fi,DT)
    check(f.name=="FINAL_LAP" and f.transitions==1,"pause in the last lap: no change")
end

-- 4. flutter: a duel that comes and goes, a last lap and a flag that are read on and off -------------------------------------------------------------------------------------------------------------------
do
    local seed=731
    local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
    -- the duel on and off EVERY frame (the worst flutter): never a CHASE
    local a=states.new();local ai=race({phase="racing"});for i=1,60*600 do ai.duel=i%2==0;states.step(a,ai,DT) end
    check(a.transitions==1,"a duel on and off every frame is no CHASE in ten minutes ("..a.transitions..")")
    -- the duel at random, in bursts of every length from 0.1 s to 12 s: every CHASE lasts the dwell, entries are spaced
    local total=0
    for rounds=1,20 do
        local s=states.new();local input=race({phase="racing"});run(s,input,.1)
        local hold,left=false,0
        for i=1,60*900 do
            if left<=0 then hold=random()<.5;left=math.floor((.1+random()*12)*60) end
            left=left-1;input.duel=hold;states.step(s,input,DT)
        end
        local enters={}
        for _,e in ipairs(s.log) do if e.to=="CHASE" then enters[#enters+1]=e.t elseif e.from=="CHASE" then
            check(e.t-enters[#enters]>=states.CHASE_DWELL-.03,"every CHASE lasts the dwell of "..states.CHASE_DWELL.." s (round "..rounds..": "..(e.t-enters[#enters])..")") end end
        for i=2,#enters do check(enters[i]-enters[i-1]>=states.CHASE_DWELL+states.CHASE_REARM+states.CHASE_IN-.05,"two CHASE starts are at least dwell + re-arm + CHASE_IN apart ("..(enters[i]-enters[i-1])..")") end
        total=total+#enters
        check(s.transitions<=2*(900/(states.CHASE_DWELL+states.CHASE_REARM+states.CHASE_IN))+2,"the transitions of 15 minutes stay bounded ("..s.transitions..")")
    end
    check(total>20,"the random duels did make chases ("..total..")")
    -- the last lap and the flag read on and off every frame: latched, one transition each
    local s=states.new();local input=race({phase="racing"});run(s,input,.1)
    for i=1,600 do input.final=i%2==0;states.step(s,input,DT) end
    check(s.name=="FINAL_LAP" and s.transitions==2,"a last lap that is read on and off is one transition")
    for i=1,600 do input.finished=i%2;states.step(s,input,DT) end
    check(s.name=="FINISH" or s.name=="RESULTS" or s.name=="VICTORY","the flag read on and off ends in the results")
    -- co-op: one flag that is read on and off (the other human is still racing) holds FINISH; it does not fall back to the race
    local c=states.new();local ci=race({phase="racing",humans=2});run(c,ci,1)
    ci.finished=1;states.step(c,ci,DT)
    for i=1,600 do ci.finished=i%2;states.step(c,ci,DT) end
    check(c.name=="FINISH" and c.transitions==2,"co-op: a flag read on and off holds FINISH ("..c.name..", "..c.transitions..")")
    local order={}
    for _,e in ipairs(s.log) do order[#order+1]=P[e.to] end
    for i=2,#order do check(order[i]>order[i-1] or s.log[i].to=="RACE","no state ever goes back to a lower one after the last lap") end
end

-- 5. deterministic: the same inputs give the same log, to the last transition ------------------------------------------------------------------------------------------------------------------------------
do
    local function story()
        local s=states.new();local input=race()
        local seed=99
        local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
        for i=1,60*400 do
            if i==120 then input.phase="countdown" elseif i==300 then input.phase="racing" end
            if i>400 and i%240==0 then input.duel=random()<.5 end
            if i==60*200 then input.final=true elseif i==60*300 then input.finished=1;input.winner=true end
            if i%977==0 then input.paused=not input.paused end
            states.step(s,input,DT)
        end
        local out={}
        for _,e in ipairs(s.log) do out[#out+1]=string.format("%.4f %s %s %s",e.t,e.from,e.to,e.why) end
        return table.concat(out,"\n"),s.name,s.time
    end
    local l1,n1,t1=story();local l2,n2,t2=story()
    check(l1==l2 and n1==n2 and t1==t2 and #l1>0,"two runs of the same inputs give the same log")
end

-- 6. a restart and a Riff Rewind playback ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s=states.new();local input=race({phase="racing",final=true});run(s,input,2)
    input.playback=true;states.step(s,input,DT);check(s.name=="OUT","a Riff Rewind playback is no race: OUT")
    input.playback=false;states.step(s,input,DT);check(s.name=="FINAL_LAP" or s.name=="PRE_RACE","... and a race again")
    local fresh=states.new();check(fresh.name=="PRE_RACE" and fresh.transitions==0 and not fresh.final_seen and not fresh.chase,"a restart builds a new machine: nothing is remembered")
    check(states.context("menu","CHAMPIONSHIP_SETUP")=="CHAMPIONSHIP" and states.context("menu","CHAMPIONSHIP_STANDINGS")=="CHAMPIONSHIP" and states.context("menu","podium")=="CHAMPIONSHIP" and states.context("menu","champion")=="CHAMPIONSHIP","the championship scenes")
    check(states.context("menu","MAIN_MENU")=="OUT" and states.context("preview","podium")=="OUT" and states.context("results",nil)=="OUT","everything else outside a race is OUT")
end

-- 7. reading a race session: the final lap, the flags, the winner and the duel as the rivalry module and the HUD mean them ------------------------------------------------------------------------------
do
    local rivalry=require "game.core.ai.rivalry"
    local C=require "game.content.foundation.rivalry"
    local length,gates=3000,30
    local function session(over)
        local s={track={laps=3,length=length,checkpoints={}},race={phase="racing",drivers={}},humans={{entrant_id=1}},rivalry={rows={}}}
        for i=1,gates do s.track.checkpoints[i]=i end
        for i=1,12 do s.race.drivers[i]={laps=0,finished=false,position=i,progress=10} end
        for k,v in pairs(over or {}) do s[k]=v end
        return s
    end
    local out={}
    local s=session();states.read(s,out)
    check(out.race and not out.final and not out.duel and out.humans==1 and out.finished==0 and out.winner,"a plain race: no last lap, no duel, one human, in first place (rank 1)")
    s.race.drivers[1].laps=1;states.read(s,out);check(not out.final,"the second lap is not the last")
    s.race.drivers[1].laps=2;states.read(s,out);check(out.final,"the third lap of three is the last: the condition of cheer.lua and of the music hook")
    s.race.drivers[1].finished=true;states.read(s,out);check(not out.final and out.finished==1,"with the flag it is no longer the last lap")
    local one=session({track={laps=1,length=length,checkpoints=s.track.checkpoints}});one.race.drivers[1].laps=0;states.read(one,out);check(not out.final,"a one-lap race has no last lap before the flag")
    -- the duel: the grudge level of the HUD (36 points = `rival`), a gap under near_gap along the track, both directions, the other racing
    local function duel(value,gap_m,over,direction)
        local d=session(over);d.race.drivers[7].progress=10+gap_m/length*gates
        local rec={v=value}
        if direction=="in" then d.rivalry.rows[7]={[1]=rec} else d.rivalry.rows[1]={[7]=rec} end
        states.read(d,out);return out.duel
    end
    check(rivalry.level(35.9)==2 and rivalry.level(36)==3,"the level the music means is the one the HUD means (36)")
    check(duel(36,100)==true and duel(35.9,100)==false,"a grudge of 36 counts, of 35.9 does not")
    check(duel(60,C.near_gap-1)==true and duel(60,C.near_gap+1)==false,"within near_gap ("..C.near_gap.." m, the rivalry module's own 'racing close') counts, beyond it does not")
    check(duel(60,50,nil,"in")==true,"the grudge the OTHER kart holds against the human counts as well")
    local over={};local d=session();d.race.drivers[7].finished=true;d.race.drivers[7].progress=10+50/length*gates;d.rivalry.rows[1]={[7]={v=60}};states.read(d,out);check(not out.duel,"a rival that has the flag is no duel")
    local pre=session();pre.race.phase="countdown";pre.race.drivers[7].progress=10;pre.rivalry.rows[1]={[7]={v=60}};states.read(pre,out);check(not out.duel,"no duel before the start")
    local free=session({rivalry=false});free.race.drivers[7].progress=11;states.read(free,out);check(not out.duel,"a session without the rivalry module has no duel")
    -- the winner is the first human's rank
    local w=session();w.race.drivers[1].position=2;states.read(w,out);check(not out.winner,"second place is no win")
    -- co-op
    local co=session({humans={{entrant_id=1},{entrant_id=2}}});co.race.drivers[2].finished=true;states.read(co,out);check(out.humans==2 and out.finished==1,"two humans, one flag")
    -- nothing is written
    local before={};for i,d in ipairs(s.race.drivers) do before[i]={d.laps,d.finished,d.position,d.progress} end
    states.read(s,out);for i,d in ipairs(s.race.drivers) do check(before[i][1]==d.laps and before[i][2]==d.finished and before[i][3]==d.position and before[i][4]==d.progress,"read writes nothing") end
    -- garbage never raises
    for _,bad in ipairs({{},{race={}},{race={drivers={}},humans={{}}},{race={phase="racing",drivers={{laps="x",progress={}}}},humans={{entrant_id=1}}}}) do check(pcall(states.read,bad,{}),"a broken session is read without an error") end
    check(pcall(states.read,nil,{}),"no session at all")
end

-- 8. the routes and their fallbacks --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local world=registry.worlds.metal
    local TRACKS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
    local with_final=0
    for _,id in ipairs(TRACKS) do
        local t=registry.tracks[id]
        local ctx={track=t,world=world,cues=registry.cues}
        local race_route=states.route("RACE",ctx)
        check(race_route.cue==t.continuous and race_route.source=="old" and not race_route.missing,id..": the race plays its continuous cue")
        check(states.route("PRE_RACE",ctx).cue==t.continuous,id..": PRE_RACE plays the same, the race music has always started with the scene")
        local final=states.route("FINAL_LAP",ctx)
        if t.final_lap~=t.main then          -- (the generated registry gives a track without a final-lap cue its own `main` as `final_lap`: music.py)
            with_final=with_final+1
            check(final.cue==t.final_lap and final.source=="new" and not final.missing,id..": the final-lap cue of the track")
        else
            check(final.cue==nil and final.source=="keep" and final.missing=="final_lap",id..": no final-lap cue: keep the phrase and name the gap")
        end
        check(states.route("CHASE",ctx).source=="keep" and states.route("FINISH",ctx).source=="keep","a duel and a flag have no music of their own")
        local res=states.route("RESULTS",ctx);check(res.cue==world.results_music and not res.overlay,"RESULTS plays the results music")
        local vic=states.route("VICTORY",ctx);check(vic.cue==world.results_music and vic.overlay==world.victory_sting,"VICTORY is the results music with the victory stinger over it")
    end
    check(with_final==5,"all five tracks have a final-lap cue (Iron Chorus since S4-29 round 4: provisional, built in on the owner's instruction before listening)")
    -- a track WITHOUT a final-lap cue (the generated registry gives it its own `main` as `final_lap`: music.py; Iron Chorus was one until S4-29 round 4): keep the phrase and name the gap
    do
        local t=registry.tracks.iron_chorus;local saved=t.final_lap;t.final_lap=t.main
        local final=states.route("FINAL_LAP",{track=t,world=world,cues=registry.cues})
        check(final.cue==nil and final.source=="keep" and final.missing=="final_lap","no final-lap cue: keep the phrase and name the gap")
        t.final_lap=saved
    end
    -- the scenes
    for _,c in ipairs({{"CHAMPIONSHIP_SETUP","driver","global_garage"},{"CHAMPIONSHIP_SETUP","setup","global_championship"},{"CHAMPIONSHIP_STANDINGS",nil,"global_championship"},{"podium",nil,"global_podium"},{"champion",nil,"global_champion"}}) do
        local r=states.route("CHAMPIONSHIP",{world=world,cues=registry.cues,scene=c[1],step=c[2]})
        check(r.cue==c[3] and r.source=="old",c[1]..": "..c[3])
    end
    -- a cue music.json does not know is no cue: the old working path is taken, or the music goes on
    local broken={track={continuous="missing_a",main=registry.tracks.iron_chorus.main,final_lap="missing_b"},world={results_music="missing_c",menu_music="menu_main",victory_sting="missing_d"},cues=registry.cues}
    local r=states.route("RACE",broken);check(r.cue==broken.track.main and r.missing=="continuous","a race without its continuous cue plays `main`")
    check(states.route("FINAL_LAP",broken).source=="keep","an unregistered final-lap cue is `keep`")
    check(states.route("RESULTS",broken).source=="none" and states.route("VICTORY",broken).missing=="victory_sting","no results cue: none; no stinger: named")
    check(states.route("RACE",{track={},cues=registry.cues}).source=="none","a track with no cue at all: none (the coordinator then plays nothing, as before)")
    local scene=states.route("CHAMPIONSHIP",{world={menu_music="menu_main",garage_music="nope",championship_music="nope"},cues=registry.cues,scene="CHAMPIONSHIP_SETUP",step="driver"})
    check(scene.cue=="menu_main","a championship scene cue that is not registered falls back to the menu music (the path music.lua has always taken)")
    -- the decisions of the old code against the routes, on 600 registries with cues taken away at random
    local seed=5
    local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
    local names={};for id in pairs(registry.cues) do names[#names+1]=id end;table.sort(names)
    for round=1,600 do
        local cues={};for _,id in ipairs(names) do if random()>.35 then cues[id]=registry.cues[id] end end
        local id=TRACKS[round%5+1];local t=registry.tracks[id]
        local ctx={track=t,world=world,cues=cues}
        -- the old music.lua: `track.continuous or track.main` (no check of the registry: the player then refuses the unknown cue and plays nothing)
        local old_race=t.continuous
        local r=states.route("RACE",ctx)
        if cues[t.continuous] then check(r.cue==old_race,"a registered continuous cue is what the old code played")
        else check(r.cue==nil or r.cue==t.main,"an unregistered one is the main cue or nothing: the old code played nothing") end
        -- the old final-lap decision
        local old_final=(t.final_lap~=t.main and cues[t.final_lap]) and t.final_lap or nil
        check(states.route("FINAL_LAP",ctx).cue==old_final,"the final-lap decision is the old one")
        -- the old sting lookup: world[name.."_sting"] when the cue is registered
        local old_sting=cues[world.victory_sting] and world.victory_sting or nil
        check(states.route("VICTORY",ctx).overlay==old_sting,"the stinger is the old one")
        local old_results=cues[world.results_music] and world.results_music or nil
        check(states.route("RESULTS",ctx).cue==old_results,"the results cue is the old one")
    end
end

-- 9. the plan against the REAL soundtrack coordinator, five tracks: the plan LIVES in music.lua (wall clock), the race session only publishes (the hook `plan`) ---------------------------------------------------------
do
    local audio=require 'game.core.audio.service'
    local music=require 'game.core.audio.music'
    -- (the plan takes at most a quarter second of the coordinator's clock per update: a hitch of the app is not a minute of duel; so every step here is cut into tenths)
    local function step(dt) local n=math.max(1,math.ceil(dt/.1));for _=1,n do scope='shell';audio.update(dt/n);music.update(dt/n);scope='race' end end
    local function complete(request,ok) scope='shell';request[2](nil,request[1],ok~=false);scope='race' end
    -- the loader asks for one bank at a time (the reserved results bank first, then the cue's own): answer them all
    local function settle() for _=1,6 do step(.01);local request=table.remove(callbacks,1);if request then complete(request,true) end;step(.5) end end
    local function settle_one() step(.1);local request=table.remove(callbacks,1);if request then complete(request,true) end end
    local function publish(input) audio.music_hook("plan",{input=input}) end
    local mode_of={PRE_RACE={race=true},RACE={race=true},CHASE={race=true},FINAL_LAP={final=true},FINISH={final=true,results=true},RESULTS={results=true},VICTORY={results=true}}
    music.init('app:/app#','metal')
    check(music.situation()=="OUT" and music.plan.name=="OUT","the app starts outside a race: OUT")
    local PASSES={{"iron_chorus"},{"razorline_riot"},{"cathedral_of_ash"},{"machine_reign"},{"frostfire_run"},{"iron_chorus","nocue"}}      -- the sixth pass: Iron Chorus as if it had no final-lap cue (the fallback stays tested)
    for _,pass in ipairs(PASSES) do
        local id=pass[1]
        local t=registry.tracks[id]
        local saved_final=t.final_lap
        if pass[2] then t.final_lap=t.main end
        -- the scene: the race music starts with the scene (race_start), the start (race hook) does not restart it
        music.start_race_music(id,true);settle()
        local s=music.plan
        check(s.name=="PRE_RACE" and s.transitions==0,id..": a new race starts the plan in PRE_RACE and waits for the race session: no flicker through OUT ("..s.name..", "..s.transitions..")")
        local input=race();publish(input)
        local continuous=music.state.current
        check(music.mode=="race" and continuous.id==t.continuous,id..": the race scene plays the continuous cue")
        local function coherent(label) check(mode_of[s.name][music.mode],id..": "..label..": state "..s.name.." with soundtrack mode "..tostring(music.mode)) end
        step(5);check(s.name=="PRE_RACE" and music.situation()=="PRE_RACE",id..": pre-race");coherent("pre-race")
        input.phase="racing";step(DT);music.start_race_music(id);step(.1)
        check(s.name=="RACE" and music.state.current==continuous,id..": GO is RACE and does not restart the song");coherent("start")
        input.duel=true;step(2.5)
        check(s.name=="CHASE" and music.state.current==continuous and music.mode=="race",id..": a duel changes nothing the music does");coherent("duel")
        -- the last lap
        input.final=true;step(DT);music.enter_final_lap();step(.01)
        check(s.name=="FINAL_LAP" and music.mode=="final",id..": the last lap: the plan and the coordinator agree");coherent("last lap")
        local final=states.route("FINAL_LAP",{track=t,world=registry.worlds.metal,cues=registry.cues})
        step(.9)
        check(music.state.current==continuous,id..": the switch does not come before the earliest moment (1 s: S4-29)")
        if final.cue then
            for _=1,90 do settle_one();if music.state.current.id==final.cue then break end end                -- a marker, or the latest moment: at most 6 s (+ the bank)
            settle();step(1)
            check(music.state.current.id==final.cue,id..": the final-lap cue is playing after the wait: "..tostring(music.state.current.id))
            check(audio.voices.count("music")==1,id..": one music voice after the crossfade")
        else
            step(1);check(music.state.current==continuous and music.final_pending==nil,id..": no final-lap cue: the same phrase goes on, nothing waits")
            check(music.route_gap=="final_lap",id..": and the gap is named")
        end
        -- the pause of a race: the plan stands, the music stands (the race session says it, or the coordinator is told)
        local before_chase=s.chase_dwell
        input.paused=true;music.pause(true);local time=music.state.current.time;step(30)
        check(s.name=="FINAL_LAP" and music.state.current.time==time and s.chase_dwell==before_chase,id..": a paused race: plan and music stand still")
        input.paused=false;music.pause(false);step(.1)
        -- the coordinator's own pause (the app flow tells it, whatever the race session publishes) freezes the plan as well
        input.paused=false;music.pause(true);local dwell=s.chase_dwell;step(30);check(s.chase_dwell==dwell and s.name=="FINAL_LAP",id..": the pause the coordinator is told about freezes the plan alone");music.pause(false);step(.1)
        -- a hitch of the app (one update of ten seconds) is not ten seconds of duel
        local was=s.chase_dwell;scope='shell';audio.update(.01);music.update(10);scope='race'
        check(s.chase and s.chase_dwell-was>0 and s.chase_dwell-was<=.26,id..": an update of ten seconds counts a quarter second in the plan ("..(s.chase_dwell-was)..")")
        -- the flag and the results
        input.finished=1;input.winner=true;step(DT);music.finish_race();step(.01)
        check(s.name=="FINISH" and music.mode=="results",id..": the flag: the plan is FINISH while the results music is already requested");coherent("flag")
        settle()
        check(s.name=="VICTORY",id..": the plan reaches VICTORY");coherent("results")
        check(music.state.current.id==registry.worlds.metal.results_music,id..": the results music plays")
        -- the shell pauses the race when the results are final: nothing of that touches the results state
        input.paused=true;music.pause(true);step(5)
        check(s.name=="VICTORY" and not music.state.paused,id..": a race the shell has paused leaves the results as they are")
        music.pause(false)
        -- the menu again: no race
        music.play_menu_music('metal','CHAMPIONSHIP_STANDINGS');settle()
        check(music.situation()=="CHAMPIONSHIP",id..": the championship scene")
        music.play_menu_music('metal','MAIN_MENU');settle()
        check(music.situation()=="OUT",id..": the main menu is OUT")
        music.stop_music();step(.1);step(.1);step(.1)
        t.final_lap=saved_final
    end
    -- the shell pauses the race the moment the flag falls (time step 0): the results hold still ends on the coordinator's clock
    music.start_race_music('frostfire_run',true);settle()
    local q=race({phase="racing"});publish(q);step(1)
    q.finished=1;q.winner=true;q.paused=true;publish(q);music.pause(true);step(.2);music.finish_race();step(.2)
    check(music.plan.name=="FINISH","the flag in the very step the shell pauses the race: FINISH")
    step(1.5);check(music.plan.name=="VICTORY","... the hold ends on the coordinator's clock although the race never steps again")
    music.pause(false);music.stop_music();step(.1)
    -- a final-lap cue that is registered but cannot be loaded (a missing bank): the phrase goes on, nothing restarts, nothing is silent
    music.start_race_music('razorline_riot',true);settle()
    local current=music.state.current;music.enter_final_lap();step(2.1)
    local asked=false
    for _=1,8 do
        step(.01);local request=table.remove(callbacks,1)
        if request then
            local is_final=request[1]:find("final_lap",1,true)~=nil;asked=asked or is_final
            complete(request,not is_final)          -- the results bank loads, the final-lap bank does not
        end
        step(.3)
    end
    check(asked,"the final-lap bank is asked for")
    check(music.state.current==current and audio.voices.count("music")==1 and music.mode=="final","a final-lap bank that cannot be loaded: the song goes on, one voice, no restart")
    music.stop_music();step(.1)
    -- a final-lap cue taken out of the registry: the same
    local saved=registry.cues.frostfire_run_final_lap;registry.cues.frostfire_run_final_lap=nil
    music.start_race_music('frostfire_run',true);settle();current=music.state.current;music.enter_final_lap();step(3)
    local asked_final=false;for _,request in ipairs(callbacks) do if request[1]:find("final_lap",1,true) then asked_final=true end end
    check(music.state.current==current and music.route_gap=="final_lap" and not asked_final,"a final-lap cue that is not registered: the song goes on and its bank is not asked for")
    settle()
    registry.cues.frostfire_run_final_lap=saved
    -- the audit's finding about the restart (09-adaptive-music.md section 10.3 F-7) was a hard cut; S4-29 made it a fade: the old voice fades out over player.RETIRE (0.2 s), then the new one starts
    music.start_race_music('razorline_riot',true);settle();local old=music.state.current;step(2)
    music.start_race_music('razorline_riot',true);step(.01)
    check(audio.voices.active[old.handle.serial],"the restart does not stop the old voice at once (S4-29)")
    for _=1,25 do step(.01) end
    local fresh=music.state.current
    check(fresh and fresh~=old and fresh.id=='razorline_riot_continuous' and fresh.weight<.3 and not audio.voices.active[old.handle.serial],"... it is gone after the fade and the new one fades in from silence")
    settle();check(music.state.current==fresh and fresh.weight==1,"... to full level")
    music.stop_music();step(.1)
    -- a restart in the last lap: the plan starts again, the coordinator starts the race over and forgets the last lap
    music.start_race_music('frostfire_run',true);settle();music.enter_final_lap();step(.5);music.start_race_music('frostfire_run',true);settle()
    check(music.mode=="race" and music.final_pending==nil and music.final==false,"a restart in the last lap: the coordinator is back in the race, nothing pending")
    scope='shell';music.finalize();assert(audio.voices.count()==0)
end

print("MUSIC STATE PASS: "..checks.." checks")
