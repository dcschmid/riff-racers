#version 140
in mediump vec2 sky_uv;
in highp vec3 sky_ray;
uniform samplerCube iron_night;
uniform sky_fs { mediump vec4 cubemap_enabled; highp vec4 menu_sky; mediump vec4 weather; mediump vec4 weather_b; mediump vec4 weather_f; };
out vec4 out_fragColor;
#include "/game/ui/showcase/menu_sky.glsl"
#include "/game/render/atmosphere.glsl"
void main() {
    float height=smoothstep(0.0,0.85,sky_uv.y);
    vec3 color=mix(vec3(.22,.25,.31),vec3(.06,.085,.15),height);
    float haze=exp(-sky_uv.y*7.0);
    float warm=.5+.5*sin(sky_uv.x*12.0);
    color+=vec3(.055,.022,.006)*haze*warm;
    if (cubemap_enabled.x>0.5) color=texture(iron_night,sky_ray).rgb;
    // Cloud cover: the sky dims and goes grey with the cloud amount and the darkness of the weather (neutral while the weather system is off).
    float overcast = weather_b.x * weather_b.y;
    vec3 grey = vec3(dot(color, vec3(.3333))) * vec3(.82, .88, 1.0) * (1.0 - weather.z * .9);
    color = mix(color, mix(color * (1.0 - weather.z * .6), grey, weather_f.y), overcast * weather_f.x);
    float horizon=1.0-smoothstep(.02,.75,abs(normalize(sky_ray).y));
    // The cubemap contains distant landscape too. Dense atmosphere covers
    // that complete backdrop; light haze retains the colourful clear sky.
    float sky_cover=mix(.05,.70,smoothstep(.40,.80,atm_fog.x));
    color=mix(color,atm_color.rgb,atm_fog.x*mix(sky_cover,.98,horizon));
    if (menu_sky.x > .001) color=menu_background(color);
    out_fragColor=vec4(color,0.0);
}
