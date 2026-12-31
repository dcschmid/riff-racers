-- The player's choice of the graphics interface (graphics.renderer): AUTO leaves it to the engine, every other value is applied by the engine
-- restart of display.lua with --graphics-adapter=<name>.
-- An interface asked for by name has no way back in the engine: if it does not start, the process ends. So the attempt is noted in a small file
-- before the restart and the note is removed once the game has run for a few seconds. A launch that finds the note knows that the attempt failed,
-- puts the choice back to AUTO and tells the player.
local schema=require "game.core.preferences.schema"
local M={reverted=nil,started=nil,confirming=false}
local ID,CONFIRM_SECONDS="graphics.renderer",4
local FAMILY={["DIRECTX 12"]="dx12",VULKAN="vulkan",OPENGL="opengl",METAL="metal"}
local LABEL={};for label,family in pairs(FAMILY) do LABEL[family]=label end
local function query(fn)
    if type(fn)~="function" then return nil end
    local ok,value=pcall(fn)
    return ok and type(value)=="table" and value or nil
end
function M.running() return (query(graphics and graphics.get_adapter_info) or {}).family end
-- Compiled in, in the engine's order of preference; whether the driver works is only known after a start.
local function compiled() return query(graphics and graphics.get_engine_adapters) or {} end
function M.values()
    local list={"AUTO"}
    for _,family in ipairs(compiled()) do if LABEL[family] then list[#list+1]=LABEL[family] end end
    return list
end
function M.available()
    local name=sys and sys.get_sys_info().system_name
    return (name=="Linux" or name=="Windows" or name=="Darwin") and #M.values()>2
end
function M.running_label() return LABEL[M.running() or ""] or "AUTO" end
-- An interface asked for on the command line (racing.renderer_fixed=1, set by the Linux launcher for --backend=vulkan/opengl) stays until the
-- player chooses another value in Settings.
local function fixed(value) return value==M.started and sys.get_config_string("racing.renderer_fixed","0")=="1" end
-- The interface the profile asks for by name; nil for AUTO and for a choice this system does not have (a profile from another computer).
function M.wanted(profile)
    local value=schema.get(profile,ID)
    if fixed(value) or not M.available() then return nil end
    for _,offered in ipairs(M.values()) do if offered==value then return FAMILY[value] end end
end
-- Back to AUTO while an interface chosen by name runs that is not the engine's first choice.
local function back_to_auto(profile)
    return schema.get(profile,ID)=="AUTO" and M.started~=nil and M.started~="AUTO" and M.running()~=FAMILY[M.values()[2]]
end
function M.mismatch(profile)
    local wanted=M.wanted(profile)
    if wanted then return wanted~=M.running() end
    return M.available() and back_to_auto(profile)
end
-- The name the restarted engine gets; nil lets it choose. AUTO keeps the running interface, which is known to work here.
function M.argument(profile)
    local wanted=M.wanted(profile)
    if wanted then return wanted end
    if M.available() and back_to_auto(profile) then return nil end
    return M.running()
end
local function path()
    local suffix=sys.get_config_string("racing.preferences","")
    return sys.get_save_file("riff_racers",(suffix~="" and suffix.."-" or "").."renderer-attempt")
end
local function write(note) local ok,saved=pcall(sys.save,path(),note);return ok and saved==true end
local function read() local ok,note=pcall(sys.load,path());return ok and type(note)=="table" and note or {} end
local function clear() M.confirming=false;os.remove(path()) end
-- Before a restart; false when the attempt cannot be noted: then it must not be made.
function M.arm(profile)
    M.confirming=false
    if M.wanted(profile) and M.wanted(profile)~=M.running() then return write({attempt=schema.get(profile,ID)}) end
    if M.reverted then write({failed=M.reverted}) end      -- the message survives a restart into a window
    return true
end
-- Once per launch, before any restart. True when the profile was changed and has to be saved.
function M.start(profile,restarted)
    local note,changed=read(),false
    if note.failed then M.reverted=note.failed;clear()
    elseif note.attempt then
        if restarted and FAMILY[note.attempt]==M.running() then
            M.confirming=true
            timer.delay(CONFIRM_SECONDS,false,M.close)
        else
            clear()
            if schema.get(profile,ID)==note.attempt then schema.set(profile,ID,"AUTO");M.reverted=note.attempt;changed=true end
        end
    end
    M.started=schema.get(profile,ID)
    return changed
end
-- The attempt has proved itself, or the player quits normally. Does nothing while a restart is on its way.
function M.close() if M.confirming then clear() end end
return M
