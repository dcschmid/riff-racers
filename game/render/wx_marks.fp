#version 140
// One ribbon fragment: the amount of each kind of mark in its own channel of the map (additive).
//   r rubber (a dark drift mark)   g water pushed aside (a drier strip on a wet road)   b compacted snow (the asphalt shows through)   a the ridge of snow beside it
in mediump vec2 var_uv;
in mediump vec4 var_c;
out vec4 out_fragColor;
void main() {
    float x = abs(var_uv.x * 2.0 - 1.0);
    float core = 1.0 - smoothstep(.50, 1.0, x);
    float edge = smoothstep(.45, .80, x) * (1.0 - smoothstep(.88, 1.0, x));
    float streak = .82 + .18 * sin(var_uv.y * 23.0 + var_uv.x * 5.0);           // faint tread pattern along the ribbon
    float a = var_c.y;
    vec4 o = vec4(0.0);
    if (var_c.x < .5) o.r = core * a * streak * (.75 + .25 * var_c.z);
    else if (var_c.x < 1.5) o.g = core * a;
    else { o.b = core * a * streak; o.a = edge * a; }
    out_fragColor = o;
}
