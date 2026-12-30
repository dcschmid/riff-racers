// The gusts of Frostfire Run (Sprint 6 F05-T10 and F05-T12): the vertex program that spindrift.vp (blown snow on the High Road) and cinders.vp (embers and ash in the basalt bend) share. The including file declares the attributes, the
// uniforms steam_run and steam_cfg and these constants: LEAD, WAY, SHOW, FAST_MIN/_MAX, CREEP_WAY, CREEP_MIN/_MAX, EDGE, DIVE, DIVE_CREEP. x of the frame runs with the wind.
void main() {
    vec2 corner = vec2(texcoord0.x, 1.0 - texcoord0.y);
    float snake = 1.0 - step(.05, position.y);
    float r1 = color.r, r2 = color.g, r3 = color.b, r4 = color.a;
    float cloud = (1.0 - snake) * (1.0 - step(.2, r2));
    float born = snake > .5 ? mix(steam_cfg.z, steam_run.z, r1) : steam_run.z - LEAD + r1 * (steam_run.w - steam_run.z + LEAD);
    float cycles = (steam_run.x - born) / steam_run.y;
    float age = fract(cycles) * steam_run.y;
    float turn = fract(floor(cycles) * .618 + r3);                  // another random number every cycle: no two gusts look the same
    float speed = snake > .5 ? mix(CREEP_MIN, CREEP_MAX, r2) : mix(FAST_MIN, FAST_MAX, r4) * mix(1.0, .72, cloud);
    float life = (snake > .5 ? CREEP_WAY : WAY) / speed;
    if (cycles < 0.0 || age >= life || r4 > steam_cfg.x) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); var_uv = vec2(0.0); var_a = vec4(0.0); atm_world = vec3(0.0); return; }
    float k = age / life;
    float way = speed * age;
    vec3 p = position.xyz + vec3(way, 0.0, (turn - .5) * .8);
    float wave = p.x * 1.4 + turn * 6.2831;
    p.z += sin(wave) * mix(.16, .30, snake);
    float over = max(0.0, p.x - EDGE);                              // behind the edge there is no deck: the snow dives
    float dive = snake > .5 ? DIVE_CREEP : DIVE;
    p.y = snake > .5 ? .07 + .04 * sin(wave * 1.7) : mix(position.y, position.y * .55 + .10, smoothstep(0.0, .45, k)) + .05 * sin(wave * 1.3);
    if (snake < .5) p.y = max(p.y, .22);
    p.y -= dive * over * over;
    vec3 dir = normalize(vec3(1.0, -2.0 * dive * over, cos(wave) * 1.4 * mix(.16, .30, snake)));
    float len = snake > .5 ? mix(.45, .95, r3) : mix(.55, 1.25, r3) * mix(1.0, .75, cloud);                  // half the length
    float wide = snake > .5 ? mix(.05, .10, turn) : mix(mix(.028, .070, turn), mix(.36, .66, turn), cloud);          // half the width
    float alpha = snake > .5 ? .62 * smoothstep(0.0, .25, k) * (1.0 - smoothstep(.65, 1.0, k)) : mix(.85, .50, cloud) * smoothstep(SHOW, SHOW + 1.3, p.x) * (1.0 - smoothstep(.6, 1.0, k));
    vec3 at = (mtx_world * vec4(p, 1.0)).xyz;
    vec3 along = normalize(mat3(mtx_world) * dir);
    vec3 eye = -(transpose(mat3(mtx_view)) * mtx_view[3].xyz);
    vec3 look = at - eye;
    float far = length(look);
    vec3 across = normalize(cross(along, look / max(far, .001)) + vec3(0.0, .0001, 0.0));
    wide = max(wide, far * .0011);                                  // never thinner than about a pixel and a half at 720p: the gust must be seen from the fork
    vec3 world = at + along * corner.x * len + across * corner.y * wide;
    atm_world = world;
    gl_Position = view_proj * vec4(world, 1.0);
    var_uv = corner;
    var_a = vec4(alpha * steam_cfg.y * smoothstep(1.5, 4.0, far), k, turn, cloud);
}
