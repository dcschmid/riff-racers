#version 140
uniform fs_uniforms { mediump vec4 color; };
out vec4 out_fragColor;
void main() { out_fragColor = color; }
