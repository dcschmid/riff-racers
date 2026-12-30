#version 140
// Tinted lenses of a driver: premultiplied, drawn with the soft quads after the opaque world (world_pass.lua, tag "steam": depth-tested, no depth writes, bloom mask untouched).
in mediump vec4 var_color;
in highp vec3 var_world;
in mediump vec3 var_world_normal;
out vec4 out_fragColor;
uniform fs_uniforms { mediump vec4 glass; mediump vec4 fog_color; };
void main() {
    float light = .62 + .38 * clamp(normalize(var_world_normal).y * .5 + .5, 0.0, 1.0);
    out_fragColor = vec4(var_color.rgb * light * glass.x, glass.x);
}
