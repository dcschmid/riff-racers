-- Behavior contracts: registries, input ownership/repeat and asynchronous cancellation.
hash=function(value) return value end
local content=require "game.content.catalog"
assert(content.worlds[1].config.name=="Heavy Metal")
assert(content.track("iron_chorus").laps==3)
local saved_worlds,saved_tracks=content.worlds,content.tracks
content.worlds={{id="first"},{id="second"}}
content.tracks={{id="one",world_id="first"},{id="two",world_id="second"},{id="three",world_id="second"}}
assert(#content.for_world("second")==2 and content.for_world("first")[1].id=="one")
assert(content.world("second")==content.worlds[2] and content.track("three")==content.tracks[3])
content.worlds,content.tracks=saved_worlds,saved_tracks
local prefs=require "game.app.preferences"
local clean=prefs.sanitize({master=-3,music=7,sfx="bad",deadzone=.9,intro_seen="yes"})
assert(clean.master==0 and clean.music==1 and clean.sfx==1 and clean.deadzone==.4 and not clean.intro_seen)
assert(prefs.sanitize(nil).deadzone==.15)
local navigation=require "game.ui.common.navigation"
local nav=navigation.new()
assert(navigation.event(nav,"pad_up",{gamepad=1,value=1})=="up")
navigation.clear(nav)
assert(navigation.event(nav,"pad_up",{gamepad=0,value=.4})==nil)
assert(navigation.event(nav,"pad_up",{gamepad=0,value=.8})=="up")
assert(navigation.event(nav,"pad_up",{gamepad=0,value=.9})==nil)
assert(navigation.update(nav,.3)==nil and navigation.update(nav,.03)=="up")
navigation.event(nav,"pad_disconnected",{gamepad=0});assert(navigation.update(nav,1)==nil)
assert(navigation.event(nav,"start",{pressed=true})=="confirm")
navigation.clear(nav);assert(navigation.update(nav,1)==nil)
navigation.observe(nav,"throttle",{value=1});navigation.clear(nav)
assert(navigation.event(nav,"throttle",{value=1})==nil)
navigation.event(nav,"throttle",{released=true,value=0})
assert(navigation.event(nav,"throttle",{pressed=true,value=1})=="up")
local messages={};msg={url=function(x) return x end,post=function(target,name,data) messages[#messages+1]={target,name,data} end}
local loader=require "game.app.loader"
local l=loader.new();local a={proxy="#a",camera="a",kind="showcase"};local b={proxy="#b",camera="b",kind="race"}
loader.request(l,a);loader.request(l,b)
assert(loader.message(l,"proxy_loaded","#a")==nil and messages[#messages][2]=="unload")
loader.message(l,"proxy_unloaded","#a");assert(messages[#messages][1]=="#b" and messages[#messages][2]=="async_load")
assert(loader.message(l,"proxy_loaded","#b")=="race" and not l.busy)
loader.request(l,nil);assert(messages[#messages][2]=="unload")
loader.message(l,"proxy_unloaded","#b");assert(not l.loaded and not l.busy)
local result=require "game.app.result"
local d={finished=true,position=2,finish_time=123.45,best_lap=39}
local snapshot=result.snapshot({race={drivers={d}}},{world_id="w",track_id="t",driver_id="d",kart_id="k"})
d.finish_time=999
assert(snapshot.total_time==123.45 and snapshot.position==2 and snapshot.groove_earned==nil)
assert(result.snapshot({race={drivers={{finished=false}}}},{})==nil)
print("SHELL CONTRACT PASS registries, preferences, ownership, analog threshold, repeat, disconnect, proxy cancellation")
