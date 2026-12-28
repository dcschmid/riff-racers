#version 140
// Blown snow (spindrift.vp): a streak with a sharp head and a long thin tail, or a torn cloud. Premultiplied alpha; the pass leaves the bloom mask alone, so the snow never glows.
in mediump vec2 var_uv;
in mediump vec4 var_a;
in highp vec3 atm_world;
uniform fs_uniforms {
    mediump vec4 steam_tint;     // rgb colour of the snow, w opacity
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
    float u = var_uv.x * .5 + .5, v = abs(var_uv.y);               // u: 0 at the tail, 1 at the head
    float a;
    if (var_a.w > .5) {
        float r = length(var_uv);
        float n = noise(vec2(var_uv.x * 2.2 - var_a.y * 3.0, var_uv.y * 1.6) + var_a.z * 37.0) * .65 + noise(vec2(var_uv.x * 5.0, var_uv.y * 3.4) + var_a.z * 19.0) * .35;
        a = max(0.0, 1.0 - r * r) * smoothstep(.25 + var_a.y * .2, .8, n);
    } else {
        a = max(0.0, 1.0 - v * v) * smoothstep(0.0, .75, u) * (1.0 - smoothstep(.88, 1.0, u));
    }
    a *= var_a.x * steam_tint.w;
    if (!(a > .003)) discard;
    out_fragColor = vec4(mix(steam_tint.rgb, atm_color.rgb, atm_amount(atm_world) * .65) * a, a);
}
