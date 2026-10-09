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
 difficulty="headliner",assists={auto_recovery=false,track_guidance=true},equipped={kart="riff_runner"},
 records={iron_chorus={overall={best_total=93}}},seen_rewards={example=true}})
check(p.master==.37 and p.music==.82 and p.sfx==0,"migration retains existing non-grid mixer levels and silence")
check(p.preferences.version==schema.VERSION and schema.get(p,"controls.steering_deadzone")==.2,"new preference defaults preserve the old native steering gate")
check(schema.get(p,"audio.dynamic_music") and schema.get(p,"graphics.vsync") and not schema.get(p,"graphics.bloom"),"defaults preserve the original presentation")
for _,bad in ipairs({false,7,"corrupt"}) do check(schema.sanitize({preferences=bad}).controls.sensitivity==1,"malformed preference container is safe") end
local false_values=profile.sanitize({preferences={audio={dynamic_music=false,menu_music=false},graphics={vsync=false,color_grade=false}}})
check(not schema.get(false_values,"audio.menu_music") and not schema.get(false_values,"graphics.vsync"),"false values survive sanitize")
check(schema.clean(schema.by_id['controls.sensitivity'],0/0)==1,"NaN is rejected")
check(schema.clean(schema.by_id['controls.steering_deadzone'],9)==.4,"deadzone cannot make steering unusable")
check(schema.clean(schema.by_id['graphics.render_scale'],99)==100,"unsupported selector values fall back")
local audio=schema.by_id['audio.master'];local v=1
for _=1,20 do v=model.adjust(audio,v,-1) end
check(v==0 and model.adjust(audio,0,-1)==0,"twenty 5 percent steps silence audio with bounded edges")
for _=1,20 do v=model.adjust(audio,v,1) end
check(v==1 and model.adjust(audio,.37,1)==.4,"steps do not drift and off-grid legacy levels snap")
check(model.window(1,8,8)==2 and model.window(2,1,8)==1,"focused options stay in the scroll window")
model.apply_preset(p,'audio',1);check(model.preset(p,'audio')=='QUIET' and p.master==.35,"audio preset changes actual saved buses")
schema.set(p,'audio.master',.4);check(model.preset(p,'audio')=='CUSTOM',"individual mixer edits are custom")
model.apply_preset(p,'graphics',1);check(model.preset(p,'graphics')=='LOW' and schema.get(p,'graphics.render_scale')==67,"quality presets alter scene resolution")
check(require('game.render.quality').preset(p)=='LOW',"existing graphics diagnostics and Settings share the same real preset definition")
schema.set(p,'graphics.surface_detail',true);check(model.preset(p,'graphics')=='CUSTOM',"individual quality edits are custom")
schema.set(p,'graphics.vsync',false);schema.set(p,'graphics.frame_limit',144)
local before={fans=p.fans,records=p.records,equipped=p.equipped,seen=p.seen_rewards}
schema.reset(p,'audio');check(p.master==1 and schema.get(p,'graphics.frame_limit')==144,"category reset affects only that category")
schema.reset(p);check(p.fans==before.fans and p.records==before.records and p.equipped==before.equipped and p.seen_rewards==before.seen and p.intro_seen,"reset all preserves progression, cosmetics and intro history")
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
check(input.read(neutral).steer==-.5,"native centre quantization cannot block steering after join or pause")
input.clear(neutral,true);input.event(neutral,'pad_right',{value=.5})
check(input.read(neutral).steer==0,"genuinely held steering is blocked across a reset")
input.event(neutral,'pad_right',{value=.03});input.event(neutral,'pad_right',{value=.5})
check(input.read(neutral).steer==-.5,"returning inside the configured neutral range releases the held-input guard")
local paused=model.rows('gameplay',1,function() return true end,true,true)
check(paused[1].id=='assists' and paused[#paused].disabled,"assists link remains and intro cannot replace a paused race")
local help=require('game.ui.controls.model').rows(saved)
check(help[2].keyboard[1].cap=='S' and help[3].keyboard[1].cap=='W',"help reflects the actual remapped controls")
runtime.use(old)
print('SETTINGS MODEL PASS: '..count..' migration, reset, presets, remapping and analog-effect assertions')
