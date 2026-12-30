-- Ingame update notification (ALPHA-14). Pure Lua: every engine function (http.request, json.decode, sys) comes in through `env`, so a plain Lua host tests it.
--
-- What it does, once per start and only in an itch.io desktop build with the setting ON: one GET to https://api.itch.io/wharf/latest?target=<account>/<slug>&channel_name=<windows|linux|macos-arm64|macos-intel>
-- (the documented, key-less update endpoint of itch.io; the answer is {"latest":"<user version>"}), compares that version with this build's SemVer and, only when it is newer,
-- lets the main menu show a small notice. It never downloads anything, never installs, never forces an update, never polls, never runs while a race is loading, running or paused.
--
-- What it sends: the GET request itself (url above, Accept: application/json). No account, no id, no telemetry; itch.io sees the IP address like for any download.
-- What it opens: only the fixed product page https://<account>.itch.io/<slug>, built from the build configuration (release.update_target). A url in the answer is never read.
-- Every failure (offline, TLS, timeout, 400 "invalid game" for a private page, 404 "invalid channel" before the first upload, 429, 5xx, bad JSON, odd version) leaves the game silent.
local M={TIMEOUT=5,MAX_BODY=2048,MAX_VERSION=64,API="https://api.itch.io/wharf/latest"}
M.state={status="idle",started=false,dismissed=false,latest=nil,current=nil,reason=nil,revision=0}

