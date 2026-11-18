-- UI sprint 2, package 16: every real option is reachable, defaults are safe, old and damaged saves load, and a restart restores the choices.
-- Only the schema, the Settings model and the profile storage are exercised; nothing here changes a default or the save format.
hash=hash or function(v) return v end
local schema=require "game.core.preferences.schema"
local model=require "game.ui.settings.model"
local bindings=require "game.core.preferences.bindings"
local profile=require "game.core.progression.profile"
local count=0
local function check(ok,message) count=count+1;if not ok then error(message,2) end end
local function clone(v) if type(v)~="table" then return v end local r={};for k,x in pairs(v) do r[k]=clone(x) end;return r end

-- In-memory stand-in for sys.save / sys.load: values are copied both ways, exactly like a serialised file.
local files,fail_writes={},false
sys={get_config_string=function() return "" end,get_save_file=function(_,name) return "memory/"..name end,
    get_sys_info=function() return {system_name="Linux"} end,
    load=function(path) local f=files[path];if f=="corrupt" then error("invalid file") end;return clone(f) or {} end,
    save=function(path,data) if fail_writes then error("disk unavailable") end;files[path]=clone(data);return true end}

local function allowed(d,v)
    if d.type=="toggle" then return type(v)=="boolean" end
    if d.type=="slider" then return type(v)=="number" and v==v and v>=d.min and v<=d.max end
    if d.values then for _,x in ipairs(d.values) do if x==v then return true end end end
    return false
end
local function group(profile_data,d)
    if d.category=="audio" and d.type=="slider" then return profile_data end
    return profile_data.preferences[d.category]
end

