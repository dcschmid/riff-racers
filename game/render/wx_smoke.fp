#version 140
// Tyre smoke: a soft, slightly lumpy puff, light grey when it is young and greyer as it ages. Premultiplied alpha, bloom mask untouched.
in mediump vec2 var_uv;
in mediump vec2 var_a;
in mediump float var_d;
uniform fs_uniforms {
    mediump vec4 wx_smoke_tint;   // rgb colour of young smoke, w gain
    mediump vec4 wx_dust_tint;    // rgb colour of young dust, w gain
};
out vec4 out_fragColor;
in highp vec3 atm_world;
#include "/game/render/atmosphere.glsl"
void main() {
    vec2 q = var_uv * 2.0 - 1.0;
    float r = length(q);
    float puff = exp(-r * r * 2.5) * (1.0 - smoothstep(.55, 1.0, r));
    puff *= .86 + .14 * sin(q.x * 3.1 + var_a.y * 5.0) * sin(q.y * 2.7 - var_a.y * 4.0);
    vec3 young = mix(wx_smoke_tint.rgb, wx_dust_tint.rgb, var_d);
    vec3 col = mix(young, young * .68, var_a.y);
    float a = puff * var_a.x * mix(wx_smoke_tint.w, wx_dust_tint.w, var_d);
    if (!(a>.001)) discard;
    out_fragColor = vec4(mix(col,atm_color.rgb,atm_amount(atm_world)*.65) * a, a);
}
