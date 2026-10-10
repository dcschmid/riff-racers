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
sys,msg,graphics=saved_sys,saved_msg,saved_graphics
package.loaded["game.core.preferences.display"]=nil;package.loaded["game.core.build_info"]=nil
print("DISPLAY MODE PASS: "..count.." first launch, persistence and restart assertions")
