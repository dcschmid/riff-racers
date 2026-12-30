-- S4-30: the duel mix. The model (game/core/audio/chase_mix.lua), the gain product in the player (the deeper of the event duck and the duel mix), the REAL soundtrack coordinator (music.lua, music_player.lua, the
-- voice service) on stand-ins for the Defold natives, and the plan's own hysteresis (music_state.lua) against a music gain that follows it, on random races.
--   python3 tools/validation/run_lua.py tests/music_chase.lua
-- With the global CHASE_SWEEP=true before the require, the parameter tables of docs/engineering/audio-sprint-4/10-mixing.md section "S4-30" are printed.
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
local controls,callbacks,created,paused,plays={},{},0,{},{}
local scope='race'
local function shell_only() assert(scope=='shell','native shell object accessed from race collection') end
go={set=function(url,key,value) shell_only();controls[url]=controls[url] or {};controls[url][key]=value end,delete=shell_only}
local play_id=0
sound={set_group_gain=function() end,play=function(url,options) play_id=play_id+1;controls[url]={options=options};plays[#plays+1]={url=url,options=options};return play_id end,stop=function() end,pause=function(url,value) paused[url]=value end}
collectionfactory={load=function(url,callback) callbacks[#callbacks+1]={url,callback} end,create=function() shell_only();created=created+1;return {['/music']='object'..created} end,unload=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end

local audio=require 'game.core.audio.service'
local music=require 'game.core.audio.music'
local player=require 'game.core.audio.music_player'
local states=require 'game.core.audio.music_state'
local mix=require 'game.core.audio.chase_mix'
local registry=require 'game.content.audio.music'
local TRACKS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local DT=.01
local function db(x) return 20*math.log(x,10) end
local function stepdb(x,target,dt) return mix.step(x,target,dt) end

-- 1. the model -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    check(mix.target("CHASE",true)==mix.DEPTH_DB and mix.target("CHASE",false)==mix.DEPTH_DB,"CHASE: the depth of the race")
    check(mix.target("FINAL_LAP",true)==mix.FINAL_DEPTH_DB,"the last lap with a duel: the depth of the last lap")
    for _,name in ipairs({"PRE_RACE","RACE","FINAL_LAP","FINISH","RESULTS","VICTORY","OUT","CHAMPIONSHIP"}) do
        check(mix.target(name,false)==0,name..": no duel, no duel mix")
        if name~="FINAL_LAP" then check(mix.target(name,true)==0,name..": the duel overlay only counts in the last lap, where it is part of the state") end
    end
    check(mix.DEPTH_DB<0 and mix.FINAL_DEPTH_DB<0 and mix.FINAL_DEPTH_DB>mix.DEPTH_DB,"the last lap is lowered less than the race")
    check(-mix.DEPTH_DB<3 and -mix.DEPTH_DB>=1,"the duel mix is audible (1 dB or more) and under the project's own duck (3 dB)")
    close(mix.gain(0),1,1e-12,"0 dB is unity");close(mix.gain(-6.0206),.5,1e-4,"-6 dB is half")
    -- one step: no overshoot, monotone, a slope under the cap, the target reached exactly
    for _,case in ipairs({{0,mix.DEPTH_DB},{mix.DEPTH_DB,0},{0,mix.FINAL_DEPTH_DB},{mix.FINAL_DEPTH_DB,mix.DEPTH_DB},{mix.DEPTH_DB,mix.FINAL_DEPTH_DB}}) do
        for _,frame in ipairs({.001,1/240,1/60,.05,.25}) do
            local x,target=case[1],case[2];local last=x;local down=target<x;local cap=(down and mix.MAX_DOWN or mix.MAX_UP);local t=0;local worst=0
            while x~=target and t<30 do
                x=stepdb(x,target,frame);t=t+frame
                check((down and x<=last+1e-12 and x>=target-1e-12) or (not down and x>=last-1e-12 and x<=target+1e-12),"monotone, no overshoot: "..case[1].." -> "..case[2])
                worst=math.max(worst,(math.abs(x-last)-mix.SNAP)/frame);last=x            -- (the last 0.05 dB are a snap to the target: no slope)
            end
            check(x==target,"the target is reached ("..case[1].." -> "..case[2]..", frame "..frame..")")
            check(worst<=cap+1e-9,"the slope stays under the cap ("..worst.." of "..cap.." dB/s)")
        end
    end
    check(stepdb(-1,-1,.1)==-1 and stepdb(-1,-2,0)==-1,"standing still at the target, and no time is no step")
    -- a hitch: a long frame is a step of at most the cap times its length, and never to the target in one go
    local deep=-2.5                                        -- (deep enough that the cap is what holds; the game's own depth is smaller since SOUND-01)
    close(stepdb(0,deep,.3),-mix.MAX_DOWN*.3,1e-9,"a frame of 0.3 s falls by the cap (not by what the time constant alone would give)")
    close(stepdb(deep,0,.3),deep+mix.MAX_UP*.3,1e-9,"... and rises by the cap")
    check(stepdb(0,deep,1)>deep+.2 and stepdb(0,deep,1)>=-mix.MAX_DOWN,"a frame of a second does not reach the target either ("..stepdb(0,deep,1)..")")
    check(stepdb(0,mix.DEPTH_DB,60)>=mix.DEPTH_DB and stepdb(0,mix.DEPTH_DB,60)<mix.DEPTH_DB+.06,"a frame of a minute lands at the target and not past it")
    -- the time constants
    local function seconds_to(from,to,share)
        local x,t=from,0;local goal=from+(to-from)*share
        while ((to<from and x>goal) or (to>from and x<goal)) and t<60 do x=stepdb(x,to,DT);t=t+DT end
        return t
    end
    local attack90=seconds_to(0,mix.DEPTH_DB,.9);local release90=seconds_to(mix.DEPTH_DB,0,.9)
    check(attack90>=1.0 and attack90<=2.5,"the music is down (90 %) after "..attack90.." s: soon enough to hear the duel begin, late enough not to be a cut")
    check(release90>=3.0 and release90<=6.0 and release90>attack90*1.5,"the music is back (90 %) after "..release90.." s: slower than the way down")
    -- the same curve on any frame rate (30, 60, 144, 240 Hz: the same level after 1 s, to a tenth of a dB)
    local ref
    for _,hz in ipairs({30,60,144,240,1000}) do
        local x=0;for _=1,hz do x=stepdb(x,mix.DEPTH_DB,1/hz) end
        if ref then close(x,ref,.15,"the curve does not depend on the frame rate ("..hz.." Hz)") else ref=x end
    end
end

-- 2. the gain product: the deeper of the two ducks, never both ------------------------------------------------------------------------------------------------------------------------------------------------
do
    local s={mix=1,energy=1,duck=1,chase=1,sting_duck=1}
    close(player.level(s),1,1e-12,"nothing ducked")
    s.chase=mix.gain(mix.DEPTH_DB);close(db(player.level(s)),mix.DEPTH_DB,1e-9,"the duel alone")
    s.duck=10^(-3/20);close(db(player.level(s)),-3,1e-9,"an event duck of 3 dB under a duel's smaller one is 3 dB: they do not add")
    s.chase=mix.gain(-4);close(db(player.level(s)),-4,1e-9,"a deeper duel mix wins over the 3 dB")
    s.duck=1;s.chase=nil;close(player.level(s),1,1e-12,"a player state without the field (an old one) is untouched")
    s.chase=1;s.mix=.5;s.energy=2;s.sting_duck=.5;close(player.level(s),.5,1e-12,"the setting, the energy and the sting's duck multiply as before")
    check(select(2,pcall(function() local n=player.new('app:/app#');return n.chase==1 and n.chase_db==0 end)),"a new player state starts at unity")
end

-- the REAL coordinator ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
music.init('app:/app#','metal')
local function step(dt)
    scope='shell';audio.update(dt);music.update(dt);scope='race'
    local request=table.remove(callbacks,1);if request then scope='shell';request[2](nil,request[1],true);scope='race' end
end
local function run(seconds) for _=1,math.floor(seconds/DT+.5) do step(DT) end end
local function publish(input) audio.music_hook("plan",{input=input}) end
local function race(extra)
    local r={race=true,phase="racing",final=false,finished=0,humans=1,winner=false,duel=false,paused=false,elapsed=0}
    for k,v in pairs(extra or {}) do r[k]=v end
    return r
end
-- the gain the voice of the playing cue really has, as a factor of its own base gain (the cue's gain times its fade weight)
local function voice_level(voice) return voice.handle.gain/(voice.gain*voice.weight) end
local function start(id,input)
    music.start_race_music(id,true);run(1.5)
    input=input or race();publish(input);run(.5)
    return input
end
local function trace(seconds,fn)          -- the duel mix in dB at every update of `seconds`
    local list={music.state.chase_db}                    -- (the start is part of the curve: a step between it and the first update is a step)
    for _=1,math.floor(seconds/DT+.5) do
        if fn then fn() end
        step(DT);list[#list+1]=music.state.chase_db
    end
    return list
end
-- the steepest step of a curve in dB per second (the last 0.05 dB into the target are a snap: no slope)
local function slope(list,dt) local worst=0;for i=2,#list do worst=math.max(worst,math.max(0,math.abs(list[i]-list[i-1])-mix.SNAP)/dt) end;return worst end

-- 3. a duel in the race: the music comes down with the plan's CHASE, stays, and comes back --------------------------------------------------------------------------------------------------------------------------
for _,id in ipairs(TRACKS) do
    local input=start(id)
    check(music.plan.name=="RACE" and music.state.chase_db==0 and music.state.chase==1,id..": a race without a duel is untouched")
    local base=voice_level(music.state.current)
    input.duel=true
    local down=trace(1.9,nil)
    check(music.plan.name=="RACE" and music.state.chase_db==0,id..": the first 1.9 s of a duel do not move the music (CHASE_IN) ("..music.state.chase_db..")")
    local fall=trace(5.1,nil)
    check(music.plan.name=="CHASE",id..": the duel is CHASE")
    close(music.state.chase_db,mix.DEPTH_DB,.06,id..": the music is "..mix.DEPTH_DB.." dB in a duel")
    close(db(voice_level(music.state.current)/base),mix.DEPTH_DB,.05,id..": the voice the engine plays is that much under its own gain")
    check(slope(fall,DT)<=mix.MAX_DOWN+1e-9,id..": the way down never falls faster than "..mix.MAX_DOWN.." dB/s ("..slope(fall,DT)..")")
    -- the duel is gone: the music stays down until the plan ends CHASE (4 s absent, 6 s long), then comes back, slower
    input.duel=false
    local stay=trace(3.8,nil)
    close(music.state.chase_db,mix.DEPTH_DB,.06,id..": 3.8 s after the duel left the music is still down")
    local up=trace(12,nil)
    check(music.plan.name=="RACE" and music.state.chase_db==0 and music.state.chase==1,id..": the music is back at unity ("..music.state.chase_db..")")
    check(slope(up,DT)<=mix.MAX_UP+1e-9,id..": the way up never rises faster than "..mix.MAX_UP.." dB/s ("..slope(up,DT)..")")
    close(db(voice_level(music.state.current)/base),0,.05,id..": the voice is back at its own gain")
    music.stop_music();run(.3)
end

-- 4. the music-only helpers of the recordings: the script forces a duel, the race is not touched ------------------------------------------------------------------------------------------------------------
do
    local input=start("razorline_riot")
    music.forced_duel=true;run(2.6)
    check(music.plan.name=="CHASE" and input.duel==false,"a forced duel is read by the plan and does not write to the race's table")
    music.forced_duel=false;run(10.5)
    check(music.plan.name=="RACE","a forced end of the duel ends CHASE")
    music.forced_duel=nil;run(.1)
    music.stop_music();run(.3)
end

-- 5. the flicker is not heard: a duel on and off, at every rate, never moves the music -------------------------------------------------------------------------------------------------------------------------
do
    for _,period in ipairs({.02,.1,.5,1.0,1.9}) do
        local input=start("iron_chorus");local worst=0;local t=0
        for _=1,math.floor(60/DT) do
            t=t+DT;input.duel=(math.floor(t/period)%2)==0
            step(DT);worst=math.min(worst,music.state.chase_db)
        end
        check(worst==0 and music.plan.name=="RACE","a duel that comes and goes every "..period.." s never moves the music ("..worst..")")
        music.stop_music();run(.3)
    end
    -- the overtaking sequence: a pass every 3 s, 2.1 s of duel at a time (just over CHASE_IN), 0.9 s gap: the plan holds the duel, the music goes down once and stays
    local input=start("iron_chorus");local t=0;local list={}
    for _=1,math.floor(60/DT) do t=t+DT;input.duel=(t%3)<2.1;step(DT);list[#list+1]=music.state.chase_db end
    local reversals,last_dir=0,0
    for i=2,#list do local d=list[i]-list[i-1];local dir=d>1e-9 and 1 or d<-1e-9 and -1 or 0;if dir~=0 then if last_dir~=0 and dir~=last_dir then reversals=reversals+1 end;last_dir=dir end end
    check(reversals==0 and music.plan.name=="CHASE","an overtaking sequence every 3 s is one steady dip: no reversal of the level in a minute ("..reversals..")")
    music.stop_music();run(.3)
end

-- 6. the other ducks: the pit stop (6 dB since S4-34, the mix plan: it was 3) and the intro (3 dB) win, they never add --------------------------------------------------------------------------------------------------------------------------------
do
    local input=start("razorline_riot");input.duel=true;run(8)
    check(music.plan.name=="CHASE","(a duel)")
    local base=voice_level(music.state.current)
    music.duck(nil,"pit_service",true);run(2)
    close(db(music.state.duck),require("game.core.audio.mix_plan").CAUSES.pit.depth,.05,"the pit stop's duck is the mix plan's pit depth (-6 dB since S4-34, -3 dB before)")
    close(db(player.level(music.state)),-6,.1,"the music is at -6 dB in a pit stop during a duel, not -8.5 ("..db(player.level(music.state))..")")
    music.duck(nil,"pit_service",false);run(5)
    close(db(player.level(music.state)),mix.DEPTH_DB,.1,"the pit stop is over: the duel mix is what is left")
    -- a timed duck (the count, the last lap's flash) inside the duel: same rule
    music.duck(1.5);run(.7);check(db(player.level(music.state))<mix.DEPTH_DB-.4 and db(player.level(music.state))>-3.05,"a timed duck in a duel is 3 dB at the most ("..db(player.level(music.state))..")")
    run(3);close(db(player.level(music.state)),mix.DEPTH_DB,.1,"... and the duel mix again after it")
    check(base>0,"(the voice plays)")
    music.stop_music();run(.3)
end

-- 7. the last lap: the cue comes in under the duel mix, the cross-fade is untouched; a duel in the last lap is lowered less ----------------------------------------------------------------------------------------
for _,id in ipairs({"razorline_riot","cathedral_of_ash"}) do
    local input=start(id);input.duel=true;run(8)
    check(music.plan.name=="CHASE",id..": (a duel)")
    input.final=true;run(.05);music.enter_final_lap();run(.05)
    check(music.plan.name=="FINAL_LAP" and music.plan.chase,id..": the last lap outranks the duel and the duel stays its overlay")
    local before=music.state.chase_db
    local list=trace(1.5,nil)
    check(slope(list,DT)<=mix.MAX_UP+1e-9,id..": the target moves from "..before.." to "..mix.FINAL_DEPTH_DB.." with the slope of the way up")
    -- the cross-fade of the last lap: equal power, both voices under the same duel mix
    local worst,seen=0,false
    for _=1,math.floor(12/DT) do
        step(DT)
        local c,o=music.state.current,music.state.outgoing
        if c and o then
            seen=true;worst=math.max(worst,math.abs(c.weight^2+o.weight^2-1))
            if c.weight>.05 and o.weight>.05 then close(db(voice_level(c)),db(voice_level(o)),.001,id..": both voices of the fade have the same level on top of their own") end
        end
    end
    check(seen and worst<.02,id..": the cross-fade of the last lap is still equal power ("..worst..")")
    check(music.state.current.id==registry.tracks[id].final_lap,id..": the final-lap cue plays")
    run(2)
    close(music.state.chase_db,mix.FINAL_DEPTH_DB,.06,id..": in the last lap the duel lowers the music "..mix.FINAL_DEPTH_DB.." dB")
    -- the duel is gone in the last lap
    input.duel=false;run(16)
    close(music.state.chase_db,0,.06,id..": ... and it comes back when the duel is gone")
    music.stop_music();run(.3)
end

-- 8. a pause in the middle of the way down, of the plateau and of the way up: the music stands and goes on where it was ---------------------------------------------------------------------------------------------
do
    for _,case in ipairs({{"way down",3.0},{"plateau",8.0},{"way up",nil}}) do
        local input=start("machine_reign");input.duel=true
        if case[2] then run(case[2]) else run(8);input.duel=false;run(6.5) end
        local before=music.state.chase_db;local plan=music.plan.name
        input.paused=true;music.pause(true);run(60);local during=music.state.chase_db
        close(during,before,1e-12,case[1]..": the duel mix stands still while the race is paused")
        check(music.plan.name==plan,case[1]..": and so does the plan")
        input.paused=false;music.pause(false);run(.2)
        check(math.abs(music.state.chase_db-before)<=mix.MAX_DOWN*.21,case[1]..": it goes on from where it was, no jump ("..before.." -> "..music.state.chase_db..")")
        music.stop_music();run(.3)
    end
end

-- 9. a restart, the way to the menu and the Riff Rewind playback ------------------------------------------------------------------------------------------------------------------------------------------------
do
    local input=start("razorline_riot");input.duel=true;run(8)
    local before=music.state.chase_db
    check(before<mix.DEPTH_DB+.1,"(in a duel)")
    local gain_before=music.state.current.handle.gain
    music.restart_music();step(DT)
    local retiring=music.state.retiring and music.state.retiring[1]
    check(retiring~=nil,"(the old voice retires)")
    check(retiring.voice.handle.gain<=gain_before*1.01,"the voice that fades out after a restart in a duel keeps the duel mix: no step up of "..db(retiring.voice.handle.gain/gain_before).." dB")
    local list=trace(3,nil)                          -- the retry of the race: the plan is new, the voices fade, the duel mix lets go
    check(slope(list,DT)<=mix.MAX_UP+1e-9,"a restart in a duel: the duel mix releases with the slope of the way up, it does not snap ("..slope(list,DT)..")")
    check(music.state.chase_db>before,"... and it has let go")
    run(9);close(music.state.chase_db,0,.06,"... all the way")
    music.stop_music();run(.3)
    -- leaving the race: all voices stopped = nothing left for the next cue to start under
    local input2=start("razorline_riot");input2.duel=true;run(8)
    check(music.state.chase_db<mix.DEPTH_DB+.1,"(in a duel again)")
    music.stop_music();run(.05);check(music.state.chase==1 and music.state.chase_db==0,"a stopped soundtrack has no duel mix left")
    run(.3)
    -- the way to the menu: the voices are kept and fade, the duel mix releases
    local input3=start("razorline_riot");input3.duel=true;run(8)
    music.play_menu_music("metal");local l3=trace(14,nil)
    check(slope(l3,DT)<=mix.MAX_UP+1e-9 and math.abs(music.state.chase_db)<.06,"the way to the menu: the duel mix releases with the slope of the way up and is gone ("..music.state.chase_db..")")
    music.stop_music();run(.3)
    -- a Riff Rewind playback has no plan: no duel mix, whatever the input says
    local input4=start("razorline_riot");input4.duel=true;run(8)
    input4.playback=true;run(8)
    close(music.state.chase_db,0,.06,"a Rewind playback is not a duel")
    music.stop_music();run(.3)
    -- the flag has fallen for the music (the hook) but the plan has not read it yet: the results music is not under a duel
    local input6=start("razorline_riot");input6.duel=true;run(8)
    check(music.plan.name=="CHASE" and music.state.chase_db<mix.DEPTH_DB+.1,"(in a duel)")
    music.finish_race();local list6=trace(9,nil)
    check(music.mode=="results" and music.plan.name=="CHASE","(the plan has not seen the flag: still CHASE, the music is the results music)")
    check(music.state.chase_db>.4*mix.DEPTH_DB and slope(list6,DT)<=mix.MAX_UP+1e-9,"the results music is not under the duel mix: it lets go at the slope of the way up ("..music.state.chase_db..")")
    music.stop_music();run(.3)
    -- the development switch: the build without the mix
    music.chase_off=true
    local input5=start("razorline_riot");input5.duel=true;run(10)
    check(music.plan.name=="CHASE" and music.state.chase_db==0 and music.state.chase==1,"racing.music_chase=off: the plan says CHASE, the music is untouched")
    music.chase_off=nil
    music.stop_music();run(.3)
end

-- 10. random races: the plan's hysteresis against a music gain that follows it (the model and the plan, 15 minutes each, 10 ms) -----------------------------------------------------------------------------------
local seed
local function random() seed=(seed*48271)%2147483647;return seed/2147483647 end
-- the reversals of a level curve: the turning points of its legs of at least `min` dB (a zigzag); the legs down; the steepest slope over 0.5 s
local function summary(curve,dt)
    -- turning points with a prominence of 0.5 dB
    local turns,downs=0,{}
    local last,dir,low,high,high_i,low_i=curve[1],0,curve[1],curve[1],1,1
    for i=2,#curve do
        local v=curve[i]
        if v>high then high=v;high_i=i end
        if v<low then low=v;low_i=i end
        if dir>=0 and high-v>=.5 then       -- falling by 0.5 dB from the top: a turn (up -> down); the leg down starts at the top
            if dir==1 then turns=turns+1 end
            dir=-1;low=v;low_i=i;downs[#downs+1]=high_i*dt
        elseif dir<=0 and v-low>=.5 then
            if dir==-1 then turns=turns+1 end
            dir=1;high=v;high_i=i
        end
    end
    local steep=0;local k=math.floor(.5/dt+.5)
    for i=1+k,#curve do steep=math.max(steep,math.abs(curve[i]-curve[i-k])/(k*dt)) end
    -- most legs down in any 30 s
    local worst30=0;local j=1
    for i=1,#downs do while downs[i]-downs[j]>30 do j=j+1 end;worst30=math.max(worst30,i-j+1) end
    local low=0;for i=1,#curve do if curve[i]<=mix.DEPTH_DB/2 then low=low+1 end end
    return {turns=turns,downs=#downs,steep=steep,worst30=worst30,ducked=low/#curve}
end
-- one stream of the raw duel: `burst` decides how long it stays on and off
local function stream(burst,seconds)
    local list={};local on=false;local left=0
    for i=1,math.floor(seconds/DT) do
        if left<=0 then on=not on;left=burst(on)/DT end
        left=left-1;list[i]=on
    end
    return list
end
local STREAMS={
    flicker={function() return .02+random()*.1 end,900},                                       -- per-frame to 0.1 s
    rapid={function() return .3+random()*2.7 end,900},                                          -- a pass every few seconds: 0.3 to 3 s on and off
    pack={function(on) return on and 1+random()*14 or .5+random()*6 end,900},                  -- a pack: long duels with short gaps
    duels={function(on) return on and 5+random()*40 or 3+random()*30 end,900},                  -- the real field's rhythm (S4-28 engine run: phases 11 to 281 s, gaps 8 to 24 s)
}
-- the music gain for a raw duel stream: `naive` follows the raw duel at once with the event duck's time constant (what one more reason in the existing duck would be), else the plan and the model
local function gain_curve(raw,naive,hold)
    local curve={};local x=0;local held,left=0,0
    local plan=states.new("RACE");local input=race()
    for i=1,#raw do
        input.duel=raw[i]
        local target
        if naive then target=raw[i] and -3 or 0
        else states.step(plan,input,DT);target=mix.target(plan.name,plan.chase) end
        if hold and hold>0 and not naive then      -- evidence only (the sweep of the hold): the music stays down this long after the plan ended CHASE; the shipped model has none
            if target<0 then held,left=target,hold elseif left>0 then left=left-DT;target=held end
        end
        if naive then x=x+(target-x)*(1-math.exp(-DT/.12)) else x=mix.step(x,target,DT) end
        curve[i]=x
    end
    return curve
end
local report={}
for name,spec in pairs(STREAMS) do
    seed=11
    local rounds=12;local worst={turns=0,steep=0,worst30=0,downs=0};local naive_worst={turns=0,steep=0,worst30=0,downs=0};local total_turns,total_naive,minutes=0,0,0
    for _=1,rounds do
        local raw=stream(spec[1],spec[2])
        local a=summary(gain_curve(raw,false),DT);local b=summary(gain_curve(raw,true),DT)
        for k in pairs(worst) do worst[k]=math.max(worst[k],a[k]);naive_worst[k]=math.max(naive_worst[k],b[k]) end
        total_turns=total_turns+a.turns;total_naive=total_naive+b.turns;minutes=minutes+spec[2]/60
        check(a.steep<=mix.MAX_DOWN+1e-9,name..": the music never moves faster than "..mix.MAX_DOWN.." dB/s ("..a.steep..")")
    end
    report[name]={designed=worst,naive=naive_worst,turns_per_min=total_turns/minutes,naive_turns_per_min=total_naive/minutes}
    -- at most one duck per CHASE_DWELL + CHASE_REARM + CHASE_IN (14 s): three in any 30 s
    check(worst.worst30<=3,name..": at most three legs down in any 30 s ("..worst.worst30..")")
    check(total_turns/minutes<=2*60/(states.CHASE_DWELL+states.CHASE_REARM+states.CHASE_IN)+.001,name..": the level turns at most twice per 14 s ("..total_turns/minutes.." per minute)")
    if name=="flicker" then check(worst.turns==0,"flicker: the music never moves") end
    if name~="duels" then check(naive_worst.turns>=4*math.max(1,worst.turns) or naive_worst.turns>=40,name..": the music that follows the raw duel turns "..naive_worst.turns.." times in 15 minutes against "..worst.turns) end
end

if CHASE_SWEEP then
    print("# S4-30 sweep: 12 races of 15 minutes per stream, worst race of each; designed = the plan + the model, naive = the raw duel with the event duck's 0.12 s")
    local names={};for n in pairs(report) do names[#names+1]=n end;table.sort(names)
    for _,n in ipairs(names) do
        local r=report[n]
        print(string.format("%-8s designed: turns %3d, legs down %3d, worst 30 s %d, steepest %.2f dB/s | naive: turns %4d, legs down %4d, worst 30 s %2d, steepest %.2f dB/s | turns/min %.2f vs %.2f",n,r.designed.turns,r.designed.downs,r.designed.worst30,r.designed.steep,r.naive.turns,r.naive.downs,r.naive.worst30,r.naive.steep,r.turns_per_min,r.naive_turns_per_min))
    end
end

-- 11. every track has the same behaviour: the duel mix is a property of the mix, not of a song (no registry key, no file) ----------------------------------------------------------------------------------------------
for _,id in ipairs(TRACKS) do
    local t=registry.tracks[id]
    check(t.chase==nil and t.chase_db==nil,id..": the duel mix is no registry data")
end

if CHASE_SWEEP then
    -- the plan's hysteresis (S4-28: 2 s in, 4 s out, 6 s dwell, 6 s re-arm) against its neighbours, on the same streams: how often the music turns, how many legs down in 30 s, how long the music is lowered
    local saved={states.CHASE_IN,states.CHASE_OUT,states.CHASE_DWELL,states.CHASE_REARM}
    print("# plan hysteresis (in/out/dwell/rearm), 12 races of 15 minutes per stream: turns per minute | legs down in the worst 30 s | share of the time the music is down by half the depth or more")
    for _,v in ipairs({{1,2,3,0},{1,2,3,3},{2,4,6,0},{2,4,6,3},{2,4,6,6},{2,4,6,10},{3,6,8,8},{3,6,10,12}}) do
        states.CHASE_IN,states.CHASE_OUT,states.CHASE_DWELL,states.CHASE_REARM=v[1],v[2],v[3],v[4]
        local line={}
        for _,name in ipairs({"rapid","pack","duels"}) do
            seed=11;local spec=STREAMS[name];local turns,minutes,w30,low=0,0,0,0
            for _=1,12 do
                local a=summary(gain_curve(stream(spec[1],spec[2]),false),DT)
                turns=turns+a.turns;minutes=minutes+spec[2]/60;w30=math.max(w30,a.worst30);low=low+a.ducked
            end
            line[#line+1]=string.format("%s %.2f | %d | %.0f %%",name,turns/minutes,w30,100*low/12)
        end
        print(string.format("%d/%d/%d/%d%s  %s",v[1],v[2],v[3],v[4],(v[1]==2 and v[2]==4 and v[3]==6 and v[4]==6) and " (S4-28)" or "         ",table.concat(line,"   ")))
    end
    states.CHASE_IN,states.CHASE_OUT,states.CHASE_DWELL,states.CHASE_REARM=saved[1],saved[2],saved[3],saved[4]
    -- the hold of the mix itself (the plan as in S4-28): the music stays down this long after the plan ended CHASE
    print("# hold of the duel mix after the end of CHASE (the plan as in S4-28), same streams and columns")
    for _,hold in ipairs({0,2,4,6,8,10}) do
        local line={}
        for _,name in ipairs({"rapid","pack","duels"}) do
            seed=11;local spec=STREAMS[name];local turns,minutes,w30,low=0,0,0,0
            for _=1,12 do
                local a=summary(gain_curve(stream(spec[1],spec[2]),false,hold),DT)
                turns=turns+a.turns;minutes=minutes+spec[2]/60;w30=math.max(w30,a.worst30);low=low+a.ducked
            end
            line[#line+1]=string.format("%s %.2f | %d | %.0f %%",name,turns/minutes,w30,100*low/12)
        end
        print(string.format("hold %2d s  %s",hold,table.concat(line,"   ")))
    end
end

print(string.format("MUSIC CHASE PASS: %d checks",checks))