-- 1. Definitions are complete: no row can be blank, every default is itself an allowed value, ids are unique.
local seen={}
for _,d in ipairs(schema.definitions) do
    check(not seen[d.id],"duplicate preference id "..d.id);seen[d.id]=true
    check(type(d.label)=="string" and #d.label>0 and type(d.sub)=="string" and #d.sub>0 and type(d.description)=="string" and #d.description>20,
        d.id.." has a label, a one-line hint and a description")
    check(allowed(d,d.default),d.id.." default is an allowed value")
    check(schema.clean(d,d.default)==d.default,d.id.." default survives its own validation")
    if d.type=="selector" then check(type(d.values)=="table" and #d.values>=2,d.id.." selector offers at least two values") end
end

-- 2. A first launch (nothing saved) is exactly the schema defaults.
local fresh=profile.sanitize({})
for _,d in ipairs(schema.definitions) do check(schema.get(fresh,d.id)==d.default,"fresh profile "..d.id.." is its default") end
check(fresh.preferences.version==schema.VERSION,"the preference schema version is unchanged")

-- 3. Hostile values never leave the allowed set, in any of the places a value can be read from.
local hostile={true,false,0,-1,1e9,-1e9,math.huge,-math.huge,0/0,"x","","true","60","NaN",{},{1,2},{x=1}}
for _,d in ipairs(schema.definitions) do
    for _,bad in ipairs(hostile) do
        local v=schema.clean(d,bad)
        check(allowed(d,v),d.id.." survives hostile value "..tostring(bad).." as an allowed value")
        local p
        if d.category=="audio" and d.type=="slider" then p=profile.sanitize({[d.key]=bad}) else p=profile.sanitize({preferences={[d.category]={[d.key]=bad}}}) end
        check(allowed(d,schema.get(p,d.id)),d.id.." from a damaged save is an allowed value ("..tostring(bad)..")")
    end
    -- A missing key and a missing group fall back to the default and leave the other keys alone.
    local p=profile.sanitize({preferences={[d.category]={}}})
    check(schema.get(p,d.id)==d.default,d.id.." missing key -> default")
end
for _,bad in ipairs({false,true,0,7,"corrupt",{},{1,2,3},function() end}) do
    local p=profile.sanitize({preferences=bad})
    check(p.master==1 and schema.get(p,"graphics.quality")=="AUTO" and p.preferences.controls.bindings.keyboard.throttle[1]=="key_w",
        "a damaged preference container loads as the defaults ("..tostring(bad)..")")
end
for _,bad in ipairs({false,"x",7,{},{keyboard=7},{keyboard={throttle="key_w"}},{keyboard={throttle={7,{},"nonsense","key_f1"}}},{gamepad={drift={"pad_nonsense"}}}}) do
    local b=bindings.sanitize({bindings=bad})
    for _,action in ipairs(bindings.actions) do check(#b.keyboard[action]>=1,"keyboard "..action.." keeps a key after damaged bindings") end
    for _,action in ipairs(bindings.pad_actions) do check(#b.gamepad[action]>=1,"gamepad "..action.." keeps a button after damaged bindings") end
    local used={}
    for _,kind in ipairs({"keyboard","gamepad"}) do for _,list in pairs(b[kind]) do for _,key in ipairs(list) do
        check(not used[kind..key],"damaged bindings never give one input to two actions");used[kind..key]=true
    end end end
end

-- 4. Old saves stay usable: progression is untouched and the new options start at their defaults.
local old=profile.sanitize({master=.42,music=.5,sfx=.25,ambience=.9,ui=.1,fans=777,intro_seen=true,difficulty="headliner",
    assists={auto_recovery=false,track_guidance=true},records={iron_chorus={overall={best_total=93}}}})
check(old.master==.42 and old.music==.5 and old.sfx==.25 and old.ambience==.9 and old.ui==.1,"an old save keeps its five mixer levels")
check(old.fans==777 and old.intro_seen and old.difficulty=="headliner" and old.assists.auto_recovery==false and old.records.iron_chorus.overall.best_total==93,"an old save keeps its progress")
for _,d in ipairs(schema.definitions) do
    if not (d.category=="audio" and d.type=="slider") then check(schema.get(old,d.id)==d.default,"an old save starts "..d.id.." at its default") end
end
local partial=profile.sanitize({preferences={graphics={quality="HIGH",render_scale=75,bloom=true,particles="LOW"},accessibility={reduced_motion=true,unknown_future_option=3},
    audio={menu_music=false},controls={response="QUICK"},gameplay={speed_effects="LOW"}},unknown_root_key={1,2,3}})
check(schema.get(partial,"graphics.quality")=="HIGH" and schema.get(partial,"graphics.render_scale")==75 and schema.get(partial,"accessibility.reduced_motion")==true,"a partial save keeps what it has")
check(schema.get(partial,"audio.menu_music")==false and schema.get(partial,"controls.response")=="QUICK" and schema.get(partial,"gameplay.speed_effects")=="LOW","a partial save keeps every category it has")
check(partial.preferences.graphics.bloom==nil and partial.preferences.graphics.particles==nil and partial.preferences.accessibility.unknown_future_option==nil,"retired and unknown keys are dropped, not carried forever")
check(schema.get(partial,"graphics.dynamic_resolution")=="AUTO" and schema.get(partial,"accessibility.hud_scale")==100 and schema.get(partial,"accessibility.hud_detail")=="FULL","options missing from a partial save are their defaults")

-- 5. A restart restores every choice: every option moved off its default, written through the real profile storage, read back, compared.
local function other(d)
    if d.type=="toggle" then return not d.default end
    if d.type=="slider" then return d.default==d.max and d.min or d.max end
    for i=#d.values,1,-1 do if d.values[i]~=d.default then return d.values[i] end end
end
files={}
local p=profile.load()
for _,d in ipairs(schema.definitions) do if not d.hidden then schema.set(p,d.id,other(d)) end end
bindings.assign(p.preferences.controls.bindings,"keyboard","throttle","key_x",true)
bindings.assign(p.preferences.controls.bindings,"gamepad","pit","pad_confirm",true)
p.fans=4242;p.assists.track_guidance=false
check(profile.save(p),"settings save to the profile")
local expect={}
for _,d in ipairs(schema.definitions) do if not d.hidden then expect[d.id]=schema.get(p,d.id);check(expect[d.id]~=d.default,d.id.." was really moved off its default for the restart test") end end
local expect_bindings=clone(p.preferences.controls.bindings)
for round=1,2 do
    profile.read_only=false;profile.current=nil
    local back=profile.load()
    for id,v in pairs(expect) do check(schema.get(back,id)==v,"after restart "..id.." keeps its value (load "..round..")") end
    check(back.fans==4242 and back.assists.track_guidance==false,"after restart the progress is untouched")
    for _,kind in ipairs({"keyboard","gamepad"}) do for action,list in pairs(expect_bindings[kind]) do
        for i,key in ipairs(list) do check(back.preferences.controls.bindings[kind][action][i]==key,"after restart the "..kind.." binding "..action.." is kept") end
    end end
    check(profile.save(back),"the restored profile saves again")
end
-- Reset all restores every default and does not touch the progress.
schema.reset(p)
for _,d in ipairs(schema.definitions) do if not d.hidden then check(schema.get(p,d.id)==d.default,"reset all restores "..d.id) end end
check(p.fans==4242,"reset all keeps the progress")

-- 6. Damaged or unwritable storage never loses the choices.
files={}
p=profile.load();schema.set(p,"graphics.quality","ULTRA");schema.set(p,"accessibility.reduced_motion",true);check(profile.save(p),"writes work")
files["memory/preferences"]="corrupt"
profile.read_only=false
local recovered=profile.load()
check(schema.get(recovered,"graphics.quality")=="ULTRA" and schema.get(recovered,"accessibility.reduced_motion")==true,"a corrupt primary file is recovered from the backup copy")
check(profile.read_only,"a recovered profile is protected from overwriting the damaged original")
profile.read_only=false
files={};p=profile.load();fail_writes=true
schema.set(p,"graphics.quality","LOW")
check(not profile.save(p) and profile.pending,"a failing disk is reported, not hidden")
check(schema.get(p,"graphics.quality")=="LOW","the choice still applies in memory while the disk fails")
fail_writes=false;check(profile.save(p) and not profile.pending,"the save succeeds once the disk works again")
files={["memory/preferences"]={version=99,fans=100}};profile.read_only=false
local future=profile.load()
check(profile.read_only and not profile.save(future),"a save from a newer game is protected, never rewritten")
profile.read_only=false;profile.pending=false;files={}

-- 7. Every real option is reachable in Settings, once, in its own category; nothing is dead and nothing is listed twice.
package.loaded["game.core.launcher"]={available=function() return false end}
local function available() return true end
local listed={}
for _,c in ipairs(model.categories) do
    local rows=model.rows(c.id,1,available)
    local labels={}
    for _,r in ipairs(rows) do
        check(type(r.id)=="string" and type(r.label)=="string" and #r.label>0,"every row in "..c.id.." has an id and a label")
        check(not labels[r.label],"no two rows in "..c.id.." share the label "..r.label);labels[r.label]=true
        listed[r.id]=(listed[r.id] or 0)+1
        check(r.type=="button" or r.type=="binding" or schema.by_id[r.id],r.id.." is a real preference or an action")
    end
end
local category_ids={};for _,c in ipairs(model.categories) do category_ids[c.id]=true end
for _,d in ipairs(schema.definitions) do
    if d.hidden then check(not listed[d.id],d.id.." is hidden and not listed")
    else
        check(category_ids[d.category],d.id.." belongs to a category Settings shows")
        check(listed[d.id]==1,d.id.." appears exactly once in Settings (found "..tostring(listed[d.id] or 0)..")")
    end
end
-- Every value of every selector can be reached with the arrows and the cycle returns to where it started, in both directions.
for _,d in ipairs(schema.definitions) do
    if d.type=="selector" and not d.hidden then
        local list=model.values(d)
        local v,visited=list[1],{}
        for _=1,#list do visited[v]=true;v=model.adjust(d,v,1) end
        check(v==list[1],d.id.." cycles back to its first value")
        for _,x in ipairs(list) do check(visited[x],d.id.." can reach "..tostring(x)) end
        for _=1,#list do v=model.adjust(d,v,-1) end
        check(v==list[1],d.id.." cycles back going the other way")
        for _,x in ipairs(list) do check(#model.value({preferences={[d.category]={[d.key]=x}}},d)>0,d.id.." shows a readable value for "..tostring(x)) end
    end
end
-- The binding tabs list every rebindable action, with the reset button last.
for tab,kind in pairs({[2]="gamepad",[3]="keyboard"}) do
    local rows=model.rows("controls",tab,available)
    local actions=kind=="keyboard" and bindings.actions or bindings.pad_actions
    check(#rows==#actions+1 and rows[#rows].id=="reset_bindings:"..kind,kind.." tab lists every action and RESET BINDINGS")
    for i,action in ipairs(actions) do check(rows[i].action==action and rows[i].kind==kind,kind.." tab row "..i.." is "..action) end
end
-- A control that only exists on desktop hardware is not offered where it would do nothing.
local desktop_only,offered=0,0
for _,d in ipairs(schema.definitions) do if d.desktop then desktop_only=desktop_only+1 end end
for _,r in ipairs(model.rows("graphics",1,function(d) return not d.desktop end)) do offered=offered+1;check(not r.desktop,"a desktop-only option is not offered when unavailable") end
check(desktop_only>=3 and offered>=3,"the graphics page keeps the options that work everywhere")
print("SETTINGS PERSISTENCE PASS: "..count.." default, damaged-value, old-save, restart, recovery and reachability assertions")
