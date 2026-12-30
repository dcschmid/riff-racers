-- Savegame compatibility and migration (ALPHA-15), pure Lua over a virtual file system that can fail on demand. The scenarios of the work package, one block each:
--   S1 first install · S2 current save · S3 every older schema (v1..v4) migrates and keeps its data · S4 restart / second migration changes nothing · S5 deterministic steps
--   S6 missing fields and hostile values · S7 damaged file with a recovery copy (+ the deliberate restore) · S8 damaged file without one · S9 newer or invalid schema (downgrade)
--   S10 no write permission (every kind of failure) · S11 interruption (killed process, atomic and not atomic) · S12 manual backup restore · S13 update preference
--   S14 where the game writes · S15 what the player is told · S16 NEW PROFILE (keeps every old file, undoes a failed rename, never overwrites).
-- The shapes are SYNTHETIC (game/app/save_fixtures.lua); a schema 5 profile is built by the real code. The real engine (files, sys.save, the UI) is checked natively: ALPHA-15.md.
hash=hash or function(v) return v end
local fixtures=require "game.app.save_fixtures"
local count=0
local real_print=print
local function check(ok,message) count=count+1;if not ok then error(message,2) end end
local function clone(v) if type(v)~="table" then return v end local r={};for k,x in pairs(v) do r[k]=clone(x) end;return r end
local function same(a,b)
    if type(a)~=type(b) then return false end
    if type(a)~="table" then return a==b or (a~=a and b~=b) end
    for k,v in pairs(a) do if not same(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end

-- Virtual disk: a path holds a table (a good file) or "corrupt" (bytes sys.load cannot read). Failures are injected per path pattern.
local files,writes,deny,kill,saved_app,printed
local function reset() files,writes,deny,kill,saved_app={},{},nil,nil,nil end
sys={get_config_string=function(_,default) return default end,
    get_save_file=function(app,name) saved_app=app;return "save/"..app.."/"..name end,
    get_sys_info=function() return {system_name="Linux"} end,
    exists=function(path) return files[path]~=nil end,
    load=function(path) local f=files[path];if f=="corrupt" then error("invalid file") end;return clone(f) or {} end,
    save=function(path,data)
        if deny then
            local how=deny(path)
            if how=="error" then error("disk unavailable") elseif how=="false" then return false elseif how=="nil" then return nil end
        end
        if kill then
            kill.left=kill.left-1
            if kill.left==0 then                     -- the process dies in the middle of this write
                if not kill.atomic then files[path]="corrupt" end     -- a write that is not an atomic rename leaves a torn file
                error("process killed")
            end
        end
        files[path]=clone(data);writes[#writes+1]=path;return true
    end}
local PRIMARY,BACKUP,OLD="save/riff_racers/preferences","save/riff_racers/preferences.backup","save/riff_racers/preferences.migration-backup"

local profile=require "game.core.progression.profile"
local migrations=require "game.core.progression.migrations"
local schema=require "game.core.preferences.schema"
local manager=require "game.core.championship.manager"
local VERSION=profile.VERSION
print=function(text) printed=(printed or "")..tostring(text).."\n" end      -- the profile prints SAVE lines; keep them for the checks
local function load() printed=nil;return profile.load() end
-- Replace the raw-bytes copy of the damaged file by a recorder (the virtual disk has no bytes to copy).
local kept
profile.keep_damaged=function(path) kept=(kept or 0)+1;files[path..".damaged"]=files[path];return true end

-- What every fixture of a given schema must still hold after the upgrade.
local function holds(p,from)
    check(p.version==VERSION,"upgraded to the current schema")
    if from>=1 then
        check(p.master==.42 and p.music==.5 and p.sfx==.25 and p.ambience==.9 and p.ui==.1 and p.deadzone==.15 and p.intro_seen==true,"v"..from..": mixer levels, deadzone and intro flag survive")
    end
    if from>=2 then
        check(p.fans==1500 and p.difficulty=="opening_act","v"..from..": fans and difficulty survive")
        check(p.assists.auto_recovery==false and p.assists.track_guidance==true,"v"..from..": assists survive")
        local r=p.records.iron_chorus
        check(r and r.overall.best_total==93.5 and r.overall.best_lap==30.25 and r.overall.best_rating=="A" and r.overall.best_position==2 and r.overall.totals["3"]==93.5,"v"..from..": the best times survive")
        check(r.difficulties.headliner and r.difficulties.headliner.best_total==95,"v"..from..": the per-difficulty times survive")
        check(p.unlocks.tracks.razorline_riot==true and p.challenges.iron_chorus.first_win==true and p.awarded.welcome==true and p.seen_intros.iron_chorus==true,"v"..from..": unlocks, challenges and awards survive")
    end
    if from>=4 then
        check(p.campaign.tracks.iron_chorus.best_position==2 and p.campaign.unlocked.razorline_riot==true,"v"..from..": the campaign progress survives")
    end
    check(type(p.championships)=="table" and type(p.career)=="table" and type(p.coop_records)=="table" and type(p.campaign)=="table","every field of the current schema exists after the upgrade")
    check(schema.get(p,"gameplay.update_check")==true and schema.get(p,"graphics.quality")=="AUTO","options added later start at their documented defaults")
end

-- A schema 5 profile with a championship in progress, built by the real code.
local function current()
    local p=profile.sanitize(fixtures.v4())
    assert(manager.start(p,"metal","daniel_stormforge","headliner"))
    schema.set(p,"graphics.quality","HIGH");schema.set(p,"gameplay.update_check",false)
    p.version=VERSION
    return profile.sanitize(p)
end

-- S1 first install ---------------------------------------------------------------------------------------------------------------
reset()
local p=load()
check(not profile.read_only and profile.error_kind==nil and #writes==0,"S1: nothing is written just by starting")
check(p.version==VERSION and p.fans==0 and p.master==1 and schema.get(p,"gameplay.update_check")==true,"S1: a first start is exactly the defaults")
check(profile.save(p) and files[PRIMARY] and files[BACKUP] and not files[OLD],"S1: the first save writes the profile and its recovery copy, no upgrade backup")
check(files[PRIMARY].version==VERSION and same(files[PRIMARY],files[BACKUP]),"S1: both files hold the current schema")

-- S2 current save ----------------------------------------------------------------------------------------------------------------
reset();local saved=current();files[PRIMARY]=clone(saved)
p=load()
check(not profile.read_only and #writes==0 and files[OLD]==nil,"S2: a current save loads without any write and without an upgrade backup")
check(same(p,profile.sanitize(saved)) and next(p.championships.active)~=nil,"S2: everything, a championship in progress included, comes back unchanged")

-- S3 every older schema ----------------------------------------------------------------------------------------------------------
for from,name in ipairs({"v1","v2","v3","v4"}) do
    reset();local old=fixtures[name]();files[PRIMARY]=clone(old)
    check((from==1 and migrations.schema(old)==1) or migrations.schema(old)==from,"S3: "..name.." has schema "..from)
    p=load()
    check(not profile.read_only and profile.error_kind==nil,"S3: "..name.." loads without protection")
    holds(p,from)
    check(same(files[OLD],old),"S3: "..name..": the upgrade backup is the untouched old file")
    check(files[PRIMARY].version==VERSION and same(files[PRIMARY],p),"S3: "..name..": the upgraded profile is on disk")
    check(writes[1]==OLD and writes[2]==PRIMARY and #writes==2,"S3: "..name..": backup first, then the replacement, nothing else")
    -- S4 restart: a second start finds the upgraded file and changes nothing
    local on_disk=clone(files[PRIMARY]);local backup_before=clone(files[OLD]);writes={}
    local again=load()
    check(#writes==0 and same(files[PRIMARY],on_disk) and same(files[OLD],backup_before) and same(again,p),"S4: "..name..": a restart neither migrates again nor touches a file")
end
-- S5 the steps are deterministic and stepwise equal to the whole chain
local v2=fixtures.v2()
check(same(migrations.run(v2,VERSION),migrations.run(v2,VERSION)),"S5: the same input gives the same output")
local half=assert(migrations.run(v2,4))
check(half.version==4 and same(migrations.run(half,VERSION),migrations.run(v2,VERSION)),"S5: stopping at an intermediate schema and going on equals the whole chain")
check(same(v2,fixtures.v2()),"S5: the input is never modified")
check(migrations.run(fixtures.newer(),VERSION)==nil and select(2,migrations.run(fixtures.newer(),VERSION)):find("newer",1,true),"S5: a newer schema is refused with its reason")
check(migrations.run(fixtures.invalid(),VERSION)==nil and select(2,migrations.run(fixtures.invalid(),VERSION)):find("invalid",1,true),"S5: an invalid version is refused with its reason")
local gap=migrations.steps[3];migrations.steps[3]=nil
check(select(2,migrations.run(fixtures.v3(),VERSION)):find("missing migration from v3",1,true),"S5: a missing step is named, not skipped");migrations.steps[3]=gap
migrations.steps[3]=function(d) d.version=7;return d end
check(select(2,migrations.run(fixtures.v3(),VERSION)):find("failed",1,true),"S5: a step that does not advance by one is a failure");migrations.steps[3]=gap
migrations.steps[3]=function() error("boom") end
check(select(2,migrations.run(fixtures.v3(),VERSION)):find("boom",1,true),"S5: an exception inside a step is caught and named");migrations.steps[3]=gap

-- S6 missing fields and hostile values -------------------------------------------------------------------------------------------
reset();files[PRIMARY]={version=VERSION,fans=77,preferences={graphics={quality="HIGH"}}}
p=load()
check(p.fans==77 and schema.get(p,"graphics.quality")=="HIGH" and schema.get(p,"audio.menu_music")==true and next(p.championships.active)==nil,"S6: missing fields get their defaults, the valid ones stay")
reset();files[PRIMARY]={version=VERSION,fans=1234,intro_seen=true,difficulty="headliner",master=7,music=-3,sfx="loud",ambience=0/0,ui=math.huge,
    preferences={version=1,graphics={quality="MAXIMUM",render_scale=-5},accessibility={hud_scale=500}},records="no",unlocks=5,campaign=true}
p=load()
check(p.fans==1234 and p.intro_seen==true and p.difficulty=="headliner","S6: valid progress next to hostile values survives")
check(p.master==1 and p.music==0 and p.sfx==1 and p.ambience==1 and p.ui==1,"S6: out-of-range or wrong-typed levels become safe values")
check(schema.get(p,"graphics.quality")=="AUTO" and schema.get(p,"accessibility.hud_scale")==100,"S6: option values outside their set fall back to the default")
check(type(p.records)=="table" and type(p.unlocks)=="table" and type(p.campaign)=="table","S6: tables of the wrong type become empty tables")

-- S7 damaged primary with a recovery copy, and the deliberate restore ----------------------------------------------------------
reset();local good=current();files[PRIMARY]="corrupt";files[BACKUP]=clone(good)
p=load();kept=nil
check(profile.read_only and profile.error_kind=="unreadable" and profile.recovery_available==true,"S7: a damaged file is protected and a recovery copy is found")
check(same(p,profile.sanitize(good)),"S7: the recovery copy is what the player sees")
check(printed:find("SAVE PROTECTED",1,true),"S7: the log names the protection")
check(files[PRIMARY]=="corrupt" and #writes==0,"S7: the damaged original is not touched")
check(profile.save(p)==false and profile.pending and #writes==0,"S7: nothing is saved while protected (and the game knows it)")
local note=profile.protection()
check(note.kind=="unreadable" and note.can_restore and note.line:find("restore the last copy",1,true) and note.short:find("restore it in Settings",1,true),"S7: the player is told what to do")
check(profile.restore_backup()==true and kept==1,"S7: RESTORE BACKUP works")
check(files[PRIMARY].version==VERSION and files[PRIMARY..".damaged"]=="corrupt","S7: the damaged file was kept beside it, the recovery copy is in its place")
check(not profile.read_only and profile.error_kind==nil and same(profile.current,profile.sanitize(good)) and profile.protection()==nil,"S7: the profile works again, with all progress")
check(profile.save(profile.current) and not profile.pending,"S7: saving works again after the restore")
-- A restore that cannot keep the damaged file replaces nothing.
reset();files[PRIMARY]="corrupt";files[BACKUP]=clone(good);load()
local keeper=profile.keep_damaged;profile.keep_damaged=function() return false end
check(profile.restore_backup()==false and files[PRIMARY]=="corrupt" and profile.read_only,"S7: no copy of the damaged file, no replacement")
profile.keep_damaged=keeper
deny=function(path) if path==PRIMARY then return "false" end end
check(profile.restore_backup()==false and files[PRIMARY]=="corrupt","S7: a failing write during the restore leaves the damaged file where it is")
deny=nil
check(profile.restore_backup()==true,"S7: and the restore works once the disk does")
check(profile.restore_backup()==false,"S7: restoring twice has nothing to do")

-- S8 damaged with no recovery copy -----------------------------------------------------------------------------------------------
reset();files[PRIMARY]="corrupt"
p=load()
check(profile.read_only and profile.error_kind=="unreadable" and not profile.recovery_available and p.fans==0,"S8: no copy: protected, defaults in memory")
check(files[PRIMARY]=="corrupt" and not profile.save(p) and #writes==0,"S8: the damaged file stays exactly as it is, nothing is written")
check(profile.restore_backup()==false and not profile.protection().can_restore and profile.protection().line:find("Damaged save",1,true),"S8: no restore is offered when there is nothing to restore")
reset();files[BACKUP]="corrupt"
p=load()
check(profile.read_only and printed:find("recovery save unreadable",1,true) and files[BACKUP]=="corrupt","S8: a missing profile with a damaged recovery copy is protected too")
reset();files[PRIMARY]={}                                                   -- an existing but empty file is a damaged file, not a first install
p=load()
check(profile.read_only and profile.error_kind=="unreadable","S8: an empty file is treated as damaged, never as a fresh start")

-- S9 newer or invalid schema (downgrade) ------------------------------------------------------------------------------------------
reset();local newer=fixtures.newer();files[PRIMARY]=clone(newer);files[BACKUP]=clone(newer)
p=load()
check(profile.read_only and profile.error_kind=="newer" and #writes==0,"S9: a newer save is protected and nothing is written")
check(profile.save(p)==false and same(files[PRIMARY],newer) and same(files[BACKUP],newer),"S9: neither the save nor the copy is ever rewritten")
check(files[OLD]==nil,"S9: no upgrade backup is made for a save that is not upgraded")
check(profile.protection().kind=="newer" and profile.protection().line:find("Newer save",1,true) and not profile.protection().can_restore,"S9: the player is told why, and no restore is offered")
for _,bad in ipairs({"five",0,-1,2.5,0/0,math.huge,{},true}) do
    reset();local d=fixtures.v4();d.version=bad;files[PRIMARY]=clone(d)
    load()
    check(profile.read_only and profile.error_kind=="invalid" and #writes==0,"S9: an invalid version ("..tostring(bad)..") is protected")
end
-- Downgrade then upgrade again: the newer file is still there for the newer game.
reset();files[PRIMARY]=clone(newer);load();check(same(files[PRIMARY],newer),"S9: after a downgrade run the newer game finds its own file")

-- S10 no write permission, every kind of failure -----------------------------------------------------------------------------------
for _,how in ipairs({"error","false","nil"}) do
    reset();files[PRIMARY]=clone(fixtures.v4())
    deny=function() return how end
    p=load()
    check(profile.read_only and profile.error_kind=="migration" and printed:find("migration backup failed",1,true),"S10 ("..how.."): the upgrade backup cannot be written: protected, not upgraded")
    check(same(files[PRIMARY],fixtures.v4()) and files[OLD]==nil and p.fans==1500,"S10 ("..how.."): the old file is untouched and the game still shows the old progress")
    deny=nil;p=load()
    check(not profile.read_only and files[PRIMARY].version==VERSION,"S10 ("..how.."): once writing works the same file upgrades")
    holds(p,4)
    reset();p=load();deny=function() return how end
    schema.set(p,"graphics.quality","LOW")
    check(profile.save(p)==false and profile.pending,"S10 ("..how.."): a failing save is reported, not hidden")
    check(schema.get(p,"graphics.quality")=="LOW","S10 ("..how.."): the choice still applies in memory")
    deny=nil;check(profile.save(p) and not profile.pending and files[PRIMARY].preferences.graphics.quality=="LOW","S10 ("..how.."): the retry succeeds")
end
-- Only the commit fails: the backup exists, the old file is still the file.
reset();files[PRIMARY]=clone(fixtures.v3());deny=function(path) if path==PRIMARY then return "false" end end
load()
check(profile.read_only and profile.error_kind=="migration" and printed:find("migration commit failed",1,true) and same(files[OLD],fixtures.v3()) and same(files[PRIMARY],fixtures.v3()),"S10: a failing commit leaves the old file and the backup")
-- The recovery copy failing after a successful save is a warning, never a lost save.
reset();p=load();deny=function(path) if path==BACKUP then return "error" end end
check(profile.save(p)==true and files[PRIMARY] and printed:find("recovery copy failed",1,true),"S10: a failing recovery copy does not fail the save")

-- S11 interruption: the process dies during a write --------------------------------------------------------------------------------
for _,atomic in ipairs({true,false}) do
    local label=atomic and "atomic rename" or "torn write"
    -- during the upgrade: write 1 is the backup, write 2 the replacement
    for write=1,2 do
        reset();files[PRIMARY]=clone(fixtures.v4());kill={left=write,atomic=atomic}
        load();kill=nil
        check(profile.read_only,"S11 ("..label..", upgrade write "..write.."): the failed upgrade is protected")
        p=load()
        if write==2 and not atomic then
            check(files[PRIMARY]=="corrupt" or files[PRIMARY].version==VERSION,"S11: a torn replacement leaves a damaged file or the upgraded one")
            check(profile.read_only and profile.error_kind=="unreadable" and profile.recovery_available and profile.recovery_source==OLD,"S11 (torn replacement): the upgrade backup is found as the last good copy")
            check(profile.restore_backup()==true,"S11 (torn replacement): and the restore brings every old value back")
            holds(profile.current,4)
        else
            check(not profile.read_only,"S11 ("..label..", write "..write.."): the next start recovers by itself")
            holds(p,4)
        end
    end
    -- during an ordinary save: write 1 is the profile, write 2 the recovery copy
    for write=1,2 do
        reset();local first=current();files[PRIMARY]=clone(first);files[BACKUP]=clone(first)
        p=load();p.fans=p.fans+10;kill={left=write,atomic=atomic};profile.save(p);kill=nil
        local after=load()
        if write==1 and atomic then check(after.fans==first.fans and not profile.read_only,"S11: an interrupted atomic save keeps the previous profile")
        elseif write==1 then check(profile.read_only and profile.recovery_available and after.fans==first.fans,"S11: a torn save is protected and the recovery copy has the previous profile")
        else check(after.fans==first.fans+10 or profile.read_only,"S11: an interrupted recovery copy never costs the saved profile") end
    end
end

-- S12 the manual restore of the guide: copy the recovery copy over the damaged file ------------------------------------------------------
reset();good=current();files[PRIMARY]="corrupt";files[BACKUP]=clone(good)
load();check(profile.read_only,"S12: protected")
files[PRIMARY]=clone(files[BACKUP])                                       -- the owner copies preferences.backup over preferences
p=load()
check(not profile.read_only and same(p,profile.sanitize(good)),"S12: the manual restore gives the profile back, nothing lost")
-- the old upgrade backup is a restore point as well
reset();files[PRIMARY]=clone(fixtures.v2());load();local upgraded=clone(files[PRIMARY])
files[PRIMARY]=clone(files[OLD])                                          -- back to the file as it was before the upgrade
p=load();holds(p,2);check(same(files[PRIMARY],upgraded),"S12: restoring the upgrade backup and starting again upgrades to the same result")

-- S13 the update preference (ALPHA-14) ------------------------------------------------------------------------------------------
reset();p=load();schema.set(p,"gameplay.update_check",false);check(profile.save(p),"S13: saved")
p=load();check(schema.get(p,"gameplay.update_check")==false,"S13: an OFF choice survives a restart")
reset();files[PRIMARY]=clone(fixtures.v4());p=load();check(schema.get(p,"gameplay.update_check")==true,"S13: an upgraded old save starts with the default ON")

-- S14 where the game writes ----------------------------------------------------------------------------------------------------------------
reset();files[PRIMARY]=clone(fixtures.v1());p=load();profile.save(p)
local allowed={[PRIMARY]=true,[BACKUP]=true,[OLD]=true}
for _,path in ipairs(writes) do check(allowed[path],"S14: unexpected write to "..path) end
check(saved_app=="riff_racers","S14: the stable app name riff_racers is used for every path (a rename would orphan every save)")
local source=function(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
check(not source("game/core/progression/storage.lua"):find("io%.open") and not source("game/core/progression/profile.lua"):find("os%.getenv"),"S14: the profile storage has no path of its own: only sys.get_save_file")

-- S15 what the player is told ---------------------------------------------------------------------------------------------------------------------
local status=require "game.ui.common.status"
reset();files[PRIMARY]=clone(newer);load()
local title,line,tone=status.save(profile,false)
check(title=="PROFILE PROTECTED" and tone=="warning" and line:find("Newer save",1,true),"S15: Settings says why")
reset();load()
check(status.save(profile,false)=="SAVES AUTOMATICALLY","S15: a healthy profile says nothing alarming")
for _,state in ipairs({{"newer",false},{"invalid",false},{"migration",false},{"unreadable",false},{"unreadable",true}}) do
    profile.read_only=true;profile.error_kind=state[1];profile.recovery_available=state[2]
    local note=profile.protection()
    check(#note.line<=40,"S15: the Settings line fits its field: "..note.line)
    check(#note.short<=46,"S15: the menu banner caption fits: "..note.short)
    check(note.can_restore==(state[1]=="unreadable" and state[2]),"S15: a restore is offered exactly for a damaged file with a copy")
end
profile.read_only=false;profile.error_kind=nil;profile.recovery_available=false
local panels,settings=source("game/ui/main_menu/panels.lua"),source("game/ui/settings/screen.lua")
check(panels:find('require("game.core.progression.profile").protection()',1,true),"S15: the main menu shows the protection banner")
check(settings:find('"restore_backup"',1,true) and settings:find("store.restore_backup()",1,true),"S15: Settings offers RESTORE BACKUP and runs the core restore")

-- S16 NEW PROFILE: the deliberate way out of a protected profile -------------------------------------------------------------------------------
-- The profile renames files instead of copying or deleting them; the virtual disk gets the same two hooks.
profile.exists=function(path) return files[path]~=nil end
local move_fails
profile.move=function(from,to)
    if move_fails and move_fails(from,to) then return false end
    if files[to]~=nil then return false end                               -- like Windows: never overwrite
    files[to]=files[from];files[from]=nil;return true
end
local real_time=os.time
os.time=function() return 1000 end
local function kept_names() local out={};for path in pairs(files) do if path:find(".kept-",1,true) then out[#out+1]=path end end;table.sort(out);return out end
local cases={
    {"newer",function() files[PRIMARY]=clone(fixtures.newer());files[BACKUP]=clone(fixtures.newer()) end},
    {"invalid",function() files[PRIMARY]=clone(fixtures.invalid()) end},
    {"damaged with a copy",function() files[PRIMARY]="corrupt";files[BACKUP]=clone(current()) end},
    {"damaged without a copy",function() files[PRIMARY]="corrupt" end},
    {"upgrade failed",function() files[PRIMARY]=clone(fixtures.v3());deny=function(path) if path==OLD then return "error" end end end},
}
for _,case in ipairs(cases) do
    reset();case[2]()
    local before={};for path,value in pairs(files) do before[path]=clone(value) end
    load();deny=nil
    check(profile.read_only,"S16 ("..case[1].."): protected before")
    check(profile.start_new()==true,"S16 ("..case[1].."): NEW PROFILE works")
    check(not profile.read_only and profile.error_kind==nil and profile.protection()==nil,"S16 ("..case[1].."): the protection is gone")
    check(profile.current.fans==0 and profile.current.master==1 and next(profile.current.championships.active)==nil,"S16 ("..case[1].."): the new profile is empty")
    local kept=kept_names()
    for path,value in pairs(before) do
        check(files[path]==nil and same(files[path..".kept-1000"],value),"S16 ("..case[1].."): "..path.." is kept byte for byte under a new name, and is gone from its old one")
    end
    local total=0;for _ in pairs(before) do total=total+1 end
    check(#kept==total and total>=1,"S16 ("..case[1].."): every old file was kept ("..total..")")
    check(profile.save(profile.current) and files[PRIMARY].version==VERSION and files[BACKUP],"S16 ("..case[1].."): the new profile saves normally")
    for path,value in pairs(before) do check(same(files[path..".kept-1000"],value),"S16 ("..case[1].."): the kept file is untouched by the new profile") end
    local again=load()
    check(not profile.read_only and again.version==VERSION,"S16 ("..case[1].."): the next start loads the new profile without protection")
end
-- Not protected: nothing to replace, nothing moves.
reset();files[PRIMARY]=clone(current());load()
check(profile.start_new()==false and files[PRIMARY] and #kept_names()==0,"S16: a healthy profile cannot be replaced from here")
-- A rename that fails undoes the ones already done.
reset();files[PRIMARY]=clone(fixtures.newer());files[BACKUP]=clone(fixtures.newer());files[OLD]=clone(fixtures.v4());load()
move_fails=function(from) return from==BACKUP end
check(profile.start_new()==false and profile.read_only,"S16: a failing rename stops the new profile")
check(same(files[PRIMARY],fixtures.newer()) and same(files[BACKUP],fixtures.newer()) and same(files[OLD],fixtures.v4()) and #kept_names()==0,"S16: nothing was changed, the first rename was undone")
move_fails=nil
-- A name that is taken is never overwritten.
reset();files[PRIMARY]=clone(fixtures.newer());files[PRIMARY..".kept-1000"]={precious=true};load()
check(profile.start_new()==true and same(files[PRIMARY..".kept-1000"],{precious=true}) and same(files[PRIMARY..".kept-1000-1"],fixtures.newer()),"S16: an existing kept file is never overwritten")
os.time=real_time
-- The screens
local dcopy=source("game/ui/settings/dialog_copy.lua");local dialogs=source("game/ui/settings/dialogs.lua")
check(settings:find('"new_profile"',1,true) and settings:find('dialogs.open(self,"new_profile")',1,true),"S16: Settings offers NEW PROFILE and asks first")
check(dialogs:find("store.start_new()",1,true) and dcopy:find("START A NEW PROFILE?",1,true) and dcopy:find("KEEP MY SAVE",1,true),"S16: the dialog's default is to keep the save, the accept runs the core function")
local body=dcopy:match('title="START A NEW PROFILE%?",body="(.-)"')
check(body and #body<=170,"S16: the dialog body fits three lines ("..tostring(body and #body)..")")

-- S17 the driver and kart of slot 02 changed after 0.3.0 (docs/forma-racers.md) ----------------------------------------------------------------------------------
do
    local BACK={daniel_stormforge="kira_pulse",iron_valkyrie="pulse_kart"}
    local function before(v)
        if type(v)=="string" then return BACK[v] or v end
        if type(v)~="table" then return v end
        local r={};for k,x in pairs(v) do r[BACK[k] or k]=before(x) end;return r
    end
    local function mentions(v,name)
        if type(v)=="table" then for k,x in pairs(v) do if k==name or mentions(x,name) then return true end end;return false end
        return v==name
    end
    reset()
    local now=current();now.unlocks.drivers={daniel_stormforge=true};now.unlocks.karts={iron_valkyrie=true}
    files[PRIMARY]=before(now)
    check(mentions(files[PRIMARY],"kira_pulse") and mentions(files[PRIMARY],"pulse_kart") and not mentions(files[PRIMARY],"daniel_stormforge"),"S17: the fixture is a profile from before the change")
    local p=load()
    check(not profile.read_only and not mentions(p,"kira_pulse") and not mentions(p,"pulse_kart"),"S17: the old names are gone after loading")
    check(same(p,profile.sanitize(now)),"S17: unlocks and the championship in progress come back under the new names")
    check(manager.active(p,"metal") and same(manager.active(p,"metal"),manager.active(profile.sanitize(now),"metal")),"S17: the series goes on with Daniel Stormforge")
    now.unlocks.drivers.kira_pulse=true
    check(same(profile.sanitize(now).unlocks,profile.sanitize(clone(now)).unlocks) and profile.sanitize(now).unlocks.drivers.kira_pulse==nil,"S17: a profile that knows both names keeps the new one")
end

print=real_print
io.write("SAVE COMPAT PASS: "..count.." assertions (S1-S17: first install, current, v1-v4 upgrades, restart, damaged, newer, no permission, interruption, restore, update preference, new profile, renamed driver)\n")
