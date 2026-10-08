// Main-menu-only venue skyline. Drawn in the existing sky pass, behind all 3D geometry.
float venue_hash(float x) { return fract(sin(x*127.1)*43758.5453); }
vec3 menu_background(vec3 original) {
    vec2 uv=sky_uv;
    float aspect=max(menu_sky.z,1.0), t=menu_sky.y;
    vec3 cyan=vec3(.04,.85,1.0), pink=vec3(1.0,.06,.65), orange=vec3(1.0,.48,.08);
    float horizon=.50;
    vec3 color=mix(vec3(.025,.027,.075),vec3(.009,.012,.034),smoothstep(.35,1.0,uv.y));
    float venue=smoothstep(.30,.48,uv.x);
    float p=uv.x*aspect*12.0;
    float block=floor(p), local=fract(p), height=.19+.32*venue_hash(block+3.0);
    float roof=horizon+height;
    float silhouette=step(local,.66)*step(horizon,uv.y)*step(uv.y,roof);
    color=mix(color,vec3(.016,.019,.043),silhouette*venue);
    vec3 hue=mix(cyan,pink,step(.42,venue_hash(block)));
    hue=mix(hue,orange,step(.77,venue_hash(block)));
    float lamp=exp(-pow((local-.14)*150.0,2.0));
    float lamp_halo=exp(-pow((local-.14)*18.0,2.0));
    float vertical=step(horizon+.028,uv.y)*step(uv.y,roof-.025);
    color+=hue*(lamp*.40+lamp_halo*.03)*vertical*venue;
    vec2 cell=vec2(fract(p*18.0),fract((uv.y-horizon)*90.0));
    float windows=step(.24,cell.x)*step(cell.x,.63)*step(.27,cell.y)*step(cell.y,.67);
    float lit=step(.70,venue_hash(floor(p*18.0)+floor(uv.y*90.0)*31.0));
    float flicker=.85+.08*sin(t*.23+block*2.0);
    color+=mix(vec3(.16,.13,.36),orange*.25,venue_hash(block+7.0))*windows*lit*silhouette*venue*flicker;
    // A soft festival horizon and restrained graphic light response below it.
    color+=mix(pink,cyan,smoothstep(.4,.9,uv.x))*exp(-pow((uv.y-horizon)*9.0,2.0))*.037*venue;
    color+=hue*lamp_halo*exp(-pow((uv.y-horizon+.12)*9.0,2.0))*.018*venue;
    return mix(original,color,menu_sky.x);
}
