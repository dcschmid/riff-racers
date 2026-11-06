#version 140
// Particles write into the HDR scene target: rgb is boosted by the emissive gain (so embers and sparks exceed 1.0
// and feed the bloom) and alpha carries the bloom mask, accumulated by the additive blend.
in mediump vec2 var_texcoord0;
in lowp vec4 var_color;
uniform sampler2D texture_sampler;
uniform fs_uniforms {
    mediump vec4 fx_gain; // x colour gain, y bloom mask strength
    mediump vec4 tint;    // per emitter (particlefx.set_constant): rgb colour, a strength; 1,1,1,1 leaves a particle untouched (weather fades rain, snow and spray with it)
};
out vec4 out_fragColor;
in highp vec3 atm_world;
#include "/game/render/atmosphere.glsl"
void main() {
    vec4 c = texture(texture_sampler, var_texcoord0.xy) * var_color * tint;
    if (!(c.a>.001)) discard;
    out_fragColor = vec4(c.rgb * fx_gain.x * (1.0-atm_amount(atm_world)*.8), c.a * fx_gain.y);
}
