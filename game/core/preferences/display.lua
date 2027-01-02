-- Fullscreen / windowed start-up and switching.
-- Defold 1.13.2 has no Lua call to switch the window mode at run time (window.set_size/position only move
-- a window), but the documented `reboot` system message restarts the engine with new command line
-- arguments: "equivalent to starting the engine with the same arguments". game.project starts desktop
-- builds fullscreen (borderless, Defold 1.13.1+), so a first launch is fullscreen without any restart.
-- A saved WINDOWED choice is applied by one early restart; a change in Settings does the same on request.
-- The player's choice of the graphics interface (renderer.lua) uses the same restart.
-- The reboot accepts only six arguments: the display mode and loop guard always, then the graphics adapter, the
-- standalone launcher session, the status file, the save profile name and the development project file in that priority.
local schema=require "game.core.preferences.schema"
local wm=require "game.core.preferences.wm_fullscreen"
local renderer=require "game.core.preferences.renderer"
local M={pending=false,render_cap=1,wm=wm}
local function config(key,default) return sys.get_config_string(key,default) end
function M.supported()
    local name=sys.get_sys_info().system_name
    return name=="Linux" or name=="Windows" or name=="Darwin"
end
function M.running_fullscreen() return sys.get_config_int("display.fullscreen",0)==1 end
-- FULLSCREEN and BORDERLESS both run as a fullscreen engine window; WINDOWED is the only window mode.
function M.wanted_fullscreen(profile) return schema.get(profile,"graphics.display_mode")~="WINDOWED" end
-- FULLSCREEN additionally asks the window manager for its real fullscreen state (Linux/X11, native extension riff_window);
-- BORDERLESS keeps the plain borderless window Defold 1.13.1+ creates.
function M.wants_wm(profile) return schema.get(profile,"graphics.display_mode")=="FULLSCREEN" end
-- Whether the window-manager fullscreen can be offered at all (Settings lists BORDERLESS only then).
function M.wm_listed() return M.supported() and wm.available() end
function M.mismatch(profile) return M.supported() and M.wanted_fullscreen(profile)~=M.running_fullscreen() end
-- Probes and review tools start windowed engines on purpose and must never restart themselves.
function M.sync_enabled()
    return require("game.core.build_info").dev_config("racing.display_sync","1")~="0"
end
function M.arguments(profile)
    -- `reboot` starts the engine with ONLY these arguments (at most six), so everything the process needs again is repeated here, in priority order.
    local args={"--config=display.fullscreen="..(M.wanted_fullscreen(profile) and "1" or "0"),"--config=racing.display_applied=1"}
    local function add(arg) if #args<6 then args[#args+1]=arg end end
    local family=renderer.argument(profile)
    if family and family~="" then add("--graphics-adapter="..family) end
    local token,directory=config("launcher.session_token",""),config("launcher.session_dir","")
    if token~="" and directory~="" and #args<=4 then add("--config=launcher.session_token="..token);add("--config=launcher.session_dir="..directory) end
    for _,key in ipairs({"racing.graphics_status_file","racing.preferences"}) do
        local value=config(key,"")
        if value~="" then add("--config="..key.."="..value) end
    end
    local project=config("racing.project_arg","")
    if project~="" then add(project) end
    return args