-- ---- SemVer 2.0.0 (numeric precedence, prerelease before release, build metadata ignored) ----
local function digits(s) return s:match("^%d+$")~=nil end
local function ident_ok(s) return s~="" and s:match("^[0-9A-Za-z%-]+$")~=nil end
-- Returns {major,minor,patch,pre={identifiers}|nil} or nil for anything that is not a SemVer 2.0.0 string (also: longer than MAX_VERSION).
function M.parse(text)
    if type(text)~="string" or #text==0 or #text>M.MAX_VERSION then return nil end
    local a,b,c,rest=text:match("^(%d+)%.(%d+)%.(%d+)(.*)$")
    if not a then return nil end
    local core={a,b,c}
    for i=1,3 do
        if #core[i]>9 or (#core[i]>1 and core[i]:sub(1,1)=="0") then return nil end
        core[i]=tonumber(core[i])
    end
    local pre
    if rest:sub(1,1)=="-" then
        local body,meta=rest:sub(2):match("^([^%+]*)(.*)$")
        pre={}
        for identifier in (body.."."):gmatch("([^%.]*)%.") do
            if not ident_ok(identifier) then return nil end
            if digits(identifier) and #identifier>1 and identifier:sub(1,1)=="0" then return nil end
            pre[#pre+1]=identifier
        end
        rest=meta
    end
    if rest~="" then                                                    -- build metadata: identifiers only, ignored by precedence
        if rest:sub(1,1)~="+" then return nil end
        for identifier in (rest:sub(2).."."):gmatch("([^%.]*)%.") do if not ident_ok(identifier) then return nil end end
    end
    return {major=core[1],minor=core[2],patch=core[3],pre=pre}
end
local function compare_identifiers(x,y)
    local nx,ny=digits(x),digits(y)
    if nx and ny then                                                   -- digit strings without leading zeros: longer is larger, equal length compares as text
        if #x~=#y then return #x<#y and -1 or 1 end
        return x==y and 0 or (x<y and -1 or 1)
    end
    if nx then return -1 end                                            -- numeric identifiers have lower precedence than alphanumeric ones
    if ny then return 1 end
    return x==y and 0 or (x<y and -1 or 1)
end
-- -1, 0, 1 for two parsed versions (SemVer 2.0.0 section 11).
function M.compare(a,b)
    for _,key in ipairs({"major","minor","patch"}) do
        if a[key]~=b[key] then return a[key]<b[key] and -1 or 1 end
    end
    if not a.pre and not b.pre then return 0 end
    if not a.pre then return 1 end
    if not b.pre then return -1 end
    for i=1,math.max(#a.pre,#b.pre) do
        local x,y=a.pre[i],b.pre[i]
        if x==nil then return -1 end                                    -- a shorter prerelease field is lower
        if y==nil then return 1 end
        local r=compare_identifiers(x,y)
        if r~=0 then return r end
    end
    return 0
end
-- True only when both strings are valid and `latest` is strictly newer than `current`; anything unknown is no update.
function M.newer(latest,current)
    local a,b=M.parse(latest),M.parse(current)
    return a~=nil and b~=nil and M.compare(a,b)>0
end

-- ---- target, channel, urls ----
function M.valid_target(target)
    if type(target)~="string" or #target>80 then return false end
    local account,slug=target:match("^([a-z0-9_%-]+)/([a-z0-9_%-]+)$")
    return account~=nil
end
-- Defold reports sys_info.system_name as "Windows", "Linux" or "Darwin"; the itch.io channels are the stable names windows, linux, macos-arm64 and macos-intel (ALPHA-12, S5U-11).
-- sys_info has no CPU architecture, so macOS uses the build's own `release.architecture` (arm64 or x86_64, written by the release settings). Anything else: no check.
local CHANNELS={windows=true,linux=true,["macos-arm64"]=true,["macos-intel"]=true}
function M.channel_for(system_name,architecture)
    if system_name=="Windows" then return "windows" end
    if system_name=="Linux" then return "linux" end
    if system_name=="Darwin" then
        if architecture=="arm64" then return "macos-arm64" end
        if architecture=="x86_64" then return "macos-intel" end
    end
end
local function encode(s) return (s:gsub("[^%w%-_%.~]",function(c) return string.format("%%%02X",c:byte()) end)) end
function M.url(target,channel)
    if not M.valid_target(target) or CHANNELS[channel]~=true then return nil end
    return M.API.."?target="..encode(target).."&channel_name="..encode(channel)
end
-- The product page opened by "Visit download page": fixed https, derived from the validated build target, never from a server answer.
function M.page_url(target)
    if not M.valid_target(target) then return nil end
    local account,slug=target:match("^([^/]+)/(.+)$")
    return "https://"..account..".itch.io/"..slug
end

-- ---- whether to ask at all ----
-- ok,reason. Only the itch.io desktop build asks: standalone/steam/web builds and development builds never do (Steam is handled separately, later).
function M.eligible(env)
    if env.distribution~="itch" then return false,"not an itch.io build" end
    if env.channel=="dev" then return false,"development build" end
    if not env.enabled then return false,"switched off in the settings" end
    if not M.channel_for(env.system_name,env.architecture) then return false,"no itch.io channel for this platform" end
    if not M.valid_target(env.target) then return false,"no valid update target in the build configuration" end
    if M.parse(env.current)==nil then return false,"this build has no valid version" end
    return true
end

-- ---- the answer ----
-- "available"|"none"|"error", latest, reason. A response is trusted only as status 200, a short string body and JSON with a valid SemVer `latest`.
function M.interpret(response,current,decode)
    if type(response)~="table" then return "error",nil,"no response" end
    if response.status~=200 then return "error",nil,"status "..tostring(response.status) end
    local body=response.response
    if type(body)~="string" or #body==0 or #body>M.MAX_BODY then return "error",nil,"body missing or too long" end
    local ok,document=pcall(decode,body)
    if not ok or type(document)~="table" then return "error",nil,"not JSON" end
    local latest=document.latest
    if latest==nil then return "none",nil,"no user version on the channel" end   -- the field is absent when the latest build has no user version
    if type(latest)~="string" or M.parse(latest)==nil then return "error",nil,"unusable version" end
    if M.parse(current)==nil then return "error",nil,"unusable current version" end
    if M.newer(latest,current) then return "available",latest end
    return "none",latest
end
local function set(status,latest,reason,current)
    local s=M.state
    s.status,s.latest,s.reason,s.current=status,latest,reason,current or s.current
    s.revision=s.revision+1
end

-- ---- one request per start ----
-- Idempotent: the first call that is allowed to ask asks, later calls do nothing. `env.in_race()` true (a race is loading, running or paused) postpones it.
-- Returns true when a request was sent. Errors of the engine call itself are caught: the game goes on.
function M.begin(env)
    local s=M.state
    if s.started then return false end
    local ok=M.eligible(env)
    if not ok then s.status="idle";return false end
    if env.in_race and env.in_race() then return false end
    s.started=true;s.status="pending";s.current=env.current
    local url=M.url(env.target,M.channel_for(env.system_name,env.architecture))
    local sent=pcall(env.http,url,"GET",function(_,_,response)
        if M.state.status~="pending" then return end
        local status,latest,reason=M.interpret(response,env.current,env.decode)
        set(status,latest,reason,env.current)
        if env.log then env.log("UPDATE_CHECK status="..status.." latest="..tostring(latest).." reason="..tostring(reason)) end
    end,{Accept="application/json"},nil,{timeout=M.TIMEOUT})
    if not sent then set("error",nil,"request could not start",env.current) end
    return sent
end

-- ---- what the menu shows ----
-- {current,new,page_url} while a newer version is known and the player has not clicked LATER in this session; nil otherwise.
function M.notice(target)
    local s=M.state
    if s.status~="available" or s.dismissed then return nil end
    local page=M.page_url(target)
    if not page then return nil end
    return {current=s.current,new=s.latest,page_url=page}
end
function M.dismiss()
    M.state.dismissed=true;M.state.revision=M.state.revision+1
end
-- Opens the fixed product page with `open_url` (sys.open_url) and counts as a dismissal for this session. True when the call reported success.
function M.open_page(target,open_url)
    local page=M.page_url(target)
    if not page or type(open_url)~="function" then return false end
    local ok,result=pcall(open_url,page)
    M.dismiss()
    return ok and result~=false
end
function M.reset() M.state={status="idle",started=false,dismissed=false,latest=nil,current=nil,reason=nil,revision=0} end

-- ---- the real environment (only the game calls this; tests pass their own) ----
function M.system_env()
    local build=require "game.core.build_info"
    local info=sys.get_sys_info()
    local state=require "game.app.state"
    local racing={RACE=true,RACE_LOADING=true,RACE_FINISH=true,PAUSE=true}
    local env={enabled=require("game.core.preferences.runtime").get("gameplay.update_check")==true,
        distribution=build.distribution(),channel=build.channel(),system_name=info.system_name,architecture=sys.get_config_string("release.architecture",""),
        target=sys.get_config_string("release.update_target",""),current=build.GAME_VERSION,
        http=http.request,decode=json.decode,in_race=function() return racing[state.current]==true end}
    -- Development builds only: ask the real endpoint as if this were the itch.io build, and log the verdict (the engine's http, TLS and callback in one go).
    if build.dev_config("racing.update_check_probe","0")=="1" then
        env.distribution,env.channel,env.enabled,env.target="itch","beta",true,"brimframe/riffcharged-racing"
        env.log=function(text) print(text) end
    end
    return env
end
function M.target() return M.mock_target or sys.get_config_string("release.update_target","") end
-- Development builds only (screen.lua gates it with build.dev_config): pretend that `version` is the newest one, to look at the notice without a network.
function M.mock(version)
    local s=M.state
    if s.started then return end                        -- once per process: a rebuilt menu must not undo a LATER
    s.started=true;s.status="available";s.latest=version;s.current=require("game.core.build_info").GAME_VERSION;s.dismissed=false
    M.mock_target="brimframe/riffcharged-racing"
end
return M
