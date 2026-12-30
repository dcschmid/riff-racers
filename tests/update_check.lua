-- Ingame update notification (ALPHA-14), pure Lua. Mock tests for game/core/update_check.lua and its menu/setting wiring:
--   1. SemVer: older/equal/newer, alpha/beta/rc/final, 0.9 vs 0.10, alpha.9 vs alpha.10, build metadata ignored, unknown formats are no update.
--   2. The request: exact url, URL encoding, fixed product page, platform to channel, no key / id / extra header, a short timeout, one request per start.
--   3. The answer: 200 + JSON + valid `latest` only; 400 "invalid game", 404 "invalid channel", 429, 500, timeout, offline, bad JSON, missing field, odd versions: silent.
--   4. Eligibility (itch.io desktop build, setting ON, not a race), the session dismissal, the page that is opened (fixed, never from the answer).
--   5. The main-menu model for the notice, the setting (default ON, itch.io build only) and the sources (no network call outside the module, no url from an answer).
-- The engine (real http.request, TLS, the rendered card, focus, DE/EN does not apply: the game is English only) is checked natively: see docs/releases/alpha/ALPHA-14.md.
hash=hash or function(v) return v end
local update=require "game.core.update_check"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function read(path) local f=assert(io.open(path,"rb"));local s=f:read("*a");f:close();return s end
local function json_decode(text)                       -- the tests need a JSON decoder that rejects what Defold's json.decode rejects; this one reads the shapes used below
    local latest=text:match('^%s*{%s*"latest"%s*:%s*"([^"]*)"%s*}%s*$')
    if latest then return {latest=latest} end
    local number=text:match('^%s*{%s*"latest"%s*:%s*(%d+)%s*}%s*$')
    if number then return {latest=tonumber(number)} end
    if text:match('^%s*{%s*}%s*$') then return {} end
    local errors=text:match('^%s*{%s*"errors"%s*:%s*%[(.-)%]%s*}%s*$')
    if errors then return {errors={errors}} end
    error("invalid json")
end

-- 1. SemVer ------------------------------------------------------------------------------------------------------------------
local function cmp(a,b) return update.compare(update.parse(a),update.parse(b)) end
local ordered={"0.1.0-alpha.1","0.1.0-alpha.2","0.1.0-alpha.9","0.1.0-alpha.10","0.1.0-alpha.11","0.1.0-beta.1","0.1.0-rc.1","0.1.0-rc.2","0.1.0","0.1.1","0.2.0","0.9.0","0.10.0","1.0.0-alpha","1.0.0-alpha.1","1.0.0-alpha.beta","1.0.0-beta","1.0.0-beta.2","1.0.0-beta.11","1.0.0-rc.1","1.0.0","2.0.0"}
for i=1,#ordered do
    for j=1,#ordered do
        local want=i==j and 0 or (i<j and -1 or 1)
        check(cmp(ordered[i],ordered[j])==want,ordered[i].." vs "..ordered[j].." must be "..want)
    end
end
check(update.newer("0.1.0-alpha.2","0.1.0-alpha.1"),"a newer alpha is an update")
check(not update.newer("0.1.0-alpha.1","0.1.0-alpha.1"),"the same version is never an update")
check(not update.newer("0.1.0-alpha.1","0.1.0-alpha.2"),"an older version is never an update")
check(update.newer("0.5.0-beta.1","0.1.0-alpha.3"),"beta after alpha, minor higher")
check(update.newer("0.10.0","0.9.0") and not update.newer("0.9.0","0.10.0"),"0.10 is newer than 0.9 (numeric, not text)")
check(update.newer("0.1.0-alpha.10","0.1.0-alpha.9") and not update.newer("0.1.0-alpha.9","0.1.0-alpha.10"),"alpha.10 is newer than alpha.9")
check(update.newer("0.1.0","0.1.0-rc.1") and not update.newer("0.1.0-rc.1","0.1.0"),"the final release is newer than its release candidate")
check(update.newer("0.1.0-rc.1","0.1.0-beta.4"),"rc after beta")
check(not update.newer("0.1.0-alpha.1+rc.2","0.1.0-alpha.1+rc.1"),"build metadata (+rc.N) is ignored: a new RC of the same version is no update")
check(update.newer("0.1.0-alpha.2+rc.1","0.1.0-alpha.1+rc.9"),"build metadata does not hide a real update")
for _,bad in ipairs({"","v1.2.3","1.2","1","latest","106","1.2.3.4","01.2.3","1.02.3","1.2.03","1.2.3-","1.2.3-alpha..1","1.2.3-01","1.2.3-al pha","1.2.3+","1.2.3+a..b","1.2.3 ","1.2.3-alpha_1","1.2.3abc","1234567890.0.0",("1"):rep(70)..".0.0"}) do
    check(update.parse(bad)==nil,"not SemVer: '"..bad.."'")
    check(not update.newer(bad,"0.0.1") and not update.newer("9.9.9",bad),"an unknown format is never a usable update: '"..bad.."'")
