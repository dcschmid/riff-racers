#version 140
// A rain streak: soft across, a sharp head and a long fading tail. Premultiplied alpha; the scene's alpha channel (the bloom mask) is not written.
in mediump vec2 var_uv;
in mediump float var_alpha;
uniform fs_uniforms {
    mediump vec4 wx_tint;    // rgb colour of the rain, w base opacity
};
out vec4 out_fragColor;
in highp vec3 atm_world;
#include "/game/render/atmosphere.glsl"
void main() {
    float across = 1.0 - abs(var_uv.x * 2.0 - 1.0);
    float body = smoothstep(.0, .75, across);
    float along = smoothstep(.0, .06, var_uv.y) * (1.0 - smoothstep(.15, 1.0, var_uv.y));
    float a = body * along * var_alpha * wx_tint.w;
    if (!(a>.001)) discard;
    out_fragColor = vec4(mix(wx_tint.rgb,atm_color.rgb,atm_amount(atm_world)*.65) * a, a);
}
