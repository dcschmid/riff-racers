-- IRON CHORUS: per-track overrides over the shared Metal world (see game/core/overlay.lua).
-- Bright stylized daylight: warm sun from behind the start grid, cool violet-blue shadows and a pale warm haze.
-- Practical light pools are shader-only accents; the hottest sources (stage, gate, presses, furnaces) rank highest.
local KIT="assets/processed/metal/"
return {
    -- Authored birds-eye zoom into the actual starting straight; world-space metres.
    intro={grid_side=7.2,paths={{{position={-10,115,-20},target={0,0,-12},fov=70},{position={4,13,-42},target={0,3,-4},fov=58}},{{position={12,125,-24},target={0,0,-12},fov=70},{position={-3,14,-44},target={0,3,-4},fov=58}}},fog_path={{position={0,38,-16},target={0,0,-12},fov=58},{position={3,11,-35},target={0,2,-10},fov=58}}},

    groove={routes={backstage=16,amp=8}},
    camera={snap_distance=25},                      -- recovery teleports (off-track watchdog, falls) cut instead of gliding
    environment={
        sky={.90,.80,.74},
        accent={1,.30,.08},
        -- Rendering 2.0 look: bright outdoor festival. Same technology as every track, different numbers (see docs/RENDERING_2_0.md).
        look={
            exposure=1.03,saturation=1.16,contrast=1.07,shoulder=.82,vignette=.09,
            bloom_intensity=.75,bloom_threshold=.10,bloom_knee=.14,bloom_gain=1.2,bloom_tint={1,.93,.84},
            emissive_gain=2.0,hdr_white=.35,
            shadow_tint={.03,.02,.07,1},highlight_tint={1.0,.96,.90,.35},
            hemi=.12,sky_light={.34,.50,.86},ground_light={.50,.33,.20},sky_reflect=.65,
            ground_noise=.20,road_color={.48,.46,.49},road_tolerance=.07,road_detail=.12,road_sheen=.40,road_tone={.70,.69,.76},
            sun_scatter=.45,sun_tint={1,.82,.55},sun_exponent=5,
            rim_color={.45,.62,1},rim_strength=.28,
            shadow_strength=.78,
            -- Painted zones: the Guitar Bridge neck reads as a fretboard (rosewood, gold frets at real spacing, pearl inlays, strings).
            -- Shortcut corridors: diamond-plate steel instead of a flat black wedge; the Backstage hall is an interior (darker, warmer).
            cut_color={.13,.135,.155},cut_tolerance=.05,cut_style=1,
            zones={{style=1,x=-7,z=387.4,yaw=1.5586,length=100,width=18,ymin=9.4,ymax=14.5,scale=200},
                   {style=3,x=154.1,z=117.0,yaw=2.3807,length=46,width=18,ymin=-1,ymax=13,scale=.50,warmth=.65}},
        },
        lighting={
            key_dir={-.30,.78,-.55},key_color={1.0,.93,.80},shade_color={.52,.54,.76},fill_color={.20,.22,.30},
            haze_warm={.95,.78,.60,0},haze={start=110,finish=640,max=.46},
            rules={
                [KIT.."main-stage-titan.glb"]={offset={0,10,16},color={1,.52,.30},radius=44,intensity=3.2,priority=3.5,music={energy=.4,pulse=.2}},
                [KIT.."forge-wall-a.glb"]={offset={-3.2,3.5,3},color={1,.50,.12},radius=13,intensity=2.3,priority=2.1,flicker=.12},
                [KIT.."forge-wall-b.glb"]={offset={0,5,4},color={1,.55,.16},radius=12,intensity=1.8,priority=1.6},
                [KIT.."forge-press-frame.glb"]={offset={0,4,3},color={1,.50,.12},radius=13,intensity=2.4,priority=2.3,flicker=.1,music={energy=.35,pulse=.3}},
                [KIT.."forge-furnace.glb"]={offset={0,2,9},color={1,.46,.10},radius=15,intensity=2.6,priority=2,flicker=.12},
                [KIT.."forge-gantry.glb"]={offset={0,5,0},color={1,.62,.2},radius=14,intensity=2.2,priority=2.2},
                [KIT.."lava-pool.glb"]={offset={0,1.5,0},color={1,.45,.10},radius=16,intensity=2.2,priority=1.3,flicker=.1},
                [KIT.."jump-arch.glb"]={offset={0,6,0},color={1,.86,.52},radius=20,intensity=2.2,priority=2.4,music={energy=.3,pulse=.25}},
                [KIT.."backstage-hall.glb"]={offset={0,3,0},color={1,.70,.26},radius=16,intensity=2.4,priority=2.2,music={energy=.2,pulse=.15}},
                [KIT.."giant-guitar.glb"]={offset={0,6,20},color={1,.34,.42},radius=20,intensity=2.0,priority=2.2,music={energy=.35,pulse=.2}},
                [KIT.."speaker-tower-giant-c.glb"]={offset={0,4,6},color={1,.60,.30},radius=11,intensity=1.6,priority=1.2},
                [KIT.."flame-brazier-tower.glb"]={offset={0,3,3.4},color={1,.60,.20},radius=9,intensity=1.8,priority=1,flicker=.15},
                [KIT.."amp-wall-a.glb"]={offset={0,3,8},color={1,.62,.30},radius=11,intensity=1.3,priority=1},
                [KIT.."amp-wall-b.glb"]={offset={0,3,8},color={.74,.56,1.0},radius=11,intensity=1.3,priority=1},
            },
        },
    },
}
