-- Soundtrack lifecycle with controllable asynchronous native callbacks.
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
local profile=require('game.core.progression.profile').sanitize({})
local schema=require 'game.core.preferences.schema'
prefs.use(profile);schema.set(profile,'audio.menu_music',false)
step(.1);step(.1);assert(controls[menu.handle.url].gain==0,'menu preference must silence the native voice')
schema.set(profile,'audio.menu_music',true);step(.1);step(.1)
assert(controls[menu.handle.url].gain>0 and music.state.current==menu,'menu re-enable must restore playback without restarting')
music.play_menu_music('metal');assert(music.state.current.handle.serial==first,'menu restarts on UI navigation')
assert(controls[menu.handle.url].options.gain==1,'native gain applied twice')
local routing_world=require('game.content.audio.music').worlds.metal
local garage=routing_world.garage_music;routing_world.garage_music='missing_optional_cue'
music.play_menu_music('metal','COOP_SELECT');step(.01)
assert(music.state.current.handle.serial==first,'missing optional scene cue disrupted menu fallback')
routing_world.garage_music=garage

music.play_track_preview('iron_chorus');step(.4);assert(#callbacks==0,'preview skipped dwell')
step(.2);ready();step(1)
assert(paused[menu.handle.url] and music.state.menu==menu,'preview did not suspend menu')
local time=menu.time;step(2);assert(menu.time==time,'suspended menu clock advanced')
music.play_track_preview('razorline_riot');step(.6);step(.01)
local stale=table.remove(callbacks,1);assert(stale)
music.play_track_preview('machine_reign');step(.01);complete(stale)
assert(created==2,'stale preview callback created objects')
step(.6);ready();step(1)
assert(audio.voices.count('music')<=3,'preview allocation exceeded budget')
music.stop_preview();step(1)
assert(music.state.current==menu and not paused[menu.handle.url],'menu position was not restored')
assert(menu.time>=time and menu.time<time+2,'menu restarted after preview')
music.start_race_music('iron_chorus',true);step(.01)
assert(music.state.current==menu and audio.voices.active[menu.handle.serial],'menu stopped before race bank was ready')
local race_load=table.remove(callbacks,1);assert(race_load);complete(race_load)
assert(music.state.outgoing==menu and music.state.current.id=='iron_chorus_continuous','menu/race handoff did not crossfade')
step(1);assert(not audio.voices.active[menu.handle.serial] and not music.state.menu,'menu voice survived race fade')
local current=music.state.current;local race_serial=current.handle.serial
music.start_race_music('iron_chorus');assert(current.handle.serial==race_serial,'GO restarted intro')
music.restart_music();step(.01)
-- (S4-29) a restart no longer cuts the old voice at once: it fades out over player.RETIRE (0.2 s), then the new cue starts from its beginning
assert(audio.voices.active[current.handle.serial],'restart cut the old voice at once')
for _=1,25 do step(.01) end
assert(music.state.current.handle.serial~=race_serial and music.state.current.time<.1,'retry/debug restart reused the current cue')
current=music.state.current;step(1)
music.pause(true);local before=current.time;step(10);assert(current.time==before and paused[current.handle.url])
music.pause(false);step(.1);assert(current.time>before)
-- Overlapping named reasons survive expiry of a transient warning and each other's release.
local stored_music=audio.volumes.music
music.duck(nil,'pit_a',true);music.duck(nil,'pit_b',true);music.duck(.1);step(.8)
assert(music.state.duck<.72,'persistent pit duck expired with warning')
music.duck(nil,'pit_a',false);step(.8);assert(music.state.duck<.72,'one release cleared another reason')
music.duck(nil,'pit_b',false);step(1);assert(music.state.duck>.99,'duck did not recover')
assert(audio.volumes.music==stored_music,'duck replaced user setting')
local iron=require('game.content.audio.music').tracks.iron_chorus;local iron_final=iron.final_lap;iron.final_lap=iron.main      -- Iron Chorus has a (provisional) final-lap cue since S4-29 round 4: this scenario is the one WITHOUT
music.enter_final_lap();step(1)
assert(music.state.current==current and music.state.energy>1,'missing final cue disrupted continuous playback')
schema.set(profile,'audio.dynamic_music',false);step(2);step(.1)
assert(music.state.energy<1.001,'dynamic music OFF must remove the final-lap gain lift')
schema.set(profile,'audio.dynamic_music',true);step(.5)
assert(music.state.energy>1.04,'dynamic music ON must restore the real gain response')
step(current.duration-current.time-1.9);step(.1)
assert(music.state.current.id=='iron_chorus_main','slow race reached master EOF without fallback')
iron.final_lap=iron_final
step(800);assert(music.state.current.id=='iron_chorus_main' and audio.voices.count('music')>=1)
assert(music.state.current.time<music.state.current.duration,'loop-local marker clock failed to wrap')
audio.stop_loop(music.state.current.handle);step(.1)
assert(audio.voices.count('music')>=1 and music.state.current.id=='iron_chorus_main','lost native voice left race silent')
music.finish_race();ready()
assert(music.mode=='results' and music.state.current.id=='results_main')
music.pause(true);assert(not music.state.paused,'race proxy pause paused shell results music')
-- Optional prepared stingers overlay a continuing result bed and keep their complete tail.
local registry=require 'game.content.audio.music'
local banks=require 'game.content.audio.banks'
local sounds=require 'game.content.audio.sounds'
registry.cues.test_sting={bank='music_test_sting',duration=3,loop=false}
banks.music_test_sting={m_test_sting='test_sting'}
local def={};for key,value in pairs(sounds.results_main) do def[key]=value end
def.bank='music_test_sting';def.components={'m_test_sting'};def.loop=false;def.duration=3
sounds.test_sting=def;registry.worlds.metal.victory_sting='test_sting'
local bed=music.state.current;local bed_serial=bed.handle.serial
step(.6);music.sting('victory');step(.01);ready();assert(music.state.sting,'optional stinger absent')
step(1.1);assert(music.state.sting,'stinger tail cut off by two-second EOF fallback')
step(1);assert(not music.state.sting and music.state.current.handle.serial==bed_serial,'stinger restarted result bed')
registry.worlds.metal.victory_sting=nil
music.stop_music();step(.1);step(.1);step(.1);step(.1)
assert(audio.voices.count('music')==0 and music.debug().resident_banks==0,'music resources survived stop')
assert(unloaded>0)
music.start_race_music('iron_chorus',true);step(.01)
local old=table.remove(callbacks,1)
music.start_race_music('frostfire_run',true);step(.01);complete(old);ready()
assert(music.state.current.id=='frostfire_run_continuous','stale race load won retry')
music.enter_final_lap();step(1);music.amplify=true
music.play_menu_music('metal');ready()
assert(music.state.energy==1 and not music.amplify and music.final_energy==0,'race gain response leaked into menus')
scope='shell';music.finalize();assert(audio.voices.count()==0)
-- A capped/scaled engine timestep must not let real-time audio reach EOF first.
local wall=0
music.init('app:/app#','metal',function() return wall end)
music.start_race_music('iron_chorus',true);ready()
wall=1;step(.001);local continuous=music.state.current
wall=2;step(300);assert(music.state.current==continuous,'scaled simulation timer cut native music short')
wall=continuous.duration-1.3;step(.001)
assert(music.state.current.id=='iron_chorus_main' and music.state.outgoing==continuous,'capped engine dt reached native EOF before fallback')
assert(audio.voices.active[continuous.handle.serial],'fallback waited until continuous native voice ended')
wall=continuous.duration-.3;step(.001);local loop=music.state.current;local loop_time=loop.time
music.pause(true);wall=500;step(.001);assert(loop.time==loop_time,'real-time music advanced during pause')
music.pause(false);wall=501;step(.001);assert(math.abs(loop.time-loop_time-1)<.001,'pause accumulated into resumed music clock')
scope='shell';music.finalize();assert(audio.voices.count()==0)
music.init('app:/app#','metal')
schema.set(profile,'audio.menu_music',false);prefs.use(profile)
music.play_menu_music('metal','podium');ready();step(1)
assert(music.state.mix==1 and controls[music.state.current.handle.url].gain>0,'menu preference silenced podium fanfare')
music.play_menu_music('metal','MAIN_MENU');ready();step(1)
assert(music.state.mix==0,'returning home bypassed menu music preference')
scope='shell';music.finalize();assert(audio.voices.count()==0)
local routing=require 'game.core.audio.music_scene' 
local w={menu_music='home',garage_music='garage',championship_music='cup',podium_music='podium',champion_music='champion'}
assert(routing.cue(w,'CHAMPIONSHIP_SETUP','driver')=='garage')
assert(routing.cue(w,'CHAMPIONSHIP_SETUP','setup')=='cup')
assert(routing.cue(w,'CHAMPIONSHIP_STANDINGS')=='cup')
assert(routing.cue(w,'podium')=='podium' and routing.cue(w,'champion')=='champion')
assert(not routing.menu_setting('menu','champion') and routing.menu_setting('menu','CHAMPIONSHIP_SETUP'))
assert(routing.inherits('SETTINGS') and routing.inherits('CONTROLS') and not routing.inherits('MAIN_MENU'))
print('MUSIC CONTRACT PASS async loading, stale requests, menu restoration, dwell, voice bounds, pause, GO, slow fallback and results')
