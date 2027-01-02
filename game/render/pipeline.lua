-- Rendering 2.0 frame pipeline: world -> scene render target -> bloom chain -> final composite -> HUD.
-- The scene target is allocated once per window size (and float format); dynamic resolution only changes the
-- viewport inside it, so a quality or scale change never reallocates anything. The HUD is drawn afterwards
-- by the render script straight to the window at native resolution.
local diagnostics=require "game.render.diagnostics"
local send=require("game.render.constants").send
local M={}
-- bloom level -> resolution of the bloom chain, blur passes and blur spread
local BLOOM={{scale=1/8,passes=1,spread=1.0},{scale=1/4,passes=1,spread=1.0},{scale=1/4,passes=2,spread=1.35},{scale=1/2,passes=2,spread=1.9}}
local function target(name,width,height,format,depth,samples)
    local color={format=format,width=width,height=height,min_filter=graphics.TEXTURE_FILTER_LINEAR,mag_filter=graphics.TEXTURE_FILTER_LINEAR,
        u_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE,v_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE}
    local params={[graphics.BUFFER_TYPE_COLOR0_BIT]=color}
    if samples and samples>1 then params.sample_count=samples end
    if depth then params[graphics.BUFFER_TYPE_DEPTH_BIT]={format=graphics.TEXTURE_FORMAT_DEPTH,width=width,height=height,flags=depth=="readable" and render.TEXTURE_BIT or nil} end
    local ok,handle=pcall(render.render_target,params)       -- Defold 1.13.2 signature
    if not ok then ok,handle=pcall(render.render_target,name,params) end -- older (name, params) form
    return ok and handle or nil
end
-- A target that the next pass reads at once. On Vulkan Defold 1.14.2 makes that pass wait only when the target has a readable depth buffer
-- (CreateRenderPass in graphics_vulkan_device.cpp). Without it the blur reads tiles that are still being written: every glow flickers on NVIDIA.
-- Nothing ever uses this depth. To be removed when Defold orders targets without depth as well.
local function chain_target(name,width,height,format)
    local vulkan=(diagnostics.info or {}).family=="vulkan"
    return vulkan and target(name,width,height,format,"readable") or target(name,width,height,format,false)
end
local function release(pipe)
    for _,key in ipairs({"scene","bloom_a","bloom_b"}) do
        if pipe[key] then render.delete_render_target(pipe[key]);pipe[key]=nil end
    end
    pipe.width,pipe.height,pipe.hdr,pipe.bloom_level,pipe.samples=nil,nil,nil,nil,nil
end
function M.new()
    return {enabled=true,constants={final=render.constant_buffer(),bright=render.constant_buffer(),blur=render.constant_buffer()},sent={final={},bright={},blur={}},
        scene_width=0,scene_height=0,active=false}
end
function M.release(pipe) release(pipe) end
-- Which float format the scene target may use (RGBA8 when the driver lacks 16-bit float targets).
local function scene_format(q)
    if q.hdr and graphics.TEXTURE_FORMAT_RGBA16F then return graphics.TEXTURE_FORMAT_RGBA16F,true end
    return graphics.TEXTURE_FORMAT_RGBA,false
end
local function bloom_size(width,height,level)
    local b=BLOOM[level]
    return math.max(8,math.ceil(width*b.scale)),math.max(8,math.ceil(height*b.scale))
end
-- Decide the path for this frame and make sure the targets exist. Returns scene width/height and whether
-- the target path is active (false = legacy direct rendering to the window with backbuffer MSAA).
function M.prepare(pipe,width,height,q)
    local scale=math.max(.3,math.min(1,q.render_scale))
    local needed=pipe.enabled and not pipe.failed
    if not needed then
        if pipe.scene then release(pipe) end
        pipe.active=false;pipe.hdr_active=false;pipe.bloom_active=0
        return width,height,false
    end
    local format,hdr=scene_format(q)
    local level=q.bloom>0 and math.min(4,q.bloom) or 0
    local samples=q.msaa or 1
    if not pipe.scene or pipe.width~=width or pipe.height~=height or pipe.hdr~=hdr or pipe.samples~=samples then
        if pipe.scene then release(pipe) end
        if not diagnostics.target_fits(width,height) then
            print("RIFF_GRAPHICS_WARNING scene target exceeds adapter limits; using direct world rendering")
            pipe.failed=true;pipe.active=false;return width,height,false
        end
        pipe.scene=target("riff_scene",width,height,format,true,samples)
        if not pipe.scene and samples>1 then pipe.scene=target("riff_scene",width,height,format,true,1) end
        if not pipe.scene then
            print("RIFF_GRAPHICS_WARNING scene render target unavailable; using direct world rendering")
            pipe.failed=true;pipe.active=false;return width,height,false
        end
        pipe.width,pipe.height,pipe.hdr,pipe.samples=width,height,hdr,samples        -- `samples` as asked for: a driver that only gave a plain target is not asked again every frame
        pipe.bloom_level=nil
    end
    if level>0 and pipe.bloom_level~=level then
        for _,key in ipairs({"bloom_a","bloom_b"}) do if pipe[key] then render.delete_render_target(pipe[key]);pipe[key]=nil end end
        local bw,bh=bloom_size(width,height,level)
        pipe.bloom_a=chain_target("riff_bloom_a",bw,bh,format);pipe.bloom_b=chain_target("riff_bloom_b",bw,bh,format)
        pipe.bloom_w,pipe.bloom_h,pipe.bloom_level=bw,bh,level
        if not (pipe.bloom_a and pipe.bloom_b) then
            print("RIFF_GRAPHICS_WARNING bloom targets unavailable; no bloom until the window or the quality changes")
            for _,key in ipairs({"bloom_a","bloom_b"}) do if pipe[key] then render.delete_render_target(pipe[key]);pipe[key]=nil end end
        end
    end
    if not pipe.bloom_a then level=0 end
    pipe.active,pipe.hdr_active,pipe.bloom_active=true,hdr,level
    pipe.scene_width=math.max(1,math.floor(width*scale+.5));pipe.scene_height=math.max(2,math.floor(height*scale+.5))
    return pipe.scene_width,pipe.scene_height,true
