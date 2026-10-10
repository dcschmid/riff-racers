// Rendering 2.0 shading helpers shared by the world (lowpoly) and character (riff_stylized) fragment shaders.
// Every effect is driven by per-track look constants that are neutral (zero) by default, so a track that
// declares no look renders exactly as before. See docs/RENDERING_2_0.md.
//   r2_a      x hemisphere ambient strength, y ground tone variation, z road sheen, w sun scatter in the haze
//   r2_sky    rgb sky light from above, w sky reflection on metal
//   r2_ground rgb bounce light from below, w road detail amount
//   r2_road   rgb asphalt colour to recognise (surface code matte, facing up), w tolerance (0 = off)
//   r2_sun    rgb sun scatter tint, w exponent
//   r2_rim    rgb rim light colour, w strength (added to the legacy rim)
//   r2_fx     x reflections level, y atmosphere level, z shadow strength, w time
//   shadow_*  sun shadow map: world -> light clip matrix, x mode (0 off, 1 one tap, 2 four taps, 3 nine taps), y bias, z world texel size, w fade
float r2_hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}
float r2_noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(r2_hash(i), r2_hash(i + vec2(1.0, 0.0)), f.x), mix(r2_hash(i + vec2(0.0, 1.0)), r2_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
// Sun shadow factor: 1 lit .. (1 - strength) shadowed, fading out at the border of the covered area.
float r2_shadow(vec3 world, vec3 n, float ndl) {
    if (shadow_params.x < .5) return 1.0;
    vec4 clip = shadow_vp * vec4(world + n * (shadow_params.z * 2.0), 1.0);
    vec3 p = clip.xyz / clip.w * .5 + .5;
    float inside = 1.0 - smoothstep(.72, 1.0, max(abs(p.x * 2.0 - 1.0), abs(p.y * 2.0 - 1.0)));
    if (inside <= 0.0 || p.z >= 1.0) return 1.0;
    float bias = shadow_params.y * (1.0 + 3.0 * (1.0 - clamp(ndl, 0.0, 1.0)));
    float texel = 1.0 / float(textureSize(shadow_map, 0).x);
    float lit = step(p.z - bias, texture(shadow_map, p.xy).r);
    if (shadow_params.x > 1.5) {
        lit += step(p.z - bias, texture(shadow_map, p.xy + vec2(texel, texel) * .75).r);
        lit += step(p.z - bias, texture(shadow_map, p.xy + vec2(-texel, texel) * .75).r);
        lit += step(p.z - bias, texture(shadow_map, p.xy + vec2(texel, -texel) * .75).r);
        lit += step(p.z - bias, texture(shadow_map, p.xy + vec2(-texel, -texel) * .75).r);
        lit *= .2;
        if (shadow_params.x > 2.5) {
            float extra = step(p.z - bias, texture(shadow_map, p.xy + vec2(texel * 1.6, 0.0)).r)
                + step(p.z - bias, texture(shadow_map, p.xy + vec2(-texel * 1.6, 0.0)).r)
                + step(p.z - bias, texture(shadow_map, p.xy + vec2(0.0, texel * 1.6)).r)
                + step(p.z - bias, texture(shadow_map, p.xy + vec2(0.0, -texel * 1.6)).r);
            lit = (lit * 5.0 + extra) / 9.0;
        }
    }
    return 1.0 - (1.0 - lit) * inside * r2_fx.z;
}
