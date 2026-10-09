// Title/Main Menu response on existing geometry. No textures, targets or extra render passes.
vec3 title_lighting(vec3 color, vec3 albedo, vec3 n, vec3 v, float emissive) {
    float t = title_stage.y;
    vec3 cyan = vec3(.04,.85,1.0), pink = vec3(1.0,.06,.58), warm = vec3(1.0,.48,.06);
    float rim = smoothstep(.55,.94,1.0-max(dot(n,v),0.0));
    // Selective steel/speaker edge definition rather than a glow on every surface.
    float edge = max(code_band(var_color.a,.5,.08),step(12.5,abs(var_world.x))*.5);
    color += mix(cyan,pink,smoothstep(-8.0,12.0,var_world.x))*rim*edge*.24*(1.0-emissive);
    // The existing checker wall becomes a dot-matrix LED wall; its geometry/gaps remain visible.
    if (emissive > .5 && var_world.z < -9.1 && var_world.y > 4.4 && var_world.y < 11.8) {
        vec2 cell = fract(var_world.xy*5.0)-.5;
        float dot_led = 1.0-smoothstep(.21,.42,length(cell));
        float phase = .5+.5*sin(var_world.x*.32+var_world.y*.7-t*.6);
        vec3 led = mix(pink,warm,phase);
        if (title_stage.w > .001) {
            float tile=mod(floor(var_world.x*.65)+floor(var_world.y*.65),4.0);
            vec3 venue=tile<1.0 ? cyan*.78 : tile<2.0 ? vec3(.42,.12,1.0) : tile<3.0 ? pink : warm;
            led=mix(led,venue,title_stage.w*.82);
        }
        color = led*(.27+.68*dot_led)*(.83+.08*sin(t*.8+var_world.x*.4));
    }
    // Central physical panel (separate model): quiet grid with one bright moving waveform.
    if (title_stage.z > .5 && n.z > .5 && var_world.z > 7.1 &&
        abs(var_world.x) < 2.9 && var_world.y > 7.4 && var_world.y < 10.7) {
        float x=var_world.x, y=var_world.y-8.94;
        float envelope=exp(-x*x*.55);
        float wave=(sin(x*6.5-t*.8)*.62+sin(x*13.0+t*.5)*.2)*envelope;
        wave*=1.0+.22*title_stage.w;
        float d=abs(y-wave);
        float core=1.0-smoothstep(.035,.065,d);
        float halo=exp(-d*d*35.0);
        vec2 gridline=abs(fract(var_world.xy*5.0)-.5);
        float grid=step(.46,max(gridline.x,gridline.y));
        vec3 ink=vec3(.016,.025,.07)+vec3(.025,.03,.07)*grid;
        vec3 hue=mix(cyan,warm,smoothstep(-2.6,2.6,x));
        hue=mix(hue,mix(vec3(1.0,.22,.12),vec3(1.0,.68,.10),smoothstep(-2.6,2.6,x)),title_stage.w*.8);
        color=ink+hue*(core*(.9+.15*title_stage.w*comfort.y)+halo*.18*comfort.y);
    }
    if (title_stage.w > .001 && emissive > .5 && var_world.y < 2.2) {
        color=mix(color,mix(cyan,pink,smoothstep(-12.0,12.0,var_world.x))*.85,title_stage.w*.72);
    }
    // Main-menu floor response is graphic light, not a mirrored render target.
    if (title_stage.w > .001 && var_world.y < 2.0 && n.y > .5) {
        float stripe = exp(-pow((var_world.z-8.0)*2.8,2.0));
        vec3 hue = mix(cyan,pink,smoothstep(-12.0,12.0,var_world.x));
        color += hue*stripe*.18*title_stage.w;
    }
    return color;
}
