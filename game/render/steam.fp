#version 140
// Steam (steam.vp): a soft puff with torn edges. A slow noise eats into it from outside while it ages, so it does not fade as a disc but comes apart. Pale and cool, darker underneath, warm where the lamps of the
// field shine into it. Premultiplied alpha; the pass leaves the bloom mask alone, so the steam never glows.
in mediump vec2 var_uv;
in mediump vec4 var_a;
in mediump vec2 var_h;
in highp vec3 atm_world;
uniform fs_uniforms {
    mediump vec4 steam_tint;     // rgb colour of the steam, w opacity
    mediump vec4 steam_glow;     // rgb colour of the lamps under it, w share
};
out vec4 out_fragColor;
#include "/game/render/atmosphere.glsl"
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 9137.7); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
void main() {
    float r = length(var_uv);
    if (r >= 1.0) discard;
    vec2 q = var_uv * 1.7 + var_a.z * 37.0 + vec2(0.0, var_a.y * .8);
    float n = noise(q) * .65 + noise(q * 2.3 + 11.0) * .35;
    float body = exp(-r * r * 2.2) * (1.0 - smoothstep(.6, 1.0, r));
    float torn = smoothstep(var_a.y * .62, var_a.y * .62 + .55, body * (.45 + 1.1 * n));
    float a = torn * body * 1.25 * var_a.x * steam_tint.w * smoothstep(.0, .45, var_h.x);          // no hard line where a puff meets the road
    if (!(a > .002)) discard;
    vec3 col = steam_tint.rgb * mix(.66, 1.04, clamp(.5 + .42 * var_a.w + .35 * (n - .5), 0.0, 1.0));
    col = mix(col, steam_glow.rgb, steam_glow.w * var_h.y * exp(-max(var_h.x, 0.0) * 1.7));
    out_fragColor = vec4(mix(col, atm_color.rgb, atm_amount(atm_world) * .65) * a, a);
}
