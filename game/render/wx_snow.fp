#version 140
// A snowflake: a soft round body with a faint six-armed crystal in the nearest, largest flakes. Premultiplied alpha, scene alpha untouched.
in mediump vec2 var_uv;
in mediump float var_alpha;
in mediump float var_depth;
uniform fs_uniforms {
    mediump vec4 wx_tint;    // rgb colour of the snow, w base opacity
};
out vec4 out_fragColor;
in highp vec3 atm_world;
#include "/game/render/atmosphere.glsl"
void main() {
    vec2 q = var_uv * 2.0 - 1.0;
    float r = length(q);
    float disc = 1.0 - smoothstep(.45, 1.0, r);
    float angle = atan(q.y, q.x);
    float arms = pow(abs(cos(angle * 3.0)), 6.0);
    float crystal = (1.0 - smoothstep(.0, .95, r)) * arms * (1.0 - smoothstep(.2, .6, var_depth));
    float a = clamp(disc * .75 + crystal * .55, 0.0, 1.0) * var_alpha * wx_tint.w;
    if (!(a>.001)) discard;
    out_fragColor = vec4(mix(wx_tint.rgb,atm_color.rgb,atm_amount(atm_world)*.65) * a, a);
}
