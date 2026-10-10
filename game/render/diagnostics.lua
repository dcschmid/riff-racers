-- Backend/capability evidence only: Defold's Lua API exposes no physical GPU identity.
local quality=require "game.render.quality"
local M={hardware="unverified",window_width=0,window_height=0,render_width=0,render_height=0,views={}}
local feature_names={"INSTANCING","COMPUTE_SHADER","STORAGE_BUFFER","TEXTURE_ARRAY","MULTI_TARGET_RENDERING","3D_TEXTURES","VSYNC"}
local function query(fn)
    if type(fn)~="function" then return nil end
    local ok,value=pcall(fn)
    if ok and type(value)=="table" then return value end
end
function M.supports(name)
    local flag=graphics and graphics["CONTEXT_FEATURE_"..name]
    if not flag or not M.info or not M.info.features then return nil end
    for _,value in ipairs(M.info.features) do if value==flag then return true end end
    return false
end
function M.target_fits(width,height)
    local limits=M.info and M.info.limits or {}
    for key,value in pairs({max_texture_size_2d=math.max(width,height),max_framebuffer_width=width,max_framebuffer_height=height}) do
        local limit=limits[key]
        if limit and limit>0 and value>limit then return false end
    end
    return width>0 and height>0
end
function M.init()
    if M.initialized then return end
    M.initialized=true
    M.engine=query(sys.get_engine_info) or {}
    M.platform=(query(sys.get_sys_info) or {}).system_name or "unknown"
    M.info=query(graphics and graphics.get_adapter_info) or {}
    M.adapters=query(graphics and graphics.get_engine_adapters) or {}
    M.debug=require("game.core.build_info").is_development()
    M.fullscreen=sys.get_config_string("display.fullscreen","0")=="1"
    M.status_file=sys.get_config_string("racing.graphics_status_file","")
    -- Development override only; the player's choice arrives with the loaded preferences (core/preferences/runtime.lua).
    local override=require("game.core.build_info").dev_config("racing.graphics_quality","")
    if override~="" then quality.set(override) end
    if require("game.core.build_info").dev_config("racing.graphics_probe","0")=="1" then
        print("RIFF_GRAPHICS_QA "..json.encode({backend=M.info.family,debug=M.debug}))
    end
    if M.debug then
        print("Riff Racers Graphics")
        print("Platform: "..M.platform.." | Defold: "..(M.engine.version or "unknown").." | SHA: "..(M.engine.version_sha1 or "unknown"))
        print("Backend: "..(M.info.family or "unknown").." | API: "..(M.info.version_major or "?").."."..(M.info.version_minor or "?"))
        print("Registered Backends (compiled, not driver availability): "..table.concat(M.adapters,", "))
        print("Max Texture Size 2D: "..((M.info.limits or {}).max_texture_size_2d or "unknown"))
        for _,name in ipairs(feature_names) do
            local value=M.supports(name)
            print(name..": "..(value==nil and "unknown" or value and "yes" or "no"))
        end
        print("Physical GPU: unverified by Lua; use native device logs and OS diagnostics")
    end
    -- Private launcher handshake; never a dependency for editor or other platforms.
    if M.status_file~="" then
        local file=io.open(M.status_file..".ready","w")
        if file then file:write("ready\n");file:close() end
    end
end
function M.dimensions(width,height,views,count)
    M.window_width,M.window_height=width,height
    M.render_width,M.render_height=width,height
    if M.width==width and M.height==height and M.count==count then return end
    M.width,M.height,M.count=width,height,count
    M.views={}
    for i=1,count do
        local v=views[i];M.views[i]={x=v.x,y=v.y,width=v.width,height=v.height}
    end
    if M.debug and require("game.core.build_info").dev_config("racing.graphics_probe","0")=="1" then
        print("RIFF_GRAPHICS_VIEW "..json.encode({backend=M.info.family,width=width,height=height,views=M.views,fullscreen_configured=M.fullscreen}))
    end
end
-- Internal world resolution and the live quality state, recorded every frame by the render script.
function M.scene(width,height,q,auto)
    M.render_width,M.render_height=width,height
    M.quality,M.auto=q,auto
end
function M.poll_status()
    if not M.status_file or M.status_file=="" then return end
    local file=io.open(M.status_file,"r")
    if file then
        local status=file:read("*l");file:close()
        if status=="software" then
            M.hardware="software"
            if not M.warned then print("RIFF_GRAPHICS_WARNING software renderer confirmed by native device log");M.warned=true end
        end
    end
end
M.feature_names=feature_names
return M
