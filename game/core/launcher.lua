-- Local authenticated supervisor bridge; application updates stay outside Defold.
local build=require "game.core.build_info"
local M={ui_ready=false,profile_ready=false,reported=false}
local function session()
    if build.distribution()~="standalone" then return end
    local token=sys.get_config_string("launcher.session_token","")
    local directory=sys.get_config_string("launcher.session_dir","")
    if #token~=48 or token:find("[^0-9a-f]") or directory=="" then return end
    return directory,token
end
function M.available() return session()~=nil end
local function write(name,text)
    local directory=session();if not directory then return false end
    local file=io.open(directory.."/"..name,"w");if not file then return false end
    local ok=file:write(text);file:close();return ok~=nil
end
function M.update(state)
    if M.reported or not M.ui_ready or not M.profile_ready then return end
    if not require("game.render.diagnostics").initialized then return end
    if state.current~="INTRO" and not state.scene_ready then return end
    local _,token=session();if not token then return end
    M.reported=write("ready",token.." "..build.GAME_VERSION.." "..build.SAVE_VERSION)
end
function M.check()
    local _,token=session();if not token then return false end
    return write("check",token)
end
return M
