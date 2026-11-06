#version 140
// Final composite of the scene render target onto the window: upscale (dynamic resolution), FXAA-lite,
// sharpening, bloom, exposure, hue-preserving tone shoulder, saturation, contrast, split toning,
// vignette and dither. The HUD is drawn afterwards at native resolution and never sees this pass.
in mediump vec2 screen_uv;
uniform sampler2D scene_texture;
uniform sampler2D bloom_texture;
uniform post_uniforms {
    highp vec4 region;          // xy: valid uv extent of the scene texture, zw: scene texel size
    highp vec4 bloom_region;    // xy: valid uv extent of the bloom texture, zw: bloom texel size
    mediump vec4 tone;          // x exposure, y saturation, z contrast, w shoulder start
    mediump vec4 effects;       // x bloom intensity, y aa mode (0 none, 1 lite, 2 full), z sharpen, w vignette
    mediump vec4 shadow_tint;   // rgb added to shadows, w amount
    mediump vec4 highlight_tint;// rgb multiplied into highlights, w amount
    mediump vec4 bloom_tint;    // rgb tint of the bloom
    mediump vec4 misc;          // x dither amount, y hdr whitening
};
out highp vec4 out_fragColor;
highp vec3 S(highp vec2 px) {
    highp vec2 uv = clamp(screen_uv * region.xy + px * region.zw, region.zw * .5, region.xy - region.zw * .5);
    return texture(scene_texture, uv).rgb;
}
highp float L(highp vec3 c) { return dot(c, vec3(.299, .587, .114)); }
// Compact FXAA 3.11 style edge-directed blur (single luma edge search, 2 extra taps; mode 2 adds 2 more).
highp vec3 fxaa(highp float quality) {
    highp vec3 m = S(vec2(0.0));
    highp vec3 nw = S(vec2(-1.0, -1.0)), ne = S(vec2(1.0, -1.0)), sw = S(vec2(-1.0, 1.0)), se = S(vec2(1.0, 1.0));
    highp float lm = L(m), lnw = L(nw), lne = L(ne), lsw = L(sw), lse = L(se);
    highp float lmin = min(lm, min(min(lnw, lne), min(lsw, lse)));
    highp float lmax = max(lm, max(max(lnw, lne), max(lsw, lse)));
    if (lmax - lmin < max(.0312, lmax * .125)) return m;
    highp vec2 dir = vec2(-((lnw + lne) - (lsw + lse)), (lnw + lsw) - (lne + lse));
    highp float reduce = max((lnw + lne + lsw + lse) * .03125, .0078125);
    highp float rcp = 1.0 / (min(abs(dir.x), abs(dir.y)) + reduce);
    dir = clamp(dir * rcp, vec2(-8.0), vec2(8.0));
    highp vec3 a = .5 * (S(dir * (1.0 / 3.0 - .5)) + S(dir * (2.0 / 3.0 - .5)));
    if (quality < 1.5) return a;
    highp vec3 b = a * .5 + .25 * (S(dir * -.5) + S(dir * .5));
    highp float lb = L(b);
    return (lb < lmin || lb > lmax) ? a : b;
}
void main() {
    highp vec3 color = effects.y > .5 ? fxaa(effects.y) : S(vec2(0.0));
    if (effects.z > .001) {
        highp vec3 around = S(vec2(-1.0, 0.0)) + S(vec2(1.0, 0.0)) + S(vec2(0.0, -1.0)) + S(vec2(0.0, 1.0));
        color = max(color + (color * 4.0 - around) * effects.z * .25, vec3(0.0));
    }
    if (effects.x > .001) {
        highp vec2 buv = clamp(screen_uv * bloom_region.xy, bloom_region.zw * .5, bloom_region.xy - bloom_region.zw * .5);
        color += texture(bloom_texture, buv).rgb * bloom_tint.rgb * effects.x;
    }
    color *= tone.x;
    // Hue-preserving shoulder: highlights roll off toward 1 and burn slightly white instead of clipping per channel.
    highp float peak = max(color.r, max(color.g, color.b));
    if (peak > tone.w) {
        highp float room = 1.0 - tone.w;
        highp float mapped = tone.w + room * (1.0 - exp(-(peak - tone.w) / room));
        highp float white = smoothstep(1.1, 3.2, peak) * misc.y;
        color = mix(color * (mapped / peak), vec3(mapped), white);
    }
    highp float luma = L(color);
    color = mix(vec3(luma), color, tone.y);
    color = (color - .5) * tone.z + .5;
    luma = L(color);
    color += shadow_tint.rgb * (1.0 - smoothstep(.0, .55, luma)) * shadow_tint.w;
    color *= mix(vec3(1.0), highlight_tint.rgb, smoothstep(.25, 1.0, luma) * highlight_tint.w);
    highp vec2 centered = screen_uv * 2.0 - 1.0;
    color *= 1.0 - effects.w * smoothstep(.55, 1.45, dot(centered, centered) * .72);
    highp float noise = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    color += (noise - .5) * misc.x;
    out_fragColor = vec4(max(color, vec3(0.0)), 1.0);
}
