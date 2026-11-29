-- Meaningful pure contracts; native playback is covered by audio-smoke recordings.
hash=function(s) return s end
local controls,stops,played,groups={},0,0,{}
sound={set_group_gain=function(id,gain) groups[id]=gain end,play=function(url,options,callback)
    played=played+1;controls[url]={options=options,callback=callback};return played
end,stop=function() stops=stops+1 end,pause=function() end}
go={set=function(url,key,value) controls[url]=controls[url] or {};controls[url][key]=value end}
local audio=require "game.core.audio.service"
local voices=audio.voices
local engine=require "game.core.audio.engine"
local contact=require "game.core.audio.contact"
local ambience=require "game.core.audio.ambience"
audio.attach("race","main:/main#");audio.attach("ui","app:/app#")
-- World banks load only during a race; exercise a real registered ambience bank.
local ambience_bank
-- The race bank itself carries weather ambience; detaching it would silence the engine loops, so pick a world bank.
for _,def in pairs(require('game.content.audio.sounds')) do if def.category=='ambience' and def.bank~='race' then ambience_bank=def.bank;break end end
audio.attach(ambience_bank,'main:/ambience#')
for _,category in ipairs({'master','music','sfx','ambience','ui'}) do
    audio.set_category_volume(category,0);assert(groups[category]==0,'zero must silence '..category)
    audio.set_category_volume(category,1);assert(groups[category]==1,'maximum must restore '..category)
end
audio.focus_gain(false);audio.set_category_volume('master',.4)
assert(groups.master==0 and audio.volumes.master==.4,'unfocused master changes must stay muted')
audio.focus_gain(true);assert(groups.master==.4,'focus restores the remembered mix')
audio.set_category_volume('master',1)
audio.detach(ambience_bank)
local a=audio.start_loop("engine_low","player")
assert(a and audio.start_loop("engine_low","player")==a and voices.count()==1)
audio.set_loop_gain(a,.3);audio.set_loop_pitch(a,1.5)
assert(controls[a.url].gain==a.base_gain*.3 and controls[a.url].speed==1.5)
assert(controls[a.url].options.gain==1 and controls[a.url].options.speed==1,'loop launch applies controls twice')
audio.set_loop_gain(a,0);audio.set_loop_gain(a,.3)
assert(controls[a.url].gain==a.base_gain*.3,'muted loop lost its registry gain')
local callback=controls[a.url].callback;local play_id=a.play_id
local before=stops;audio.detach("race");assert(stops==before+1 and voices.count()==0)
audio.attach("race","main:/main#");local b=audio.start_loop("engine_low","player")
callback(nil,nil,{play_id=play_id});assert(voices.active[b.serial]==b,'stale callback stole a reused voice')
audio.set_loop_gain(a,.9);assert(controls[b.url].gain==b.base_gain,'stale handle changed a new voice')
assert(audio.play_sfx('collision_light'));assert(not audio.play_sfx('collision_light'))
audio.update(.3);assert(audio.play_sfx('collision_light'))
assert(not audio.play_sfx('collision_light'))
audio.update(1);assert(voices.count()==1)
for i=1,8 do audio.start_loop('engine_opponent','opponent'..i) end
assert(voices.count('sfx')==7,'opponent voice limit')       -- (S4-15) six rival voices (four at full level, two spare for those fading out) and the one voice that was already there
audio.pause_bank('race',true);assert(not audio.play_sfx('boost_start'))
audio.pause_bank('race',false)
assert(contact.impact_class(1)==nil and contact.impact_class(2)=='light' and contact.impact_class(5)=='medium' and contact.impact_class(10)=='heavy')
assert(contact.landing_class({airtime=.03,impact_speed=.7})==nil)
assert(contact.landing_class({airtime=.4,impact_speed=4})=='medium')
assert(contact.landing_class({airtime=1,impact_speed=7})=='heavy')
local state=contact.new();local count=played
-- (S4-19) a hit is recorded by `hit` and decided by `step` (one knock per press, whatever the physics sends: tests/audio_contact.lua holds the rest)
contact.hit(state,{kind='barrier',contact_id='wall',impact_speed=10},0);contact.step(state,0)
for i=1,60 do contact.hit(state,{kind='barrier',contact_id='wall',impact_speed=10},i/60);contact.step(state,i/60) end
assert(played==count+1,'sustained contact repeats impact')
local p={profile=require('game.content.audio.engines').standard,speed=0,throttle=0}
local k={speed=45,throttle=1,boost_time=0,grounded=true}
local prev=0
for i=1,60 do
    engine.parameters(p,k,45,1/60)
    assert(p.speed>=prev and p.speed-prev<.14,'speed parameter discontinuity');prev=p.speed
