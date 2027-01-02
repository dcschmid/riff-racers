-- Preference schema is independent of progression schema. Existing mixer keys stay at the profile root.
local M={VERSION=1,definitions={},by_id={}}
local function add(category,id,kind,label,sub,description,default,o)
    o=o or {};o.id=category.."."..id;o.category=category;o.key=id;o.type=kind;o.label=label;o.sub=sub
    o.description=description;o.default=default;o.apply=category
    M.definitions[#M.definitions+1]=o;M.by_id[o.id]=o
end
add("audio","master","slider","MASTER","Everything","Controls overall volume. Music, effects, ambience and interface sounds are multiplied by this value.",1,{min=0,max=1,step=.05})
add("audio","music","slider","MUSIC","Soundtrack","Adjusts the soundtrack without changing race effects or interface sounds.",1,{min=0,max=1,step=.05})
add("audio","sfx","slider","SFX","Kart and race effects","Adjusts engines, drift, collisions and race cues.",1,{min=0,max=1,step=.05})
add("audio","ambience","slider","AMBIENCE","Crowd and environment","Adjusts track atmosphere and crowd sounds. Heard during races.",1,{min=0,max=1,step=.05})
add("audio","ui","slider","UI","Menu and interface sounds","Adjusts menu navigation, confirmation and interface cues.",1,{min=0,max=1,step=.05})
add("audio","menu_music","toggle","MENU MUSIC","Keep the music in menus","Plays the menu soundtrack and track previews. Race and results music keep their own volume.",true)
add("audio","dynamic_music","toggle","DYNAMIC MUSIC","Groove and Remix intensity","Lets Groove, Remix and the final lap raise soundtrack intensity. Song transitions and race cues remain active.",true)
add("audio","mute_unfocused","toggle","MUTE WHEN UNFOCUSED","Silence when you switch apps","Mutes every audio bus while this window is unfocused, then restores your mix when you return.",false,{desktop=true})
add("audio","reduced_dynamics","selector","REDUCED DYNAMICS","Fewer sudden loud accents","Turns down the loudest one-shot accents (impacts, pit tools, crowd cheers) and makes the music dip less. Race cues, menu sounds and engines are never turned down.","OFF",{values={"OFF","MODERATE","STRONG"}})
add("audio","stereo_width","selector","STEREO WIDTH","Effects nearer the centre","NARROW halves the left-right placement of effects; CENTRE puts every effect in the middle of both ears (one ear or one speaker). The soundtrack keeps its stereo mix.","FULL",{values={"FULL","NARROW","CENTRE"}})
add("audio","engine_level","selector","ENGINE LEVEL","Kart engines only","Lowers only the engine sound of your kart and the rivals. SFX still scales everything, engines included. Race cues, collisions and the music keep their own level.","100%",{values={"100%","80%","60%","40%","20%"}})
add("controls","steering_deadzone","slider","STEERING DEADZONE","Ignore small stick movement","Ignores movement near the stick centre. Increase this if the kart steers by itself. Menu navigation has its own threshold.",.2,{min=0,max=.4,step=.05})
add("controls","throttle_deadzone","slider","THROTTLE DEADZONE","Right trigger","Ignores light pressure on the accelerator trigger. The remaining travel still reaches full throttle.",0,{min=0,max=.4,step=.05})
add("controls","brake_deadzone","slider","BRAKE DEADZONE","Left trigger","Ignores light pressure on the brake trigger. The remaining travel still reaches full braking.",0,{min=0,max=.4,step=.05})
add("controls","sensitivity","slider","STEERING SENSITIVITY","Analog steering strength","Adjusts analog steering after the deadzone and response curve. Full input is clamped; keyboard and D-pad steering stay unchanged.",1,{min=.5,max=1.5,step=.05})
add("controls","response","selector","STEERING RESPONSE","Shape the stick response","LINEAR follows stick travel. SMOOTH offers finer control near centre. QUICK responds earlier. All reach full steering.","LINEAR",{values={"LINEAR","SMOOTH","QUICK"}})
add("graphics","quality","selector","GRAPHICS QUALITY","AUTO adapts to your PC","AUTO measures real frame times while you race and adapts resolution and effects. Performance, Low, Medium, High and Ultra fix the level. Gameplay, AI, physics and race timing never change.","AUTO",{values={"AUTO","PERFORMANCE","LOW","MEDIUM","HIGH","ULTRA"}})
add("graphics","display_mode","selector","DISPLAY MODE","Fullscreen or window","FULLSCREEN is the default; on Linux it is real window-manager fullscreen. BORDERLESS (where offered) keeps a plain borderless window. WINDOWED restarts the game once. Your choice is remembered.","FULLSCREEN",{values={"FULLSCREEN","BORDERLESS","WINDOWED"},desktop=true})
add("graphics","dynamic_resolution","selector","DYNAMIC RESOLUTION","Keep 60 FPS","AUTO lowers the 3D resolution briefly when the GPU is under load and restores it slowly. OFF keeps the resolution of the quality level. Menus and HUD stay sharp.","AUTO",{values={"AUTO","OFF"}})
add("graphics","vsync","toggle","V-SYNC","Match display refresh","Synchronizes presentation with display refresh to reduce tearing. It can add latency. Frame limit uses DISPLAY while enabled; driver overrides may apply.",true,{desktop=true})
add("graphics","frame_limit","selector","FRAME LIMIT","Timer pacing with V-Sync off","Sets the target frame rate when V-Sync is off. V-Sync takes priority while enabled. Physics keeps its fixed 60 Hz step.",60,{values={30,60,90,120,144},desktop=true})
add("graphics","render_scale","selector","RENDER SCALE","3D resolution only","PRESET follows the quality level. A fixed value overrides the 3D resolution (the dynamic range scales with it). Menus and HUD stay sharp; lower values soften edges and detail.",0,{values={0,50,67,75,80,90,100}})
add("graphics","renderer","selector","RENDERER","Graphics interface","AUTO takes the best interface for your system. Choose another one only if the game looks wrong or runs slowly. The game restarts once. If your choice does not start, open the game again: it returns to AUTO.","AUTO",{values={"AUTO","DIRECTX 12","VULKAN","OPENGL","METAL"},desktop=true,renderer=true})
add("graphics","auto_level","selector","AUTO LEVEL","Learned by AUTO","Level AUTO kept stable for a while while racing. Not shown in Settings.","MEDIUM",{values={"PERFORMANCE","LOW","MEDIUM","HIGH"},hidden=true})
add("gameplay","race_intro","selector","RACE INTRO","Opening cinematic","ALWAYS SHOW plays the opening cinematic at every race start. FIRST TIME PER TRACK shows it once per track and starts straight from the grid afterwards. ALWAYS SKIP goes straight to the grid. The start countdown stays in every mode.","ALWAYS SHOW",{values={"ALWAYS SHOW","FIRST TIME PER TRACK","ALWAYS SKIP"}})
add("gameplay","speed_effects","selector","SPEED CAMERA","Speed and boost field of view","Controls speed and boost field-of-view expansion. OFF keeps the base lens; LOW halves expansion. Camera tracking is unchanged.","FULL",{values={"OFF","LOW","FULL"}})
add("gameplay","update_check","toggle","UPDATE CHECK","Ask itch.io once at start","Asks itch.io once at start whether a newer version exists and shows a notice in the main menu. Sends only the request (no account, no ID); itch.io sees your IP address. OFF: never contacts the network.",true,{itch=true})
add("gameplay","character_reactions","selector","DRIVER REACTIONS","Faces, nods and rivalries","FULL shows every driver's gestures and expressions. REDUCED keeps only collisions and the finish. OFF shows none. Visual only: racing, AI and results never change. REDUCED MOTION caps FULL at REDUCED.","FULL",{values={"FULL","REDUCED","OFF"}})
add("accessibility","hud_scale","selector","HUD SCALE","Race information size","Scales race HUD text and widgets around their screen anchors. Also scales the local co-op HUD. Menus keep their readable layout.",100,{values={90,100,110,120}})
add("accessibility","high_contrast","toggle","STRONG UI FOCUS","Brighter text and selection","Strengthens menu text and selected edges. Focus also has a marker and outline, so colour is never the only cue.",false)
add("accessibility","reduced_flashing","toggle","REDUCED STAGE FLASHES","Steadier concert lighting","Removes beat pulses, flashes and rapid light flicker from the stage and track lighting, the opening intro, the menus, the results and the race HUD. Static lighting and gameplay cues remain visible.",false)
add("accessibility","reduced_brightness","toggle","REDUCED BRIGHT EFFECTS","Softer emissive accents","Reduces the extra brightness of reactive emissive effects, the post-process halo and the light behind the menus. Keeps static lighting and track cues.",false)
add("accessibility","reduced_fog","toggle","REDUCED FOG","Clearer view of the road","Softens distance fog and ground mist. The weather, grip and race timing stay the same.",false)
add("accessibility","reduced_motion","toggle","REDUCED MOTION","Calmer menus and race HUD","Replaces slides, springs, shakes and count-ups in menus, results and the race HUD with short fades, swaps the podium camera sweep for a cut and eases the speed camera and landings. Gameplay, timing and sounds are unchanged.",false)
add("accessibility","hud_detail","selector","HUD DETAIL","Amount of race information","FULL shows every readout. COMPACT shows weather, tyre status and the best lap only when they carry news, and never hides pit advice or warnings. Solo HUD only; the race never changes.","FULL",{values={"FULL","COMPACT"}})
local function finite(v) return type(v)=="number" and v==v and math.abs(v)<math.huge end
function M.clean(d,v)
    if d.type=="toggle" then if type(v)=="boolean" then return v end;return d.default end
    if d.type=="slider" then return finite(v) and math.max(d.min,math.min(d.max,v)) or d.default end
    if d.values then for _,allowed in ipairs(d.values) do if v==allowed then return v end end end
    return d.default
end
function M.get(profile,id)
    local d=assert(M.by_id[id],id)
    if d.category=="audio" and d.type=="slider" then return M.clean(d,profile and profile[d.key]) end
    local prefs=profile and profile.preferences
    local group=type(prefs)=="table" and prefs[d.category]
    if type(group)=="table" then return M.clean(d,group[d.key]) end
    return d.default
end
function M.set(profile,id,value)
    local d=assert(M.by_id[id],id);value=M.clean(d,value)
    if d.category=="audio" and d.type=="slider" then profile[d.key]=value;return end
    profile.preferences=profile.preferences or {};profile.preferences[d.category]=profile.preferences[d.category] or {}
    profile.preferences[d.category][d.key]=value
end
function M.sanitize(profile)
    local out={version=M.VERSION}
    for _,d in ipairs(M.definitions) do
        if not (d.category=="audio" and d.type=="slider") then
            out[d.category]=out[d.category] or {};out[d.category][d.key]=M.get(profile,d.id)
        end
    end
    out.controls.bindings=require("game.core.preferences.bindings").sanitize(type(profile.preferences)=="table" and profile.preferences.controls)
    return out
end
function M.reset(profile,category)
    for _,d in ipairs(M.definitions) do if not category or d.category==category then M.set(profile,d.id,d.default) end end
    if not category or category=="controls" then profile.preferences.controls.bindings=require("game.core.preferences.bindings").sanitize() end
    if not category or category=="gameplay" then
        for _,a in ipairs(require("game.content.foundation.progression").assists) do profile.assists[a.id]=a.default end
    end
end
return M