end
check(update.parse(42)==nil and update.parse(nil)==nil and update.parse({})==nil,"only strings parse")
check(update.parse("1.2.3-alpha.1+build.5").pre[2]=="1","the prerelease identifiers are kept")

-- 2. The request ---------------------------------------------------------------------------------------------------------------
check(update.url("brimframe/riffcharged-racing","windows")=="https://api.itch.io/wharf/latest?target=brimframe%2Friffcharged-racing&channel_name=windows","exact url, slash encoded")
check(update.url("brimframe/riffcharged-racing","linux"):find("channel_name=linux",1,true),"linux channel")
for _,target in ipairs({"","Brimframe/riffcharged-racing","brimframe","brimframe/","/riff","a/b/c","a/b&x=1","a/b?x=1","a b/c","a/b#c","a/b\n","../x","https://evil/x",("a"):rep(90).."/b"}) do
    check(update.url(target,"windows")==nil and update.page_url(target)==nil and not update.valid_target(target),"invalid target refused: '"..target.."'")
end
check(update.url("a/b","macos")==nil and update.url("a/b","windows-beta")==nil and update.url("a/b","macos-arm64-beta")==nil and update.url("a/b",nil)==nil,"only the four stable channels")
check(update.url("brimframe/riffcharged-racing","macos-arm64")=="https://api.itch.io/wharf/latest?target=brimframe%2Friffcharged-racing&channel_name=macos-arm64" and update.url("brimframe/riffcharged-racing","macos-intel"):find("channel_name=macos-intel",1,true),"the two macOS channels")
check(update.channel_for("Windows")=="windows" and update.channel_for("Linux")=="linux","platform to channel")
check(update.channel_for("Darwin","arm64")=="macos-arm64" and update.channel_for("Darwin","x86_64")=="macos-intel","macOS: channel by the build architecture")
check(update.channel_for("Darwin")==nil and update.channel_for("Darwin","")==nil and update.channel_for("Darwin","unknown")==nil and update.channel_for("Darwin","aarch64")==nil,"macOS without a known architecture: no check")
check(update.channel_for("Windows","arm64")=="windows" and update.channel_for("Linux","arm64")=="linux" and update.channel_for("Android","arm64")==nil,"the architecture changes nothing outside macOS")
check(update.channel_for("Darwin")==nil and update.channel_for("Android")==nil and update.channel_for("HTML5")==nil and update.channel_for(nil)==nil,"other platforms: no check")
check(update.page_url("brimframe/riffcharged-racing")=="https://brimframe.itch.io/riffcharged-racing","the fixed https product page")

