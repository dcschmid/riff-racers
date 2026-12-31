-- Preferences must preserve progression, reject corrupt input, and affect real systems.
hash=hash or function(v) return v end
local model=require "game.ui.settings.model"
local schema=require "game.core.preferences.schema"
local profile=require "game.core.progression.profile"
local bindings=require "game.core.preferences.bindings"
local runtime=require "game.core.preferences.runtime"
local input=require "game.core.kart.input"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local p=profile.sanitize({master=.37,music=.82,sfx=0,ui=.1,ambience=.9,fans=123, intro_seen=true,
 difficulty="headliner",assists={auto_recovery=false,track_guidance=true},
 records={iron_chorus={overall={best_total=93}}}})
check(p.master==.37 and p.music==.82 and p.sfx==0,"migration retains existing non-grid mixer levels and silence")
check(p.preferences.version==schema.VERSION and schema.get(p,"controls.steering_deadzone")==.2,"new preference defaults preserve the old native steering gate")
check(schema.get(p,"audio.dynamic_music") and schema.get(p,"graphics.vsync") and schema.get(p,"graphics.quality")=="AUTO"
    and schema.get(p,"graphics.display_mode")=="FULLSCREEN" and schema.get(p,"graphics.dynamic_resolution")=="AUTO","defaults: AUTO quality, fullscreen, dynamic resolution")
