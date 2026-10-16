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
    mediump vec4 grid; mediump vec4 paint; mediump vec4 wheel_finish; mediump vec4 tint; mediump vec4 fog_color; mediump vec4 concert; mediump vec4 native_lighting;
    mediump vec4 color_grade; mediump vec4 toon; mediump vec4 hdr; mediump vec4 toon_light; mediump vec4 comfort;
    mediump vec4 title_stage; // x: title blend, y: time, z: central LED display
    highp vec4 cam_world; mediump vec4 key_dir; mediump vec4 key_color; mediump vec4 shade_color;
    mediump vec4 fill_color; mediump vec4 haze_warm; mediump vec4 haze;
    mediump vec4 r2_a; mediump vec4 r2_sky; mediump vec4 r2_ground; mediump vec4 r2_road; mediump vec4 r2_sun; mediump vec4 r2_rim; mediump vec4 r2_fx; mediump vec4 r2_tone;
    mediump vec4 r2_zone_a[4]; mediump vec4 r2_zone_b[4]; mediump vec4 r2_zone_c[4];
    mediump vec4 r2_cut; mediump vec4 r2_cut2;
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
// Painted zones: a style applied to the asphalt inside an oriented rectangle (position, heading, height window).
//   a: centre x, centre z, sin(yaw), cos(yaw)   b: half length, half width, min y, max y   c: style, scale, 0, 0
// style 1 fretboard (the Guitar Bridge neck): rosewood, nickel-gold frets at real fret spacing, pearl inlays, strings.
// style 2 grating (steel decks): dark plate with a diagonal grille and bright edge bands.
vec3 r2_zone_paint(int i, vec3 base, vec3 world, out float amount) {
    amount = 0.0;
    vec4 a = r2_zone_a[i]; vec4 b = r2_zone_b[i]; vec4 c = r2_zone_c[i];
    if (c.x < .5 || c.x > 2.5) return base;
    vec2 p = world.xz - a.xy;
    float u = dot(p, vec2(a.z, a.w));
    float v = dot(p, vec2(a.w, -a.z));
    float inside = (1.0 - smoothstep(b.x - .6, b.x, abs(u))) * (1.0 - smoothstep(b.y - .5, b.y, abs(v)));
    inside *= step(b.z, world.y) * step(world.y, b.w);
    if (inside <= 0.0) return base;
    amount = inside;
    if (c.x < 1.5) {
        float d = b.x - u;
        float scale = c.y;
        float n = -12.0 * log2(max(1.0 - d / scale, .02));
        float per_metre = 12.0 / (.6931 * max(scale - d, 1.0));
        float fret = 1.0 - smoothstep(.0, 1.0, abs(fract(n + .5) - .5) / (per_metre * .09));
        vec3 wood = vec3(.30, .14, .075) * (1.0 + (r2_noise(vec2(u * .31, v * 5.0)) - .5) * .22);
        wood *= 1.0 - .42 * smoothstep(.72, 1.0, abs(v) / b.y);
        vec3 color = mix(wood, vec3(.95, .78, .36), fret);
        float dot_row = min(abs(n - 2.5), min(abs(n - 4.5), min(abs(n - 6.5), abs(n - 8.5))));
        float inlay = 1.0 - smoothstep(.0, 1.0, length(vec2(dot_row / per_metre, v)) / .85);
        float twin = 1.0 - smoothstep(.0, 1.0, min(length(vec2(abs(n - 11.5) / per_metre, v - 2.6)), length(vec2(abs(n - 11.5) / per_metre, v + 2.6))) / .85);
        color = mix(color, vec3(.96, .93, .86), max(inlay, twin) * (1.0 - fret));
        float sp = b.y * 2.0 / 7.0;
        float line = abs(fract(v / sp + .5) - .5) * sp;
        color = mix(color, vec3(.86, .88, .96), (1.0 - smoothstep(.025, .085, line)) * step(abs(v), b.y - sp * .6));
        return color;
    }
    vec2 g = vec2(u + v, u - v) * 1.4;
    float grille = 1.0 - smoothstep(.12, .26, min(abs(fract(g.x) - .5), abs(fract(g.y) - .5)));
    vec3 color = mix(vec3(.10, .105, .13), vec3(.18, .19, .23), grille);
    float edge = smoothstep(b.y - 1.1, b.y - .6, abs(v)) * (1.0 - smoothstep(b.y - .6, b.y, abs(v)));
    return mix(color, vec3(1.0, .42, .08), edge * .85);
}
#include "/game/ui/showcase/title_stage.glsl"
// Interior volumes (style 3): everything inside an oriented box (surfaces, props, walls) gets darker and warmer, so a roofed
// hall or corridor reads as "indoors" without any geometry. c.y = brightness inside, c.z = warmth. Soft edges along the length.
vec3 r2_zone_light(vec3 world) {
    vec3 tint_total = vec3(1.0);
    for (int i = 0; i < 4; i++) {
        vec4 c = r2_zone_c[i];
        if (c.x < 2.5 || c.x > 3.5) continue;
        vec4 a = r2_zone_a[i]; vec4 b = r2_zone_b[i];
        vec2 p = world.xz - a.xy;
        float u = dot(p, vec2(a.z, a.w));
        float v = dot(p, vec2(a.w, -a.z));
        float inside = (1.0 - smoothstep(b.x - 5.0, b.x, abs(u))) * (1.0 - smoothstep(b.y - 2.0, b.y, abs(v)));
        inside *= step(b.z, world.y) * step(world.y, b.w);
        tint_total *= mix(vec3(1.0), c.y * mix(vec3(1.0), vec3(1.10, .86, .62), c.z), inside);
    }
    return tint_total;
}
void main() {
    vec3 albedo = var_color.rgb * tint.rgb;
    float code = var_color.a;
    albedo=mix(albedo,paint.rgb,paint.w*code_band(code,.75,.06));
    float rim_surface=max(code_band(code,.5,.08),code_band(code,.75,.06));
    albedo=mix(albedo,wheel_finish.rgb,wheel_finish.w*rim_surface);
    float emissive = 1.0 - step(.1, code);
    if (toon.x < 0.5) {
        // Legacy comparison path: simple fixed light, original fog, no response codes.
        float light = 0.48 + 0.52 * max(dot(normalize(var_world_normal), normalize(vec3(-0.4, 0.85, 0.25))), 0.0);
        vec3 legacy = albedo * mix(vec3(light), vec3(1.0), emissive);
        float legacy_fog = smoothstep(80.0, 210.0, length(cam_world.xyz - var_world));
        out_fragColor = vec4(mix(legacy, fog_color.rgb, legacy_fog), 0.0);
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
    // Weather (weather.*, weather_b.x = the weather system is on): clouds soften the sun's shadows before anything else reacts to them.
    float wx_on = weather_b.x;
    sun_shadow = mix(sun_shadow, 1.0, wx_on * weather_b.y * weather_d.y);
    vec3 refl = reflect(-v, n);
    float road_mask = 0.0;
    if (r2_road.w > .001) {
        // Asphalt: recognised by colour on matte, up-facing faces; large-scale tone and fine grain (fades with distance).
        road_mask = (1.0 - smoothstep(r2_road.w * .55, r2_road.w, length(albedo - r2_road.rgb))) * smoothstep(.85, .95, n.y) * matte;
        vec2 wp = var_world.xz;
        float grain = (r2_noise(wp * .31) - .5) * .9 + (r2_noise(wp * 1.7) - .5) * .5;
        albedo *= mix(vec3(1.0), r2_tone.rgb, road_mask);
        albedo *= 1.0 + road_mask * (1.0 - smoothstep(25.0, 90.0, dist)) * r2_ground.w * grain;
    }
    float cut_mask = 0.0; float cut_hole = 0.0;
    if (r2_cut.w > .001) {
        // Shortcut surface: recognised by its own colour on up-facing, non-emissive faces. Diamond plate (style 1) or open grating
        // with the furnace glow showing through (style 2). Plain colour beyond 85 m, so it never shimmers.
        cut_mask = (1.0 - smoothstep(r2_cut.w * .5, r2_cut.w, length(albedo - r2_cut.rgb))) * smoothstep(.85, .95, n.y) * (1.0 - emissive);
        if (cut_mask > .001) {
            vec2 wp = var_world.xz;
            float near = 1.0 - smoothstep(30.0, 85.0, dist);
            vec2 q = vec2(wp.x + wp.y, wp.x - wp.y);
            if (r2_cut2.x < 1.5) {
                q *= .9;
                vec2 id = floor(q); vec2 f = fract(q) - .5;
                vec2 d = mod(id.x + id.y, 2.0) < .5 ? f : vec2(f.y, -f.x);
                float bar = smoothstep(.13, .06, abs(d.y)) * smoothstep(.46, .34, abs(d.x));
                albedo = mix(albedo, albedo * 1.15 + vec3(.15, .16, .20), cut_mask * bar * near);
                albedo *= 1.0 + cut_mask * near * (r2_noise(wp * .8) - .5) * .35;
            } else {
                q *= .5;
                vec2 c = abs(fract(q) - .5);
                cut_hole = (1.0 - smoothstep(.20, .27, c.x)) * (1.0 - smoothstep(.20, .27, c.y)) * near * cut_mask;
                albedo = mix(albedo, albedo * 1.5 + vec3(.05, .05, .06), cut_mask * near * (1.0 - cut_hole));
                albedo = mix(albedo, albedo * .25, cut_hole);
            }
            road_mask = max(road_mask, cut_mask * .85);
        }
    }
    if (road_mask > .001) {
        for (int i = 0; i < 4; i++) {
            float zone;
            vec3 painted = r2_zone_paint(i, albedo, var_world, zone);
            albedo = mix(albedo, painted, zone * road_mask);
        }
    }
    // Weather surface: wet asphalt is darker and shines in patches; snow whitens every matte, up-facing surface (the road less: it is driven on).
    float wet = weather.x * wx_on;
    float puddle = 0.0;
    float snow_cover = 0.0;
    if (wx_on > .5) {
        if (wet > .001 && road_mask > .001) {
            puddle = smoothstep(.38, .72, r2_noise(var_world.xz * weather_e.w) * .65 + r2_noise(var_world.xz * weather_e.w * 3.1) * .35) * (1.0 - smoothstep(35.0, 110.0, dist));
            albedo *= 1.0 - weather_c.z * wet * road_mask * (.75 + .25 * puddle);
        }
        if (weather.y > .001) {
            float up = smoothstep(.85, .95, n.y) * matte * (1.0 - emissive);
            float clump = r2_noise(var_world.xz * .22) * .6 + r2_noise(var_world.xz * 1.3) * .4;
            // Ground: closed cover soon after the first flakes. Road: patches of snow beside bare asphalt (the traffic wears it), up to weather_d.x deep.
            float cover_ground = smoothstep(.0, 1.0, weather.y * 1.6 - clump * .5);
            float cover_road = smoothstep(.15, .85, weather.y * 1.1 - clump * .9) * min(1.0, weather_d.x * 1.3);
            // Lane lines, kerb stripes and signs stay readable: bright or colourful surfaces keep most of their own colour under the snow.
            float lum = dot(albedo, vec3(.2126, .7152, .0722));
            float chroma = max(albedo.r, max(albedo.g, albedo.b)) - min(albedo.r, min(albedo.g, albedo.b));
            float marking = max(smoothstep(.45, .8, lum), smoothstep(.22, .55, chroma));
            snow_cover = up * mix(cover_ground, cover_road, road_mask) * (1.0 - .85 * marking);
            albedo = mix(albedo, weather_e.rgb, snow_cover);
        }
    }
    if (r2_a.y > .001) {
        // Broad tone variation on the flat plain so large up-facing areas never read as one flat colour.
        float plain = smoothstep(.85, .95, n.y) * matte * (1.0 - road_mask);
        albedo *= 1.0 + plain * (1.0 - smoothstep(60.0, 260.0, dist)) * r2_a.y * ((r2_noise(var_world.xz * .06) - .5) + (r2_noise(var_world.xz * .35) - .5) * .5);
    }

    // Smooth volume blended with a deliberate, soft-edged anime shadow shape.
    float wrap = mix(.16, .42, skin);
    float lambert = clamp((ndl + wrap) / (1.0 + wrap), 0.0, 1.0);
    float cel = smoothstep(.30, .40, lambert);
    float light = mix(cel, lambert, .42) * mix(.84, 1.0, lambert);
    light *= sun_shadow;
    vec3 shade = mix(shade_color.rgb, shade_color.rgb * vec3(1.55, 1.0, .92) + vec3(.03, .0, .0), skin);
    vec3 illumination = mix(shade, key_color.rgb, light);
    // Colored hemisphere fill: violet sky from above, faint warm festival bounce below.
    illumination += mix(fill_color.rgb * vec3(1.4, .75, .55), fill_color.rgb, n.y * .5 + .5);
    illumination += mix(r2_ground.rgb, r2_sky.rgb, n.y * .5 + .5) * r2_a.x * mix(.55, 1.0, sun_shadow);
    // Grounding: vertical faces darken toward the ground plane.
    illumination *= mix(1.0, mix(.58, 1.0, smoothstep(.0, 1.5, var_world.y + .15)), 1.0 - abs(n.y));
    // Cloud cover: less light, and the festival colours grey out a little under thick cloud.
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
    illumination *= r2_zone_light(var_world);
    if (native_lighting.x > 0.5) {
        vec3 view_position = (mtx_view * vec4(var_world, 1.0)).xyz;
        vec3 view_normal = normalize(mat3(mtx_view) * n);
        vec3 native_color = ambient_light() + diffuse_lambert(view_normal, view_position);
        illumination *= clamp(native_color, vec3(.65), vec3(1.2));
    }

    vec3 color = albedo * illumination;
    color += r2_cut2.yzw * cut_hole * .55;
    // The authored sheen of the track's look is what a damp road shows; with the weather system on, a dry road keeps a share of it and
    // a wet one shines more (patchy: puddles), and snow takes it away.
    float sheen = r2_a.z * mix(1.0, mix(weather_c.x, weather_c.y, wet), wx_on) * (1.0 + puddle * wet * .8) * (1.0 - snow_cover);
    if (road_mask > .001 && sheen > .001 && r2_fx.x > .5) {
        // Stylized wet sheen: grazing sky reflection plus elongated reflections of the nearest practical lights.
        float fres = pow(1.0 - max(dot(n, v), 0.0), 4.0);
        vec3 sky_reflect = mix(fog_color.rgb * .55, r2_sky.rgb * 1.25, clamp(refl.y * 2.0, 0.0, 1.0)) * mix(.4, 1.0, step(1.5, r2_fx.x));
        color += road_mask * sheen * ((min(fres, .55) * .30 + .008) * sky_reflect + min(pool_spec * .7, vec3(.30))) * (1.0 - occlusion);
        if (wx_on > .5 && wet > .05 && weather_b.z > .02) {
            // Raindrops on a wet road: small bright rings that come and go near the camera.
            float drops = smoothstep(.62, 1.0, r2_noise(var_world.xz * 7.0 + vec2(weather_b.w * 2.3, -weather_b.w * 1.7)));
            color += road_mask * wet * weather_b.z * weather_c.w * drops * (1.0 - smoothstep(18.0, 50.0, dist)) * sky_reflect * .5;
        }
    }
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
        color += key_color.rgb * key_mask * (paint * satin + steel * metal);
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
    float glow = 1.0 + energy * (0.3 + concert.y * comfort.x * 0.35) * comfort.y;
    glow *= mix(1.0, 0.55 + 0.45 * smoothstep(0.45, 0.85, energy), amber);
    emissive = max(emissive, concert.z);
    color = mix(color, albedo * glow * hdr.x, emissive); // hdr.x: emissive gain of the float scene target (1 when LDR)
    if (title_stage.x > .001) color = mix(color, title_lighting(color, albedo, n, v, emissive), title_stage.x);

    // Layered haze: denser near the ground, warm toward the painted festival glows.
    float bloom_fade = 1.0;
    float haze_end = haze.y * (1.0 - weather.w * wx_on * weather_d.z);
    if (dist > haze.x) {
        float fog = smoothstep(haze.x, haze_end, dist) * min(max(haze.z, 1.0), haze.z + weather.w * wx_on * weather_d.w);
        bloom_fade = 1.0 - fog * .85;
        fog *= mix(.55, 1.0, exp(-max(var_world.y, 0.0) * .045));
        vec2 dir = normalize(-v.xz + vec2(.0001));
        float warm = max(max(smoothstep(.45, 1.0, dot(dir, vec2(-.6755, -.7374))),
            smoothstep(.45, 1.0, dot(dir, vec2(-.3429, .9394)))), smoothstep(.45, 1.0, dot(dir, vec2(.9917, -.1288))));
        vec3 haze_color = mix(fog_color.rgb, haze_warm.rgb, warm * haze_warm.w);
        haze_color = mix(haze_color, vec3(dot(haze_color, vec3(.3333))) * (1.0 - weather.z * wx_on) + vec3(.02), weather.w * wx_on * .6);
        if (r2_fx.y > 1.5) haze_color += r2_sun.rgb * (pow(max(dot(-v, l), 0.0), r2_sun.w) * r2_a.w) * (1.0 - wx_on * weather_b.y * .8);
        color = mix(color, haze_color, fog * (1.0 - emissive * .45));
    }

    // Gentle grade: slight saturation, violet toe and a soft highlight shoulder.
    float luma = dot(color, vec3(.2126, .7152, .0722));
    vec3 graded = mix(vec3(luma), color, 1.07) + vec3(.008, .004, .02) * (1.0 - smoothstep(0.0, .22, luma));
    // Hue-preserving highlight shoulder: scale by the brightest channel, never clip per channel.
    float peak = max(graded.r, max(graded.g, graded.b));
    if (peak > .78) graded *= (.78 + .22 * (1.0 - exp(-(peak - .78) / .22))) / peak;
    out_fragColor = vec4(mix(color, graded, color_grade.x), emissive * hdr.y * bloom_fade); // alpha: bloom mask (emissive surfaces only)
}