-- 3./4. Requests and answers ---------------------------------------------------------------------------------------------------
local function env(over)
    local e={enabled=true,distribution="itch",channel="beta",system_name="Linux",target="brimframe/riffcharged-racing",current="0.1.0-alpha.1",decode=json_decode,calls={}}
    e.http=function(url,method,callback,headers,post,options)
        e.calls[#e.calls+1]={url=url,method=method,callback=callback,headers=headers,post=post,options=options}
    end
    for k,v in pairs(over or {}) do e[k]=v end
    return e
end
local function answer(e,response) e.calls[1].callback(nil,nil,response) end
local function fresh() update.reset() end

fresh()
local e=env()
check(update.begin(e)==true and #e.calls==1,"one request is sent")
local call=e.calls[1]
check(call.url=="https://api.itch.io/wharf/latest?target=brimframe%2Friffcharged-racing&channel_name=linux" and call.method=="GET","GET, linux channel for a Linux build")
check(call.post==nil,"no body")
local names={};for k in pairs(call.headers) do names[#names+1]=k end
check(#names==1 and call.headers.Accept=="application/json","no header but Accept: no key, no id, no cookie")
check(call.options.timeout==5 and update.TIMEOUT==5,"a 5 s timeout (without one Defold would wait for ever)")
check(update.state.status=="pending" and update.notice("brimframe/riffcharged-racing")==nil,"pending shows nothing")
check(update.begin(e)==false and #e.calls==1,"one query per start: a second call does nothing")
answer(e,{status=200,response='{"latest":"0.1.0-alpha.2"}'})
check(update.state.status=="available" and update.state.latest=="0.1.0-alpha.2","a newer version is available")
local notice=update.notice("brimframe/riffcharged-racing")
check(notice and notice.new=="0.1.0-alpha.2" and notice.current=="0.1.0-alpha.1" and notice.page_url=="https://brimframe.itch.io/riffcharged-racing","the notice carries both versions and the fixed page")
check(update.begin(env())==false,"after the answer there is still no second query")

-- Windows build -> windows channel
fresh();e=env({system_name="Windows"});update.begin(e)
check(e.calls[1].url:find("channel_name=windows",1,true),"Windows build asks the windows channel")

-- macOS builds -> the channel of their own architecture (S5U-11); an unknown architecture stays silent
fresh();e=env({system_name="Darwin",architecture="arm64"});update.begin(e)
check(#e.calls==1 and e.calls[1].url:find("channel_name=macos-arm64",1,true),"Apple Silicon build asks the macos-arm64 channel")
fresh();e=env({system_name="Darwin",architecture="x86_64"});update.begin(e)
check(#e.calls==1 and e.calls[1].url:find("channel_name=macos-intel",1,true),"Intel Mac build asks the macos-intel channel")
for _,arch in ipairs({"","unknown","aarch64",false}) do
    fresh();e=env({system_name="Darwin",architecture=arch});check(update.begin(e)==false and #e.calls==0,"Mac build with architecture '"..tostring(arch).."': no request")
end

-- Verdicts of every kind of answer
local verdicts={
    {"newer",{status=200,response='{"latest":"0.1.0-alpha.2"}'},"available"},
    {"newer, higher minor",{status=200,response='{"latest":"0.2.0"}'},"available"},
    {"the same",{status=200,response='{"latest":"0.1.0-alpha.1"}'},"none"},
    {"the same with other metadata",{status=200,response='{"latest":"0.1.0-alpha.1+rc.7"}'},"none"},
    {"older",{status=200,response='{"latest":"0.0.9"}'},"none"},
    {"no latest field (the latest build has no user version)",{status=200,response='{}'},"none"},
    {"latest is a number",{status=200,response='{"latest":106}'},"error"},
    {"latest is not SemVer",{status=200,response='{"latest":"106"}'},"error"},
    {"latest is v-prefixed",{status=200,response='{"latest":"v0.2.0"}'},"error"},
    {"latest is empty",{status=200,response='{"latest":""}'},"error"},
    {"invalid JSON",{status=200,response='<html>nope'},"error"},
    {"empty body",{status=200,response=''},"error"},
    {"body is not a string",{status=200,response=42},"error"},
    {"no body",{status=200},"error"},
    {"body too long",{status=200,response='{"latest":"0.2.0","x":"'..("a"):rep(3000)..'"}'},"error"},
    {"400 invalid game (private page)",{status=400,response='{"errors":["invalid game"]}'},"error"},
    {"404 invalid channel (before the first upload)",{status=404,response='{"errors":["invalid channel"]}'},"error"},
    {"429",{status=429,response='{"errors":["slow down"]}'},"error"},
    {"500",{status=500,response='oops'},"error"},
    {"503",{status=503},"error"},
    {"redirect",{status=302},"error"},
    {"offline / no connection (status 0)",{status=0},"error"},
    {"TLS error (no status)",{},"error"},
    {"no response table",nil,"error"},
}
for _,v in ipairs(verdicts) do
    fresh();e=env();update.begin(e);answer(e,v[2])
    check(update.state.status==v[3],v[1]..": "..update.state.status.." instead of "..v[3])
    check((update.notice("brimframe/riffcharged-racing")~=nil)==(v[3]=="available"),v[1]..": only an update shows a notice")
end
-- A timeout: Defold calls back with an error status; if it never calls back the state stays pending and nothing shows.
fresh();e=env();update.begin(e)
check(update.state.status=="pending" and update.notice("brimframe/riffcharged-racing")==nil,"a request that never answers shows nothing and blocks nothing")
-- An engine call that throws: caught, the game goes on.
fresh();e=env({http=function() error("no network") end})
check(update.begin(e)==false and update.state.status=="error","an exception of http.request is caught")
-- A late answer after a reset (menu change / new session state) is ignored.
fresh();e=env();update.begin(e);update.reset();answer(e,{status=200,response='{"latest":"9.9.9"}'})
check(update.state.status=="idle" and update.notice("brimframe/riffcharged-racing")==nil,"an answer for a reset state is dropped")
-- A second answer for the same request is ignored.
fresh();e=env();update.begin(e);answer(e,{status=200,response='{"latest":"0.1.0-alpha.2"}'});answer(e,{status=200,response='{"latest":"0.1.0-alpha.1"}'})
check(update.state.status=="available","only the first answer counts")
-- The verdict is logged when a log function is given (dev probe) and the revision counter moves so an open menu rebuilds once.
fresh();local logged;e=env({log=function(t) logged=t end});local r0=update.state.revision;update.begin(e);answer(e,{status=404,response='{"errors":["invalid channel"]}'})
check(logged and logged:find("status=error",1,true) and logged:find("status 404",1,true) and update.state.revision==r0+1,"the verdict is logged and the revision moved once")

-- Eligibility
local cases={
    {"standalone build",{distribution="standalone"}},{"steam build",{distribution="steam"}},{"web build",{distribution="web"}},{"development build",{channel="dev"}},
    {"switched off",{enabled=false}},{"unknown platform",{system_name="Darwin"}},{"no platform",{system_name=false}},{"no target",{target=""}},
    {"invalid target",{target="Not A Target"}},{"invalid own version",{current="dev"}},
}
for _,c in ipairs(cases) do
    fresh();e=env(c[2])
    check(update.begin(e)==false and #e.calls==0 and update.state.status=="idle",c[1]..": no request")
    check(select(2,update.eligible(e))~=nil,c[1]..": a reason is named")
end
check(update.eligible(env({channel="stable"})),"stable itch.io build asks too")
-- Never during a race; asked later when the menu is back
fresh();local racing=true;e=env({in_race=function() return racing end})
check(update.begin(e)==false and #e.calls==0 and update.state.started==false,"no query while a race is loading, running or paused")
racing=false
check(update.begin(e)==true and #e.calls==1,"it asks once the race is over")

-- 4b. Dismissal and the page that opens
fresh();e=env();update.begin(e);answer(e,{status=200,response='{"latest":"0.1.0-alpha.2","url":"https://evil.example/x","download":"https://evil.example/y"}'})
local rev=update.state.revision
update.dismiss()
check(update.notice("brimframe/riffcharged-racing")==nil and update.state.revision==rev+1,"LATER removes the notice for this session")
update.dismiss();check(update.notice("brimframe/riffcharged-racing")==nil,"it does not come back in this session")
fresh();e=env();update.begin(e);answer(e,{status=200,response='{"latest":"0.1.0-alpha.2","url":"https://evil.example/x"}'})
local opened
check(update.open_page("brimframe/riffcharged-racing",function(url) opened=url;return true end)==true and opened=="https://brimframe.itch.io/riffcharged-racing","VISIT DOWNLOAD PAGE opens the fixed page, never an url from the answer")
check(update.notice("brimframe/riffcharged-racing")==nil,"opening the page also counts as dismissed")
fresh();check(update.open_page("brimframe/riffcharged-racing",function() error("no browser") end)==false,"a failing browser call is caught")
check(update.open_page("evil",function() error("must not be called") end)==false and update.open_page("a/b",nil)==false,"no valid target or no opener: nothing opens")
check(update.notice("evil")==nil,"no notice without a valid page")

-- 5. Menu model, setting, sources ----------------------------------------------------------------------------------------------
local model=require "game.ui.main_menu.model"
check(select(1,model.act(nil,"confirm","update_open"))=="update" and select(2,model.act(nil,"confirm","update_open"))=="update_open","VISIT DOWNLOAD PAGE is an update action, not a leave")
check(select(1,model.act(nil,"confirm","update_later"))=="update","LATER is an update action")
check(model.act(nil,"confirm","play")=="leave" and model.act(nil,"confirm","quit")=="ask","the core rows keep their behaviour")
check(model.act(nil,"back")=="leave" and model.act("quit","back")=="close","back keeps its behaviour")
local items=model.update_items()
check(#items==2 and items[1][1]=="VISIT DOWNLOAD PAGE" and items[1][2]=="update_open" and items[2][1]=="LATER" and items[2][2]=="update_later","two buttons, the English labels")
local title,line=model.update_copy({new="0.1.0-alpha.2",current="0.1.0-alpha.1"})
check(title=="UPDATE AVAILABLE" and line=="0.1.0-alpha.2 is out. You have 0.1.0-alpha.1.","the notice names both versions")
local plain=model.items(nil)
check(#plain==7 and plain[7][2]=="quit","the update buttons are not part of the core list")

local schema=require "game.core.preferences.schema"
local def=schema.by_id["gameplay.update_check"]
check(def and def.type=="toggle" and def.default==true and def.itch==true and def.category=="gameplay","the setting: a toggle, ON by default, itch.io build only")
check(def.description:find("IP address",1,true) and def.description:find("OFF: never contacts the network",1,true),"the setting text is the privacy notice")
local runtime=require "game.core.preferences.runtime"
local saved=sys
sys=nil
check(not runtime.available(def),"visible only in the itch.io build (no distribution known: hidden)")
sys={get_config_string=function(key,default) if key=="release.distribution" then return "itch" end return default end}
check(runtime.available(def),"visible in the itch.io build")
sys={get_config_string=function(key,default) if key=="release.distribution" then return "steam" end return default end}
check(not runtime.available(def),"hidden in other builds")
sys=saved
check(schema.get({},"gameplay.update_check")==true,"a profile without the key reads the default ON")
local profile={};schema.set(profile,"gameplay.update_check",false)
check(schema.get(profile,"gameplay.update_check")==false,"a stored OFF is read back through the preference schema")
check(schema.get(schema.sanitize(profile),"gameplay.update_check")==false or schema.get({preferences={gameplay={update_check=false}}},"gameplay.update_check")==false,"OFF survives sanitizing / the profile layout")

local source=read("game/core/update_check.lua")
check(not source:find("os%.execute") and not source:find("io%.popen") and not source:find("socket"),"no other network or process access in the module")
local opens=0;for _ in source:gmatch("open_url") do opens=opens+1 end
check(source:find("pcall%(open_url,page%)") and not source:find("document%.url") and not source:find("response%.url"),"the page opened is the fixed one, no field of an answer is opened")
check(not source:find("get_sys_info%(%)%.[a-z_]*id") and not source:find("device_ident") and not source:find("uuid"),"no installation or device id is read")
local screen=read("game/ui/main_menu/screen.lua")
check(screen:find("updates.begin(updates.system_env())",1,true),"the query starts from the main menu, which is no race")
check(not read("game/core/session.lua"):find("update_check") and not read("game/app/flow.lua"):find("update_check"),"races and the app flow never touch the update check")

print("UPDATE CHECK PASS: "..count.." assertions (semver order "..#ordered.."x"..#ordered..", "..#verdicts.." answer kinds, "..#cases.." eligibility refusals)")
