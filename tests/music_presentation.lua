-- S4-31: the audio of the finish, the podium and the finale, on the REAL soundtrack coordinator (music.lua, music_player.lua, the voice service) on stand-ins for the Defold natives, with the real registry
-- (music.json: the three stingers of the world `metal`, the podium, champion and rewind scenes), the real moments of the screens (game/core/audio/moments.lua with the numbers of ui/presentation/podium.lua)
-- and the real result cues (ui/results/cues.lua).
--   python3 tools/validation/run_lua.py tests/music_presentation.lua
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
local registry=require 'game.content.audio.music'
local moments=require 'game.core.audio.moments'
local podium=require 'game.ui.presentation.podium'
local scene=require 'game.core.audio.music_scene'
local DT=.01
local function step(dt)
    scope='shell';audio.update(dt);music.update(dt);scope='race'
    local request=table.remove(callbacks,1);if request then scope='shell';request[2](nil,request[1],true);scope='race' end
end
local function run(seconds) for _=1,math.floor(seconds/DT+.5) do step(DT) end end
local function music_voices() return audio.voices.count("music") end
local STING={victory="victory_sting",new_record="new_record_sting",reward_unlock="reward_unlock_sting"}
local DURATION=registry.cues.victory_sting.duration
music.init('app:/app#','metal')
-- the presentation of a finished race: the race song, the flag, the results music, then the finish screen's podium scene
local function finish(id)
    music.start_race_music(id or "razorline_riot",true);run(1.5)
    music.finish_race();run(2.0)
