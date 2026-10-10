#version 140
// Separable gaussian (5 bilinear fetches = 9 taps) inside the valid region of the bloom target.
in mediump vec2 screen_uv;
uniform sampler2D scene_texture;
uniform blur_uniforms {
    highp vec4 region;     // xy: valid uv extent, zw: texel size
    mediump vec4 blur;     // xy: direction (1,0)/(0,1), z: spread multiplier
};
out vec4 out_fragColor;
vec3 fetch(vec2 uv) {
    return texture(scene_texture, clamp(uv, region.zw * .5, region.xy - region.zw * .5)).rgb;
}
void main() {
    vec2 uv = screen_uv * region.xy;
    vec2 step = blur.xy * region.zw * blur.z;
    vec3 color = fetch(uv) * .2270270270;
    color += (fetch(uv + step * 1.3846153846) + fetch(uv - step * 1.3846153846)) * .3162162162;
    color += (fetch(uv + step * 3.2307692308) + fetch(uv - step * 3.2307692308)) * .0702702703;
    out_fragColor = vec4(color, 1.0);
}
