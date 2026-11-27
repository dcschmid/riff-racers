-- S4-35: the audio options of the player (game/core/audio/access.lua): the model (defaults, mapping, blending), what each option does to a voice (the REAL registry, the REAL service on stand-ins for the Defold
-- natives), what it does to the soundtrack's ducks (the REAL coordinator), and what happens when the options do not exist (the schema of Sprint 2 has none of them yet).
--   python3 tools/validation/run_lua.py tests/audio_access.lua
-- With the global ACCESS_TABLE=true before the require, the table of the sounds that REDUCED DYNAMICS turns down (docs/engineering/audio-sprint-4/11-accessibility.md section 5) is printed.
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
local controls,callbacks,created,paused,plays,gains,pans={},{},0,{},{},{},{}
local scope='shell'
local function shell_only() assert(scope=='shell','native shell object accessed from race collection') end
go={set=function(url,key,value) shell_only();controls[url]=controls[url] or {};controls[url][key]=value end,delete=shell_only}
local play_id=0
sound={set_group_gain=function() end,
    play=function(url,options,callback) play_id=play_id+1;controls[url]={options=options};plays[#plays+1]={url=url,options=options,id=play_id,callback=callback};return play_id end,
    stop=function() end,pause=function(url,value) paused[url]=value end,
    set_gain=function(url,value,options) gains[#gains+1]={url=url,value=value,id=options and options.play_id} end,
    set_pan=function(url,value,options) pans[#pans+1]={url=url,value=value,id=options and options.play_id} end}
collectionfactory={load=function(url,callback) callbacks[#callbacks+1]={url,callback} end,create=function() shell_only();created=created+1;return {['/music']='object'..created} end,unload=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number" and math.abs(a-b)<=(eps or 1e-9),(why or "").." ("..tostring(a).." / "..tostring(b)..")") end
local function db(x) return 20*math.log(x,10) end
local function clear(list) for i=#list,1,-1 do list[i]=nil end end

local access=require 'game.core.audio.access'
local registry=require 'game.content.audio.sounds'
local service=require 'game.core.audio.service'
local voices=service.voices
local plan=require 'game.core.audio.mix_plan'
local mix=require 'game.core.audio.chase_mix'

-- 1. the model: defaults, mapping, precedence ------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    check(access.state.dynamics==0 and access.state.width==1,"the state starts as before S4-35: full width, no reduction")
    access.clear();access.read()
    check(access.target.dynamics==0 and access.target.width==1 and access.target.trim.engines==1,"without options, preferences or switches the target is the default")
    -- names and numbers
    access.set{dynamics="strong",width="centre",engine="60%"};access.read()
    check(access.target.dynamics==1 and access.target.width==0 and math.abs(access.target.trim.engines-.6)<1e-12,"the names are read in any case, the engine level as a percent")
    access.set{dynamics="MODERATE",width="NARROW",engine=.4};access.read()
    check(access.target.dynamics==.5 and access.target.width==.5 and access.target.trim.engines==.4,"MODERATE .5, NARROW .5, a number is a number")
    access.set{dynamics=7,width=-3,engine=1e9};access.read()
    check(access.target.dynamics==1 and access.target.width==0 and access.target.trim.engines==1,"numbers are limited to 0 to 1")
    access.set{dynamics="LOUD",width="WIDE",engine="loud"};access.read()
    check(access.target.dynamics==0 and access.target.width==1 and access.target.trim.engines==1,"an unknown word is the default, not an error")
    access.set{dynamics=0/0,width=0/0};access.read()
    check(access.target.dynamics==0 and access.target.width==1,"NaN is the default")
    -- the override is partial and can be taken away
    access.set{width="CENTRE"};access.read()
    check(access.target.width==0 and access.target.dynamics==0,"a field that is not overridden stays at its default")
    access.set(nil);access.read();check(access.target.width==1,"set(nil) takes the override away")
    access.set{width="CENTRE"};access.clear();access.read();check(access.target.width==1,"clear() too")
    -- the trims of the API
    access.set_trim("environment",.5);access.read();close(access.target.trim.environment,.5,1e-12,"a trim for another bus")
    access.set_trim("environment",nil);access.read();check(access.target.trim.environment==nil,"and gone again")
    access.set_trim("engines",.3);access.read();close(access.target.trim.engines,.3,1e-12,"the API's trim of the engines beats the option's")
    access.set_trim("engines",nil);access.read();check(access.target.trim.engines==1,"... until it is taken away")
    access.set_trim("crowd",0/0);access.set_trim("crowd","x");access.read();check(access.target.trim.crowd==nil,"a stray value is ignored")
    access.set_trim("crowd",5);access.read();check(access.target.trim.crowd==1,"a trim is limited to 0 to 1")
    access.set_trim("crowd",nil)
    access.clear();access.read()
end

-- 2. the preferences: read only where the schema has the key ----------------------------------------------------------------------------------------------------------------------------------------------------
do
    local saved_schema,saved_runtime=package.loaded["game.core.preferences.schema"],package.loaded["game.core.preferences.runtime"]
    local store={}
    local prefs={get=function(id) assert(store[id]~=nil or id=="audio.broken","unknown "..id);if id=="audio.broken" then error("boom") end return store[id] end}
    package.loaded["game.core.preferences.runtime"]=prefs
    -- the schema of today: none of the three keys: nothing is asked (an unknown key would raise)
    package.loaded["game.core.preferences.schema"]={by_id={["audio.master"]=true}}
    access.clear();access.read()
    check(access.target.dynamics==0 and access.target.width==1 and access.target.trim.engines==1,"the schema without the keys: the defaults, nothing asked, nothing raised")
    -- the schema of the handoff: the three keys exist
    package.loaded["game.core.preferences.schema"]={by_id={["audio.reduced_dynamics"]=true,["audio.stereo_width"]=true,["audio.engine_level"]=true}}
    store["audio.reduced_dynamics"]="STRONG";store["audio.stereo_width"]="NARROW";store["audio.engine_level"]="80%"
    access.read()
    check(access.target.dynamics==1 and access.target.width==.5 and math.abs(access.target.trim.engines-.8)<1e-12,"the options of the preferences are read")
    store["audio.stereo_width"]="CENTRE";access.read();check(access.target.width==0,"a change of the preference is read at the next frame")
    -- an override beats the preference, a development switch sits between
    access.set{width="FULL"};access.read();check(access.target.width==1,"the override beats the preference")
    access.clear()
    -- a preference that raises, a value of the wrong kind
    local original=access.KEYS.width;access.KEYS.width="audio.broken"
    package.loaded["game.core.preferences.schema"].by_id["audio.broken"]=true
    access.read();check(access.target.width==1,"a preference that raises is the default")
    access.KEYS.width=original
    store["audio.reduced_dynamics"]=true;store["audio.engine_level"]={};access.read()
    check(access.target.dynamics==0 and access.target.trim.engines==1,"a value of the wrong kind is the default")
    package.loaded["game.core.preferences.schema"],package.loaded["game.core.preferences.runtime"]=saved_schema,saved_runtime
    access.clear();access.read()
end

-- 3. the blend: a toggle is a ramp, not a step ----------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local function reset() access.clear();access.settle();access.version=0 end
    reset()
    access.set{width="CENTRE",dynamics="STRONG",engine=.4}
    for _,frame in ipairs({.001,1/240,1/60,1/30,.05,.25}) do
        reset();access.set{width="CENTRE",dynamics="STRONG",engine=.4}
        local last=1;local lastd=0;local lastt=1;local t=0;local worst=0
        while t<10 and not (access.state.width==0 and access.state.dynamics==1 and access.state.trim.engines==.4) do
            access.update(frame);t=t+frame
            check(access.state.width<=last+1e-12 and access.state.width>=-1e-12,"the width falls monotone, no overshoot (frame "..frame..")")
            check(access.state.dynamics>=lastd-1e-12 and access.state.dynamics<=1+1e-12,"the amount rises monotone")
            check(access.state.trim.engines<=lastt+1e-12 and access.state.trim.engines>=.4-1e-12,"the engine trim falls monotone")
            worst=math.max(worst,math.abs(access.state.width-last)/frame);last,lastd,lastt=access.state.width,access.state.dynamics,access.state.trim.engines
        end
        check(access.state.width==0 and access.state.dynamics==1 and access.state.trim.engines==.4,"the targets are reached exactly (frame "..frame..")")
        check(t<=4,"in under four seconds ("..t..")")
        check(worst<=1/access.TAU+1e-6,"the slope never exceeds 1/TAU: no step (frame "..frame..": "..worst..")")
    end
    -- the same curve on every frame rate: the state after 0.5 s
    local ref
    for _,hz in ipairs({30,60,144,240,1000}) do
        reset();access.set{width="CENTRE"};for _=1,hz/2 do access.update(1/hz) end
        if ref then close(access.state.width,ref,.01,"the blend does not depend on the frame rate ("..hz.." Hz)") else ref=access.state.width end
    end
    close(ref,math.exp(-.5/access.TAU),.01,"after 0.5 s the width is e^(-0.5/TAU) of the way")
    -- 90 % of the way in about 0.58 s
    reset();access.set{width="CENTRE"};local t=0;while access.state.width>.1 do access.update(.001);t=t+.001 end
    close(t,access.TAU*math.log(10),.01,"90 % of the way after TAU * ln 10 = 0.58 s")
    -- the version moves only while the state moves
    reset();local v=access.version;access.update(1);check(access.version==v,"nothing to change: the version does not move (the service does no work)")
    access.set{width="NARROW"};access.update(.1);check(access.version>v,"a change moves the version")
    v=access.version;for _=1,40 do access.update(.25) end;check(access.state.width==.5,"(settled)");v=access.version;access.update(.25);check(access.version==v,"settled: still")
    -- settle() has no ramp
    reset();access.set{width="CENTRE",engine=.2};access.settle();check(access.state.width==0 and access.state.trim.engines==.2,"settle(): at once")
    access.clear();access.settle()
    -- no time is no step
    reset();access.set{width="CENTRE"};access.update(0);check(access.state.width==1,"a frame of 0 s is no step")
    reset()
end

-- 4. what the options do to a voice ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local reduced={}
do
    access.clear();access.settle()
    -- defaults: every voice's factor is 1 EXACTLY (the sound is as before S4-35)
    local n=0
    for id,def in pairs(registry) do n=n+1;check(access.voice_factor(def)==1,"default factor of "..id.." is exactly 1") end
    check(n>=130,"all registry entries were looked at ("..n..")")
    check(access.voice_factor(nil)==1,"no registry entry: 1")
    check(access.pan(.7)==.7 and access.pan(-1)==-1,"default pan is untouched")
    close(access.duck_scale(),1,0,"default duck scale");close(access.energy_scale(),1,0,"default energy scale")
    -- STRONG: a one-shot above the ceiling is put AT the ceiling, nothing else moves
    access.set{dynamics="STRONG"};access.settle()
    local never={cues=true,ui=true,engines=true}
    for id,def in pairs(registry) do
        local f=access.voice_factor(def)
        check(f<=1+1e-12 and f>0,id..": a factor between 0 and 1")
        local exempt=def.loop or def.category=="music" or never[def.bus or ""] or not def.peak
        if exempt then check(f==1,id..": loops, the music, the cues, the menus' sounds and the engines are never turned down")
        elseif def.peak>access.CEILING then
            close(def.peak+db(f),access.CEILING,.01,id..": its peak lands at the ceiling");reduced[#reduced+1]={id=id,db=db(f),peak=def.peak,bus=def.bus}
        else check(f==1,id..": a peak under the ceiling is left alone") end
    end
    check(#reduced>=15,"STRONG turns down 15 or more of the one-shots ("..#reduced..")")
    local names={};for _,r in ipairs(reduced) do names[r.id]=r end
    for _,id in ipairs({"wall_ice_hit","wall_stone_hit","pit_wheel_off","crowd_podium_cheer","collision_heavy","boost_start"}) do check(names[id],id.." is one of the accents that are turned down") end
    for _,id in ipairs({"countdown","go","new_lap","final_lap","finish","navigate","confirm","back","disabled","challenge_complete","engine_low","engine_high","engine_opponent"}) do check(not names[id],id.." is a signal or the kart: never turned down") end
    -- the loudest accent comes down by its excess and no more
    check(names.wall_ice_hit.db<-8 and names.wall_ice_hit.db>-9.5,"the loudest accent, the ice wall's hit, is turned down by 8 to 9.5 dB ("..names.wall_ice_hit.db..")")
    -- MODERATE is half of it, in dB; the amount is monotone
    access.set{dynamics="MODERATE"};access.settle()
    for _,r in ipairs(reduced) do close(db(access.voice_factor(registry[r.id])),r.db/2,.001,r.id..": MODERATE is half the reduction in dB") end
    local last=0
    for a=0,1,.05 do
        access.set{dynamics=a};access.settle()
        local f=db(access.voice_factor(registry.wall_ice_hit));check(f<=last+1e-9,"the reduction grows with the amount");last=f
    end
    -- engine trim: the engines' voices, nobody else's
    access.set{engine=.4};access.settle()
    for id,def in pairs(registry) do
        local f=access.voice_factor(def)
        if def.bus=="engines" then close(f,.4,1e-12,id..": the engines are at the trim") else check(f==1,id..": the others are not touched by the engine level") end
    end
    -- an API trim for another bus
    access.clear();access.set_trim("crowd",.5);access.settle()
    for id,def in pairs(registry) do if def.bus=="crowd" then close(access.voice_factor(def),.5,1e-12,id..": the crowd's trim") end end
    access.set_trim("crowd",nil);access.settle()
    -- width
    access.set{width="NARROW"};access.settle();close(access.pan(1),.5,1e-12,"NARROW halves a pan");close(access.pan(-.6),-.3,1e-12,"... on both sides")
    access.set{width="CENTRE"};access.settle();check(access.pan(1)==0 and access.pan(-1)==0 and access.pan(.3)==0,"CENTRE puts every pan in the middle")
    -- the ducks
    access.set{dynamics="STRONG"};access.settle()
    close(access.duck_scale(),.5,1e-12,"STRONG: the ducks are half as deep");close(access.energy_scale(),0,1e-12,"STRONG: no energy swell")
    access.set{dynamics="MODERATE"};access.settle();close(access.duck_scale(),.75,1e-12,"MODERATE: three quarters");close(access.energy_scale(),.5,1e-12,"MODERATE: half the energy swell")
    access.clear();access.settle()
end

-- 5. the REAL service: gains, pans and the live refresh ---------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local urls={};for id,def in pairs(registry) do if def.bank=="race" then urls[id]="race#"..id end end
    service.attach("race","main:/main#",urls)
    access.clear();access.settle();service.update(.016)
    -- defaults: the gain a voice is told is what it was before S4-35 (base gain x gain), the pan is the caller's
    local h=service.start_loop("engine_low","k1",{gain=1})
    check(h~=nil,"the engine loop starts")
    service.set_loop_gain(h,.7);local g=gains[#gains]
    close(g.value,h.base_gain*.7,1e-12,"default: the voice's gain is base x gain, as before");check(g.id==h.play_id,"for this voice")
    service.set_loop_pan(h,-.8);close(pans[#pans].value,-.8,1e-12,"default: the pan is the caller's")
    -- the width: a new setting is blended over a few frames, towards the middle
    access.set{width="CENTRE"}
    clear(pans)
    for _=1,12 do service.update(1/60) end
    check(#pans>=5,"the live voice is told its new pan while the width moves ("..#pans..")")
    local last=-.8;for _,p in ipairs(pans) do check(p.value>=last-1e-9 and p.value<=1e-9,"the pan moves monotone from -0.8 to 0");last=p.value end
    for _=1,200 do service.update(1/60) end
    close(pans[#pans].value,0,1e-9,"after the blend the voice is in the middle")
    close(h.pan_req,-.8,1e-12,"(the pan the caller asked for is kept)")
    -- a new pan from the caller while the width is 0 stays in the middle; back to FULL restores the asked pan
    service.set_loop_pan(h,.5);close(pans[#pans].value,0,1e-9,"CENTRE: a pan of the caller is 0 too")
    access.set{width="FULL"};for _=1,300 do service.update(1/60) end
    close(pans[#pans].value,.5,1e-6,"back to FULL: the asked pan (0.5)")
    -- the engine trim is applied to a LIVE loop nobody touches (the loop keeps its gain; the refresh re-sends it)
    clear(gains)
    access.set{engine=.4}
    for _=1,200 do service.update(1/60) end
    check(#gains>=3,"the service re-sends the gain of a live engine loop ("..#gains..")")
    close(gains[#gains].value,h.base_gain*h.gain*.4,1e-9,"the engine loop is at 0.4 of what it was")
    for i=2,#gains do check(gains[i].value<=gains[i-1].value+1e-12,"the way down is monotone") end
    clear(gains)
    for _=1,60 do service.update(1/60) end
    check(#gains==0,"nothing moves, nothing is sent: the settled state costs no calls")
    access.clear()
    for _=1,200 do service.update(1/60) end
    close(gains[#gains].value,h.base_gain*h.gain,1e-9,"the options taken away: the gain as before")
    service.stop_loop(h)
    -- a one-shot: REDUCED DYNAMICS at its start
    for _=1,3 do service.update(.2) end
    access.set{dynamics="STRONG"};access.settle()
    clear(plays)
    local shot=service.play_sfx("wall_ice_hit",{gain=1})
    check(shot~=nil and #plays==1,"the ice wall's hit starts")
    local expected=shot.base_gain*shot.gain*access.voice_factor(registry.wall_ice_hit)
    close(plays[1].options.gain,expected,1e-12,"a one-shot starts with its factor in its gain")
    check(plays[1].options.gain<shot.base_gain*.45,"the gain is under 0.45 of the registry's (8.6 dB down)")
    -- a cue starts as it always did
    clear(plays)
    for _=1,3 do service.update(.5) end
    local cue=service.play_sfx("go",{gain=1})
    close(plays[1].options.gain,cue.base_gain*cue.gain,1e-12,"STRONG: the GO cue is untouched")
    -- a pan given at the start
    access.set{width="NARROW",dynamics=0};access.settle()
    clear(plays);for _=1,3 do service.update(.5) end
    local pan_shot=service.play_sfx("wall_stone_hit",{gain=1,pan=.8})
    close(plays[1].options.pan,.4,1e-12,"NARROW: the pan of a one-shot at its start is halved")
    access.clear();access.settle()
    service.detach("race")
    -- the API on the service
    check(type(service.set_bus_trim)=="function" and service.access==access,"the service offers set_bus_trim and the access module")
end

-- 6. the soundtrack's ducks (the REAL coordinator) ------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    scope='race'
    local music=require 'game.core.audio.music'
    local player=require 'game.core.audio.music_player'
    music.init('app:/app#','metal')
    local DT=.01
    local function step(dt) scope='shell';service.update(dt);music.update(dt);scope='race';local request=table.remove(callbacks,1);if request then scope='shell';request[2](nil,request[1],true);scope='race' end end
    local function run(seconds) for _=1,math.floor(seconds/DT+.5) do step(DT) end end
    local function publish(input) service.music_hook("plan",{input=input}) end
    local function race(extra) local r={race=true,phase="racing",final=false,finished=0,humans=1,winner=false,duel=false,paused=false,elapsed=0};for k,v in pairs(extra or {}) do r[k]=v end return r end
    local function start(id) music.start_race_music(id,true);run(1.5);local input=race();publish(input);run(.5);return input end
    access.clear();access.settle()
    local input=start("iron_chorus")
    service.music_hook("duck",{seconds=.6});run(.5);close(db(music.state.duck),-3,.1,"default: an event duck is 3 dB")
    run(3)
    access.set{dynamics="STRONG"};access.settle()
    service.music_hook("duck",{seconds=.6});run(.5);close(db(music.state.duck),-1.5,.1,"STRONG: an event duck is 1.5 dB")
    run(3)
    service.music_hook("duck",{seconds=.6,cause="telegraph"});run(.9);close(db(music.state.duck),-.75,.08,"STRONG: a hazard's warning is 0.75 dB")
    run(6)
    service.music_hook("duck",{reason="pit_service",active=true});run(2)
    close(db(music.state.duck),-6,.1,"STRONG: the pit stop keeps its 6 dB (it is what makes the pit tools heard)")
    service.music_hook("duck",{reason="pit_service",active=false});run(5)
    input.duel=true;run(10)
    check(music.plan.name=="CHASE","(a duel)")
    close(music.state.chase_db,mix.DEPTH_DB*.5,.08,"STRONG: the duel mix is half as deep ("..music.state.chase_db..")")
    input.duel=false;run(14)
    -- MODERATE and back: blended, no step in the music's gain (the duck follows its own attack/release, the options' blend adds no jump)
    access.set{dynamics="MODERATE"};access.settle()
    service.music_hook("duck",{seconds=.6});run(.5);close(db(music.state.duck),-3*.75,.1,"MODERATE: three quarters of 3 dB")
    access.clear();access.settle();run(4)
    service.music_hook("duck",{seconds=.6});run(.5);close(db(music.state.duck),-3,.1,"the options taken away: 3 dB again")
    music.stop_music();step(DT);run(.3)
    scope='shell'
end

if ACCESS_TABLE then
    print("# S4-35: what REDUCED DYNAMICS turns down (static peak above the ceiling "..access.CEILING.." dBFS): id, bus, static peak, MODERATE dB, STRONG dB")
    table.sort(reduced,function(a,b) return a.peak>b.peak end)
    for _,r in ipairs(reduced) do print(string.format("%-24s %-10s %6.1f  %5.1f  %5.1f",r.id,r.bus,r.peak,r.db/2,r.db)) end
end
local deepest=0;for _,r in ipairs(reduced) do deepest=math.min(deepest,r.db) end
print(string.format("AUDIO ACCESS PASS: %d checks (STRONG turns down %d one-shots, the loudest accent by %.1f dB)",checks,#reduced,-deepest))
