#version 140
in mediump vec2 sky_uv;
in highp vec3 sky_ray;
uniform samplerCube iron_night;
uniform sky_fs { mediump vec4 cubemap_enabled; highp vec4 menu_sky; };
out vec4 out_fragColor;
#include "/game/ui/showcase/menu_sky.glsl"
void main() {
    float height=smoothstep(0.0,0.85,sky_uv.y);
    vec3 color=mix(vec3(.22,.25,.31),vec3(.06,.085,.15),height);
    float haze=exp(-sky_uv.y*7.0);
    float warm=.5+.5*sin(sky_uv.x*12.0);
    color+=vec3(.055,.022,.006)*haze*warm;
    if (cubemap_enabled.x>0.5) color=texture(iron_night,sky_ray).rgb;
    if (menu_sky.x > .001) color=menu_background(color);
    out_fragColor=vec4(color,1.0);
}
