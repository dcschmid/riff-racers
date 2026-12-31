-- The player's choice of the graphics interface: what is offered, when a restart is needed, and the way back when the choice does not start.
local schema=require "game.core.preferences.schema"
local profile_module=require "game.core.progression.profile"
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local saved={sys=sys,msg=msg,graphics=graphics,timer=timer,remove=os.remove}
local ID="graphics.renderer"
local files,timers,posted,writable
-- One start of the engine: o.running, o.adapters (priority order), o.config, o.system; the save folder (files) lives on between starts.
local function start(o)
    local config=o.config or {}
    posted={};timers={};writable=o.writable~=false
    sys={get_sys_info=function() return {system_name=o.system or "Windows"} end,
        get_config_int=function(key,default) if key=="display.fullscreen" then return o.fullscreen or 1 end return default end,
        get_config_string=function(key,default) return config[key] or default end,
        get_save_file=function(app,name) return "/save/"..app.."/"..name end,
        load=function(path) return files[path] or {} end,
        save=function(path,data) if not writable then return false end files[path]=data;return true end}
    os.remove=function(path) files[path]=nil;return true end
    msg={post=function(_,id,message) posted[#posted+1]={id=id,message=message} end}
    timer={delay=function(seconds,_,fn) timers[#timers+1]={seconds=seconds,fn=fn};return #timers end,cancel=function() end}
    graphics={get_adapter_info=function() return {family=o.running} end,get_engine_adapters=function() return o.adapters or {"dx12","vulkan","opengl"} end}
    for _,name in ipairs({"display","renderer"}) do package.loaded["game.core.preferences."..name]=nil end
    package.loaded["game.core.build_info"]=nil
    return require("game.core.preferences.display"),require("game.core.preferences.renderer")
end
local function args() local out={};for i=1,6 do out[i]=posted[1] and posted[1].message["arg"..i] end;return table.concat(out," ") end
local function with(value) return profile_module.sanitize({preferences={graphics={renderer=value}}}) end
local APPLIED={["racing.display_applied"]="1"}
files={}

-- Saved value
check(schema.get(profile_module.sanitize({}),ID)=="AUTO","a new or old profile lets the engine choose")
check(schema.get(with("VULKAN"),ID)=="VULKAN" and schema.get(with("GLIDE"),ID)=="AUTO","a known choice survives, an unknown one becomes AUTO")

-- What is offered: only what is compiled in, and nothing at all without a real choice
local display,renderer=start({running="dx12"})
check(table.concat(renderer.values(),",")=="AUTO,DIRECTX 12,VULKAN,OPENGL","Windows offers its three interfaces")
display,renderer=start({running="vulkan",adapters={"vulkan","opengl"},system="Linux"})
check(table.concat(renderer.values(),",")=="AUTO,VULKAN,OPENGL" and renderer.available(),"Linux offers two")
display,renderer=start({running="metal",adapters={"metal","opengl"},system="Darwin"})
check(table.concat(renderer.values(),",")=="AUTO,METAL,OPENGL" and renderer.available() and renderer.running_label()=="METAL","a Mac offers Metal and OpenGL")
display.restart(with("OPENGL"));check(args():find("adapter=opengl",1,true) and next(files)~=nil,"and restarts into OpenGL with the note for the way back");files={}
display,renderer=start({running="opengl",adapters={"opengl"},system="Linux"})
check(not renderer.available(),"the OpenGL rescue engine has nothing to choose")
display,renderer=start({running="webgpu",adapters={"webgpu","opengles"},system="HTML5"})
check(not renderer.available() and not display.start(with("VULKAN")) and #posted==0,"the web build is left alone")

-- AUTO never restarts, even when the engine had to take its second choice
display,renderer=start({running="vulkan"})
check(not display.start(with("AUTO")) and not display.sync(with("AUTO")) and #posted==0,"AUTO accepts whatever the engine started with")
check(not renderer.mismatch(with("AUTO")),"and Settings asks for no restart")

-- A saved choice: one early restart by name, with the guard file written first
local p=with("VULKAN")
display=start({running="dx12"})
check(not display.start(p) and display.sync(p) and #posted==1 and args():find("--graphics-adapter=vulkan",1,true),"a saved choice restarts once with that interface")
check(next(files)~=nil,"the attempt is noted before the restart")
-- It starts: the note goes away after a few seconds of running, not before
display,renderer=start({running="vulkan",config=APPLIED})
check(not display.start(p) and not display.sync(p) and #posted==0,"the restarted game stays as it is")
check(next(files)~=nil and #timers==1 and timers[1].seconds>=3,"the note stays while the game proves itself")
timers[1].fn();check(next(files)==nil and schema.get(p,ID)=="VULKAN","then the choice is confirmed")
-- Quitting within these seconds is no failure
files={};display=start({running="dx12"});display.start(p);display.sync(p)
display,renderer=start({running="vulkan",config=APPLIED});display.start(p);renderer.close()
check(next(files)==nil,"a normal quit confirms the choice, too")
-- But the script shutdown of the restart itself must not confirm it
files={};display,renderer=start({running="dx12"});display.start(p);display.sync(p);renderer.close()
check(next(files)~=nil,"the shutdown before the restart keeps the note")

-- It does not start: the next launch goes back to AUTO, says so and does not try again
display,renderer=start({running="dx12"})
check(display.start(p)==true and schema.get(p,ID)=="AUTO" and renderer.reverted=="VULKAN","the next launch returns to AUTO and the profile must be saved")
check(not display.sync(p) and #posted==0 and next(files)==nil,"without another attempt")
display,renderer=start({running="dx12"});check(not display.start(p) and not renderer.reverted,"and only says it once")
-- The same with a saved window: the restart into the window keeps the message
files={};p=with("OPENGL");schema.set(p,"graphics.display_mode","WINDOWED")
display=start({running="dx12"});display.start(p);display.sync(p)
check(args():find("display.fullscreen=0",1,true) and args():find("adapter=opengl",1,true),"window and interface share one restart")
display=start({running="dx12"});check(display.start(p) and display.sync(p) and args():find("adapter=dx12",1,true),"after the failure the window restart keeps the running interface")
display,renderer=start({running="dx12",fullscreen=0,config=APPLIED})
check(not display.start(p) and renderer.reverted=="OPENGL" and next(files)==nil,"and the message arrives after it")
-- A player who changed the setting meanwhile keeps the newer choice
files={};p=with("VULKAN");display=start({running="dx12"});display.start(p);display.sync(p);schema.set(p,ID,"OPENGL")
display,renderer=start({running="dx12"});check(not display.start(p) and schema.get(p,ID)=="OPENGL" and not renderer.reverted,"only the failed choice is taken back")

-- No guard, no attempt: a save folder that cannot be written must not lock the player out
files={};p=with("VULKAN");display=start({running="dx12",writable=false});display.start(p)
check(not display.sync(p) and #posted==0,"without the note the game stays on the running interface")
-- Not offered here (profile of another computer): ignored, not deleted
display,renderer=start({running="vulkan",adapters={"vulkan","opengl"},system="Linux"});p=with("DIRECTX 12")
check(not display.start(p) and not display.sync(p) and #posted==0 and schema.get(p,ID)=="DIRECTX 12","a choice this system does not have is ignored")
-- The command line wins (Linux launcher --backend=...)
display=start({running="vulkan",adapters={"vulkan","opengl"},system="Linux",config={["racing.renderer_fixed"]="1"}});p=with("OPENGL")
display.start(p);check(not display.sync(p) and #posted==0,"an interface asked for on the command line stays")
schema.set(p,"graphics.display_mode","WINDOWED")
check(display.sync(p) and args():find("adapter=vulkan",1,true) and next(files)==nil,"also when the saved window mode needs the restart")
schema.set(p,ID,"AUTO");schema.set(p,ID,"OPENGL");check(not require("game.core.preferences.renderer").mismatch(p),"until the player chooses something else")
display=start({running="opengl",adapters={"vulkan","opengl"},system="Linux",config={["racing.renderer_fixed"]="1"}});p=with("AUTO");display.start(p)
schema.set(p,ID,"VULKAN");check(require("game.core.preferences.renderer").mismatch(p),"a new choice in Settings counts again")

-- Settings
files={};display,renderer=start({running="dx12"});p=with("AUTO");display.start(p)
schema.set(p,ID,"DIRECTX 12");check(not renderer.mismatch(p),"choosing the running interface needs no restart")
schema.set(p,ID,"OPENGL");check(renderer.mismatch(p) and not display.mismatch(p),"another one does, and is not mixed up with the window mode")
display.restart(p);check(args():find("adapter=opengl",1,true) and next(files)~=nil,"the restart from Settings is guarded as well")
files={};display,renderer=start({running="opengl",config=APPLIED});p=with("OPENGL");display.start(p)
schema.set(p,ID,"AUTO");check(renderer.mismatch(p),"back to AUTO needs a restart while a second choice runs")
display.restart(p);check(not args():find("graphics-adapter",1,true) and next(files)==nil,"and leaves the choice to the engine")
local d=schema.by_id[ID];local model=require "game.ui.settings.model"
check(model.adjust(d,"AUTO",1)=="DIRECTX 12" and model.adjust(d,"AUTO",-1)=="OPENGL" and model.adjust(d,"METAL",1)=="DIRECTX 12","the row steps through what is offered")
check(model.effect(d,false)=="NOW OPENGL / RESTARTS" and model.effect(d,true)=="APPLIES ON NEXT LAUNCH","the detail panel names the running interface")
local copy=require("game.ui.settings.dialog_copy").get("renderer",{value="DIRECTX 12"})
check(copy.no=="LATER" and copy.yes=="RESTART GAME" and copy.title:find("DIRECTX 12",1,true) and math.ceil(#copy.body*20*.6/632)<=4,"the dialog names the choice and fits its card")

sys,msg,graphics,timer,os.remove=saved.sys,saved.msg,saved.graphics,saved.timer,saved.remove
for _,name in ipairs({"display","renderer"}) do package.loaded["game.core.preferences."..name]=nil end
print("RENDERER CHOICE PASS: "..count.." offer, restart, guard, fallback and settings assertions")
