-- Effective build metadata; release settings are generated from core/version.lua.
local version=require "game.core.version"
local M={GAME_VERSION=version.GAME_VERSION,SAVE_VERSION=version.SAVE_VERSION}
local function config(key,default)
    return sys and sys.get_config_string and sys.get_config_string(key,default) or default
end
function M.channel() return config("release.channel",version.BUILD_CHANNEL) end
function M.distribution() return config("release.distribution","standalone") end
function M.is_development()
    if M.channel()~="dev" or not sys or not sys.get_engine_info then return false end
    local ok,info=pcall(sys.get_engine_info)
    return ok and info.is_debug==true
end
function M.dev_config(key,default)
    if not M.is_development() then return default end
    return config(key,default)
end
function M.rc() return config("release.rc","") end
function M.label()
    local channel=M.channel()
    local text="Alpha v"..M.GAME_VERSION
    local rc=M.rc()
    if rc~="" then text=text.."+rc."..rc end      -- release-candidate identity is SemVer build metadata (E-2)
    if channel=="dev" then text=text.." dev" end
    local commit=config("release.commit","")
    if channel=="dev" and commit~="" then text=text.."  "..commit:sub(1,7) end
    return text
end
function M.diagnostics()
    local info=sys and sys.get_sys_info and sys.get_sys_info() or {}
    return {game_version=M.GAME_VERSION,save_version=M.SAVE_VERSION,build_channel=M.channel(),
        platform=info.system_name or "unknown",architecture=config("release.architecture","unknown"),
        commit=config("release.commit","unknown"),rc=M.rc(),build_id=config("release.build_id","local"),
        dirty=config("release.dirty","0")=="1",distribution=M.distribution(),launcher_version=config("launcher.version","")}
end
function M.log()
    local d=M.diagnostics()
    print("RIFF_BUILD version="..d.game_version.." channel="..d.build_channel.." platform="..d.platform..
        " architecture="..d.architecture.." build="..d.build_id.." dirty="..tostring(d.dirty).." rc="..(d.rc~="" and d.rc or "-").." commit="..d.commit:sub(1,12))
end
return M
