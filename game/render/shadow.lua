-- Sun shadow map: one orthographic depth pass per world view, following the camera focus.
-- Casters are the materials tagged "shadow" (the static circuit, scenery and animated life entries);
-- karts and drivers keep the analytic contact shadows. Receivers sample the map in stylized_r2.glsl.
-- The light frustum is snapped to whole texels so shadows do not shimmer while the camera moves.
local bridge=require "game.core.session"
local M={}
-- How many frames longer the static map may wait for a frame without a simulation step. Above 60 fps only some frames carry a step (the slow ones); redrawing the casters nearly doubles the draw calls of a
-- frame, so it goes into a light one. Where every frame carries a step (60 fps and below) nothing waits.
M.WAIT=2
-- True when the map is to be redrawn in this frame. `rate`: every N frames at the earliest. `stepped`: this frame carried a step.
function M.due(state,rate,stepped)
    state.age=(state.age or rate)+1
    state.light=stepped and math.max(0,(state.light or 0)-1) or 8        -- a frame without a step was seen among the last eight: it pays to wait for the next one
    if state.age<rate then return false end
    if rate>1 and stepped and state.light>0 and state.age<rate+M.WAIT then return false end
    state.age=0
    return true
end
-- A depth-only target crashes the Vulkan driver (RADV, Defold 1.13.2): always attach a colour buffer. It is marked
-- transient in the shadow pass so no bandwidth is spent storing it.
local function create(size)
    local depth={format=graphics.TEXTURE_FORMAT_DEPTH,width=size,height=size,flags=render.TEXTURE_BIT,
        min_filter=graphics.TEXTURE_FILTER_NEAREST,mag_filter=graphics.TEXTURE_FILTER_NEAREST,
        u_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE,v_wrap=graphics.TEXTURE_WRAP_CLAMP_TO_EDGE}
    local color={format=graphics.TEXTURE_FORMAT_RGBA,width=size,height=size,
        min_filter=graphics.TEXTURE_FILTER_NEAREST,mag_filter=graphics.TEXTURE_FILTER_NEAREST}
    local ok,handle=pcall(render.render_target,{[graphics.BUFFER_TYPE_COLOR0_BIT]=color,[graphics.BUFFER_TYPE_DEPTH_BIT]=depth})
    return ok and handle or nil
end
function M.new() return {maps={},size=0,failed=false,matrix={},params={}} end
function M.release(state)
    for i,rt in pairs(state.maps) do render.delete_render_target(rt);state.maps[i]=nil end
    state.size=0;state.rendered=nil        -- a new map is empty: it has to be drawn before it is read, whatever `due` says
end
-- Make sure `count` maps of `size` texels exist (a 16 texel dummy when shadows are off, so the sampler stays valid).
function M.ensure(state,count,size)
    if state.failed then return false end
    if state.size==size and #state.maps>=count then return true end
    M.release(state)
    for i=1,count do
        state.maps[i]=create(size)
        if not state.maps[i] then
            print("RIFF_GRAPHICS_WARNING shadow map unavailable; sun shadows disabled")
            M.release(state);state.failed=true;return false
        end
    end
    state.size=size
    return true
end
local function normalize(x,y,z) local l=math.sqrt(x*x+y*y+z*z);return x/l,y/l,z/l end
-- Light view/projection covering a square of half-size `half` metres around the camera focus.
function M.light(camera_view,key,half,size)
    local inv=vmath.inv(camera_view)
    local px,pz=inv.m03,inv.m23
    local fx,fz=-inv.m02,-inv.m22
    local fl=math.sqrt(fx*fx+fz*fz);if fl<1e-4 then fx,fz,fl=0,-1,1 end
    local cx,cz=px+fx/fl*half*.42,pz+fz/fl*half*.42
    local dx,dy,dz=normalize(key[1],key[2],key[3])
    -- light basis: right = up x dir, up2 = dir x right
    local rx,ry,rz=normalize(dz,0,-dx)
    local ux,uy,uz=dy*rz-dz*ry,dz*rx-dx*rz,dx*ry-dy*rx
    local texel=2*half/size
    local cy=0
    local u=cx*rx+cy*ry+cz*rz
    local v=cx*ux+cy*uy+cz*uz
    local su,sv=math.floor(u/texel+.5)*texel,math.floor(v/texel+.5)*texel
    cx,cy,cz=cx+rx*(su-u)+ux*(sv-v),cy+ry*(su-u)+uy*(sv-v),cz+rz*(su-u)+uz*(sv-v)
    local range=half+70
    local eye=vmath.vector3(cx+dx*range,cy+dy*range,cz+dz*range)
    local view=vmath.matrix4_look_at(eye,vmath.vector3(cx,cy,cz),vmath.vector3(0,1,0))
    local proj=vmath.matrix4_orthographic(-half,half,-half,half,1,range*2)
    return view,proj,texel,range
end
-- Render the shadow map of every active view and publish its matrix/parameters in the view constants.
-- The key light comes from the world lighting config. Returns true when sun shadows are active this frame.
function M.draw(self,q,session,split)
    local state=self.shadow
    local count=split and 2 or 1
    local active=q.shadow==2 and session~=nil and not state.failed
    local size=active and q.shadow_size or 16
    if not M.ensure(state,count,size) then active=false end
    local env=session and session.world.environment.lighting
    local mode=0
    if active and env and env.key_dir then
        mode=q.shadow_taps or (q.shadow_size>=2048 and q.shadow_distance>=70 and 3 or 2)
        -- The casters are static: the map keeps its own matrix, so it may be refreshed every few frames.
        local stepped=state.steps~=bridge.steps;state.steps=bridge.steps
        local due=M.due(state,q.shadow_rate or 1,stepped)
        if state.rendered==size and not due then return true end
        state.rendered=size
        render.disable_state(graphics.STATE_BLEND);render.disable_state(graphics.STATE_CULL_FACE)
        render.enable_state(graphics.STATE_DEPTH_TEST);render.set_depth_mask(true)
        render.set_depth_func(graphics.COMPARE_FUNC_LESS)
        for i=1,count do
            local pass=self.views[i]
            if pass.camera then
                local view,proj,texel,range=M.light(camera.get_view(pass.camera),env.key_dir,q.shadow_distance,size)
                local c=pass.constants
                c.shadow_vp=proj*view
                c.shadow_params=vmath.vector4(mode,.18/(range*2),texel,1)
                render.set_render_target(state.maps[i],{transient={graphics.BUFFER_TYPE_COLOR0_BIT}})
                render.set_viewport(0,0,size,size)
                render.clear({[graphics.BUFFER_TYPE_DEPTH_BIT]=1})
                render.set_view(view);render.set_projection(proj)
                render.enable_material("shadow_caster")
                render.draw(self.shadow_pred,{frustum=proj*view})
                render.disable_material()
            end
        end
        render.set_render_target(render.RENDER_TARGET_DEFAULT)
    else
        for i=1,count do
            local c=self.views[i].constants
            c.shadow_params=vmath.vector4(0,.002,.05,1)
        end
    end
    return mode>0
end
return M
