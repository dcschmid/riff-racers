-- Window-manager fullscreen on Linux/X11 (EWMH _NET_WM_STATE_FULLSCREEN) through the native `riff_window` extension (native/riff_window).
-- Defold 1.13.1+ implements display.fullscreen as a borderless window of monitor size: panels and task bars stay active and, on scaled
-- desktops, the window can disagree with the screen. Asking the window manager for its own fullscreen state fixes both.
-- Everything here is optional: no extension (other platforms, probes), no X server or no EWMH window manager means "unavailable",
-- and the borderless window simply stays as it is.
local M={}
local function module() return rawget(_G,"riff_window") end
local function title()
    if sys and sys.get_config_string then return sys.get_config_string("project.title","RIFFCHARGED RACING") end
    return "RIFFCHARGED RACING"
end
-- The extension is linked into this engine build (it exists on every platform; off Linux it only answers "unavailable").
function M.linked() return type(module())=="table" end
-- A window manager that supports fullscreen is running. Asked once per process (it does not change during a session).
function M.available()
    if M.cached~=nil then return M.cached end
    local m=module()
    if type(m)~="table" then return false end
    local ok,value=pcall(m.available)
    M.cached=ok and value==true
    return M.cached
end
-- Ask for (true) or remove (false) the fullscreen state. Returns ok, info ("pid"/"title" = how the window was found, or the reason).
function M.request(on)
    local m=module()
    if type(m)~="table" then return false,"extension missing" end
    local ok,sent,info=pcall(m.set_fullscreen,on and true or false,title())
    if not ok then return false,tostring(sent) end
    return sent==true,info
end
-- The window's current fullscreen state, or nil when it cannot be read.
function M.active()
    local m=module()
    if type(m)~="table" then return nil end
    local ok,value=pcall(m.is_fullscreen,title())
    if ok then return value end
end
return M
