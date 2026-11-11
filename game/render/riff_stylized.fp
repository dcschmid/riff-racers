#version 140
in mediump vec4 var_color;
in highp vec3 var_world;
in mediump vec3 var_world_normal;
uniform light_view { highp mat4 mtx_view; };
#define var_view mtx_view
#define MAX_LIGHT_COUNT 4
#include "/builtins/materials/lighting.glsl"
out vec4 out_fragColor;
uniform fs_uniforms {
    mediump vec4 grid; mediump vec4 paint; mediump vec4 tint; mediump vec4 fog_color; mediump vec4 concert; mediump vec4 native_lighting;
    mediump vec4 color_grade; mediump vec4 toon; mediump vec4 hdr;
    mediump vec4 hero_surface;
    highp vec4 cam_world; mediump vec4 key_dir; mediump vec4 key_color; mediump vec4 shade_color;
    mediump vec4 fill_color; mediump vec4 haze_warm; mediump vec4 haze;
    mediump vec4 r2_a; mediump vec4 r2_sky; mediump vec4 r2_ground; mediump vec4 r2_road; mediump vec4 r2_sun; mediump vec4 r2_rim; mediump vec4 r2_fx; mediump vec4 r2_tone;
    highp mat4 shadow_vp; mediump vec4 shadow_params;
    highp vec4 pool_pos[6]; mediump vec4 pool_col[6];
    highp vec4 kart_pos[12]; mediump vec4 kart_dir[12];
    mediump vec4 weather; mediump vec4 weather_b; mediump vec4 weather_c; mediump vec4 weather_d; mediump vec4 weather_e; mediump vec4 weather_f;
};
uniform sampler2D shadow_map;
// Surface codes in COLOR_0 alpha. 0 emissive, .25 hair, .5 metal, .625 skin,
// .75 satin paint/legacy skin+hair, 1 matte cloth/road/rubber. Never transparency.
// Codes are constant per face, so cheap step selects are exact.
float code_band(float code, float center, float width) {
    return step(abs(code - center), width * .5);
}
#include "/game/render/stylized_r2.glsl"
#include "/game/render/atmosphere.glsl"
void main() {
    vec3 albedo = var_color.rgb * tint.rgb;
    float code = var_color.a;
    albedo=mix(albedo,paint.rgb,paint.w*code_band(code,.75,.06));
    float emissive = 1.0 - step(.1, code);
    if (toon.x < 0.5) {
        // Legacy comparison path: simple fixed light, original fog, no response codes.
        float light = 0.48 + 0.52 * max(dot(normalize(var_world_normal), normalize(vec3(-0.4, 0.85, 0.25))), 0.0);
        vec3 legacy = albedo * mix(vec3(light), vec3(1.0), emissive);
        float legacy_fog = smoothstep(80.0, 210.0, length(cam_world.xyz - var_world));
        out_fragColor = vec4(atm_shade(mix(legacy, fog_color.rgb, legacy_fog),var_world,emissive), 0.0);
        return;
    }
    float hair = code_band(code, .25, .08);
    float metal = code_band(code, .5, .08);
    float skin = code_band(code, .625, .06);
    float satin = code_band(code, .75, .06);
    float matte = step(.9, code);

    vec3 n = normalize(var_world_normal);
    vec3 to_cam = cam_world.xyz - var_world;
    float dist = length(to_cam);
    vec3 v = to_cam / max(dist, .001);
    vec3 l = key_dir.xyz;
    float ndl = dot(n, l);
    float sun_shadow = r2_shadow(var_world, n, ndl);
    float wx_on = weather_b.x;
    sun_shadow = mix(sun_shadow, 1.0, wx_on * weather_b.y * weather_d.y);      // clouds soften the sun's shadows (as in the world)
    vec3 refl = reflect(-v, n);
    float road_mask = 0.0;

    // Smooth volume blended with a deliberate, soft-edged anime shadow shape.
    float wrap = mix(.16, .42, skin);
    float lambert = clamp((ndl + wrap) / (1.0 + wrap), 0.0, 1.0);
    float cel = smoothstep(.30, .40, lambert);
    float light = mix(cel, lambert, .42) * mix(.84, 1.0, lambert);
    light *= sun_shadow;
    if (hero_surface.x > .5) {
        float edge = hero_surface.y;
        float soft_cel = smoothstep(.35-edge*.5, .35+edge*.5, lambert);
        light = mix(soft_cel, lambert, min(.9, hero_surface.z+skin*.12)) * mix(.90, 1.0, lambert);
    }
    vec3 shade = mix(shade_color.rgb, shade_color.rgb * vec3(1.55, 1.0, .92) + vec3(.03, .0, .0), skin);
    vec3 illumination = mix(shade, key_color.rgb, light);
    // Colored hemisphere fill: violet sky from above, faint warm festival bounce below.
    illumination += mix(fill_color.rgb * vec3(1.4, .75, .55), fill_color.rgb, n.y * .5 + .5);
    illumination += mix(r2_ground.rgb, r2_sky.rgb, n.y * .5 + .5) * r2_a.x * mix(.55, 1.0, sun_shadow);
    // Grounding: vertical faces darken toward the ground plane.
    illumination *= mix(1.0, mix(.58, 1.0, smoothstep(.0, 1.5, var_world.y + .15)), 1.0 - abs(n.y));
    illumination *= 1.0 - weather.z * wx_on;
    illumination = mix(illumination, vec3(dot(illumination, vec3(.3333))), wx_on * weather_b.y * weather_f.z);

    float occlusion = 0.0;
    vec3 pools = vec3(0.0);
    vec3 pool_spec = vec3(0.0);
    if (toon.y > 0.5) {
        // Soft oriented contact shadows below every kart; no shadow maps or extra passes.
        if (n.y > .55) for (int i = 0; i < 12; i++) {
            if (float(i) >= grid.x) break;
            vec2 rel = var_world.xz - kart_pos[i].xz;
            vec2 f = kart_dir[i].xy;
            float a = dot(rel, f) / kart_dir[i].z;
            float s = dot(rel, vec2(f.y, -f.x)) / kart_dir[i].w;
            float h = var_world.y - kart_pos[i].y;
            float k = (1.0 - smoothstep(.20, 1.0, a * a + s * s)) * (1.0 - smoothstep(.12, .40, abs(h - .06)));
            occlusion = max(occlusion, k * kart_pos[i].w);
        }
        occlusion *= smoothstep(.55, .85, n.y);
        // Practical light pools from stage lamps, furnaces and gates, chosen per frame.
        for (int i = 0; i < 6; i++) {
            vec3 d = pool_pos[i].xyz - var_world;
            float d2 = dot(d, d);
            float r = pool_pos[i].w;
            // Flat centre, soft but defined edge: reads as an authored anime light pool.
            float att = 1.0 - smoothstep(.10, 1.0, d2 / (r * r));
            float nl = clamp(dot(n, d * inversesqrt(max(d2, .0001))) * .6 + .4, 0.0, 1.0);
            pools += pool_col[i].rgb * (pool_col[i].w * att * nl);
            if (r2_fx.x > .5) pool_spec += pool_col[i].rgb * (pool_col[i].w * (1.0 - smoothstep(.0, 1.0, d2 / (r * r * 2.6))) * pow(max(dot(refl, d * inversesqrt(max(d2, .0001))), 0.0), 14.0));
        }
    }
    illumination = illumination * (1.0 - occlusion * .62) + pools * (1.0 - occlusion * .5);
    if (native_lighting.x > 0.5) {
        vec3 view_position = (mtx_view * vec4(var_world, 1.0)).xyz;
        vec3 view_normal = normalize(mat3(mtx_view) * n);
        vec3 native_color = ambient_light() + diffuse_lambert(view_normal, view_position, mtx_view);
        illumination *= clamp(native_color, vec3(.65), vec3(1.2));
    }

    // Hero skin keeps the soft light shape while reducing strong festival hues
    // across the face. Color blocking and legacy materials retain their response.
    if (hero_surface.x > .5 && skin > .5) {
        float skin_light = dot(illumination, vec3(.2126, .7152, .0722));
        illumination = mix(illumination, vec3(skin_light) * vec3(1.03, 1.0, .98), .65);
    }
    vec3 color = albedo * illumination;
    vec3 h = normalize(l + v);
    float nh = max(dot(n, h), 0.0);
    float key_mask = smoothstep(.0, .3, ndl) * (1.0 - occlusion);
    // Matte cloth/road/rubber and emissive accents skip highlight work entirely.
    if (toon.y > 0.5 && emissive < .5 && matte < .5) {
        // Metal: darker diffuse plus a controlled cool sky gradient and tight highlight.
        vec3 r = reflect(-v, n);
        vec3 env = mix(vec3(.11, .075, .08), vec3(.34, .40, .62), smoothstep(-.15, .40, r.y));
        env = mix(env, mix(r2_ground.rgb * .6, r2_sky.rgb * 1.3, smoothstep(-.15, .40, r.y)), clamp(r2_sky.w, 0.0, 1.0));
        color = mix(color, albedo * illumination * .62 + env * (albedo * .85 + .08), metal);
        float nh2 = nh * nh; float nh4 = nh2 * nh2; float nh8 = nh4 * nh4;
        float paint = smoothstep(.955, .985, nh) * .50 + nh8 * nh8 * .16;
        float steel = smoothstep(.93, .975, nh) * .55 + nh8 * .10;
        color += key_color.rgb * key_mask * (paint * satin + steel * metal) * mix(1.0,hero_surface.w,step(.5,hero_surface.x));
        // Hair: a soft directional band, strands assumed to fall from the crown.
        vec3 t = normalize(vec3(0.0, -1.0, 0.0) + n * n.y + vec3(.0001, 0.0, 0.0));
        float th = dot(t, h);
        float ring = smoothstep(.955, .995, sqrt(max(0.0, 1.0 - th * th))) * smoothstep(.1, .6, dot(n, v));
        color += mix(key_color.rgb, albedo * 1.6 + .25, .55) * ring * hair * (.25 + .75 * key_mask) * .42;
        // Selective rim: separates characters/karts from the road without outlines.
        float fresnel = 1.0 - max(dot(n, v), 0.0);
        float rim = smoothstep(.62, .86, fresnel) * (1.0 - abs(n.y) * .75);
        color += mix(vec3(.28, .40, .86), haze_warm.rgb * 1.8, .22) * rim * .30;
        color += r2_rim.rgb * (r2_rim.w * rim);
    }
    // Emissive accents keep the original concert/boost reactions; never real lights.
    float solo = step(0.75, var_color.r) * step(0.4, var_color.b) * step(var_color.g, 0.3);
    float amber = step(0.75, var_color.r) * step(0.28, var_color.g) * step(var_color.b, 0.15);
    float energy = mix(concert.x, concert.w, solo);
    float glow = 1.0 + energy * (0.3 + concert.y * 0.35);
    glow *= mix(1.0, 0.55 + 0.45 * smoothstep(0.45, 0.85, energy), amber);
    emissive = max(emissive, concert.z);
    color = mix(color, albedo * glow * hdr.x, emissive); // hdr.x: emissive gain of the float scene target (1 when LDR)

    // Layered haze: denser near the ground, warm toward the painted festival glows.
    float bloom_fade = 1.0;
    if (dist > haze.x) {
        float fog = smoothstep(haze.x, haze.y, dist) * haze.z;
        fog *= 1.0-atm_fog.x*.75;
        bloom_fade = 1.0 - fog * .85;
        fog *= mix(.55, 1.0, exp(-max(var_world.y, 0.0) * .045));
        vec2 dir = normalize(-v.xz + vec2(.0001));
        float warm = max(max(smoothstep(.45, 1.0, dot(dir, vec2(-.6755, -.7374))),
            smoothstep(.45, 1.0, dot(dir, vec2(-.3429, .9394)))), smoothstep(.45, 1.0, dot(dir, vec2(.9917, -.1288))));
        vec3 haze_color = mix(fog_color.rgb, haze_warm.rgb, warm * haze_warm.w);
        if (r2_fx.y > 1.5) haze_color += r2_sun.rgb * (pow(max(dot(-v, l), 0.0), r2_sun.w) * r2_a.w);
        color = mix(color, haze_color, fog * (1.0 - emissive * .45));
    }

    float atmosphere_fog=atm_amount(var_world);
    color=atm_tint(color,atmosphere_fog,emissive);
    bloom_fade*=1.0-atmosphere_fog*.6;

    // Gentle grade: slight saturation, violet toe and a soft highlight shoulder.
    float luma = dot(color, vec3(.2126, .7152, .0722));
    vec3 graded = mix(vec3(luma), color, 1.07) + vec3(.008, .004, .02) * (1.0 - smoothstep(0.0, .22, luma));
    // Hue-preserving highlight shoulder: scale by the brightest channel, never clip per channel.
    float peak = max(graded.r, max(graded.g, graded.b));
    if (peak > .78) graded *= (.78 + .22 * (1.0 - exp(-(peak - .78) / .22))) / peak;
    out_fragColor = vec4(mix(color, graded, color_grade.x), emissive * hdr.y * bloom_fade); // alpha: bloom mask (emissive surfaces only)
}