end
function M.begin_scene(pipe) render.set_render_target(pipe.scene) end
local function draw(self,material,constants,textures)
    render.enable_material(material)
    for name,rt in pairs(textures) do render.enable_texture(name,rt,graphics.BUFFER_TYPE_COLOR0_BIT) end
    render.draw(self.post,{constants=constants})
    for name in pairs(textures) do render.disable_texture(name) end
    render.disable_material()
end
local function pass_state()
    render.disable_state(graphics.STATE_DEPTH_TEST);render.disable_state(graphics.STATE_CULL_FACE)
    render.disable_state(graphics.STATE_BLEND);render.set_depth_mask(false)
end
-- Bloom chain (bright pass at reduced resolution, separable blur) then the final composite to the window.
function M.finish(self,width,height,q,look)
    local pipe=self.pipe;local c,sent=pipe.constants,pipe.sent
    local sw,sh=pipe.scene_width,pipe.scene_height
    local rx,ry,rz,rw=sw/pipe.width,sh/pipe.height,1/pipe.width,1/pipe.height      -- the part of the scene target that is used, and the size of one of its pixels
    local bx,by,bz,bw4,intensity=1,1,.01,.01,0                                       -- the same of the bloom target
    pass_state()
    local level=pipe.bloom_active
    if level>0 then
        local b=BLOOM[level]
        local bw,bh=math.max(1,math.ceil(sw*b.scale)),math.max(1,math.ceil(sh*b.scale))
        local ex,ey=bw/pipe.bloom_w,bh/pipe.bloom_h
        render.set_render_target(pipe.bloom_a);render.set_viewport(0,0,bw,bh)
        send(c.bright,sent.bright,"region",rx,ry,rz,rw)
        send(c.bright,sent.bright,"bloom_params",look.bloom_threshold,look.bloom_knee,look.bloom_gain,math.max(.5,.25/b.scale))
        draw(self,"post_bright",c.bright,{scene_texture=pipe.scene})
        send(c.blur,sent.blur,"region",ex,ey,1/pipe.bloom_w,1/pipe.bloom_h)
        if not pipe.across or pipe.spread~=b.spread then pipe.across,pipe.down,pipe.spread=vmath.vector4(1,0,b.spread,0),vmath.vector4(0,1,b.spread,0),b.spread end
        for _=1,b.passes do
            render.set_render_target(pipe.bloom_b);render.set_viewport(0,0,bw,bh)
            c.blur.blur=pipe.across
            draw(self,"post_blur",c.blur,{scene_texture=pipe.bloom_a})
            render.set_render_target(pipe.bloom_a);render.set_viewport(0,0,bw,bh)
            c.blur.blur=pipe.down
            draw(self,"post_blur",c.blur,{scene_texture=pipe.bloom_b})
        end
        bx,by,bz,bw4=ex,ey,1/pipe.bloom_w,1/pipe.bloom_h
        intensity=look.bloom_intensity*(self.reduced_brightness and .3 or 1)
    end
    render.set_render_target(render.RENDER_TARGET_DEFAULT)
    render.set_viewport(0,0,width,height)
    local f,known=c.final,sent.final
    send(f,known,"region",rx,ry,rz,rw);send(f,known,"bloom_region",bx,by,bz,bw4)
    send(f,known,"tone",look.exposure,look.saturation,look.contrast,look.shoulder)
    send(f,known,"effects",intensity,q.aa,(sw<pipe.width or sh<pipe.height) and q.sharpen or 0,look.vignette)
    f.shadow_tint=look.shadow_tint;f.highlight_tint=look.highlight_tint
    f.bloom_tint=look.bloom_tint
    send(f,known,"misc",look.dither,pipe.hdr_active and look.hdr_white or 0,0,0)
    -- A sampler is always bound (the scene itself when bloom is off): unbound descriptors are invalid on some backends.
    draw(self,"post_final",f,{scene_texture=pipe.scene,bloom_texture=level>0 and pipe.bloom_a or pipe.scene})
end
return M
