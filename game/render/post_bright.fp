#version 140
// Bloom source: emissive surfaces only (alpha carries the emissive mask written by the world shaders),
// plus any HDR excess above 1.0. Karis-weighted 4 tap downsample into the bloom target.
in mediump vec2 screen_uv;
uniform sampler2D scene_texture;
uniform bright_uniforms {
    highp vec4 region;        // xy: valid uv extent of the source, zw: source texel size
    mediump vec4 bloom_params; // x threshold, y knee, z source gain, w tap offset in source texels
};
out vec4 out_fragColor;
vec3 source(vec2 px) {
    vec2 uv = clamp(screen_uv * region.xy + px * region.zw, region.zw * .5, region.xy - region.zw * .5);
    vec4 c = texture(scene_texture, uv);
    return c.rgb * c.a * bloom_params.z + max(c.rgb - vec3(1.0), vec3(0.0));
}
void main() {
    vec2 o = vec2(bloom_params.w);
    vec3 a = source(vec2(-o.x, -o.y)); vec3 b = source(vec2(o.x, -o.y));
    vec3 c = source(vec2(-o.x, o.y));  vec3 d = source(vec2(o.x, o.y));
    float wa = 1.0 / (1.0 + dot(a, vec3(.3333))); float wb = 1.0 / (1.0 + dot(b, vec3(.3333)));
    float wc = 1.0 / (1.0 + dot(c, vec3(.3333))); float wd = 1.0 / (1.0 + dot(d, vec3(.3333)));
    vec3 color = (a * wa + b * wb + c * wc + d * wd) / (wa + wb + wc + wd);
    float luma = dot(color, vec3(.2126, .7152, .0722));
    float soft = clamp(luma - bloom_params.x + bloom_params.y, 0.0, 2.0 * bloom_params.y);
    soft = soft * soft / (4.0 * bloom_params.y + .0001);
    float keep = max(soft, luma - bloom_params.x) / max(luma, .0001);
    out_fragColor = vec4(color * keep, 1.0);
}
