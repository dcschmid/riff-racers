#version 140
// The gust of the Cinder Drifts (cinders.vp): an ember with a bright head and a long tail, or a torn cloud of ash. Premultiplied alpha, the forms of spindrift.fp; the pass leaves the bloom mask alone, so the embers are bright colour and
// never bloom over the road.
in mediump vec2 var_uv;
in mediump vec4 var_a;
in highp vec3 atm_world;
uniform fs_uniforms {
    mediump vec4 steam_tint;     // rgb colour of the ash, w opacity
    mediump vec4 ember_tint;     // rgb colour of an ember's tail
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
    vec3 ember = mix(ember_tint.rgb, vec3(1.0, .86, .42), smoothstep(.62, .95, u) * (1.0 - v));
    vec3 ash = mix(steam_tint.rgb, ember_tint.rgb, .30 * (1.0 - var_a.y));                    // still lit by the embers where it leaves the barrier
    out_fragColor = vec4(mix(var_a.w > .5 ? ash : ember, atm_color.rgb, atm_amount(atm_world) * (var_a.w > .5 ? .65 : .4)) * a, a);
}
