#version 140
// Bloom source: emissive surfaces only (alpha carries the emissive mask written by the world shaders),
// plus any HDR excess above 1.0. Karis-weighted 4 tap downsample into the bloom target.
in mediump vec2 screen_uv;
uniform sampler2D scene_texture;
uniform bright_uniforms {
    highp vec4 region;        // xy: valid uv extent of the source, zw: source texel size
    mediump vec4 bloom_params; // x threshold, y knee, z source gain, w tap offset in source texels
};
out highp vec4 out_fragColor;
highp vec3 source(highp vec2 px) {
    highp vec2 uv = clamp(screen_uv * region.xy + px * region.zw, region.zw * .5, region.xy - region.zw * .5);
    highp vec4 c = texture(scene_texture, uv);
    // Additive FX can accumulate an HDR mask above one. It remains a mask,
    // and negative/non-finite radiance must never enter the Karis weights.
    if (any(isnan(c)) || any(isinf(c))) return vec3(0.0);
    c.rgb = max(c.rgb, vec3(0.0));
    highp float peak = max(c.r, max(c.g, c.b));
    if (peak > 64.0) c.rgb *= 64.0 / peak;
    return c.rgb * clamp(c.a, 0.0, 1.0) * bloom_params.z + max(c.rgb - vec3(1.0), vec3(0.0));
}
void main() {
    highp vec2 o = vec2(bloom_params.w);
    highp vec3 a = source(vec2(-o.x, -o.y)); highp vec3 b = source(vec2(o.x, -o.y));
    highp vec3 c = source(vec2(-o.x, o.y));  highp vec3 d = source(vec2(o.x, o.y));
    highp float wa = 1.0 / (1.0 + dot(a, vec3(.3333))); highp float wb = 1.0 / (1.0 + dot(b, vec3(.3333)));
    highp float wc = 1.0 / (1.0 + dot(c, vec3(.3333))); highp float wd = 1.0 / (1.0 + dot(d, vec3(.3333)));
    highp vec3 color = (a * wa + b * wb + c * wc + d * wd) / max(wa + wb + wc + wd, 1e-20);
    highp float luma = dot(color, vec3(.2126, .7152, .0722));
    highp float soft = clamp(luma - bloom_params.x + bloom_params.y, 0.0, 2.0 * bloom_params.y);
    soft = soft * soft / (4.0 * bloom_params.y + .0001);
    highp float keep = max(soft, luma - bloom_params.x) / max(luma, .0001);
    out_fragColor = vec4(color * keep, 1.0);
}
