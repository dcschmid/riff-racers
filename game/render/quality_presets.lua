-- Rendering 2.0 quality tiers: the single place where every visual cost parameter is defined.
-- Presentation only: no tier or adaptation step may touch physics, AI, race timing or handling.
--
--   render_scale      3D internal resolution factor (maximum; dynamic resolution works below it)
--   dyn_min           lowest scale dynamic resolution may reach
--   shadow            0 none | 1 kart contact shadows only | 2 real shadow map (sun) + contact shadows
--   shadow_size       shadow map texels (square)       shadow_distance  metres covered around the camera focus
--   shadow_rate       the (static) casters are redrawn every N frames; the map keeps its own matrix in between
--   lights            practical light pools evaluated per pixel (1..6)
--   particles/smoke/fire/sparks   density multipliers of the particle emitters (1 = authored)
--   rain              share of the weather volume (rain or snow, drawn on the GPU: game/render/weather_fx.lua) that is drawn, never below .4 so a low tier shows less rain, not none; and of the
--                     old precipitation emitters of a track with its own always-on weather (0 none; 1 = three; above 1 adds a fourth)
--   marks_size        texels of the road-marks map (tyre marks, game/render/marks_pass.lua): 512 | 1024 | 2048 (the map covers 72 m around the followed kart)
--   storm             fraction of the distant lightning bolts (tf-bolt-*) that strike
--   deco              fraction of the decorative machinery (rotating gears, fans, manipulator arms) that runs
--   crowd             share of the people on every stand and terrace (game/render/crowd.vp)      crowd_rate  how often per second a stand takes the light of the music and its reaction to an event
--   prop_distance     draw distance multiplier of animated scenery   lod_bias  LOD distance multiplier
--   bloom             0 off | 1..4 (resolution and blur width)     atmosphere  1 distance haze | 2 + sun scatter in the haze | 3 + 1.6x stronger scatter
--   reflections       0 off | 1 stylized road sheen | 2 + sky/environment reflection on metal and road
--   msaa              scene target sample count (1, 2 or 4; resolved automatically by the engine)
--   aa                0 none | 1 edge-aware (FXAA lite) | 2 full FXAA      hdr  16-bit float scene target
--   sharpen           contrast-adaptive sharpening applied when upscaling      surface_detail  material accents and light pools
--   reactions         character animation budget (game/core/reactions/level.lua): 1 collisions and finishes only | 2 + passes, duels, start | 3 everything
local M={ORDER={"PERFORMANCE","LOW","MEDIUM","HIGH","ULTRA"}}
M.tiers={
    PERFORMANCE={reactions=1,fog_detail=0,marks_size=512,render_scale=.70,dyn_min=.60,shadow=1,shadow_size=0,shadow_distance=0,shadow_rate=1,lights=2,
        particles=.35,smoke=.30,fire=.50,sparks=.35,rain=0,deco=0,storm=.35,crowd=.35,crowd_rate=8,prop_distance=.60,lod_bias=.60,
        bloom=0,atmosphere=1,reflections=0,msaa=1,aa=0,hdr=false,sharpen=.45,surface_detail=true},
    LOW={reactions=1,fog_detail=1,marks_size=512,render_scale=.80,dyn_min=.68,shadow=2,shadow_size=1024,shadow_distance=30,shadow_rate=3,lights=3,
        particles=.50,smoke=.45,fire=.70,sparks=.50,rain=.34,deco=.3,storm=.5,crowd=.50,crowd_rate=12,prop_distance=.75,lod_bias=.75,
        bloom=1,atmosphere=1,reflections=0,msaa=1,aa=1,hdr=false,sharpen=.35,surface_detail=true},
    MEDIUM={reactions=2,fog_detail=1,marks_size=1024,render_scale=.90,dyn_min=.75,shadow=2,shadow_size=2048,shadow_distance=50,shadow_rate=3,lights=4,
        particles=.70,smoke=.65,fire=.85,sparks=.70,rain=.67,deco=.6,storm=.65,crowd=.70,crowd_rate=20,prop_distance=.90,lod_bias=.90,
        bloom=2,atmosphere=2,reflections=1,msaa=1,aa=2,hdr=true,sharpen=.25,surface_detail=true},
    HIGH={reactions=3,fog_detail=2,marks_size=1024,render_scale=1,dyn_min=.85,shadow=2,shadow_size=2048,shadow_distance=80,shadow_rate=2,lights=6,
        particles=1,smoke=1,fire=1,sparks=1,rain=1,deco=1,storm=.8,crowd=1,crowd_rate=30,prop_distance=1,lod_bias=1,
        bloom=3,atmosphere=2,reflections=1,msaa=2,aa=1,hdr=true,sharpen=0,surface_detail=true},
    ULTRA={reactions=3,fog_detail=2,marks_size=2048,render_scale=1,dyn_min=.90,shadow=2,shadow_size=3072,shadow_distance=120,shadow_rate=2,lights=6,
        particles=1.25,smoke=1.25,fire=1.25,sparks=1.25,rain=1.34,deco=1,storm=1,crowd=1,crowd_rate=60,prop_distance=1.25,lod_bias=1.3,
        bloom=4,atmosphere=3,reflections=2,msaa=4,aa=0,hdr=true,sharpen=0,surface_detail=true},
}
-- AUTO never picks ULTRA by itself (it is an explicit choice) and starts conservatively.
M.AUTO_FIRST,M.AUTO_LAST,M.AUTO_START=1,4,"MEDIUM"
-- Pressure steps beyond resolution, in the order AUTO sheds cost: distant particles, shadow reach,
-- distant light budget, crowd update rate, distant scenery. Each is cumulative.
M.pressure=function(index,p)
    if index==1 then p.particles=p.particles*.6;p.smoke=p.smoke*.6;p.sparks=p.sparks*.6;p.rain=(p.rain or 0)*.6
    elseif index==2 then p.shadow_distance=math.floor(p.shadow_distance*.7)
    elseif index==3 then p.lights=math.max(2,p.lights-1)
    elseif index==4 then p.crowd_rate=math.max(6,math.floor(p.crowd_rate*.5))
    elseif index==5 then p.prop_distance=p.prop_distance*.75;p.lod_bias=p.lod_bias*.8 end
end
M.PRESSURE_STEPS=5
return M
