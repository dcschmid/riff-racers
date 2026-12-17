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
    mediump vec4 heat; // x: brake heat of this wheel 0..1 (the brake discs, surface code .375, glow with it)
    highp vec4 cam_world; mediump vec4 key_dir; mediump vec4 key_color; mediump vec4 shade_color;
    mediump vec4 fill_color; mediump vec4 haze_warm; mediump vec4 haze;
    mediump vec4 r2_a; mediump vec4 r2_sky; mediump vec4 r2_ground; mediump vec4 r2_road; mediump vec4 r2_sun; mediump vec4 r2_rim; mediump vec4 r2_fx; mediump vec4 r2_tone;
    mediump vec4 r2_zone_a[4]; mediump vec4 r2_zone_b[4]; mediump vec4 r2_zone_c[4];
    mediump vec4 r2_cut; mediump vec4 r2_cut2;
    highp mat4 shadow_vp; mediump vec4 shadow_params;
    highp vec4 pool_pos[6]; mediump vec4 pool_col[6];
    highp vec4 kart_pos[12]; mediump vec4 kart_dir[12];
    mediump vec4 weather; mediump vec4 weather_b; mediump vec4 weather_c; mediump vec4 weather_d; mediump vec4 weather_e; mediump vec4 weather_f;
    highp vec4 wx_marks_a;          // tyre-mark map: x, z centre, y half size (m), w on (1)
    highp vec4 wx_puddle_a[8];      // the nearest puddles: x, z (world), y (road height), radius
    mediump vec4 wx_puddle_b[8];    // fill 0..1 (0 = dry), aspect (length / width), sin and cos of the road heading
};
uniform sampler2D shadow_map;
uniform sampler2D marks_map;
// Surface codes in COLOR_0 alpha. 0 emissive, .25 hair, .375 brake disc (steel that glows with the wheel's heat), .5 metal, .625 skin,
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
#include "/game/render/atmosphere.glsl"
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
        out_fragColor = vec4(atm_shade(mix(legacy, fog_color.rgb, legacy_fog),var_world,emissive), 0.0);
        return;
    }
    float hair = code_band(code, .25, .08);
    float disc = code_band(code, .375, .06);
    float metal = max(code_band(code, .5, .08), disc);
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
    float road_wide = 0.0;       // the same recognition with a wider tolerance: snow treats the road's own frost-blended and apron paint as road too, so no stretch of road whitens like open ground
    if (r2_road.w > .001) {
        // Asphalt: recognised by colour on matte, up-facing faces; large-scale tone and fine grain (fades with distance).
        float road_dist = length(albedo - r2_road.rgb);
        road_mask = (1.0 - smoothstep(r2_road.w * .55, r2_road.w, road_dist)) * smoothstep(.85, .95, n.y) * matte;
        road_wide = (1.0 - smoothstep(r2_road.w * 1.1, r2_road.w * 2.8, road_dist)) * smoothstep(.85, .95, n.y) * matte;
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
    // Tyre marks (marks_pass.lua): r rubber, g water pushed aside, b compacted snow, a the snow ridge. Read wherever a wheel can have been
    // (matte, up-facing: asphalt, snow, ground), before any lighting.
    vec4 mk = vec4(0.0);
    float mark_surface = smoothstep(.85, .95, n.y) * matte * (1.0 - emissive);
    if (weather_b.x > .5 && wx_marks_a.w > .5 && mark_surface > .001) {
        vec2 muv = (var_world.xz - wx_marks_a.xy) / (2.0 * wx_marks_a.z) + .5;
        float within = 1.0 - smoothstep(.40, .49, max(abs(muv.x - .5), abs(muv.y - .5)));
        mk = texture(marks_map, muv) * within * mark_surface * (1.0 - smoothstep(55.0, 110.0, dist));
        albedo *= 1.0 - mk.r * .62;
    }
    // Weather surface: wet asphalt is darker and shines in patches; snow whitens every matte, up-facing surface (the road less: it is driven on).
    float wet = weather.x * wx_on;
    float wetv = pow(wet, .7);                // a damp road already reads as wet
    float puddle = 0.0;                        // 0..1: how much standing water this fragment of road carries
    float wet_here = 0.0;                      // 0..1: how wet this fragment is (patchy while the rain begins and while the road dries)
    float snow_cover = 0.0;
    float coat = 0.0;                          // how much of the road's sheen the snow hides: packed snow shines through, slush is wet
    float slush = 0.0;                         // snow and water together 0..1
    if (wx_on > .5) {
        vec2 wpos = var_world.xz;
        if (wet > .001 && road_mask > .001) {
            float patch = r2_noise(wpos * .21) * .55 + r2_noise(wpos * .83) * .30 + r2_noise(wpos * 2.9) * .15;
            wet_here = smoothstep(patch - .12, patch + .12, wetv * 1.22 - .06) * (1.0 - mk.g * .85);
            for (int i = 0; i < 8; i++) {
                vec4 pa = wx_puddle_a[i]; vec4 pb = wx_puddle_b[i];
                if (pb.x <= .001) continue;
                vec2 d = wpos - pa.xy;
                float u = dot(d, vec2(pb.z, pb.w));
                float v = dot(d, vec2(pb.w, -pb.z));
                float e = length(vec2(u / pb.y, v)) / pa.w;
                float wob = (r2_noise(wpos * .9 + float(i) * 7.3) - .5) * .5;
                float inside = (1.0 - smoothstep(.55, 1.0, e + wob * (.4 + .6 * e))) * (1.0 - smoothstep(.5, 1.1, abs(var_world.y - pa.z)));
                puddle = max(puddle, inside * pb.x * (1.0 - mk.g * .9));
            }
            puddle *= 1.0 - smoothstep(70.0, 150.0, dist);
            wet_here = max(wet_here, puddle);
            // Wet asphalt is darker and a little richer in colour, never a blue film: the road keeps its own colour and grain.
            float w = wet_here * road_mask;
            vec3 darker = pow(albedo, vec3(1.0 + .75 * w)) * (1.0 - weather_c.z * w * (1.0 - .45 * puddle));
            albedo = mix(albedo, darker, w);
        } else if (wet > .001) {
            // the rest of the world: a slight, cool darkening of matte surfaces that face up (kerbs, ground), nothing on emissive or metal
            float other = smoothstep(.55, .9, n.y) * matte * (1.0 - emissive) * (1.0 - road_mask) * wetv;
            albedo = mix(albedo, pow(albedo, vec3(1.25)) * .86, other * .55);
        }
        if (weather.y > .001) {
            float up = smoothstep(.85, .95, n.y) * matte * (1.0 - emissive);
            float packed_snow = weather_f.w * wx_on;
            float clump = (r2_noise(var_world.xz * .22) * .6 + r2_noise(var_world.xz * 1.3) * .4) * (1.0 - .6 * packed_snow);     // a packed cover lies evenly
            // Ground: closed cover soon after the first flakes. Road: patches of snow beside bare asphalt (the traffic wears it), up to weather_d.x deep.
            float cover_ground = smoothstep(.0, 1.0, weather.y * 1.6 - clump * .5) * (1.0 - mk.b * .92);
            float cover_road = smoothstep(.15, .85, weather.y * 1.1 - clump * .9) * min(1.0, weather_d.x * 1.3) * (1.0 - mk.b * .92);
            // Lane lines, kerb stripes and signs stay readable: bright or colourful surfaces keep most of their own colour under the snow.
            float lum = dot(albedo, vec3(.2126, .7152, .0722));
            float chroma = max(albedo.r, max(albedo.g, albedo.b)) - min(albedo.r, min(albedo.g, albedo.b));
            float marking = max(smoothstep(.45, .8, lum), smoothstep(.22, .55, chroma));
            snow_cover = up * mix(cover_ground, cover_road, max(road_mask, road_wide)) * (1.0 - .85 * marking);
            // The kinds of snow cover (the same blend as the grip): packed snow, driven flat, is duller, bluer and shines; slush, snow with water on it, is grey and wet.
            slush = smoothstep(.12, .50, wet) * min(1.0, weather.y / .30);
            vec3 snow_col = weather_e.rgb;
            snow_col = mix(snow_col, snow_col * vec3(.66, .76, .94), packed_snow * (1.0 - slush));
            snow_col = mix(snow_col, vec3(.38, .42, .49), slush);
            coat = snow_cover * (1.0 - max(slush * .75, packed_snow * (1.0 - slush) * .85));
            albedo = mix(albedo, snow_col, snow_cover);
            albedo = mix(albedo, snow_col * 1.06, mk.a * clamp(weather.y * 1.6, 0.0, 1.0));      // the ridge the tyre pushed up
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
        vec3 native_color = ambient_light() + diffuse_lambert(view_normal, view_position, mtx_view);
        illumination *= clamp(native_color, vec3(.65), vec3(1.2));
    }

    vec3 color = albedo * illumination;
    color += r2_cut2.yzw * cut_hole * .55;
    // The authored sheen of the track's look is what a damp road shows; with the weather system on, a dry road keeps a share of it and
    // a wet one shines more (patchy: puddles), and snow takes it away.
    float sheen = r2_a.z * mix(1.0, mix(weather_c.x, weather_c.y, wet), wx_on) * (1.0 + puddle * wet * .8) * (1.0 - coat);
    if (road_mask > .001 && sheen > .001 && r2_fx.x > .5) {
        // Stylized wet sheen: grazing sky reflection plus elongated reflections of the nearest practical lights.
        float fres = pow(1.0 - max(dot(n, v), 0.0), 4.0);
        vec3 sky_reflect = mix(fog_color.rgb * .55, r2_sky.rgb * 1.25, clamp(refl.y * 2.0, 0.0, 1.0)) * mix(.4, 1.0, step(1.5, r2_fx.x));
        color += road_mask * sheen * ((min(fres, .55) * .30 + .008) * sky_reflect + min(pool_spec * .7, vec3(.30))) * (1.0 - occlusion);
    }
    if (wx_on > .5 && road_mask > .001 && wet_here > .01) {
        // Wet road, stylized: a mirror-like film of sky and horizon that grows with the angle (Fresnel), glints of the practical lights,
        // and a lot more of it in a puddle. The road underneath keeps its colour; the reflection is added on top, never painted over it.
        float ndv = max(dot(n, v), 0.0);
        float fres = pow(1.0 - ndv, 4.0);
        float gloss = mix(.70, 1.0, puddle);
        float overcast = 1.0 - .45 * weather_b.y;
        float rup = clamp(refl.y * 1.7, 0.0, 1.0);
        vec3 horizon = fog_color.rgb * 1.7 + r2_sky.rgb * .55 + vec3(.04);
        vec3 zenith = r2_sky.rgb * 1.9 + vec3(.03);
        float refl_on = step(.5, r2_fx.x);                        // the quality tiers without reflections (PERFORMANCE, LOW): a flat horizon sheen instead of the full mirror
        vec3 env = mix(horizon, zenith, rup * refl_on);
        env = mix(env, vec3(dot(env, vec3(.3333))) * 1.05, weather_b.y * .55) * overcast;
        vec2 rdir = normalize(refl.xz + vec2(.0001));
        float glow_dir = max(max(smoothstep(.45, 1.0, dot(rdir, vec2(-.6755, -.7374))), smoothstep(.45, 1.0, dot(rdir, vec2(-.3429, .9394)))), smoothstep(.45, 1.0, dot(rdir, vec2(.9917, -.1288))));
        env += haze_warm.rgb * glow_dir * haze_warm.w * (1.0 - rup) * 1.6;
        // Without the full mirror the sheen stays (a wet road that turns black is not readable): flat horizon colour, no zenith, glints or rings.
        float amount = (.12 + .88 * fres) * gloss * wet_here * road_mask * (1.0 - coat) * (1.0 - occlusion) * mix(.75, 1.0, refl_on);
        color += env * amount;
        // PERFORMANCE and LOW have no pool glint on standing water: lift the puddle itself with the flat horizon colour, so it is still a lighter patch on dark asphalt.
        color += min(env * .6, vec3(.22)) * (puddle * wet_here * road_mask * (1.0 - coat) * (1.0 - occlusion) * (1.0 - refl_on));
        float glint = pow(max(dot(refl, l), 0.0), mix(70.0, 420.0, puddle)) * smoothstep(-.1, .25, l.y) * (1.0 - weather_b.y * .65);
        color += key_color.rgb * glint * wet_here * road_mask * (.8 + 1.6 * puddle) * (1.0 - occlusion) * refl_on;
        color += min(pool_spec, vec3(.6)) * wet_here * road_mask * (.9 + 1.8 * puddle) * (1.0 - occlusion);
        if (weather_b.z > .02 && refl_on > .5) {
            // Rain on the road: rings spreading from where the drops land, in the puddles and on the wet asphalt; fewer the further away.
            vec2 g = var_world.xz * 2.3;
            vec2 cell = floor(g);
            float rings = 0.0;
            for (int k = 0; k < 4; k++) {
                vec2 c = cell + vec2(float(k & 1), float(k >> 1)) - vec2(.0, .0);
                float h1 = r2_hash(c * 1.37), h2 = r2_hash(c + 17.3), h3 = r2_hash(c * .73 + 3.1);
                float life = fract(weather_b.w * (.7 + .6 * h1) + h2);
                float d = length(g - (c + vec2(h1, h2) * .76 + .12));
                float r = life * .5;
                float ring = (1.0 - smoothstep(.0, .07 + .05 * life, abs(d - r))) * (1.0 - life) * (1.0 - life);
                rings += ring * step(h3, weather_b.z * 1.15 + .12);
            }
            float near = 1.0 - smoothstep(14.0, 42.0, dist);
            color += (env * 1.1 + vec3(.04)) * rings * near * wet_here * road_mask * (.35 + .9 * puddle) * weather_c.w * (1.0 - coat);
        }
    }
    vec3 h = normalize(l + v);
    float nh = max(dot(n, h), 0.0);
    float key_mask = smoothstep(.0, .3, ndl) * (1.0 - occlusion);
    float spec_bloom = 0.0;      // bloom mask share of glossy metal highlights (0 elsewhere)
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
        // Gloss (metal code .5 only, not the brake discs): a stylised environment in the mirror direction. A sharp horizon (dark ground below,
        // bright sky above), a soft band right at the horizon, and the warm stage glows in the same three directions the wet road uses, so lit
        // edges of faceted panels catch a streak. Strongest on grazing facets (fourth-power Fresnel); the hottest part and the key highlight
        // also feed the bloom mask.
        float gloss = code_band(code, .5, .08);
        float fr_gloss = pow(1.0 - max(dot(n, v), 0.0), 4.0);
        float band = exp(-pow((r.y - .06) * 4.5, 2.0));
        float horizon_cut = smoothstep(-.04, .10, r.y);
        vec3 horizon_col = fog_color.rgb * 1.3 + r2_sky.rgb * .55 + vec3(.05);
        vec3 gloss_env = mix(r2_ground.rgb * .45 + vec3(.02), r2_sky.rgb * 1.0 + vec3(.03), horizon_cut) + horizon_col * band * .55;
        vec2 gdir = normalize(r.xz + vec2(.0001));
        float glow_refl = max(max(smoothstep(.45, 1.0, dot(gdir, vec2(-.6755, -.7374))), smoothstep(.45, 1.0, dot(gdir, vec2(-.3429, .9394)))), smoothstep(.45, 1.0, dot(gdir, vec2(.9917, -.1288))));
        gloss_env += haze_warm.rgb * haze_warm.w * glow_refl * (1.0 - smoothstep(.0, .55, r.y)) * 1.3;
        // Two long soft light strips like a studio softbox (one low, one overhead) on the side of the key light; they are what makes a curved or
        // faceted glossy panel show a bright streak instead of a uniform sheen. No texture: the shared material has no environment sampler.
        vec2 rxz = normalize(r.xz + vec2(.0001));
        float key_side = smoothstep(-.3, .8, dot(rxz, normalize(key_dir.xz + vec2(.0001))));
        float box_low = exp(-pow((r.y - .42) * 10.0, 2.0)) * key_side;
        float box_top = exp(-pow((r.y - .80) * 8.0, 2.0)) * (.35 + .65 * key_side);
        vec3 boxes = key_color.rgb * (box_low * .80 + box_top * .50);
        color += gloss_env * (.03 + .40 * fr_gloss) * gloss * (1.0 - occlusion);
        color += boxes * (.05 + .32 * fr_gloss) * gloss * (1.0 - occlusion);
        spec_bloom = gloss * clamp(band * fr_gloss * 1.4 + box_low * fr_gloss * .8 + steel * key_mask * .6, 0.0, 1.0);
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
    // Brake discs glow with the wheel's heat (heat.x, written per wheel by game/core/racers/tyres.lua through view.lua): dull red, then orange, then yellow-white.
    // Emissive, so the bloom mask and the haze treat a hot disc like a lamp. A cold disc (heat 0) is plain steel.
    float hot = disc * smoothstep(.04, .3, heat.x);
    vec3 incandescent = mix(vec3(.62, .06, .01), mix(vec3(1.0, .30, .04), vec3(1.0, .76, .36), smoothstep(.55, 1.0, heat.x)), smoothstep(.12, .6, heat.x));
    color = mix(color, incandescent * (.6 + .9 * heat.x) * hdr.x, hot);
    emissive = max(emissive, hot);
    if (title_stage.x > .001) color = mix(color, title_lighting(color, albedo, n, v, emissive), title_stage.x);

    // Layered haze: denser near the ground, warm toward the painted festival glows.
    float bloom_fade = 1.0;
    float haze_end = haze.y * (1.0 - weather.w * wx_on * weather_d.z);
    if (dist > haze.x) {
        float fog = smoothstep(haze.x, haze_end, dist) * min(max(haze.z, 1.0), haze.z + weather.w * wx_on * weather_d.w);
        fog *= 1.0-atm_fog.x*.75;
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

    float atmosphere_fog=atm_amount(var_world);
    color=atm_tint(color,atmosphere_fog,emissive);
    bloom_fade*=1.0-atmosphere_fog*.6;

    // Gentle grade: slight saturation, violet toe and a soft highlight shoulder.
    float luma = dot(color, vec3(.2126, .7152, .0722));
    vec3 graded = mix(vec3(luma), color, 1.07) + vec3(.008, .004, .02) * (1.0 - smoothstep(0.0, .22, luma));
    // Hue-preserving highlight shoulder: scale by the brightest channel, never clip per channel.
    float peak = max(graded.r, max(graded.g, graded.b));
    if (peak > .78) graded *= (.78 + .22 * (1.0 - exp(-(peak - .78) / .22))) / peak;
    out_fragColor = vec4(mix(color, graded, color_grade.x), max(emissive, spec_bloom * .35) * hdr.y * bloom_fade); // alpha: bloom mask (emissive surfaces, plus the hot highlights of glossy metal)
}
