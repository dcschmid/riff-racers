#version 140
in mediump vec2 screen_uv;
uniform sampler2D scene_texture;
uniform post_uniforms { mediump vec4 post_settings; };
out vec4 out_fragColor;
vec3 bright(vec2 uv) {
    vec3 c=texture(scene_texture,uv).rgb;
    float high=max(c.r,max(c.g,c.b));
    return c*max(high-.9,0.0)*smoothstep(.28,.5,c.g);
}
void main() {
    vec3 color=texture(scene_texture,screen_uv).rgb;
    if (post_settings.z>0.0) {
        vec2 d=post_settings.xy*4.0;
        vec3 halo=bright(screen_uv+vec2(d.x,0))+bright(screen_uv-vec2(d.x,0));
        halo+=bright(screen_uv+vec2(0,d.y))+bright(screen_uv-vec2(0,d.y));
        color+=halo*post_settings.z;
    }
    float luma=dot(color,vec3(.2126,.7152,.0722));
    vec3 graded=mix(vec3(luma),color,.98)*vec3(.995,1.0,1.012);
    color=mix(color,graded,post_settings.w);
    out_fragColor=vec4(color,1.0);
}
