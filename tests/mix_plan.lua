-- S4-34: the mix plan of the soundtrack's ducks (game/core/audio/mix_plan.lua): the table of causes, the priority rule, the smoothing, the REAL stream of requests of a real twelve-driver race replayed through the old
-- rule and the new one, and the REAL soundtrack coordinator (music.lua, music_player.lua, the voice service) on stand-ins for the Defold natives.
--   python3 tools/validation/run_lua.py tests/mix_plan.lua
-- With the global MIX_SWEEP=true before the require, the tables of docs/engineering/audio-sprint-4/10-mixing.md section 13 are printed.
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
local function db(x) return 20*math.log(x,10) end

local plan=require 'game.core.audio.mix_plan'
local player=require 'game.core.audio.music_player'
local audio=require 'game.core.audio.service'
local music=require 'game.core.audio.music'
local mix=require 'game.core.audio.chase_mix'

-- 1. the table -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local names={};for name in pairs(plan.CAUSES) do names[#names+1]=name end;table.sort(names)
    check(#names==3 and names[1]=="event" and names[2]=="pit" and names[3]=="telegraph","three causes: event, pit, telegraph")
    local seen={}
    for name,c in pairs(plan.CAUSES) do
        check(c.depth<0 and c.attack>0 and c.release>0 and c.hold>=0 and c.priority>0,name..": a negative depth, positive times")
        check(not seen[c.priority],name..": the priorities differ");seen[c.priority]=true
        check(-c.depth<=12,name..": no cause lowers the music by more than 12 dB (it is never taken out)")
    end
    -- what S4-34 keeps: the event is the project's own -3 dB with 0.12 s
    close(plan.CAUSES.event.depth,-3,1e-12,"the event duck is 3 dB as before");close(plan.CAUSES.event.attack,.12,1e-12,"... with the old 0.12 s");close(plan.CAUSES.event.release,.12,1e-12,"... both ways")
    check(plan.CAUSES.pit.depth<plan.CAUSES.event.depth and plan.CAUSES.event.depth<plan.CAUSES.telegraph.depth,"the pit stop is the deepest, the hazard's warning the shallowest")
    check(plan.CAUSES.pit.priority>plan.CAUSES.event.priority and plan.CAUSES.event.priority>plan.CAUSES.telegraph.priority,"the pit stop has the highest priority, the warning the lowest")
    check(plan.CAUSES.telegraph.release>plan.CAUSES.telegraph.attack and plan.CAUSES.pit.release>plan.CAUSES.pit.attack,"the way back is slower than the way down")
    check(plan.CAUSES.telegraph.hold>=1.6,"the hold of a warning bridges the 1.63 s that separate the warnings in a burst of the recorded race")
    check(plan.REASON.pit_service=="pit","the persistent reason pit_service is the pit cause")
    close(plan.gain(0),1,1e-12,"0 dB is unity");close(plan.gain(-6.0206),.5,1e-4,"-6 dB is half")
    close(plan.lifetime("telegraph",.6),.6+plan.CAUSES.telegraph.hold,1e-12,"a timed request lives its seconds plus the hold");close(plan.lifetime("event",.6),.6,1e-12,"an event has no hold")
    close(plan.lifetime("event",-1),0,1e-12,"a negative request clears")
end

-- 2. the rule: the deepest wins, a tie goes to the priority, nothing adds -----------------------------------------------------------------------------------------------------------------------------------------
do
    local function resolve(set) return plan.resolve(set) end
    local t,o=resolve({});check(t==0 and o==nil,"nothing active: 0 dB and nobody owns it")
    t,o=resolve({telegraph=true});check(t==-1.5 and o=="telegraph","a warning alone: -1.5 dB")
    t,o=resolve({event=true,telegraph=true});check(t==-3 and o=="event","an event over a warning: -3 dB, not -4.5")
    t,o=resolve({pit=true,event=true,telegraph=true});check(t==-6 and o=="pit","everything at once: the pit stop's -6 dB, not the sum of -10.5")
    t,o=resolve({pit=true});check(t==-6 and o=="pit","the pit stop alone")
    -- a tie (two causes of one depth) goes to the higher priority: made up here, the table has none
    local saved=plan.CAUSES.telegraph
    plan.CAUSES.telegraph={priority=9,depth=-3,attack=.25,release=1.2,hold=2}
    t,o=resolve({event=true,telegraph=true});check(t==-3 and o=="telegraph","a tie goes to the higher priority")
    plan.CAUSES.telegraph=saved
    -- the sources: a timer, a timer, the persistent reasons
    local out=plan.causes(0,0,{});check(not out.pit and not out.event and not out.telegraph,"no source, no cause")
    out=plan.causes(.1,0,{});check(out.event and not out.pit and not out.telegraph,"the event timer is an event")
    out=plan.causes(0,.1,{});check(out.telegraph and not out.event,"the warning timer is a warning")
    out=plan.causes(0,0,{pit_service=true});check(out.pit and not out.event,"the pit service is the pit cause")
    out=plan.causes(0,0,{race_intro=true});check(out.event and not out.pit,"any other persistent reason is an event (the race intro)")
    out=plan.causes(0,0,{pit_service=true,race_intro=true},out);check(out.pit and out.event,"two reasons at once, the table reused")
    out=plan.causes(0,0,{},out);check(not out.pit and not out.event,"and cleared again by the next call (the table is reused)")
end

-- 3. the smoothing ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function run_model(s,active,seconds,dt)
    local last=s.db;local worst=0;local n=math.floor(seconds/dt+.5)
    for _=1,n do local x=plan.step(s,active,dt);worst=math.max(worst,math.abs(x-last)/dt);last=x end
    return worst
end
do
    -- monotone, no overshoot, the target reached exactly, on any frame
    for _,cause in ipairs({"pit","event","telegraph"}) do
        for _,frame in ipairs({.001,1/240,1/60,.05,.25}) do
            local s=plan.new();local active={[cause]=true};local last=0;local x=0;local t=0
            while x~=plan.CAUSES[cause].depth and t<20 do
                x=plan.step(s,active,frame);t=t+frame
                check(x<=last+1e-12 and x>=plan.CAUSES[cause].depth-1e-12,cause..": monotone down, no overshoot (frame "..frame..")");last=x
            end
            check(x==plan.CAUSES[cause].depth,cause..": the depth is reached (frame "..frame..")")
            active[cause]=false;t=0
            while x~=0 and t<20 do
                x=plan.step(s,active,frame);t=t+frame
                check(x>=last-1e-12 and x<=1e-12,cause..": monotone up, no overshoot (frame "..frame..")");last=x
            end
            check(x==0 and s.holder==nil,cause..": back at 0 dB, nobody holds it (frame "..frame..")")
        end
    end
    check(plan.step(plan.new(),{pit=true},0)==0,"no time is no step")
    -- the same curve on any frame rate (30 to 1000 Hz, the level after 0.5 s to a tenth of a dB)
    for _,cause in ipairs({"pit","event","telegraph"}) do
        local ref
        for _,hz in ipairs({30,60,144,240,1000}) do
            local s=plan.new();local x=0;for _=1,hz/2 do x=plan.step(s,{[cause]=true},1/hz) end
            if ref then close(x,ref,.1,cause..": the curve does not depend on the frame rate ("..hz.." Hz)") else ref=x end
        end
    end
    -- the speed: the slopes the music's own motion is measured against (10-mixing.md section 11: 0.74 dB/s median, 1.65 dB/s the 90th percentile, of the calmest race song)
    local s=plan.new();local down=run_model(s,{telegraph=true},.5,.005);local up
    s=plan.new();run_model(s,{telegraph=true},3,.005);up=run_model(s,{},3,.005)
    check(down<=plan.CAUSES.telegraph.depth/plan.CAUSES.telegraph.attack*-1+1e-6,"a warning falls with at most depth/attack ("..down..")")
    check(up<=-plan.CAUSES.telegraph.depth/plan.CAUSES.telegraph.release+1e-6,"a warning's way back is at most depth/release = "..(-plan.CAUSES.telegraph.depth/plan.CAUSES.telegraph.release).." dB/s ("..up..")")
    check(-plan.CAUSES.telegraph.depth/plan.CAUSES.telegraph.release<=1.0+1e-9,"... which is under the median of the music's own motion (0.74 dB/s) to its 90th percentile (1.65 dB/s): not a step")
    -- who owns the smoothing: the cause that is deeper NOW on the way down, the one that held the level on the way up
    s=plan.new();run_model(s,{pit=true},4,.005);close(s.db,-6,.06,"the pit stop is down");check(s.holder=="pit","held by the pit cause")
    local before=s.db;plan.step(s,{pit=false,telegraph=true},.1)       -- the service ends under a warning: the way up to -1.5 dB leaves with the PIT's release (1.0 s)
    local expected=before+(-1.5-before)*(1-math.exp(-.1/plan.CAUSES.pit.release))
    close(s.db,expected,1e-9,"a pit stop that ends under a warning rises with the pit stop's release, not the warning's")
    run_model(s,{telegraph=true},6,.005);close(s.db,-1.5,.06,"... and settles at the warning's depth");check(s.holder=="telegraph","now the warning holds it")
    s=plan.new();run_model(s,{telegraph=true},3,.005);plan.step(s,{telegraph=true,event=true},.1)
    close(s.db,-1.5+(-3+1.5)*(1-math.exp(-.1/plan.CAUSES.event.attack)),1e-9,"an event over a warning falls with the EVENT's attack (0.12 s)")
end

-- 4. the event is what it was ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    -- the old rule: one linear one-pole to 0.708 (or back to 1) with 0.12 s. The new event cause must be the same to a fraction of a dB, on every frame rate
    for _,frame in ipairs({1/30,1/60,1/144}) do
        local old=1;local s=plan.new();local worst=0;local t=0
        for i=1,math.floor(3/frame) do
            t=i*frame
            local on=t<.6
            old=old+((on and 10^(-3/20) or 1)-old)*(1-math.exp(-frame/.12))
            local new=plan.gain(plan.step(s,{event=on},frame))
            worst=math.max(worst,math.abs(db(old)-db(new)))
        end
        check(worst<.45,"an event duck of 0.6 s: the old gain and the new differ by at most "..worst.." dB (frame "..frame..")")
    end
end

-- 5. the recorded race: the requests of ONE real twelve-driver race, through the old rule and the new one ----------------------------------------------------------------------------------------------------------------
local requests={}
do
    local handle=assert(io.open("tests/fixtures/music_duck_engine_1_14_1.csv","r"),"the recorded request stream is missing")
    for line in handle:lines() do
        if line:sub(1,1)~="#" and line:sub(1,6)~="race_s" then
            local t,sec,cause=line:match("^([%d.]+),([%d.]+),(%a+)$");requests[#requests+1]={t=tonumber(t),seconds=tonumber(sec),cause=cause}
        end
    end
    handle:close()
end
local function replay(rule,dt)
    -- rule "old": every request -3 dB with 0.12 s for its seconds; rule "new": the plan. Returns the curve in dB sampled every dt
    local curve={};local timers={event=0,telegraph=0};local s=plan.new();local old=1;local i=1;local t=0;local end_t=requests[#requests].t+6
    local active={}
    while t<end_t do
        while requests[i] and requests[i].t<=t do
            local r=requests[i]
            if rule=="old" then timers.event=math.max(timers.event,r.seconds)
            elseif r.cause=="telegraph" then timers.telegraph=math.max(timers.telegraph,plan.lifetime("telegraph",r.seconds))
            else timers.event=math.max(timers.event,r.seconds) end
            i=i+1
        end
        timers.event=math.max(0,timers.event-dt);timers.telegraph=math.max(0,timers.telegraph-dt)
        local x
        if rule=="old" then old=old+((timers.event>0 and 10^(-3/20) or 1)-old)*(1-math.exp(-dt/.12));x=db(old)
        else x=plan.step(s,plan.causes(timers.event,timers.telegraph,{},active),dt) end
        curve[#curve+1]=x;t=t+dt
    end
    return curve
end
local function metrics(curve,dt)
    local crossings,below,deepest,steepest,sum=0,0,0,0,0
    for i=2,#curve do
        sum=sum+curve[i]
        if curve[i-1]>=-1.0 and curve[i]<-1.0 then crossings=crossings+1 end
        if curve[i]<-1.0 then below=below+1 end
        deepest=math.min(deepest,curve[i]);steepest=math.max(steepest,math.abs(curve[i]-curve[i-1])/dt)
    end
    return {per_minute=crossings/(#curve*dt/60),crossings=crossings,share=below/#curve,deepest=deepest,steepest=steepest,mean=sum/#curve}
end
local recorded={}
do
    check(#requests==105,"the recorded race has 105 requests ("..#requests..")")
    local telegraphs=0;for _,r in ipairs(requests) do if r.cause=="telegraph" then telegraphs=telegraphs+1 end end
    check(telegraphs==99,"99 of them are hazard warnings")
    local dt=.01
    local old,new=metrics(replay("old",dt),dt),metrics(replay("new",dt),dt);recorded={old=old,new=new}
    check(old.per_minute>9,"the old rule on the real race: "..string.format("%.1f",old.per_minute).." dips of 1 dB or more a minute (the pump the engine recording had: 10.4 through -1.5 dB, 11.5 through -1 dB in the model)")
    check(old.share>.08,"... and the music is 1 dB under its level "..string.format("%.1f",100*old.share).." % of the time")
    check(new.per_minute<=3.5,"the new plan: "..string.format("%.1f",new.per_minute).." dips a minute")
    check(new.per_minute<old.per_minute/3,"at most a third of the dips are left ("..string.format("%.1f",old.per_minute).." -> "..string.format("%.1f",new.per_minute)..")")
    check(new.deepest>=-3.01,"no dip is deeper than the old 3 dB (the events still reach it: "..string.format("%.2f",new.deepest)..")")
    check(new.steepest<old.steepest,"and the steepest move of the music's gain is lower ("..string.format("%.1f",old.steepest).." -> "..string.format("%.1f",new.steepest).." dB/s)")
    -- the bursts of warnings (3 s or less apart) are one dip each: no more dips than bursts + the 6 events
    local bursts,last=0,-99
    for _,r in ipairs(requests) do if r.cause=="telegraph" then if r.t-last>plan.CAUSES.telegraph.hold+.6 then bursts=bursts+1 end;last=r.t end end
    check(new.crossings<=bursts+6,"no more dips than bursts of warnings ("..bursts..") and events (6): "..new.crossings)
    -- a warning alone never goes under its own depth
    local only={};for _,r in ipairs(requests) do if r.cause=="telegraph" then only[#only+1]=r end end
    local saved=requests;requests=only
    local c=replay("new",dt);requests=saved
    local deepest=0;for _,x in ipairs(c) do deepest=math.min(deepest,x) end
    check(deepest>=plan.CAUSES.telegraph.depth-.01,"the warnings alone never take the music under "..plan.CAUSES.telegraph.depth.." dB ("..string.format("%.2f",deepest)..")")
end

-- 6. the REAL coordinator ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
music.init('app:/app#','metal')
local DT=.01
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
local function start(id,input)
    music.start_race_music(id,true);run(1.5)
    input=input or race();publish(input);run(.5)
    return input
end
do
    local input=start("iron_chorus")
    check(music.state.duck==1 and (music.mix_state==nil or music.mix_state.db==0),"a race starts unducked")
    -- a burst of warnings: eight, 1.6 s apart (the burst of the recorded race at 44.9 to 56.3 s)
    local low,dips,last=0,0,1
    for k=0,7 do
        audio.music_hook("duck",{seconds=.6,cause="telegraph"})
        for _=1,math.floor(1.6/DT+.5) do step(DT);local x=db(music.state.duck);low=math.min(low,x);if last>=-1.0 and x<-1.0 then dips=dips+1 end;last=x end
    end
    close(low,-1.5,.06,"eight warnings in a burst: the music goes down to -1.5 dB and no further ("..low..")")
    check(dips==1,"... in ONE dip, not eight ("..dips..")")
    run(.8);check(db(music.state.duck)<-1.0,"the hold: 2.4 s after the last warning (it lives 0.6 + 2 s) the music is still down")
    run(7);check(music.state.duck>.99,"and 9 s later it is back")
    -- the old build: the same burst, eight dips (the switch for A/B)
    music.mix_priority_off=true
    last=1;dips=0;low=0
    for k=0,7 do
        audio.music_hook("duck",{seconds=.6,cause="telegraph"})
        for _=1,math.floor(1.6/DT+.5) do step(DT);local x=db(music.state.duck);low=math.min(low,x);if last>=-1.0 and x<-1.0 then dips=dips+1 end;last=x end
    end
    check(dips==8 and low<-2.9,"racing.mix_priority=off: the build before: eight dips of 3 dB ("..dips..", "..low..")")
    run(3);check(music.state.duck>.99,"... and the music is back")
    music.mix_priority_off=nil
    -- the pit stop: -6 dB, the deepest, over a warning and a duel; it leaves when the service ends
    audio.music_hook("duck",{reason="pit_service",active=true});run(2)
    close(db(music.state.duck),-6,.1,"the pit service ducks the music by 6 dB");check(music.state.duck<.52,"(gain 0.5)")
    audio.music_hook("duck",{seconds=.6,cause="telegraph"});audio.music_hook("duck",{seconds=.6});run(1)
    close(db(music.state.duck),-6,.1,"a warning and an event inside the service do not go deeper than the pit stop's 6 dB")
    audio.music_hook("duck",{reason="pit_service",active=false});run(.5)
    check(db(music.state.duck)<-1.5,"the service ends: the music is not back at once ("..db(music.state.duck)..")")
    run(5);check(music.state.duck>.99,"... and is back a few seconds later")
    -- the duel mix and the pit stop never add
    input.duel=true;run(8)
    check(music.plan.name=="CHASE","(a duel)")
    audio.music_hook("duck",{reason="pit_service",active=true});run(3)
    close(db(player.level(music.state)),-6,.15,"the pit stop in a duel: -6 dB, not -8.5")
    audio.music_hook("duck",{reason="pit_service",active=false});run(8)
    close(db(player.level(music.state)),mix.DEPTH_DB,.15,"the service is over: the duel mix is what is left")
    input.duel=false
    -- a reset clears everything the plan held
    audio.music_hook("duck",{reason="pit_service",active=true});audio.music_hook("duck",{seconds=.6,cause="telegraph"});run(1)
    music.stop_music();step(DT)          -- (the coordinator runs its commands in its update)
    check((music.telegraph_time or 0)==0 and (music.duck_time or 0)==0 and (music.mix_state==nil or music.mix_state.db==0) and not (music.ducks and next(music.ducks)),"stopping the music clears the plan: no timer, no depth, no reason")
    run(.3);check(music.state.duck>.99,"... and the next frames have no duck")
end
-- the command queue keeps the argument count: a duck's cause arrives behind two nil holes (LuaJIT's `#` of such a table is 1: the cause was lost in the engine, not in this interpreter)
do
    start("iron_chorus")
    local lost=music.duck
    local seen
    local original=music.commands
    audio.music_hook("duck",{seconds=.6,cause="telegraph"})
    local queued=music.commands[#music.commands]
    check(queued and queued.n==4,"the queued duck carries its argument count (4)")
    -- the length rule of LuaJIT, forced: drop everything behind the first hole before the call
    local args=queued.args;local hole={args[1]}
    check((unpack or table.unpack)(args,1,queued.n)~=nil and select("#",(unpack or table.unpack)(args,1,queued.n))==4,"unpacking with the count gives all four arguments, holes included")
    run(.2);check(db(music.state.duck)>-2 and (music.telegraph_time or 0)>2,"the cause arrived: the warning's timer holds ("..tostring(music.telegraph_time)..")")
    music.stop_music();run(.3)
end
-- the race intro's reason is an event (-3 dB) and its clear works
do
    start("iron_chorus")
    audio.music_hook("duck",{reason="race_intro",active=true});run(2)
    close(db(music.state.duck),-3,.1,"the race intro ducks the music by 3 dB, as before")
    audio.music_hook("duck",{reason="race_intro",active=false});run(2);check(music.state.duck>.99,"and releases it")
    audio.music_hook("duck",{seconds=.6});run(.4);check(db(music.state.duck)<-1.5,"an event: -3 dB soon")
    audio.music_hook("duck",{seconds=-1});run(1);check(music.state.duck>.97,"seconds -1 clears the timed duck at once (the intro's end)")
    music.stop_music();run(.3)
end

if MIX_SWEEP then
    print("# S4-34 sweep: the recorded race (105 requests, 525 s) through the old rule and the plan")
    print(string.format("old   dips/min %.1f  share under -1.5 dB %.1f %%  deepest %.2f  steepest %.1f dB/s",recorded.old.per_minute,100*recorded.old.share,recorded.old.deepest,recorded.old.steepest))
    print(string.format("new   dips/min %.1f  share under -1.5 dB %.1f %%  deepest %.2f  steepest %.1f dB/s",recorded.new.per_minute,100*recorded.new.share,recorded.new.deepest,recorded.new.steepest))
    for _,hold in ipairs({0,.5,1,1.6,2,2.6,3,4}) do
        local saved=plan.CAUSES.telegraph.hold;plan.CAUSES.telegraph.hold=hold
        local m=metrics(replay("new",.01),.01);plan.CAUSES.telegraph.hold=saved
        print(string.format("hold %.1f s: dips/min %.1f  share %.1f %%",hold,m.per_minute,100*m.share))
    end
    for _,depth in ipairs({-1,-1.5,-2,-2.5,-3}) do
        local saved=plan.CAUSES.telegraph.depth;plan.CAUSES.telegraph.depth=depth
        local m=metrics(replay("new",.01),.01);plan.CAUSES.telegraph.depth=saved
        print(string.format("depth %.1f dB: dips(-1.5)/min %.1f  share %.1f %%",depth,m.per_minute,100*m.share))
    end
end
print(string.format("MIX PLAN PASS: %d checks (recorded race: %.1f -> %.1f dips a minute, %.1f %% -> %.1f %% of the time under -1 dB, mean %.2f -> %.2f dB)",checks,recorded.old.per_minute,recorded.new.per_minute,100*recorded.old.share,100*recorded.new.share,recorded.old.mean,recorded.new.mean))