end
local function podium_scene() music.play_menu_music('metal','podium');run(1.4) end
local function hear(name,result) music.sting(name,{result=result or "r1"}) end
local function playing() return music.state.sting and music.state.sting.id end
local function reset_plays() for i=#plays,1,-1 do plays[i]=nil end end
local function record_stings()      -- every start of a stinger voice, in order (the registry id of the sound the engine was asked for)
    local list={}
    for _,p in ipairs(plays) do for name,id in pairs(STING) do if p.url:find(id,1,true) or (p.options and p.options.id==id) then list[#list+1]=id end end end
    return list
end

-- 1. the three stingers are registered and are short cues that do not loop ---------------------------------------------------------------------------------------------------------------------------------
for name,id in pairs(STING) do
    local cue=registry.cues[id]
    check(cue and not cue.loop and cue.duration>1 and cue.duration<6,name..": a registered stinger of a few seconds ("..id..")")
    check(registry.worlds.metal[name.."_sting"]==id,name..": the world names it")
end

-- 2. where a stinger may sound: the results music and the podium and champion scenes; nowhere else ---------------------------------------------------------------------------------------------------------------
do
    finish();hear("victory");run(.2)
    check(playing()==STING.victory,"in the results music the victory stinger plays")
    run(DURATION+1);check(not playing(),"... and ends")
    podium_scene();hear("new_record");run(.3)
    check(music.mode=="menu" and music.menu_scene=="podium" and playing()==STING.new_record,"in the podium scene (the 3D finish: where the music of every real race finish is) it plays: before S4-31 it was dropped here")
    run(DURATION+1)
    music.play_menu_music('metal','champion');run(1.4);hear("reward_unlock");run(.3)
    check(playing()==STING.reward_unlock,"in the champion scene (the finale) it plays")
    run(DURATION+1)
    music.play_menu_music('metal','TRACK_SELECT');run(1.4);hear("victory","other");run(.5)
    check(not playing() and #music.stingers==0,"in a menu scene that is no presentation nothing plays and nothing waits")
    music.start_race_music("razorline_riot",true);run(1.5);hear("victory","race");run(.5)
    check(not playing() and #music.stingers==0,"in the race nothing plays and nothing waits")
    music.stop_music();run(.3)
end

-- 3. ONE stinger at a time, the highest priority first, the ones that cannot start in time are dropped -----------------------------------------------------------------------------------------------------
do
    reset_plays();finish();podium_scene()
    hear("new_record");hear("reward_unlock");hear("victory");run(.2)
    check(playing()==STING.victory,"of three that arrive together the victory starts")
    local peak=0
    for _=1,math.floor((DURATION+3)/DT) do step(DT);peak=math.max(peak,music_voices()) end
    check(peak<=2,"never more than the music and one stinger at the same time ("..peak..")")
    local started=record_stings()
    check(#started==1 and started[1]==STING.victory,"the other two are not heard after it ("..#started.." stinger voices)")
    check(#music.stingers==0,"and nothing is left in the queue")
    music.stop_music();run(.3)
    -- the second of two within the length of the first (the record banner, then the unlocked track 0.35 s later: ui/results/model.lua) is lost as well
    reset_plays()
    finish();podium_scene();hear("new_record");run(.35);hear("reward_unlock",nil);run(DURATION+3)
    started=record_stings()
    check(#started==1 and started[1]==STING.new_record,"a record and an unlock 0.35 s later are ONE jingle, the record's")
    -- a stinger that was dropped before it began was never heard: its own moment may still bring it (the record at t=0.35 s was lost, the same result's record a little later is not "already played")
    reset_plays()
    hear("victory","r3");hear("new_record","r3");run(DURATION+2.5)
    check(#record_stings()==1,"(the record that waited behind the victory was dropped)")
    hear("new_record","r3");run(.3)
    check(playing()==STING.new_record and #record_stings()==2,"a stinger that was dropped before it began has not been heard: a hook of its own moment plays it")
    run(DURATION+.5)
    hear("new_record","r3");run(.5)
    check(#record_stings()==2,"... once")
    -- the same hook twice while it waits is one
    reset_plays()
    hear("victory","r4");hear("reward_unlock","r4");hear("reward_unlock","r4");run(.2);check(#music.stingers==1,"the same hook twice while it waits is one in the queue")
    run(DURATION+2.5);reset_plays()
    -- but two moments that are further apart than the first one lasts are both heard
    reset_plays()
    hear("victory","r2");run(DURATION+.5);hear("reward_unlock","r2");run(DURATION+.5)
    started=record_stings()
    check(#started==2 and started[1]==STING.victory and started[2]==STING.reward_unlock,"two moments a stinger apart are two stingers ("..#started..")")
    music.stop_music();run(.3)
end

-- 4. a stinger comes late only by what the music underneath needs (the fade into the scene), and not by more than STING_LATE ----------------------------------------------------------------------------------
do
    finish();music.play_menu_music('metal','podium');run(.2)                  -- the scene is still fading in
    hear("victory","fade");run(.1)
    check(not playing() and #music.stingers==1,"during the fade into the scene the stinger waits")
    run(1.2);check(playing()==STING.victory,"... and starts when the scene's music has arrived")
    music.stop_music();run(.3)
    -- a hold-up longer than STING_LATE (a bank that does not load) drops it: its moment is over
    finish();podium_scene()
    music.state.destination={id="x",bank="x"}                                       -- the player is busy loading something else
    hear("victory","late");run(music.STING_LATE+.3)
    check(#music.stingers==0 and not playing(),"a stinger that could not start within "..music.STING_LATE.." s of its hook is dropped")
    music.state.destination=nil
    run(1);check(not playing(),"... and does not come back")
    music.stop_music();run(.3)
end

-- 5. ONCE for every result, whatever the screens do ------------------------------------------------------------------------------------------------------------------------------------------------------
do
    reset_plays()
    finish();podium_scene();hear("victory","raceA");run(DURATION+.5)
    hear("victory","raceA");run(DURATION+.5)
    check(#record_stings()==1,"the same result twice: one victory")
    -- the screen changes (the saved highlights, the performance page, a rebuilt finish): the result is remembered
    music.play_menu_music('metal','rewind');run(1.4);podium_scene();hear("victory","raceA");run(.5)
    check(#record_stings()==1 and not playing(),"back from the saved highlights the same result is not celebrated again")
    hear("victory","raceB");run(.3)
    check(playing()==STING.victory and #record_stings()==2,"another result is")
    run(DURATION+.5)
    hear("new_record","raceB");run(.3);check(playing()==STING.new_record,"another stinger of the same result is")
    run(DURATION+.5)
    -- a new race has results of its own
    music.start_race_music("razorline_riot",true);run(1.5);music.finish_race();run(2);podium_scene()
    hear("victory","raceA");run(.3)
    check(playing()==STING.victory,"after a new race the ledger is empty again")
    music.stop_music();run(.3)
end

-- 5b. the same through the hook the screens call (the payload is the result)
do
    reset_plays();finish();podium_scene()
    audio.music_hook("victory",{result="hookA"});run(DURATION+.5)
    audio.music_hook("victory",{result="hookA"});run(.5)
    check(#record_stings()==1,"through music_hook: the same result is celebrated once")
    audio.music_hook("victory",{result="hookB"});run(.3)
    check(#record_stings()==2 and playing()==STING.victory,"through music_hook: another result is celebrated")
    music.stop_music();run(.3)
end

-- 6. a stinger whose context ends fades out; it is never cut ------------------------------------------------------------------------------------------------------------------------------------------
do
    finish();podium_scene();hear("victory","fade");run(1.0)
    check(playing(),"(playing)")
    local voice=music.state.sting
    local before=voice.handle.gain
    music.start_race_music("razorline_riot",true);step(DT);step(DT)
    check(not music.state.sting and music.state.sting_out and #music.state.sting_out==1,"the next race: the stinger is released, not stopped")
    local gains={}
    for _=1,math.floor((player.STING_OUT+.1)/DT) do step(DT);gains[#gains+1]=voice.handle.gain end
    local worst,last=0,before
    for _,g in ipairs(gains) do worst=math.max(worst,g-last);last=g end
    check(worst<=1e-9,"the gain only falls")
    local biggest=0;last=before
    for _,g in ipairs(gains) do biggest=math.max(biggest,(last-g)/before);last=g end
    check(biggest<=.2,"no step of more than a fifth of the level in one update ("..biggest..")")
    check(gains[#gains]<=before*.05,"the released stinger has reached silence at the end of its fade ("..gains[#gains].." of "..before..")")
    check(gains[math.floor(#gains/2)]<before*.8 and gains[math.floor(#gains/2)]>before*.1,"and it fades, it does not jump (half way: "..gains[math.floor(#gains/2)]..")")
    check(not music.state.sting_out or #music.state.sting_out==0,"after "..player.STING_OUT.." s the voice is gone")
    check(not audio.voices.active[voice.handle.serial],"... stopped, not leaked")
    run(2)
    check(music_voices()<=2,"the race song and nothing else ("..music_voices()..")")
    music.stop_music();run(.3)
    -- a full stop is a full stop
    finish();podium_scene();hear("victory","stop");run(.5)
    music.stop_music();run(.1)
    check(music_voices()==0,"stop_music leaves no stinger behind")
end

-- 7. the finale: the champion and the trophy are two moments, the stingers follow them -------------------------------------------------------------------------------------------------------------------------
do
    reset_plays()
    finish();podium_scene()
    music.play_menu_music('metal','CHAMPIONSHIP_CEREMONY')
    local before=#plays;run(.5)
    check(#plays==before,"entering the finale scene starts no music of its own: it keeps the bed until the finale says who won (before S4-31: the plain menu music for 0.4 s)")
    check(scene.defers("CHAMPIONSHIP_CEREMONY") and not scene.inherits("CHAMPIONSHIP_CEREMONY"),"(the routing says so)")
    music.play_menu_music('metal','champion');run(1.4)
    check(music.state.current.id==registry.worlds.metal.champion_music,"the finale picks the champion music")
    -- a finale that is the first screen of the run (nothing plays yet): the screen change starts nothing either
    music.stop_music();run(.3);reset_plays()
    music.play_menu_music('metal','CHAMPIONSHIP_CEREMONY');run(.5)
    check(#plays==0 and not music.state.current,"with nothing playing the change of screen starts no music at all (before S4-31: the plain menu music)")
    music.play_menu_music('metal','champion');run(1.4)
    check(#plays==1 and music.state.current.id==registry.worlds.metal.champion_music,"and the finale's own hook starts the champion music, alone")
    finish();podium_scene();music.play_menu_music('metal','champion');run(1.4)
    local F=podium.FINAL
    local s=moments.new({{name="champion",at=F.enter[1]},{name="trophy",at=podium.GLINT.at}})
    local fired={}
    local t=0
    while t<12 do
        t=t+DT
        for _,name in ipairs(moments.step(s,t,false) or {}) do
            fired[name]=t
            if name=="champion" then hear("victory","series1") else hear("reward_unlock","series1") end
        end
        step(DT)
    end
    close(fired.champion,F.enter[1],.02,"the champion moment is when the champion appears")
    close(fired.trophy,podium.GLINT.at,.02,"the trophy moment is when the cup catches the light")
    local started=record_stings()
    check(#started==2 and started[1]==STING.victory and started[2]==STING.reward_unlock,"the victory stinger at the champion, the unlock stinger after it ("..#started..")")
    check(podium.GLINT.at-F.enter[1]<DURATION and podium.GLINT.at-F.enter[1]<music.STING_LATE+DURATION,"(the two moments are closer than the first stinger is long: the second waits and is still inside its time)")
    music.stop_music();run(.3)
end

-- 8. the moments: once, on the clock, heard when live, announced once when the player skips, never when the show is repeated, never when stale ----------------------------------------------------------------------
do
    local s=moments.new({{name="a",at=2.2},{name="b",at=4.4}})
    check(moments.step(s,2.1)==nil,"before its time nothing is due")
    local due=moments.step(s,2.21);check(due and #due==1 and due[1]=="a","at its time it is due")
    check(moments.step(s,2.3)==nil and moments.step(s,3)==nil,"and only once")
    check(not moments.finished(s),"b is still to come")
    due=moments.step(s,4.5);check(due and due[1]=="b" and moments.finished(s),"b at its time")
    -- a REPEATED show (the screen built again, the finale watched before): nothing is heard, ever
    s=moments.new({{name="a",at=2.2,skip=true},{name="b",at=4.4}})
    check(moments.step(s,99,"replay")==nil and moments.finished(s),"a repeated show consumes its moments without a sound, the ones marked `skip` too")
    check(moments.step(s,100)==nil,"and they do not come back when the show is live again")
    s=moments.new({{name="a",at=2.2}});check(moments.step(s,2.3,true)==nil and moments.finished(s),"`true` is a repeat as well (the old call)")
    -- SKIPPED by the player: the final picture shows the result; ONE of the moments marked `skip` is heard, at once
    s=moments.new({{name="win",at=2.2,skip=true},{name="cup",at=7.4,skip=true},{name="spark",at=3,skip=false}})
    due=moments.step(s,99,"skip")
    check(due and #due==1 and due[1]=="win" and moments.finished(s),"a skipped show announces the first moment that carries `skip`, and only that one")
    check(moments.step(s,100,"skip")==nil,"once")
    s=moments.new({{name="win",at=2.2,skip=true}});check(moments.step(s,1.0,"skip")==nil,"(a skip before the moment's time waits for the clock the skip then sets)")
    due=moments.step(s,99,"skip");check(due and due[1]=="win","... and announces it when the clock is there")
    s=moments.new({{name="win",at=2.2,skip=true}});due=moments.step(s,2.3,"skip");check(due and due[1]=="win","a skip in the instant the moment is due: announced once")
    check(moments.step(s,2.4,"skip")==nil,"... and not again")
    s=moments.new({{name="a",at=2.2},{name="b",at=4.4}});check(moments.step(s,99,"skip")==nil and moments.finished(s),"a moment that is not marked `skip` is silent when skipped")
    -- the moment that already sounded live is not announced again by a later skip
    s=moments.new({{name="win",at=2.2,skip=true}});moments.step(s,2.25);check(moments.step(s,99,"skip")==nil,"a skip after the moment sounded announces nothing")
    -- a screen built after the moment (a hitch longer than LATE): nothing is announced
    s=moments.new({{name="a",at=2.2}});check(moments.step(s,2.2+moments.LATE+.01)==nil,"a moment that is already over is not announced")
    s=moments.new({{name="a",at=2.2}});check(moments.step(s,2.2+moments.LATE-.01)~=nil,"one inside LATE is")
    -- the real numbers of the screens
    close(podium.RACE_ENTER[1],2.2,1e-9,"(the winner steps up at 2.2 s of the finish)")
    check(podium.RACE_ENTER[1]>podium.RACE_ENTER[2] or podium.RACE_ENTER[1]>=2.2,"(the last occupant is the winner)")
end

-- 8b. the crowd of the podium: the swell of the finish line (approved cuts of S4-27) in the bank the shell keeps, so that it can sound where the race bank is gone ------------------------------------------------
do
    local sounds=require 'game.content.audio.sounds'
    local cheer,swell=sounds.crowd_podium_cheer,sounds.crowd_finish_swell
    check(cheer and swell,"both sounds are registered")
    check(cheer.bank=="ui" and swell.bank=="race","the cheer lives in the shell's bank `ui`, the finish line's swell in the race bank")
    check(cheer.asset==swell.asset and #cheer.variants==#swell.variants and cheer.variants[1]==swell.variants[1] and cheer.variants[2]==swell.variants[2],"it plays the SAME approved cuts: no new file")
    check(cheer.category=="sfx" and cheer.loop==false and cheer.max_voices==1 and not cheer.positional,"an effect of the effects slider, one voice, no position")
    check(cheer.gain>.5 and cheer.gain<=1,"a level that is heard over the music of the podium")
    local banks=require 'game.content.audio.banks'
    check(banks.ui.a_crowd_podium_cheer_0_0 and banks.ui.a_crowd_podium_cheer_1_0,"both variants are components of the shell's bank")
    audio.play_ui("crowd_podium_cheer");check(true,"(it can be asked for)")
end

-- 9. the result cues: which step asks for which stinger, with the result's id, and a skipped or repeated reveal asks for none ----------------------------------------------------------------------------------
do
    local asked,uis={},{}
    package.loaded["game.app.state"]={result={race_id="resultX"}}
    package.loaded["game.core.audio.service"]={music_hook=function(name,data) asked[#asked+1]={name,data and data.result} end,play_ui=function(id) uis[#uis+1]=id end,schedule=function() end}
    package.loaded["game.ui.results.cues"]=nil
    local cues=require "game.ui.results.cues"
    local function reveal(list,skip,played)
        asked,uis={},{}
        local expanded=cues.expand(list);played=played or {}
        cues.step(expanded,played,100,skip,cues.emit,"p:")
        return played
    end
    reveal({{t=.1,name="reveal"},{t=1,name="trophy"},{t=1.2,name="best"},{t=1.4,name="challenge"}})
    check(#asked==0 and #uis>=4,"reveal, trophy, best and challenge are sounds and no stinger")
    reveal({{t=1,name="record"}});check(#asked==1 and asked[1][1]=="new_record" and asked[1][2]=="resultX","a record asks for the record stinger of THIS result")
    reveal({{t=1,name="unlock"}});check(#asked==1 and asked[1][1]=="reward_unlock" and asked[1][2]=="resultX","an unlocked track asks for the unlock stinger")
    reveal({{t=1,name="world"}});check(#asked==1 and asked[1][1]=="reward_unlock","a completed world is at least as much of a moment")
    reveal({{t=1,name="perfect"}});check(#asked==1 and asked[1][1]=="reward_unlock","and a perfect one")
    reveal({{t=1,name="record"},{t=1,name="unlock"}},true);check(#asked==0 and #uis==0,"a skipped reveal asks for nothing and plays nothing")
    local played=reveal({{t=1,name="record"}});local n=#asked
    asked={};cues.step(cues.expand({{t=1,name="record"}}),played,100,false,cues.emit,"p:")
    check(n==1 and #asked==0,"a page that is built again with its ledger asks for nothing a second time")
    asked={};cues.play("record");check(#asked==1 and asked[1][1]=="new_record","the direct call does the same")
    asked={};cues.classified({record_broken=true,challenges_completed={},campaign={unlocked_id="x"},race_id="coopR"})
    check(#asked==2 and asked[1][1]=="new_record" and asked[1][2]=="coopR" and asked[2][1]=="reward_unlock" and asked[2][2]=="coopR","the co-op page asks with its own result id")
    package.loaded["game.ui.results.cues"]=nil;package.loaded["game.core.audio.service"]=audio;package.loaded["game.app.state"]=nil
end

-- 10. the way back from a Riff Rewind detour on a co-op page: the results music, not the replay's loop --------------------------------------------------------------------------------------------------------
do
    finish();music.play_menu_music('metal','rewind');run(1.4)
    check(music.state.current.id==registry.worlds.metal.rewind_music,"(the replay's music plays)")
    audio.music_hook("results");run(2)
    check(music.mode=="results" and music.state.current.id==registry.worlds.metal.results_music,"the results hook brings the results music back")
    music.stop_music();run(.3)
end

-- 11. a restart in the middle of the presentation: nothing of it stays ----------------------------------------------------------------------------------------------------------------------------------------
do
    finish();podium_scene();hear("victory","restart");hear("reward_unlock","restart");run(.5)
    music.restart_music();run(3)
    check(#music.stingers==0 and not music.state.sting,"no stinger is waiting or playing after a restart")
    check(music.state.duck>.99 and music.state.sting_duck>.99,"and no duck of it is left behind ("..music.state.sting_duck..")")
    music.stop_music();run(.3)
end

print(string.format("MUSIC PRESENTATION PASS: %d checks",checks))
