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
add("controls","steering_deadzone","slider","STEERING DEADZONE","Ignore small stick movement","Ignores movement near the stick centre. Increase this if the kart steers by itself. Menu navigation has its own threshold.",.2,{min=0,max=.4,step=.05})
add("controls","throttle_deadzone","slider","THROTTLE DEADZONE","Right trigger","Ignores light pressure on the accelerator trigger. The remaining travel still reaches full throttle.",0,{min=0,max=.4,step=.05})
add("controls","brake_deadzone","slider","BRAKE DEADZONE","Left trigger","Ignores light pressure on the brake trigger. The remaining travel still reaches full braking.",0,{min=0,max=.4,step=.05})
add("controls","sensitivity","slider","STEERING SENSITIVITY","Analog steering strength","Adjusts analog steering after the deadzone and response curve. Full input is clamped; keyboard and D-pad steering stay unchanged.",1,{min=.5,max=1.5,step=.05})
add("controls","response","selector","STEERING RESPONSE","Shape the stick response","LINEAR follows stick travel. SMOOTH offers finer control near centre. QUICK responds earlier. All reach full steering.","LINEAR",{values={"LINEAR","SMOOTH","QUICK"}})
add("graphics","vsync","toggle","V-SYNC","Match display refresh","Synchronizes presentation with display refresh to reduce tearing. It can add latency. Frame limit uses DISPLAY while enabled; driver overrides may apply.",true,{desktop=true})
add("graphics","frame_limit","selector","FRAME LIMIT","Timer pacing with V-Sync off","Sets the target frame rate when V-Sync is off. V-Sync takes priority while enabled. Physics keeps its fixed 60 Hz step.",60,{values={30,60,90,120,144},desktop=true})
add("graphics","render_scale","selector","RENDER SCALE","3D resolution only","Lowers 3D resolution to reduce rendering work. Menus and HUD stay sharp. Lower values can soften edges and fine detail.",100,{values={50,67,75,80,90,100}})
add("graphics","surface_detail","toggle","SURFACE DETAIL","Material accents and light pools","Enables material highlights, contact shading and practical light pools in the world shader. Geometry and gameplay stay unchanged.",true)
add("graphics","color_grade","toggle","COLOUR GRADING","Concert colour finish","Applies the existing subtle cool colour grade to the 3D scene. Interface colours stay unchanged.",true)
add("graphics","bloom","toggle","GLOW","Soft emissive halo","Adds a soft halo around bright concert accents. Uses more rendering work and can soften edges. Disabled by default.",false)
add("graphics","particles","selector","TRAIL DENSITY","Decorative kart sparks","Reduces decorative spark spawn rates. Every drift tier, boost, route and race cue remains visible on every level.","HIGH",{values={"LOW","MEDIUM","HIGH"}})
add("gameplay","speed_effects","selector","SPEED CAMERA","Speed and boost field of view","Controls speed and boost field-of-view expansion. OFF keeps the base lens; LOW halves expansion. Camera tracking is unchanged.","FULL",{values={"OFF","LOW","FULL"}})
add("accessibility","hud_scale","selector","HUD SCALE","Race information size","Scales race HUD text and widgets around their screen anchors. Also scales the local co-op HUD. Menus keep their readable layout.",100,{values={90,100,110,120}})
add("accessibility","high_contrast","toggle","STRONG UI FOCUS","Brighter text and selection","Strengthens menu text and selected edges. Focus also has a marker and outline, so colour is never the only cue.",false)
add("accessibility","reduced_flashing","toggle","REDUCED STAGE FLASHES","Steadier concert lighting","Removes beat pulses and rapid light flicker from the stage and track lighting. Static lighting and gameplay cues remain visible.",false)
add("accessibility","reduced_brightness","toggle","REDUCED BRIGHT EFFECTS","Softer emissive accents","Reduces the extra brightness of reactive emissive effects and the post-process halo. Keeps static lighting and track cues.",false)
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
