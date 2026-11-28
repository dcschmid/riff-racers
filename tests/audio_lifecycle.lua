-- S4-37: the lifecycle of the soundtrack across scene changes, with the stand-ins of tests/music.lua (controllable asynchronous native callbacks; the same chunk head).
-- The regression found by the engine journey (tools/audio_pipeline/life_journey.py, 13-qa-results.md): a race left straight into the TRACK SELECT, where the preview of a track cancels the load of the menu cue,
-- kept the RACE cue as the "menu bed" and, after the preview, as the menu music until the next race.
hash=function(value) return value end
msg={url=function(_,object,component) return object..'#'..component end}
local controls,callbacks,created,unloaded,paused={},{},0,0,{}
local scope='race'
local function shell_only() assert(scope=='shell','native shell object accessed from race collection') end
go={set=function(url,key,value) shell_only();controls[url]=controls[url] or {};controls[url][key]=value end,
    delete=shell_only}
local play_id=0
sound={set_group_gain=function() end,play=function(url,options)
    play_id=play_id+1;controls[url]={options=options};return play_id
end,stop=function() end,pause=function(url,value) paused[url]=value end}
collectionfactory={load=function(url,callback) callbacks[#callbacks+1]={url,callback} end,
    create=function() shell_only();created=created+1;return {['/music']='object'..created} end,
    unload=function() unloaded=unloaded+1 end}
local audio=require 'game.core.audio.service'
local music=require 'game.core.audio.music'
-- Also exercise legacy non-looping continuous masters and their EOF recovery.
-- New authored provisional race derivatives loop natively from the first play.
require('game.content.audio.music').cues.iron_chorus_continuous.loop=false
require('game.content.audio.sounds').iron_chorus_continuous.loop=false
local function step(dt) scope='shell';audio.update(dt);music.update(dt);scope='race' end
local function complete(request) scope='shell';request[2](nil,request[1],true);scope='race' end
local function ready()
    step(.01);local request=table.remove(callbacks,1);assert(request,'expected async load')
    complete(request);step(1)
end
music.init('app:/app#','metal')
music.play_menu_music('metal');assert(created==0,'synchronous create/load stall')
ready();local menu=music.state.current;local first=menu.handle.serial
local prefs=require 'game.core.preferences.runtime'
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
require('game.content.audio.music').cues.iron_chorus_continuous.loop=true
require('game.content.audio.sounds').iron_chorus_continuous.loop=true
local function cur() return music.state.current and music.state.current.id end
local function load_all(n) for i=1,n or 20 do step(.05);local r=table.remove(callbacks,1);if r then complete(r) end end end
local function run_preview_to_end() for i=1,600 do step(.1);local r=table.remove(callbacks,1);if r then complete(r) end end end
music.init('app:/app#','metal')
-- both orders of the two loads: the preview asked while the menu cue's bank is not loaded yet (a race left at once), and with it loaded
for _,case in ipairs({{"menu bank not loaded",false},{"menu bank loaded",true}}) do
    local name,loaded_first=case[1],case[2]
    for round=1,3 do                                   -- the same sequence again and again: nothing may accumulate
        music.start_race_music('iron_chorus',true);load_all();step(1)
        check(cur()=='iron_chorus_continuous' and music.mode=='race',name..': the race music plays')
        music.play_menu_music('metal','TRACK_SELECT')                                -- the race is left to the track select
        if loaded_first then load_all();step(1) end
        music.play_track_preview('razorline_riot');load_all(30)
        check(cur()=='razorline_riot_preview' and music.mode=='preview',name..': the preview plays')
        check(music.state.menu==nil or music.state.menu.id==music.menu_cue,name..': only the menu cue may be held as the bed of the preview (round '..round..')')
        run_preview_to_end()
        check(music.mode=='menu',name..': the preview is over, the menu is back')
        check(cur()==music.menu_cue,name..': what plays after the preview is the MENU cue, not the race cue ('..tostring(cur())..')')
        music.play_menu_music('metal','DIFFICULTY');load_all();step(1)
        check(cur()==music.menu_cue,name..': the difficulty screen keeps the menu music')
        music.play_menu_music('metal','MAIN_MENU');load_all();step(1)
        check(cur()==music.menu_cue and audio.voices.count('music')==1,name..': the main menu has exactly one music voice')
    end
end
-- the voices that are left over after all of it: one (the menu), no race voice, every loop that started has ended or runs
local report=audio.voices.audit()
check(report.loops==1 and audio.voices.loop_started-audio.voices.loop_ended==1,'one loop runs and every other loop has ended: started '..audio.voices.loop_started..' ended '..audio.voices.loop_ended)
check(report.without_play_id==0 and report.duplicate_components==0 and report.duplicate_owners==0,'no voice without an id, none doubled')
-- the recorder (game/core/audio/life.lua): one AUDIO_LIFE line with every field tools/audio_pipeline/life_report.py reads, and nothing without the switch
local life=require "game.core.audio.life"
check(not life.enabled(),'the recorder is off without its switch')
life.set_mode("1")
local lines={};local real_print=print
print=function(...) local t={};for i=1,select("#",...) do t[#t+1]=tostring((select(i,...))) end lines[#lines+1]=table.concat(t," ") end
socket=socket or {gettime=function() return 0 end}
life.snapshot("quiet");life.snapshot("tick");print=real_print
check(#lines==2 and lines[1]:find("AUDIO_LIFE seq=1 tag=quiet",1,true),'one line per snapshot')
for _,key in ipairs({"seq","tag","t","shell","rev","voices","loops","sfx","ambience","ui","music_voices","by_bank","components","without_id","dups","engines","started","ended","stopping","unconfirmed","stale",
    "play_failures","stop_failures","denied","evictions","peak","denied_kinds","denied_by","stops_pending","stops_lost","banks","mode","cur","out","menu","sting","dest","fade","sting_out","loaded","retiring","loading","pending","lua_kb",
    "audio_entries","audio_top","rss_kb","hwm_kb"}) do check(lines[1]:find(" "..key.."=",1,true),'field '..key) end
local entries=tonumber(lines[1]:match("audio_entries=(%d+)"));check(entries and entries>0,'the audio modules hold entries')
life.set_mode("0");check(not life.enabled(),'the switch turns it off')
life.set_mode(nil)
print(string.format("AUDIO LIFECYCLE PASS: %d checks (the race music is never the menu bed after a preview, 2 orders x 3 rounds; loops %d started, %d ended)",checks,audio.voices.loop_started,audio.voices.loop_ended))