for _,bad in ipairs({false,7,"corrupt"}) do check(schema.sanitize({preferences=bad}).controls.sensitivity==1,"malformed preference container is safe") end
local false_values=profile.sanitize({preferences={audio={dynamic_music=false,menu_music=false},graphics={vsync=false,display_mode="WINDOWED"}}})
check(not schema.get(false_values,"audio.menu_music") and not schema.get(false_values,"graphics.vsync"),"false values survive sanitize")
check(schema.get(false_values,"graphics.display_mode")=="WINDOWED","a saved WINDOWED display mode survives sanitize")
local legacy=profile.sanitize({preferences={graphics={render_scale=67,bloom=true,particles="LOW",surface_detail=false,color_grade=false}}})
check(schema.get(legacy,"graphics.render_scale")==67 and schema.get(legacy,"graphics.quality")=="AUTO" and legacy.preferences.graphics.bloom==nil,"old graphics settings load: scale kept, quality AUTO, retired options dropped")
check(schema.clean(schema.by_id['controls.sensitivity'],0/0)==1,"NaN is rejected")
check(schema.clean(schema.by_id['controls.steering_deadzone'],9)==.4,"deadzone cannot make steering unusable")
check(schema.clean(schema.by_id['graphics.render_scale'],99)==0,"unsupported selector values fall back (render scale: PRESET)")
check(model.adjust(schema.by_id['graphics.quality'],"AUTO",1)=="PERFORMANCE" and model.adjust(schema.by_id['graphics.quality'],"ULTRA",1)=="AUTO","quality cycles AUTO, Performance ... Ultra")
local graphics_rows=model.rows('graphics',1,function() return true end)
local ids={};for _,d in ipairs(graphics_rows) do ids[#ids+1]=d.id end
check(ids[1]=="graphics.quality" and ids[2]=="graphics.display_mode" and ids[3]=="graphics.dynamic_resolution" and #ids==7 and ids[7]=="graphics.renderer","graphics rows: quality, display mode, dynamic resolution, V-Sync, frame limit, render scale, renderer")
check(model.value(p,schema.by_id['graphics.render_scale'])=="PRESET","render scale 0 reads PRESET")
check(not schema.by_id['graphics.auto_level'] or schema.by_id['graphics.auto_level'].hidden,"the learned AUTO level is not a visible setting")
local audio=schema.by_id['audio.master'];local v=1
for _=1,20 do v=model.adjust(audio,v,-1) end
check(v==0 and model.adjust(audio,0,-1)==0,"twenty 5 percent steps silence audio with bounded edges")
for _=1,20 do v=model.adjust(audio,v,1) end
check(v==1 and model.adjust(audio,.37,1)==.4,"steps do not drift and off-grid legacy levels snap")
check(model.window(1,8,8)==2 and model.window(2,1,8)==1,"focused options stay in the scroll window")
model.apply_preset(p,'audio',1);check(model.preset(p,'audio')=='QUIET' and p.master==.35,"audio preset changes actual saved buses")
schema.set(p,'audio.master',.4);check(model.preset(p,'audio')=='CUSTOM',"individual mixer edits are custom")
schema.set(p,'graphics.quality','HIGH');check(require('game.render.quality').preset(p)=='HIGH',"diagnostics and Settings share the one quality selector")
check(model.preset(p,'graphics')=='HIGH',"the graphics category reports its quality level")
schema.set(p,'graphics.vsync',false);schema.set(p,'graphics.frame_limit',144)
local before={fans=p.fans,records=p.records}
schema.reset(p,'audio');check(p.master==1 and schema.get(p,'graphics.frame_limit')==144,"category reset affects only that category")
schema.reset(p);check(p.fans==before.fans and p.records==before.records and p.intro_seen,"reset all preserves progression and intro history")
local maps=p.preferences.controls.bindings
local ok,conflict=bindings.assign(maps,'keyboard','throttle','key_s')
check(not ok and conflict=='brake' and maps.keyboard.throttle[1]=='key_w',"conflicts leave bindings intact until explicit confirmation")
check(bindings.assign(maps,'keyboard','throttle','key_s',true) and maps.keyboard.brake[1]=='key_w',"confirmed swap preserves both actions")
check(not bindings.assign(maps,'keyboard','throttle','key_r',true),"quick restart remains reserved")
local saved=profile.sanitize(p);check(saved.preferences.controls.bindings.keyboard.throttle[1]=='key_s',"custom binding survives save sanitize")
local old=runtime.profile;runtime.use(saved)
local controls=input.new(true)
input.event(controls,'key_s',{pressed=true,value=1});check(input.read(controls).throttle==1,"remapped keyboard actually accelerates")
input.event(controls,'key_s',{released=true,value=0});input.event(controls,'key_w',{pressed=true,value=1})
check(input.read(controls).brake==1 and input.read(controls).throttle==0,"explicit binding swap affects gameplay")
input.clear(controls,true);input.event(controls,'key_w',{value=1});check(input.read(controls).brake==0,"held physical sources stay blocked after a remap or pause")
input.event(controls,'key_w',{released=true,value=0});input.event(controls,'pad_right',{value=.1});check(input.read(controls).steer==0,"stick drift is filtered")
schema.set(saved,'controls.steering_deadzone',0);check(input.read(controls).steer==-.1,"zero deadzone permits small real input")
schema.set(saved,'controls.response','SMOOTH');local smooth=input.read(controls).steer
schema.set(saved,'controls.response','QUICK');check(math.abs(smooth)<.1 and math.abs(input.read(controls).steer)>.1,"response presets change analog steering")
schema.set(saved,'controls.sensitivity',1.5);input.event(controls,'pad_right',{value=1});check(input.read(controls).steer==-1,"high sensitivity is clamped")
schema.set(saved,'controls.throttle_deadzone',.2);input.event(controls,'pad_throttle',{value=.1});check(input.read(controls).throttle==0,"trigger deadzone filters light pressure")
input.event(controls,'pad_throttle',{value=.6});check(math.abs(input.read(controls).throttle-.5)<1e-8,"remaining trigger travel is normalized")
input.event(controls,'pad_throttle',{value=1});check(input.read(controls).throttle==1,"trigger still reaches full throttle")
local neutral=input.new(true);schema.set(saved,'controls.steering_deadzone',.2)
schema.set(saved,'controls.response','LINEAR');schema.set(saved,'controls.sensitivity',1)
input.event(neutral,'pad_right',{value=1/65536});input.clear(neutral,true)
input.event(neutral,'pad_right',{value=.5})
check(math.abs(input.read(neutral).steer+.375)<1e-9,"native centre quantization cannot block steering after join or pause (the travel past the 0.2 dead zone is rescaled: 0.5 -> 0.375)")
input.clear(neutral,true);input.event(neutral,'pad_right',{value=.5})
check(input.read(neutral).steer==0,"genuinely held steering is blocked across a reset")
input.event(neutral,'pad_right',{value=.03});input.event(neutral,'pad_right',{value=.5})
check(math.abs(input.read(neutral).steer+.375)<1e-9,"returning inside the configured neutral range releases the held-input guard")
local paused=model.rows('gameplay',1,function() return true end,true,true)
check(paused[1].id=='assists' and paused[#paused].disabled,"assists link remains and intro cannot replace a paused race")
local help=require('game.ui.controls.model').rows(saved)
check(help[2].keyboard[1].cap=='S' and help[3].keyboard[1].cap=='W',"help reflects the actual remapped controls")
runtime.use(old)
-- UI explains timing without changing application/default ownership.
check(model.effect(schema.by_id["graphics.display_mode"],false)=="WINDOWED RESTARTS ONCE" and model.effect(schema.by_id['graphics.display_mode'],true)=="APPLIES ON NEXT LAUNCH","display restart versus a paused race")
check(model.effect(paused[1],true)=="APPLIES FROM YOUR NEXT RACE" and model.effect(paused[#paused],true)=="AVAILABLE AFTER THIS RACE","assist snapshots and disabled actions explain their timing")
check(model.effect(paused[1],true,true)=="AFTER THIS TOUR" and model.effect(paused[1],false,true)=="CHOOSE IN RACE SETUP","an active tour keeps its snapshot and stale launch metadata does not lock the main menu")
check(model.effect(schema.by_id['audio.master'])=="APPLIES NOW","normal values keep immediate application")
check(model.effect(schema.by_id['gameplay.race_intro'])=="APPLIES FROM YOUR NEXT RACE" and model.effect(schema.by_id['gameplay.race_intro'],true)=="APPLIES FROM YOUR NEXT RACE","the opening cinematic is chosen at the next race start and says so")
local unknown={index=0,connected=true,unknown=true,name="Unmapped HID"}
local mapped={index=4,connected=true,unknown=false,name="Actual controller"}
local chosen,n=model.controller({unknown,mapped})
check(chosen==mapped and n==1,"a mapped controller remains visible beside an earlier unknown HID")
local second={index=2,connected=true}
check(model.controller({unknown,mapped,second})==second,"diagnostics deterministically choose the lowest mapped index")
check(model.controller({unknown})==unknown and model.controller({})==nil,"unmapped/no-controller states are truthful")
local status=require "game.ui.common.status"
local title,body,tone,retry=status.save({read_only=true,pending=true},true)
check(title=="PROFILE PROTECTED" and tone=="warning" and not retry,"read-only profile protection takes precedence over a transient saved time")
title,body,tone,retry=status.save({pending=true},true)
check(title=="NOT SAVED" and retry,"pending writes remain visible after leaving and revisiting Settings")
check(status.save({},true)=="SAVED" and status.save({})=="SAVES AUTOMATICALLY","successful and idle saves use the storage flags, not unrelated notices")
check(status.device_error(nil)==nil and status.device_error("full device diagnostic"):find("UNMAPPED INPUT DEVICE",1,true),"device footer remains concise without concealing an unmapped input")
local copy=require "game.ui.settings.dialog_copy"
check(copy.get('all').yes=="RESET SETTINGS" and copy.get('all').body:find('difficulty',1,true),"all reset names the action and preserves difficulty/history/progress")
check(copy.get('category',{category='audio'}).yes=="RESET AUDIO","category reset is explicit")
check(copy.get('bindings',{kind='gamepad'}).title=="RESET CONTROLLER BINDINGS?","device reset is explicit")
check(copy.get('swap',{label='S',conflict='brake',action='throttle'}).no=="KEEP BINDINGS","swap defaults to keeping the existing map")
check(copy.get('display',{mode='WINDOWED'}).no=="LATER" and copy.get('capture',{}, {action='throttle'}).capture,"restart/capture preserve their safe exit")
-- Every dialog carries a kicker, like every other confirmation card (UI sprint 2, package 17, C-05).
for _,c in ipairs({copy.get('all'),copy.get('category',{category='audio'}),copy.get('bindings',{kind='gamepad'}),copy.get('swap',{label='S',conflict='brake',action='throttle'}),
        copy.get('display',{mode='WINDOWED'}),copy.get('capture',{},{action='throttle'})}) do
    check(type(c.kicker)=="string" and #c.kicker>=1 and c.kicker==c.kicker:upper(),"dialog kicker is a short capitalised word: "..tostring(c.title))
    -- The card (settings/dialogs.lua CARD) holds four 20-unit body lines of 632 units above its buttons; 0.6 em per character is a cautious average width.
    check(math.ceil(#c.body*20*.6/632)<=4,"dialog body fits the card's four lines: "..tostring(c.title))
end
-- No option description may need more than the 7 lines of the detail panel (settings/detail.lua: 7 nodes, 338 units wide, 18 units; a longer text would lose its tail
-- silently). A cautious width model: 0.52 em per character on average, plus a quarter line of slack for word breaks.
for _,d in ipairs(schema.definitions) do
    check(math.ceil(#d.description*18*.52/338+.25)<=7,"description of "..d.id.." fits the seven detail lines")
end
local navigation=require "game.ui.common.navigation"
local nav=navigation.new();nav.settings=true
check(navigation.event(nav,'wheel_down',{pressed=true})=='wheel_down' and navigation.event(nav,'wheel_up',{pressed=true})=='wheel_up',"Settings can reach hidden rows using a real mouse wheel")
nav.settings=false
check(navigation.event(nav,'wheel_down',{pressed=true})=='any',"wheel routing is opt-in and leaves other screens unchanged")
-- DISPLAY MODE offers BORDERLESS only next to a fullscreen-capable window manager (UI sprint 2); a stored value that is not offered still steps on.
local mode=schema.by_id["graphics.display_mode"]
local saved_display=package.loaded["game.core.preferences.display"]
package.loaded["game.core.preferences.display"]={wm_listed=function() return false end}
check(#model.values(mode)==2 and model.adjust(mode,"FULLSCREEN",1)=="WINDOWED" and model.adjust(mode,"WINDOWED",1)=="FULLSCREEN","without a fullscreen-capable window manager only FULLSCREEN and WINDOWED are offered")
check(model.adjust(mode,"BORDERLESS",1)=="WINDOWED" and model.adjust(mode,"BORDERLESS",-1)=="WINDOWED","a stored BORDERLESS that is not offered here steps from FULLSCREEN")
package.loaded["game.core.preferences.display"]={wm_listed=function() return true end}
check(#model.values(mode)==3 and model.adjust(mode,"FULLSCREEN",1)=="BORDERLESS" and model.adjust(mode,"BORDERLESS",1)=="WINDOWED" and model.adjust(mode,"WINDOWED",1)=="FULLSCREEN" and model.adjust(mode,"FULLSCREEN",-1)=="WINDOWED","with a fullscreen-capable window manager the three modes cycle")
package.loaded["game.core.preferences.display"]=saved_display
print('SETTINGS MODEL PASS: '..count..' migration, reset, presets, remapping and analog-effect assertions')
