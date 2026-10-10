local lighting=require "game.render.lighting"
local M={}
local sky_options={use_frustum=false};local world_options={use_frustum=true}
function M.draw(self,pass)
    if not pass.camera then return end
    render.set_viewport(pass.x,pass.y,pass.width,pass.height)
    render.disable_state(graphics.STATE_DEPTH_TEST);render.disable_state(graphics.STATE_CULL_FACE)
    render.disable_state(graphics.STATE_BLEND);render.set_depth_mask(false)
    render.set_camera(pass.camera,sky_options)
    local view=camera.get_view(pass.camera);local constants=pass.constants
    constants.sky_inverse_view=vmath.inv(view)
    lighting.apply(pass,constants,constants.sky_inverse_view,pass.player_slot)
    constants.toon_light=view*vmath.vector4(-0.4114766,0.8743878,0.2571729,0)
    constants.sky_inverse_projection=vmath.inv(camera.get_projection(pass.camera))
    render.draw(self.sky,pass.draw_options)
    render.set_depth_mask(true);render.enable_state(graphics.STATE_DEPTH_TEST)
    render.set_depth_func(graphics.COMPARE_FUNC_LEQUAL);render.enable_state(graphics.STATE_CULL_FACE)
    render.set_cull_face(graphics.FACE_TYPE_BACK);render.disable_state(graphics.STATE_BLEND)
    render.set_camera(pass.camera,world_options)
    local map=(not self.no_shadow) and self.shadow and self.shadow.maps[pass.player_slot or 1]
    if map then render.enable_texture("shadow_map",map,graphics.BUFFER_TYPE_DEPTH_BIT) end
    render.draw(self.model,pass.draw_options)
    if map then render.disable_texture("shadow_map") end
    -- Particles (embers, smoke, sparks): after the opaque world, depth-tested, no depth writes; additive ones feed the bloom.
    render.set_depth_mask(false);render.disable_state(graphics.STATE_CULL_FACE);render.enable_state(graphics.STATE_BLEND)
    render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE)
    render.draw(self.fx_add,{constants=self.fx_constants})
    render.set_blend_func(graphics.BLEND_FACTOR_ONE,graphics.BLEND_FACTOR_ONE_MINUS_SRC_ALPHA)
    render.draw(self.fx_alpha,{constants=self.fx_smoke_constants})
    render.disable_state(graphics.STATE_BLEND);render.set_depth_mask(true);render.enable_state(graphics.STATE_CULL_FACE)
    render.draw_debug3d()
end
return M
