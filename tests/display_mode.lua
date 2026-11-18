-- Fullscreen first launch, saved WINDOWED choice and the one-shot restart that applies it.
local schema=require "game.core.preferences.schema"
local profile_module=require "game.core.progression.profile"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local saved_sys,saved_msg,saved_graphics=sys,msg,graphics
local function stub(fullscreen,system,config)
    config=config or {}
    local posted={}
    sys={get_sys_info=function() return {system_name=system or "Linux"} end,
        get_config_int=function(key,default) if key=="display.fullscreen" then return fullscreen end return default end,
        get_config_string=function(key,default) return config[key] or default end}
    msg={post=function(url,id,message) posted[#posted+1]={url=url,id=id,message=message} end}
    graphics={get_adapter_info=function() return {family="vulkan"} end}
    package.loaded["game.core.preferences.display"]=nil
    package.loaded["game.core.build_info"]=nil
    return require("game.core.preferences.display"),posted
end
local fresh=profile_module.sanitize({})
check(schema.get(fresh,"graphics.display_mode")=="FULLSCREEN","a profile without a saved choice (first launch) wants fullscreen")
check(schema.get(profile_module.sanitize({preferences={graphics={display_mode="bogus"}}}),"graphics.display_mode")=="FULLSCREEN","unknown values fall back to fullscreen")
check(schema.get(profile_module.sanitize({preferences={graphics={vsync=false}}}),"graphics.display_mode")=="FULLSCREEN","an old profile without display settings starts fullscreen")
local windowed=profile_module.sanitize({preferences={graphics={display_mode="WINDOWED"}}})
check(schema.get(windowed,"graphics.display_mode")=="WINDOWED","a saved WINDOWED choice survives sanitize")
check(schema.get(profile_module.sanitize(windowed),"graphics.display_mode")=="WINDOWED","and survives a second save/load")

-- First launch: game.project starts fullscreen, the profile wants fullscreen: no restart at all.
local display,posted=stub(1,"Linux")
check(not display.sync(fresh) and #posted==0,"first launch is fullscreen without a restart")
-- Saved WINDOWED: one restart into a window.
display,posted=stub(1,"Linux")
check(display.sync(windowed) and #posted==1 and posted[1].url=="@system:" and posted[1].id=="reboot","a saved window choice restarts once")
check(posted[1].message.arg1=="--config=display.fullscreen=0" and posted[1].message.arg2=="--config=racing.display_applied=1","the restart asks for a window and sets the loop guard")
-- The guard stops a second restart even if the request could not be honoured.
display,posted=stub(1,"Linux",{["racing.display_applied"]="1"})
check(not display.sync(windowed) and #posted==0,"never restarts twice")
-- Already in the wanted mode.
display,posted=stub(0,"Linux")
check(not display.sync(windowed) and #posted==0,"a window already matching the choice does not restart")
-- Switching back from a window to fullscreen later.
display,posted=stub(0,"Windows")
check(display.mismatch(fresh) and display.restart(fresh) and posted[1].message.arg1=="--config=display.fullscreen=1","switching to fullscreen restarts into fullscreen")
-- The web build must never try (browsers require a user gesture).
display,posted=stub(0,"HTML5")
check(not display.supported() and not display.sync(fresh) and #posted==0,"HTML5 is left alone")
-- Forwarded arguments are limited to six and keep the adapter, the launcher session, the status file and the save profile.
display,posted=stub(1,"Linux",{["launcher.session_token"]=string.rep("a",48),["launcher.session_dir"]="/tmp/x",["racing.graphics_status_file"]="/tmp/status",["racing.preferences"]="qa"})
local args=display.arguments(windowed)
check(#args==6 and args[3]=="--graphics-adapter=vulkan","at most six arguments, the adapter is kept across the restart")
local joined=table.concat(args," ")
check(joined:find("launcher.session_token",1,true) and joined:find("launcher.session_dir",1,true) and joined:find("racing.graphics_status_file",1,true),"the launcher session and status file survive the restart")
display,posted=stub(1,"Linux",{["racing.project_arg"]="build/default/game.projectc",["racing.preferences"]="qa"})
args=display.arguments(windowed)
check(args[4]=="--config=racing.preferences=qa" and args[5]=="build/default/game.projectc","a development run re-launches its project file with its save profile")
-- Fullscreen on a RandR-scaled desktop: the video mode is 1920x1200 but the screen area is 3072x1920 (the owner's Mint machine).
display=stub(1,"Linux")
local xrandr=[[
Screen 0: minimum 320 x 200, current 4352 x 1920, maximum 16384 x 16384
eDP connected primary 3072x1920+0+0 (normal left inverted right x axis y axis) 302mm x 188mm
   1920x1200     60.00*+  40.00
   1920x1080     60.00
   1280x720      60.00
HDMI-A-0 connected 1280x960+3072+0 (normal left inverted right x axis y axis) 0mm x 0mm
   640x480       59.94*
DisplayPort-0 disconnected (normal left inverted right x axis y axis)
]]
local outputs=display.parse_xrandr(xrandr)
check(#outputs==2 and outputs[1].w==3072 and outputs[1].mode_w==1920 and outputs[1].primary and outputs[2].x==3072 and outputs[2].mode_w==640,"xrandr output parsed: logical areas and current modes")
local target=display.fit_target(outputs,1920,1200)
check(target and target.name=="eDP" and target.w==3072 and target.h==1920 and target.x==0,"a scaled desktop grows the window to the whole monitor area")
check(math.abs(math.min(target.mode_w/target.w,target.mode_h/target.h)-.625)<1e-9,"the 3D cap is mode size / area size")
check(display.fit_target(outputs,640,480)==nil or display.fit_target(outputs,640,480).name=="HDMI-A-0" and display.fit_target(outputs,640,480).w==1280,"the window is matched to the monitor whose mode it has")
check(display.fit_target(display.parse_xrandr("eDP connected primary 1920x1200+0+0 (normal)\n   1920x1200     60.00*+\n"),1920,1200)==nil,"an unscaled desktop is left alone")
check(display.fit_target(outputs,1234,567)==nil and #display.parse_xrandr("")==0 and #display.parse_xrandr(nil)==0,"unknown sizes and empty text change nothing")

-- Window-manager fullscreen (UI sprint 2): FULLSCREEN asks the window manager (Linux/X11 native extension riff_window); BORDERLESS and
-- WINDOWED never do; a missing extension, window manager or window is harmless and retried a bounded number of times.
local borderless=profile_module.sanitize({preferences={graphics={display_mode="BORDERLESS"}}})
check(schema.get(borderless,"graphics.display_mode")=="BORDERLESS","a saved BORDERLESS choice survives sanitize")
local saved_timer,saved_ext=timer,rawget(_G,"riff_window")
local function fake_ext(o)
    local e={calls={}}
    local fullscreen,requests=o.start or false,0
    e.available=function() return o.available~=false end
    e.set_fullscreen=function(on)
        requests=requests+1;e.calls[#e.calls+1]=on
        if requests<(o.after or 1) then return false,"game window not found" end
        fullscreen=on;return true,"pid"
    end
    e.is_fullscreen=function() if o.after and requests<o.after then return nil end return fullscreen end
    return e
end
local function wm_stub(ext,fullscreen,system,config)
    local pending={}
    timer={delay=function(_,_,callback) pending[#pending+1]=callback;return #pending end,cancel=function() end}
    _G.riff_window=ext
    local module=stub(fullscreen,system or "Linux",config)
    package.loaded["game.core.preferences.wm_fullscreen"]=nil   -- the module caches `available`
    package.loaded["game.core.preferences.display"]=nil
    return require("game.core.preferences.display"),pending
end
local function drain(pending) local n=0;while #pending>0 do local cb=table.remove(pending,1);cb();n=n+1 end return n end
local display_wm,pending
display_wm=wm_stub(nil,1)
check(not display_wm.wm_listed() and not display_wm.start_wm(fresh),"without the extension nothing is offered or attempted")
display_wm=wm_stub(fake_ext{available=false},1)
check(not display_wm.wm_listed() and not display_wm.start_wm(fresh),"no fullscreen-capable window manager: nothing is offered or attempted")
local ext=fake_ext{}
display_wm,pending=wm_stub(ext,1)
check(display_wm.wm_listed(),"a fullscreen-capable window manager lists BORDERLESS")
check(display_wm.wants_wm(fresh) and not display_wm.wants_wm(borderless) and not display_wm.wants_wm(windowed),"only FULLSCREEN asks the window manager")
check(display_wm.wanted_fullscreen(fresh) and display_wm.wanted_fullscreen(borderless) and not display_wm.wanted_fullscreen(windowed),"FULLSCREEN and BORDERLESS are both fullscreen windows")
check(not display_wm.mismatch(borderless) and display_wm.mismatch(windowed),"BORDERLESS needs no restart on a fullscreen engine; WINDOWED does")
check(display_wm.start_wm(fresh) and #ext.calls==1 and ext.calls[1]==true,"FULLSCREEN requests the state once")
check(drain(pending)==1 and #pending==0 and display_wm.wm_timer==nil,"the request is verified on the next tick and the retry loop ends")
ext=fake_ext{after=3}
display_wm,pending=wm_stub(ext,1)
display_wm.start_wm(fresh)
local ticks=drain(pending)
check(#ext.calls==3 and ticks==3 and display_wm.wm_timer==nil,"a window that is mapped late is found on the third request")
ext=fake_ext{after=1e9}
display_wm,pending=wm_stub(ext,1,"Linux",{["racing.display_fit"]="0"})   -- the borderless fit fallback is switched off here
display_wm.start_wm(fresh)
drain(pending)
check(#ext.calls==20 and display_wm.wm_timer==nil,"a window that never appears stops after 20 attempts")
ext=fake_ext{start=true}
display_wm,pending=wm_stub(ext,1)
check(display_wm.start_wm(borderless) and ext.calls[1]==false,"switching to BORDERLESS removes the fullscreen state")
drain(pending)
ext=fake_ext{start=true}
display_wm,pending=wm_stub(ext,1)
check(display_wm.start_wm(fresh) and #ext.calls==0 and #pending==0,"an already fullscreen window is left alone")
ext=fake_ext{}
display_wm,pending=wm_stub(ext,0)
check(not display_wm.start_wm(fresh) and #ext.calls==0,"a windowed engine is never asked for fullscreen")
timer,_G.riff_window=saved_timer,saved_ext
package.loaded["game.core.preferences.wm_fullscreen"]=nil
sys,msg,graphics=saved_sys,saved_msg,saved_graphics
package.loaded["game.core.preferences.display"]=nil;package.loaded["game.core.build_info"]=nil
print("DISPLAY MODE PASS: "..count.." first launch, persistence, restart and window-manager fullscreen assertions")
