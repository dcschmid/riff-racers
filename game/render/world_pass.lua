local lighting=require "game.render.lighting"
local weather_fx=require "game.render.weather_fx"
local marks_pass=require "game.render.marks_pass"
local tyre_smoke=require "game.render.tyre_smoke"
local atmosphere=require "game.render.atmosphere"
local M={}
local sky_options={use_frustum=false};local world_options={use_frustum=true}
local function options(pass,buffer)          -- the draw options of a constant buffer, made once and kept with the view
    local kept=pass.options
    if not kept then kept={};pass.options=kept end
    local o=kept[buffer]
    if not o then o={constants=buffer};kept[buffer]=o end
    return o
end
function M.draw(self,pass)
    if not pass.camera then return end
    render.set_viewport(pass.x,pass.y,pass.width,pass.height)
    render.disable_state(graphics.STATE_DEPTH_TEST);render.disable_state(graphics.STATE_CULL_FACE)
    render.disable_state(graphics.STATE_BLEND);render.set_depth_mask(false)
    render.set_camera(pass.camera,sky_options)
    local view=camera.get_view(pass.camera);local constants=pass.constants
    local inverse=vmath.inv(view)
    constants.sky_inverse_view=inverse
    lighting.apply(pass,constants,inverse,pass.player_slot)
    local eye=constants.cam_world                    -- read once: every read of a constant makes a new vector
    atmosphere.apply(self.atmosphere,constants,eye)
    atmosphere.apply(self.atmosphere,self.fx_constants,eye)
    atmosphere.apply(self.atmosphere,self.fx_smoke_constants,eye)
    constants.toon_light=view*vmath.vector4(-0.4114766,0.8743878,0.2571729,0)
    constants.sky_inverse_projection=vmath.inv(camera.get_projection(pass.camera))
    render.draw(self.sky,pass.draw_options)
    render.set_depth_mask(true);render.enable_state(graphics.STATE_DEPTH_TEST)
    render.set_depth_func(graphics.COMPARE_FUNC_LEQUAL);render.enable_state(graphics.STATE_CULL_FACE)
    render.set_cull_face(graphics.FACE_TYPE_BACK);render.disable_state(graphics.STATE_BLEND)
    render.set_camera(pass.camera,world_options)
    local map=(not self.no_shadow) and self.shadow and self.shadow.maps[pass.player_slot or 1]
    if map then render.enable_texture("shadow_map",map,graphics.BUFFER_TYPE_DEPTH_BIT) end
    local marks=self.marks and marks_pass.map(self.marks,pass.player_slot or 1)
    if marks then render.enable_texture("marks_map",marks,graphics.BUFFER_TYPE_COLOR0_BIT) end
    render.draw(self.model,pass.draw_options)
    if marks then render.disable_texture("marks_map") end
    if map then render.disable_texture("shadow_map") end
    -- Particles (embers, smoke, sparks): after the opaque world, depth-tested, no depth writes; additive ones feed the bloom.
    render.set_depth_mask(false);render.disable_state(graphics.STATE_CULL_FACE);render.enable_state(graphics.STATE_BLEND)
    render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE)
    render.draw(self.fx_add,options(pass,self.fx_constants))
    render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE_MINUS_SRC_ALPHA)
    render.draw(self.fx_alpha,options(pass,self.fx_smoke_constants))
    -- Steam of a hazard's nozzles (steam.vp, Thunderforge's Steam Vents): soft quads that cover what is behind them, the bloom mask (alpha) untouched. Placed by its own object, so it is culled like any model.
    render.set_color_mask(true,true,true,false);render.draw(self.steam,options(pass,self.fx_smoke_constants));render.set_color_mask(true,true,true,true)
    -- Weather volumes (rain, snow): GPU quads placed around this view's camera, depth-tested, premultiplied alpha, the bloom mask (alpha) untouched.
    local buffers=pass.wx_buffers
    if not buffers then buffers=weather_fx.buffers();pass.wx_buffers=buffers end
    local bridge=require "game.core.session"
    local session=bridge.presentation or bridge.current
    local focus=session and session.karts and session.karts[session.devcap_target or pass.player_slot or 1]
    local rain,snow,sprayed,splashed=weather_fx.apply(self.weather_fx,buffers,constants,focus,session)
    for _,buffer in pairs(buffers) do atmosphere.apply(self.atmosphere,buffer,eye) end
    -- Tyre smoke of locked wheels (dry road): its own field and buffer, drawn after the wheel spray.
    buffers.smoke=buffers.smoke or render.constant_buffer()
    atmosphere.apply(self.atmosphere,buffers.smoke,eye)
    local smoked=tyre_smoke.apply(self.tyre_smoke,buffers.smoke,eye,focus,session)
    if rain or snow or sprayed or splashed or smoked then
        render.set_camera(pass.camera,sky_options)        -- no frustum culling: the meshes are positioned by their vertex programs, their boxes sit at the origin
        render.set_color_mask(true,true,true,false)
        render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE_MINUS_SRC_ALPHA)
        if sprayed then render.draw(self.wx_spray,options(pass,buffers.spray)) end
        if splashed then render.draw(self.wx_burst,options(pass,buffers.burst)) end
        if smoked then render.draw(self.wx_smoke,options(pass,buffers.smoke)) end
        if rain then render.draw(self.wx_rain,options(pass,buffers.rain)) end
        if snow then render.draw(self.wx_snow,options(pass,buffers.snow)) end
        render.set_color_mask(true,true,true,true)
    end
    render.disable_state(graphics.STATE_BLEND);render.set_depth_mask(true);render.enable_state(graphics.STATE_CULL_FACE)
    render.draw_debug3d()
end
return M
