-- The road-marks map: for every world view a square map (one RGBA channel per kind of mark) of the road around the followed kart, redrawn each
-- frame from the ribbon ring (weather_marks.lua). The world shader reads it at the world position of every road fragment, so a mark darkens,
-- dries or opens the surface it lies on before any lighting happens. Drawn before the scene target starts (like the shadow map), snapped to
-- whole texels so the marks do not swim while the kart moves.
local quality=require "game.render.quality"
local M={SIZE=1024,HALF=36,DUMMY=16}
local function create(size)
    local color={format=graphics.TEXTURE_FORMAT_RGBA,width=size,height=size,min_filter=graphics.TEXTURE_FILTER_LINEAR,mag_filter=graphics.TEXTURE_FILTER_LINEAR,
        u_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE,v_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE}
    local ok,handle=pcall(render.render_target,{[graphics.BUFFER_TYPE_COLOR0_BIT]=color})
    return ok and handle or nil
end
function M.new()
    return {maps={},size=0,dummy=nil,failed=false,a={},buffers={},cam=vmath.vector4(0,0,0,0),fade=vmath.vector4(1,0,0,0),clear=vmath.vector4(0,0,0,0)}
end
local function dummy(state)
    if state.failed then return false end
    if not state.dummy then
        state.dummy=create(M.DUMMY)
        if not state.dummy then state.failed=true;return false end
        render.set_render_target(state.dummy)
        render.clear({[graphics.BUFFER_TYPE_COLOR0_BIT]=state.clear})
        render.set_render_target(render.RENDER_TARGET_DEFAULT)
    end
    return true
end
local function ensure(state,count)
    if state.failed then return false end
    local size=quality.current().marks_size or M.SIZE
    if #state.maps>=count and state.size==size then return true end
    for i,rt in pairs(state.maps) do render.delete_render_target(rt);state.maps[i]=nil end
    for i=1,count do
        state.maps[i]=create(size)
        if not state.maps[i] then
            print("RIFF_GRAPHICS_WARNING marks map unavailable; tyre marks disabled")
            state.failed=true
            return false
        end
    end
    state.size=size
    return true
end
-- Draw the map of every active view. `time` is the weather clock. Publishes wx_marks_a (x, z, half size, on) in each view's constants.
function M.draw(self,session,split,time)
    local state=self.marks
    local count=split and 2 or 1
    local w=session and session.weather
    local active=w and w.enabled and session.karts~=nil and not state.failed
    if not dummy(state) then return false end
    if active and not ensure(state,count) then active=false end
    local drawn=false
    for i=1,count do
        local pass=self.views[i]
        local a=state.a[i]
        if not a then a=vmath.vector4(0,0,1,0);state.a[i]=a end
        a.w=0
        local buf=state.buffers[i]
        if not buf then buf=render.constant_buffer();state.buffers[i]=buf end
        local kart=active and session.karts[pass.player_slot or 1]
        if kart and pass.camera then
            local texel=2*M.HALF/state.size
            local cx,cz=math.floor(kart.x/texel+.5)*texel,math.floor(kart.z/texel+.5)*texel
            a.x,a.y,a.z,a.w=cx,cz,M.HALF,1
            state.cam.w=time
            state.fade.x=1-.55*(w.snow_intensity or 0)
            local marks=vmath.vector4(cx,cz,M.HALF,kart.y-.28)
            buf.wx_marks_a=marks;buf.wx_cam=state.cam;buf.wx_marks_b=state.fade
            render.set_render_target(state.maps[i])
            render.set_viewport(0,0,state.size,state.size)
            render.set_depth_mask(false)
            render.disable_state(graphics.STATE_DEPTH_TEST);render.disable_state(graphics.STATE_CULL_FACE)
            render.clear({[graphics.BUFFER_TYPE_COLOR0_BIT]=state.clear})
            render.enable_state(graphics.STATE_BLEND)
            render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE)
            render.draw(self.wx_marks,{constants=buf})
            render.disable_state(graphics.STATE_BLEND)
            drawn=true
        end
        pass.constants.wx_marks_a=a
    end
    if drawn then render.set_render_target(render.RENDER_TARGET_DEFAULT) end
    return drawn
end
-- The map a view's road shader samples (a transparent dummy when the marks are off, so the sampler stays valid).
function M.map(state,slot)
    if state.failed or not state.dummy then return nil end
    local a=state.a[slot]
    return a and a.w>.5 and state.maps[slot] or state.dummy
end
return M
