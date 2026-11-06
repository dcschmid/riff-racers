// Original analytic fog: metres, Y-up. Shared by world, heroes and transparent FX.
// No depth texture, fullscreen overlay, raymarching, fog geometry or extra draw.
uniform atmosphere_uniforms {
    highp vec4 atm_camera;
    highp vec4 atm_fog;       // density, start, end, haze amount
    mediump vec4 atm_color;
    highp vec4 atm_height;    // height, falloff, ground amount, quality detail
    highp vec4 atm_safety;    // near clear, reaction distance, local cap, reaction opacity cap
    highp vec4 atm_zone[4];   // centre xyz, horizontal radius
    highp vec4 atm_shape[4];  // vertical radius, amount, extinction / metre
};
// Integral of (1-r^2)^2 through a soft ellipsoid. Zero value AND slope at its
// boundary: no rectangle edges or intersecting alpha cards, even from inside.
highp float atm_primitive(highp float t) {
    // Normalized chord coordinates stay in [-1,1]. Avoid u^5 and tiny A^2
    // intermediates that can overflow/underflow on relaxed-precision GPUs.
    highp float t2=t*t;
    return t*(1.0+t2*(-2.0/3.0+.2*t2));
}
highp float atm_bank(highp vec3 origin, highp vec3 ray, highp float distance, highp vec4 zone, highp vec4 shape) {
    if (shape.y<.001) return 0.0;
    highp vec3 size=max(vec3(zone.w,shape.x,zone.w),vec3(.01));
    highp vec3 p=(origin-zone.xyz)/size;
    highp vec3 d=ray/size;
    highp float a=max(dot(d,d),.000001);
    highp float centre=-dot(p,d)/a;
    highp vec3 closest=p+d*centre;
    highp float h=1.0-dot(closest,closest);
    if (!(h>0.0)) return 0.0;
    highp float half_chord=sqrt(h/a);
    highp float entry=max(atm_safety.x,centre-half_chord);
    highp float exit=min(distance,centre+half_chord);
    if (!(exit>entry)) return 0.0;
    highp float lo=clamp((entry-centre)/half_chord,-1.0,1.0);
    highp float hi=clamp((exit-centre)/half_chord,-1.0,1.0);
    highp float integral=max(0.0,h*h*half_chord*(atm_primitive(hi)-atm_primitive(lo)));
    return integral*shape.y*shape.z;
}
highp float atm_amount(highp vec3 world) {
    if (atm_fog.x+atm_height.z<.001) return 0.0;
    highp vec3 delta=world-atm_camera.xyz;
    highp float distance=length(delta);
    if (!(distance>atm_safety.x)) return 0.0;
    highp vec3 ray=delta/max(distance,.001);
    highp float height=atm_height.w>.5 ? exp(-max(world.y-atm_height.x,0.0)*atm_height.y) : 1.0;
    // Height adds variation, but tall scenery must also disappear into dense
    // landscape fog. Local banks supply the stronger ground-only component.
    highp float fog=smoothstep(atm_fog.y,atm_fog.z,distance)*atm_fog.x*(.85+.15*height);
    highp float tau=0.0;
    if (atm_height.z>.001 && atm_height.w>.5) {
        for (int i=0;i<4;i++) {
            if (atm_height.w<1.5 && i>=2) break;
            tau+=atm_bank(atm_camera.xyz,ray,distance,atm_zone[i],atm_shape[i]);
        }
    }
    highp float local_fog=min(atm_safety.z,1.0-exp(-tau));
    // Fog onset is not visibility distance. Allow visible mid-distance fog,
    // preserving contrast throughout the shared speed/reaction envelope.
    highp float ceiling=mix(atm_safety.w,.96,smoothstep(atm_safety.y,atm_safety.y*1.8,distance));
    return min(ceiling,1.0-(1.0-fog)*(1.0-local_fog));
}
vec3 atm_tint(vec3 color, float amount, float emissive) {
    color=mix(color,vec3(dot(color,vec3(.2126,.7152,.0722))),amount*atm_fog.w*.12);
    // Keep nearby guidance lights clear; distant emissive scenery must still
    // recede into actual fog rather than remaining fully saturated cut-outs.
    return mix(color,atm_color.rgb,amount*(1.0-.45*emissive*(1.0-amount)));
}
vec3 atm_shade(vec3 color, vec3 world, float emissive) {
    return atm_tint(color,atm_amount(world),emissive);
}
