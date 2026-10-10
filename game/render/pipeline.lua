-- Rendering 2.0 frame pipeline: world -> scene render target -> bloom chain -> final composite -> HUD.
-- The scene target is allocated once per window size (and float format); dynamic resolution only changes the
-- viewport inside it, so a quality or scale change never reallocates anything. The HUD is drawn afterwards
-- by the render script straight to the window at native resolution.
local diagnostics=require "game.render.diagnostics"
local M={}
-- bloom level -> resolution of the bloom chain, blur passes and blur spread
local BLOOM={{scale=1/8,passes=1,spread=1.0},{scale=1/4,passes=1,spread=1.0},{scale=1/4,passes=2,spread=1.35},{scale=1/2,passes=2,spread=1.9}}
local function target(name,width,height,format,depth,samples)
    local color={format=format,width=width,height=height,min_filter=graphics.TEXTURE_FILTER_LINEAR,mag_filter=graphics.TEXTURE_FILTER_LINEAR,
        u_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE,v_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE}
    local params={[graphics.BUFFER_TYPE_COLOR0_BIT]=color}
    if samples and samples>1 then params.sample_count=samples end
    if depth then params[graphics.BUFFER_TYPE_DEPTH_BIT]={format=graphics.TEXTURE_FORMAT_DEPTH,width=width,height=height} end
    local ok,handle=pcall(render.render_target,params)       -- Defold 1.13.2 signature
    if not ok then ok,handle=pcall(render.render_target,name,params) end -- older (name, params) form
    return ok and handle or nil
end
local function release(pipe)
    for _,key in ipairs({"scene","bloom_a","bloom_b"}) do
        if pipe[key] then render.delete_render_target(pipe[key]);pipe[key]=nil end
    end
    pipe.width,pipe.height,pipe.hdr,pipe.bloom_level,pipe.samples=nil,nil,nil,nil,nil
end
function M.new()
    return {enabled=true,constants={final=render.constant_buffer(),bright=render.constant_buffer(),blur=render.constant_buffer()},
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
        if not pipe.scene and samples>1 then pipe.scene=target("riff_scene",width,height,format,true,1);samples=1 end
        if not pipe.scene then
            print("RIFF_GRAPHICS_WARNING scene render target unavailable; using direct world rendering")
            pipe.failed=true;pipe.active=false;return width,height,false
        end
        pipe.width,pipe.height,pipe.hdr,pipe.samples=width,height,hdr,samples
        pipe.bloom_level=nil
    end
    if level>0 and pipe.bloom_level~=level then
        for _,key in ipairs({"bloom_a","bloom_b"}) do if pipe[key] then render.delete_render_target(pipe[key]);pipe[key]=nil end end
        local bw,bh=bloom_size(width,height,level)
        pipe.bloom_a=target("riff_bloom_a",bw,bh,format,false);pipe.bloom_b=target("riff_bloom_b",bw,bh,format,false)
        pipe.bloom_w,pipe.bloom_h,pipe.bloom_level=bw,bh,level
        if not (pipe.bloom_a and pipe.bloom_b) then pipe.bloom_level=nil;level=0 end
    end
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
    local pipe=self.pipe;local c=pipe.constants
    local sw,sh=pipe.scene_width,pipe.scene_height
    local scene_region=vmath.vector4(sw/pipe.width,sh/pipe.height,1/pipe.width,1/pipe.height)
    local bloom_region,intensity=vmath.vector4(1,1,.01,.01),0
    pass_state()
    local level=pipe.bloom_active
    if level>0 then
        local b=BLOOM[level]
        local bw,bh=math.max(1,math.ceil(sw*b.scale)),math.max(1,math.ceil(sh*b.scale))
        local ex,ey=bw/pipe.bloom_w,bh/pipe.bloom_h
        render.set_render_target(pipe.bloom_a);render.set_viewport(0,0,bw,bh)
        c.bright.region=scene_region
        c.bright.bloom_params=vmath.vector4(look.bloom_threshold,look.bloom_knee,look.bloom_gain,math.max(.5,.25/b.scale))
        draw(self,"post_bright",c.bright,{scene_texture=pipe.scene})
        local blur_region=vmath.vector4(ex,ey,1/pipe.bloom_w,1/pipe.bloom_h)
        c.blur.region=blur_region
        for _=1,b.passes do
            render.set_render_target(pipe.bloom_b);render.set_viewport(0,0,bw,bh)
            c.blur.blur=vmath.vector4(1,0,b.spread,0)
            draw(self,"post_blur",c.blur,{scene_texture=pipe.bloom_a})
            render.set_render_target(pipe.bloom_a);render.set_viewport(0,0,bw,bh)
            c.blur.blur=vmath.vector4(0,1,b.spread,0)
            draw(self,"post_blur",c.blur,{scene_texture=pipe.bloom_b})
        end
        bloom_region=vmath.vector4(ex,ey,1/pipe.bloom_w,1/pipe.bloom_h)
        intensity=look.bloom_intensity*(self.reduced_brightness and .3 or 1)
    end
    render.set_render_target(render.RENDER_TARGET_DEFAULT)
    render.set_viewport(0,0,width,height)
    local f=c.final
    f.region=scene_region;f.bloom_region=bloom_region
    f.tone=vmath.vector4(look.exposure,look.saturation,look.contrast,look.shoulder)
    f.effects=vmath.vector4(intensity,q.aa,(sw<pipe.width or sh<pipe.height) and q.sharpen or 0,look.vignette)
    f.shadow_tint=look.shadow_tint;f.highlight_tint=look.highlight_tint
    f.bloom_tint=look.bloom_tint
    f.misc=vmath.vector4(look.dither,pipe.hdr_active and look.hdr_white or 0,0,0)
    -- A sampler is always bound (the scene itself when bloom is off): unbound descriptors are invalid on some backends.
    draw(self,"post_final",f,{scene_texture=pipe.scene,bloom_texture=level>0 and pipe.bloom_a or pipe.scene})
end
return M
