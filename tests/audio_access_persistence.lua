-- S4-35: the three lines of the hand-over (docs/engineering/audio-sprint-4/sprint2-audio-settings-handoff.md section 4) in Sprint 2's preference schema, against the REAL schema, the REAL profile storage,
-- the REAL settings model and Sprint 2's OWN tests: they appear in the menu, are saved and loaded, come back after a restart, are reset with the category, and an old or damaged save is the default. Nothing of
-- Sprint 2 is changed: the proposed lines are cut out of the hand-over document, appended to a COPY of the schema in memory, and swapped in for the duration of this file.
--   python3 tools/validation/run_lua.py tests/audio_access_persistence.lua
hash=hash or function(v) return v end
local checks=0
local function check(ok,why) checks=checks+1;if not ok then error(why,2) end end
local function clone(v) if type(v)~="table" then return v end local r={};for k,x in pairs(v) do r[k]=clone(x) end;return r end
local function read(path) local f=assert(io.open(path,"r"),path);local text=f:read("*a");f:close();return text end

-- 1. the patched schema: the real file plus the block of the hand-over ----------------------------------------------------------------------------------------------------------------------------------
local original=package.loaded["game.core.preferences.schema"] or require("game.core.preferences.schema")
local SWAPPED={"game.core.preferences.schema","game.core.preferences.runtime","game.ui.settings.model","game.core.progression.profile"}
local saved={};for _,name in ipairs(SWAPPED) do saved[name]=package.loaded[name] end
local doc=read("docs/engineering/audio-sprint-4/sprint2-audio-settings-handoff.md")
local block=doc:match("%-%- BEGIN S4%-35 schema\n(.-)%-%- END S4%-35 schema")
check(block and block:find('add%("audio","reduced_dynamics"') and block:find('add%("audio","stereo_width"') and block:find('add%("audio","engine_level"'),"the hand-over carries the three lines")
local source=read("game/core/preferences/schema.lua")
-- Since 2026-11-27 (the owner's approval) the three lines ARE in the real schema: they must be exactly the lines of the hand-over. Before that (or if they were ever taken out again) they are appended to a COPY in memory.
local patched
if original.by_id["audio.reduced_dynamics"] then
    check(source:find(block,1,true),"the lines of the real schema are the lines of the hand-over, character for character")
    patched=original
else
    local at=source:find('add("controls","steering_deadzone"',1,true)
    check(at,"the schema's controls section is where the lines go before")
    patched=load(source:sub(1,at-1)..block..source:sub(at),"=schema(S4-35)")()
end
check(patched.by_id["audio.reduced_dynamics"] and patched.by_id["audio.stereo_width"] and patched.by_id["audio.engine_level"],"the schema defines the three options")
local order={};for _,d in ipairs(patched.definitions) do if d.category=="audio" then order[#order+1]=d.id end end
check(table.concat(order,",")=="audio.master,audio.music,audio.sfx,audio.ambience,audio.ui,audio.menu_music,audio.dynamic_music,audio.mute_unfocused,audio.reduced_dynamics,audio.stereo_width,audio.engine_level","the new rows follow the old ones, in the order of the hand-over")
local function swap_in()
    package.loaded["game.core.preferences.schema"]=patched
    for _,name in ipairs({"game.core.preferences.runtime","game.ui.settings.model","game.core.progression.profile"}) do package.loaded[name]=nil end
end
local function swap_out() for _,name in ipairs(SWAPPED) do package.loaded[name]=saved[name] end end
swap_in()
local ok,err=pcall(function()
    local schema=package.loaded["game.core.preferences.schema"]
    local model=require "game.ui.settings.model"
    local profile=require "game.core.progression.profile"
    local runtime=require "game.core.preferences.runtime"
    local access=require "game.core.audio.access"

    -- 2. definitions: complete, defaults allowed, the words the audio side understands -----------------------------------------------------------------------------------------------------------------
    for _,id in ipairs({"audio.reduced_dynamics","audio.stereo_width","audio.engine_level"}) do
        local d=schema.by_id[id]
        check(d.type=="selector" and type(d.label)=="string" and #d.label>0 and #d.sub<=29 and #d.label<=22 and #d.description>20 and #d.description<=200,id.." has a label, a short hint and a description that fits")
        check(schema.clean(d,d.default)==d.default,id.." default is an allowed value")
        for _,v in ipairs(d.values) do check(schema.clean(d,v)==v,id.." offers "..v) end
        for _,bad in ipairs({true,false,0,-1,1e9,0/0,"x","","off","strong","60",{},{1}}) do
            local v=schema.clean(d,bad);local allowed=false;for _,x in ipairs(d.values) do if x==v then allowed=true end end
            check(allowed,id.." survives the hostile value "..tostring(bad))
        end
    end
    -- every value the schema offers is a word the audio side reads (and nothing it offers is unknown to it)
    for _,v in ipairs(schema.by_id["audio.reduced_dynamics"].values) do check(access.DYNAMICS[v]~=nil,"access knows "..v) end
    for _,v in ipairs(schema.by_id["audio.stereo_width"].values) do check(access.WIDTH[v]~=nil,"access knows "..v) end
    for _,v in ipairs(schema.by_id["audio.engine_level"].values) do check(access.ENGINE[v]~=nil,"access knows "..v) end
    check(access.KEYS.dynamics=="audio.reduced_dynamics" and access.KEYS.width=="audio.stereo_width" and access.KEYS.engine=="audio.engine_level","the keys the audio side reads are the ones of the hand-over")

    -- 3. the menu: the rows are there, step through, show a word ----------------------------------------------------------------------------------------------------------------------------------
    local rows=model.rows("audio",1,function() return true end,false,false)
    check(#rows==11,"the page AUDIO has eleven rows ("..#rows..")")
    local ids={};for _,r in ipairs(rows) do ids[#ids+1]=r.id end
    check(ids[9]=="audio.reduced_dynamics" and ids[10]=="audio.stereo_width" and ids[11]=="audio.engine_level","the three rows are the last three")
    local p=profile.sanitize({})
    local d=schema.by_id["audio.reduced_dynamics"]
    check(model.value(p,d)=="OFF" and model.effect(d,false,false)=="APPLIES NOW","the row shows its word and says it applies now")
    local v=schema.get(p,d.id);local seen={}
    for _=1,3 do v=model.adjust(d,v,1);seen[#seen+1]=v end
    check(table.concat(seen,",")=="MODERATE,STRONG,OFF","the right arrow steps OFF, MODERATE, STRONG and round")
    v=model.adjust(d,"OFF",-1);check(v=="STRONG","the left arrow from OFF is STRONG")
    check(model.preset(p,"audio")=="LOUD","the presets still read the five sliders only: a fresh profile is still LOUD")
    schema.set(p,"audio.stereo_width","CENTRE");check(model.preset(p,"audio")=="LOUD","a width does not make the mixer CUSTOM")

    -- 4. persistence: a choice, a restart, an old save, a damaged save ----------------------------------------------------------------------------------------------------------------------------------
    local chosen=profile.sanitize({})
    schema.set(chosen,"audio.reduced_dynamics","STRONG");schema.set(chosen,"audio.stereo_width","NARROW");schema.set(chosen,"audio.engine_level","60%")
    check(chosen.preferences.audio.reduced_dynamics=="STRONG" and chosen.preferences.audio.stereo_width=="NARROW" and chosen.preferences.audio.engine_level=="60%","the choices are in preferences.audio (the profile's group, not its root)")
    local file=clone(chosen)                                  -- what sys.save writes and sys.load gives back: a copy
    local restarted=profile.sanitize(file)
    check(schema.get(restarted,"audio.reduced_dynamics")=="STRONG" and schema.get(restarted,"audio.stereo_width")=="NARROW" and schema.get(restarted,"audio.engine_level")=="60%","after a restart the three choices are back")
    check(restarted.preferences.version==schema.VERSION,"the schema version is unchanged")
    -- the choices do not disturb the mixer and the old toggles
    check(schema.get(restarted,"audio.master")==1 and schema.get(restarted,"audio.menu_music")==true and schema.get(restarted,"audio.mute_unfocused")==false,"the five sliders and three toggles are as they were")
    local old=profile.sanitize({master=.5,music=.7,preferences={audio={menu_music=false}}})
    check(schema.get(old,"audio.reduced_dynamics")=="OFF" and schema.get(old,"audio.stereo_width")=="FULL" and schema.get(old,"audio.engine_level")=="100%","an old save (without the keys) starts the three at their defaults")
    check(schema.get(old,"audio.master")==.5 and schema.get(old,"audio.menu_music")==false,"and keeps what it had")
    for _,bad in ipairs({true,0,-1,1e9,0/0,"x","","strong",{},{1,2}}) do
        local q=profile.sanitize({preferences={audio={reduced_dynamics=bad,stereo_width=bad,engine_level=bad}}})
        check(schema.get(q,"audio.reduced_dynamics")=="OFF" and schema.get(q,"audio.stereo_width")=="FULL" and schema.get(q,"audio.engine_level")=="100%","a damaged value ("..tostring(bad)..") is the default")
    end
    for _,bad in ipairs({false,true,0,7,"corrupt",{},function() end}) do
        local q=profile.sanitize({preferences=bad})
        check(schema.get(q,"audio.reduced_dynamics")=="OFF","a damaged preference group ("..tostring(bad)..") is the default")
    end

    -- 5. reset: the category's reset takes the three with it -----------------------------------------------------------------------------------------------------------------------------------------
    local mixed=clone(restarted);schema.set(mixed,"audio.master",.3);schema.set(mixed,"audio.menu_music",false)
    schema.reset(mixed,"audio")
    check(schema.get(mixed,"audio.reduced_dynamics")=="OFF" and schema.get(mixed,"audio.stereo_width")=="FULL" and schema.get(mixed,"audio.engine_level")=="100%","RESET AUDIO puts the three back")
    check(schema.get(mixed,"audio.master")==1 and schema.get(mixed,"audio.menu_music")==true,"and the others")
    local all=clone(restarted);schema.reset(all)
    check(schema.get(all,"audio.stereo_width")=="FULL" and schema.get(all,"audio.engine_level")=="100%","RESET ALL too")
    local other=clone(restarted);schema.reset(other,"graphics")
    check(schema.get(other,"audio.reduced_dynamics")=="STRONG","another category's reset leaves them alone")

    -- 6. live: the profile the preferences hold IS the profile the settings screen writes; the audio side reads it at the next frame -----------------------------------------------------------------
    local live=profile.sanitize({})
    runtime.use(live)
    access.clear();access.settle()
    check(access.state.width==1 and access.state.dynamics==0 and (access.state.trim.engines or 1)==1,"a profile at its defaults: the sound as before")
    schema.set(live,"audio.stereo_width","CENTRE");schema.set(live,"audio.reduced_dynamics","MODERATE");schema.set(live,"audio.engine_level","40%")
    access.update(1/60)
    check(access.target.width==0 and access.target.dynamics==.5 and math.abs(access.target.trim.engines-.4)<1e-12,"the next frame reads the three choices (schema.set on the profile the runtime holds)")
    check(access.state.width<1 and access.state.width>.9,"... and the state starts to move towards them (a ramp, not a step): "..access.state.width)
    for _=1,300 do access.update(1/60) end
    check(access.state.width==0 and access.state.dynamics==.5 and math.abs(access.state.trim.engines-.4)<1e-9,"a few seconds later it is there")
    schema.reset(live,"audio");for _=1,300 do access.update(1/60) end
    check(access.state.width==1 and access.state.dynamics==0 and access.state.trim.engines==1,"RESET AUDIO brings the sound back, blended")
    -- an override beats the preference; taking it away gives the preference back
    schema.set(live,"audio.stereo_width","NARROW");access.set{width="FULL"};access.update(1/60);check(access.target.width==1,"the override beats the preference")
    access.clear();access.update(1/60);check(access.target.width==.5,"without it the preference is back")
    access.clear();access.settle()

    -- 7. Sprint 2's OWN tests, with the three lines in the schema ----------------------------------------------------------------------------------------------------------------------------------------
    local saved_sys=sys
    for _,file in ipairs({"tests/settings_persistence.lua","tests/settings_model.lua"}) do
        package.loaded["game.ui.settings.model"]=nil;package.loaded["game.core.progression.profile"]=nil;package.loaded["game.core.preferences.runtime"]=nil
        local fn=assert(loadfile(file),file)
        local ran,message=pcall(fn)
        check(ran,file.." with the three lines: "..tostring(message))
    end
    sys=saved_sys
    -- the text fit of every description in its box (Sprint 2's test) needs the real UI; it is run when it can be
    local fit=loadfile("tests/ui_text_fit.lua")
    if fit then
        package.loaded["game.ui.settings.model"]=nil
        local ran,message=pcall(fit)
        check(ran,"tests/ui_text_fit.lua with the three lines: "..tostring(message))
    end
end)
swap_out()
if not ok then error(err,0) end
check(package.loaded["game.core.preferences.schema"]==saved["game.core.preferences.schema"],"the real schema is back")
print(string.format("AUDIO ACCESS PERSISTENCE PASS: %d checks (the three lines of the hand-over, Sprint 2's settings_persistence, settings_model and ui_text_fit with them)",checks))
