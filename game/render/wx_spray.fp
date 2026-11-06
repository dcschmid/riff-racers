#version 140
// Spray, mist, powder, slush and chunks. Water is a cool white, snow a soft blue-white, slush a heavy grey; the shapes differ too: water mist is a fine airy puff,
// powder a fuller, lumpier one, and a droplet is a short streak where a chunk of snow is a round blob. Premultiplied alpha, bloom mask untouched.
in mediump vec2 var_uv;
in mediump vec4 var_a;
in mediump float var_slush;
uniform fs_uniforms {
    mediump vec4 wx_tint;         // rgb colour of water spray, w gain
    mediump vec4 wx_tint_snow;    // rgb colour of snow powder
};
out vec4 out_fragColor;
in highp vec3 atm_world;
#include "/game/render/atmosphere.glsl"
void main() {
    vec2 q = var_uv * 2.0 - 1.0;
    float r = length(q);
    float snow = var_a.z;
    float mist = exp(-r * r * mix(3.2, 2.4, snow)) * (1.0 - smoothstep(.62, 1.0, r));
    mist *= mix(1.0, .84 + .16 * sin(q.x * 3.3 + var_a.w * 5.0) * sin(q.y * 2.9 - var_a.w * 4.0), snow);        // a lumpy puff, no spokes
    float streak = (1.0 - smoothstep(.30, 1.0, abs(q.x))) * (1.0 - smoothstep(.40, 1.0, abs(q.y)));
    float chunk = 1.0 - smoothstep(.55, 1.0, r);
    float drop = mix(streak, chunk, snow);
    float shape = mix(mist, drop, var_a.y);
    vec3 col = mix(wx_tint.rgb, wx_tint_snow.rgb, snow);
    col = mix(col, vec3(.42, .44, .48), var_slush * .92);                       // slush: dark grey, not white
    float a = shape * var_a.x * wx_tint.w * (1.0 + .45 * var_slush);
    if (!(a>.001)) discard;
    out_fragColor = vec4(mix(col,atm_color.rgb,atm_amount(atm_world)*.65) * a, a);
}