end
-- Borderless fullscreen in Defold 1.13.2 takes the size of the monitor's *video mode*. On X11 desktops that scale through RandR
-- (Cinnamon / Mint "fractional scaling": mode 1920x1200, desktop area 3072x1920) that covers only the top-left part of the screen.
-- `xrandr --current` lists both: the current mode (marked *) and the logical area in the output header. Pure parsing, tested.
function M.parse_xrandr(text)
    local outputs,current={},nil
    for line in tostring(text or ""):gmatch("[^\n]+") do
        local name,rest=line:match("^(%S+) connected (.*)$")
        if name then
            local w,h,x,y=rest:match("(%d+)x(%d+)%+(%-?%d+)%+(%-?%d+)")
            current=w and {name=name,primary=rest:find("^primary ")~=nil,w=tonumber(w),h=tonumber(h),x=tonumber(x),y=tonumber(y)} or nil
            if current then outputs[#outputs+1]=current end
        elseif line:match("^%S+ disconnected") then current=nil
        elseif current and line:find("%*") then
            local mw,mh=line:match("^%s+(%d+)x(%d+)")
            if mw then current.mode_w,current.mode_h=tonumber(mw),tonumber(mh) end
        end
    end
    return outputs
end
-- The output a borderless fullscreen window of size (width,height) was opened on: the one whose current mode has that size
-- (primary first). Returns its logical rectangle only when that is larger than the window, otherwise nil.
function M.fit_target(outputs,width,height)
    local best
    for _,o in ipairs(outputs) do
        if o.mode_w==width and o.mode_h==height then
            if not best or (o.primary and not best.primary) or (o.primary==best.primary and o.x==0 and o.y==0 and not (best.x==0 and best.y==0)) then best=o end
        end
    end
    if best and (best.w>width or best.h>height) and best.w<=16384 and best.h<=16384 then return best end
end
-- Linux only, best effort (needs `xrandr`; any failure leaves the engine's window as it is). Called once at start-up while fullscreen.
function M.fit_fullscreen()
    if not M.supported() or sys.get_sys_info().system_name~="Linux" or not M.running_fullscreen() or not M.sync_enabled() then return false end
    if config("racing.display_fit","1")=="0" or not os.getenv or not os.getenv("DISPLAY") or not io.popen then return false end
    local ok,handle=pcall(io.popen,"xrandr --current 2>/dev/null")
    if not ok or not handle then return false end
    local text=handle:read("*a");handle:close()
    local width,height=window.get_size()
    local target=M.fit_target(M.parse_xrandr(text),width,height)
    if not target then return false end
    window.set_size(target.w,target.h);window.set_position(target.x,target.y)
    M.render_cap=math.min(target.mode_w/target.w,target.mode_h/target.h)
    if require("game.core.build_info").is_development() then print(string.format("RIFF_DISPLAY fitted %dx%d -> %dx%d at %d,%d (%s)",width,height,target.w,target.h,target.x,target.y,target.name)) end
    return true
end
-- Brings the window manager's fullscreen state in line with the profile. true = nothing left to do (state verified, or not applicable).
-- A request is verified on the next call, because the window manager answers asynchronously.
function M.apply_wm(profile)
    if not M.supported() or not M.running_fullscreen() or not wm.available() then return true end
    local want=M.wants_wm(profile)
    local active=wm.active()
    if active==want then return true end
    local ok,info=wm.request(want)
    if require("game.core.build_info").is_development() then
        print(string.format("RIFF_DISPLAY wm_fullscreen want=%s was=%s requested=%s (%s)",tostring(want),tostring(active),tostring(ok),tostring(info)))
    end
    return false
end
-- Applies the window-manager fullscreen with a few retries (the window may not be mapped yet at start-up, and the manager needs a moment to
-- answer). When it never takes effect the borderless window is fitted to the screen as before. Returns true when an attempt was started.
function M.start_wm(profile)
    if not M.supported() or not M.running_fullscreen() or not M.sync_enabled() or not wm.available() then return false end
    local tries=0
    local step
    step=function()
        tries=tries+1
        if M.apply_wm(profile) then M.wm_timer=nil;return end
        if tries>=20 then
            M.wm_timer=nil
            if M.wants_wm(profile) and M.fit_fullscreen() then require("game.render.quality").set_render_cap(M.render_cap) end
            return
        end
        M.wm_timer=timer.delay(.3,false,step)
    end
    if M.wm_timer then timer.cancel(M.wm_timer);M.wm_timer=nil end
    step()
    return true
end
-- Development probe (racing.wm_probe=1, debug engines only): switches the window-manager fullscreen on, off and on again and prints the
-- state the window manager reports after each step (RIFF_WM_PROBE lines); used by the real-display check in docs/engineering/ui-ux-sprint-2.
function M.wm_probe(profile)
    local build=require "game.core.build_info"
    if not build.is_development() or build.dev_config("racing.wm_probe","0")~="1" or not wm.available() then return false end
    local steps={true,false,true}
    local index=0
    local function step()
        index=index+1
        if index>#steps then print("RIFF_WM_PROBE done");return end
        local ok,info=wm.request(steps[index])
        timer.delay(1.2,false,function()
            print(string.format("RIFF_WM_PROBE step=%d want=%s sent=%s via=%s reported=%s",index,tostring(steps[index]),tostring(ok),tostring(info),tostring(wm.active())))
            step()
        end)
    end
    timer.delay(2,false,step)
    return true
end
function M.restart(profile)
    if not renderer.arm(profile) then return false end
    local args=M.arguments(profile)
    local message={}
    for i,arg in ipairs(args) do message["arg"..i]=arg end
    M.pending=false
    msg.post("@system:","reboot",message)
    return args
end
-- Called once at start-up after the profile is loaded, before `sync`: a renderer choice that did not start goes back to AUTO.
-- True when the profile has to be saved.
function M.start(profile)
    if not M.supported() or not M.sync_enabled() then return false end
    return renderer.start(profile,config("racing.display_applied","0")=="1")
end
-- Called once at start-up after the profile is loaded; true when a restart was requested.
function M.sync(profile)
    if require("game.core.build_info").is_development() then
        print(string.format("RIFF_DISPLAY running_fullscreen=%s wanted=%s applied=%s",tostring(M.running_fullscreen()),tostring(M.wanted_fullscreen(profile)),config("racing.display_applied","0")))
    end
    if not M.supported() or not M.sync_enabled() or not (M.mismatch(profile) or renderer.mismatch(profile)) then return false end
    if config("racing.display_applied","0")=="1" then return false end -- never loop if the request cannot be honoured
    if config("racing.project_arg","")=="" and require("game.core.build_info").is_development() then return false end
    return M.restart(profile)~=false
end
return M