end
assert(p.high>p.low and p.pitch>1.5)
for i=1,120 do engine.parameters(p,{speed=45,throttle=0,boost_time=0,grounded=true},45,1/60) end
assert(p.high>.49,'high-speed coasting engine became silent')
local g,pan=ambience.spatial({x=0,z=0,yaw=0},{x=5,z=0},20)
assert(g>0 and g<1 and pan<0,'a source at +x seen by a kart heading +z is on the screen\'s left')
assert(ambience.spatial({x=0,z=0,yaw=0},{x=30,z=0},20)==0)
audio.detach('race');audio.detach('ui');assert(voices.count()==0)
-- A critical cue displaces an opponent under pressure; the player's engine stays.
audio.attach('race','main:/main#');voices.limits.sfx=2
local player=audio.start_loop('engine_low','priority-player')
local opponent=audio.start_loop('engine_opponent','priority-opponent')
assert(audio.play_sfx('boost_start'))
assert(voices.active[player.serial]==player and not voices.active[opponent.serial])
assert(voices.count('sfx')==2 and not audio.start_loop('engine_opponent','far'))
voices.limits.sfx=20;audio.detach('race')
-- Pausing preserves a one-shot's expiry until its bank resumes.
audio.attach('race','main:/main#');audio.update(1)
local cue=audio.play_sfx('finish');audio.pause_bank('race',true);audio.update(10)
assert(voices.active[cue.serial]==cue)
audio.pause_bank('race',false);audio.update(2);assert(not voices.active[cue.serial])
audio.detach('race')
local samples=require('game.content.audio.engines');local pitches={}
for id,profile in pairs(samples) do
    local model={profile=profile,speed=0,throttle=0}
    for i=1,120 do engine.parameters(model,{speed=36,throttle=1,boost_time=0,grounded=true},45,1/60) end
    assert(model.pitch>=.5 and model.pitch<=2.5 and model.low>=0 and model.high>=0)
    pitches[id]=model.pitch
end
-- every kart names an existing engine profile (all twelve share `standard` since the old karts' profiles were removed on 2026-11-10)
for id,kart in pairs(require('game.content.racers').karts) do assert(samples[kart.audio_profile],id..' names an unknown engine profile') end
assert(pitches.standard)
assert(voices.count()==0)
-- Two human engines keep separate voices, while race and music hooks remain shared.
local runtime=require 'game.main.runtime'
local harness=require 'tests.lap_harness'
local track=require('game.content.catalog').tracks[1]
local session=runtime.new(require('game.core.overlay').apply(require('game.content.catalog').world(track.world_id).config,track.overlay),track.runtime,harness.environment(track.runtime),{mode='coop',difficulty='headliner'})
local shared={discovered={},remix={},routes={}}
local feedback=require 'game.core.audio.feedback'
local f1,f2=feedback.bind(session,1,shared),feedback.bind(session,2,shared)
audio.attach('race','main:/main#');audio.update(10)
local e1,e2=engine.new(session,1),engine.new(session,2)
engine.step(e1,session,1/60);engine.step(e2,session,1/60)
assert(e1.low_handle~=e2.low_handle and e1.high_handle~=e2.high_handle,'human engines share voices')
assert(e1.low_handle.gain==e1.low*.5 and e2.low_handle.gain==e2.low*.5,'co-op doubles engine mix')
assert(not e1.opponents[2] and next(e2.opponents)==nil,'P2 plays an additional opponent engine')
local n=played
require('game.core.audio.events').emit(session.bus,'drift_start',{driver_id=1})
require('game.core.audio.events').emit(session.bus,'drift_start',{driver_id=2})
assert(played==n+2,'one player suppresses the other vehicle sound')
local hooks={race=0,final_lap=0,results=0}
local previous={}
for name in pairs(hooks) do previous[name]=audio.hooks[name];local key=name;audio.hooks[name]=function() hooks[key]=hooks[key]+1 end end
session.race.phase='racing'
feedback.step(f1,session,1/60);feedback.step(f2,session,1/60)
assert(hooks.race==1,'duplicate race soundtrack hook')
session.race.drivers[1].laps=session.track.laps-1;session.race.drivers[2].laps=session.track.laps-1
feedback.step(f1,session,1/60);feedback.step(f2,session,1/60)
assert(hooks.final_lap==1,'duplicate final-lap music hook')
session.race.drivers[1].finished=true
feedback.step(f1,session,1/60);feedback.step(f2,session,1/60);assert(hooks.results==0,'results music starts before both finish')
session.race.drivers[2].finished=true
feedback.step(f1,session,1/60);feedback.step(f2,session,1/60);assert(hooks.results==1,'duplicate co-op results music hook')
for name in pairs(hooks) do audio.hooks[name]=previous[name] end
audio.detach('race');assert(voices.count()==0)
print('AUDIO CONTRACT PASS lifecycle, voice limits, pause, contacts, engine smoothing, two human engines and shared soundtrack hooks')
