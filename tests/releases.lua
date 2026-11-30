-- Public channels resist developer flags; migrations preserve originals on every failure.
local saved_sys=sys
local build=require "game.core.build_info"
local channel,debug="dev",true
sys={get_engine_info=function() return {is_debug=debug} end,
    get_config_string=function(key,default)
        if key=="release.channel" then return channel end
        if key=="racing.boot_mode" then return "race" end
        if key=="racing.unlock_all" then return "1" end
        return default
    end}
assert(build.is_development() and build.dev_config("racing.boot_mode","shell")=="race")
for _,c in ipairs({"beta","stable"}) do
    channel=c;assert(not build.is_development())
    assert(build.dev_config("racing.boot_mode","shell")=="shell")
    assert(build.dev_config("racing.unlock_all","0")=="0")
end
channel="dev";debug=false;assert(not build.is_development())
-- The public wordmark is "Alpha" and a release candidate is SemVer build metadata (E-2, E-3).
local rc=""
local base_get=sys.get_config_string
sys.get_config_string=function(key,default) if key=="release.rc" then return rc end return base_get(key,default) end
channel="beta";assert(build.label()=="Alpha v"..build.GAME_VERSION,build.label())
rc="2";assert(build.label()=="Alpha v"..build.GAME_VERSION.."+rc.2",build.label())
assert(build.diagnostics().rc=="2")
channel="dev";rc="";assert(build.label():find("^Alpha v"..build.GAME_VERSION:gsub("%-","%%-").." dev"),build.label())
assert(not build.label():find("Demo"))
local migrations=require "game.core.progression.migrations"
local original={version=1,music=.35,fans=432,records={iron_chorus={overall={best_total=99}}}}
local migrated=assert(migrations.run(original,require("game.core.version").SAVE_VERSION))
assert(original.version==1 and original.campaign==nil and migrated.version==5 and migrated.fans==432)
assert(migrated.records.iron_chorus.overall.best_total==99 and migrated.music==.35)
local step=migrations.steps[2];migrations.steps[2]=function(data) data.fans=0;error("fixture failure") end
assert(not migrations.run(original,4) and original.fans==432);migrations.steps[2]=step
local profile=require "game.core.progression.profile"
local files,fail={fixture=original},nil
sys={get_config_string=function() return "" end,get_save_file=function() return "fixture" end,
    load=function(path) if files[path]=="corrupt" then error("fixture corrupt") end;return files[path] or {} end,
    save=function(path,data) if fail==path then error("fixture full disk") end;files[path]=data;return true end}
profile.load();assert(files.fixture.version==5 and files['fixture.migration-backup'].version==1)
assert(profile.current.fans==432 and not profile.read_only)
files.fixture=original;fail='fixture.migration-backup';profile.load()
assert(profile.read_only and files.fixture==original and not profile.save())
fail='fixture';profile.load();assert(profile.read_only and files.fixture==original)
fail=nil;files.fixture=original;migrations.steps[2]=function() error("migration failure") end
profile.load();assert(profile.read_only and files.fixture==original);migrations.steps[2]=step
for _,v in ipairs({99,"bad",-1,1.5}) do
    files.fixture={version=v,fans=88};local stored=files.fixture
    profile.load();assert(profile.read_only and not profile.save() and files.fixture==stored)
end
files.fixture="corrupt";files['fixture.backup']={version=4,fans=77}
profile.load();assert(profile.current.fans==77 and profile.read_only and not profile.save() and files.fixture=="corrupt")
files={};profile.load();assert(not profile.read_only and profile.current.version==5)
local rename=os.rename;local web_fail=false
sys.get_sys_info=function() return {system_name="HTML5"} end
os.rename=function(from,to) if web_fail then return nil,"fixture error" end;files[to]=files[from];files[from]=nil;return true end
assert(profile.save(profile.current) and files.fixture.version==5 and files['fixture.staging']==nil)
local stored=files.fixture;web_fail=true;assert(not profile.save(profile.sanitize{fans=55}) and files.fixture==stored)
os.rename=rename;sys=saved_sys;profile.read_only=false
print("RELEASE CONTRACT PASS channel gates, sequential migrations, backup/failure/future/corrupt protection and staged web saves")
require "tests.launcher"
