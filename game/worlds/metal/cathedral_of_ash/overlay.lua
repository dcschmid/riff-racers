-- CATHEDRAL CIRCUIT (track id cathedral_of_ash): per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    -- Authored birds-eye zoom into the actual starting straight; world-space metres.
    intro={grid_side=7.2,paths={{{position={-12,125,-20},target={0,0,-12},fov=70},{position={3,14,-43},target={0,3,-4},fov=58}},{{position={12,135,-24},target={0,0,-12},fov=70},{position={-3,14,-45},target={0,3,-4},fov=58}}},fog_path={{position={0,38,-16},target={0,0,-12},fov=58},{position={3,11,-35},target={0,2,-10},fov=58}}},

    music={bpm=74,beats_per_section=8,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=6},
    groove={routes={cloister=14,gallery=22}},
    audio=overlay.replace(require "game.content.audio.worlds.cathedral_of_ash"),
    environment={
        sky={.14,.16,.28},
        accent={.62,.46,1.0},
        -- Rendering 2.0 look: a moonlit gothic ruin at the blue hour. Dark, but every surface keeps form: lifted blue-violet shadows, a cool hemisphere, a stone road that the shader
        -- recognises (road_color = palette.asphalt) and wet-sheen reflections of the torches, warm gold only where fire or glass is. Same technology as the other tracks, different numbers.
        look={
            exposure=1.13,saturation=.94,contrast=1.12,shoulder=.80,vignette=.18,
            bloom_intensity=.72,bloom_threshold=.10,bloom_knee=.14,bloom_gain=1.25,bloom_tint={.84,.88,1.0},
            emissive_gain=2.1,hdr_white=.30,
            shadow_tint={.03,.035,.10,1},highlight_tint={.92,.94,1.0,.28},
            hemi=.40,sky_light={.26,.29,.44},ground_light={.24,.20,.22},sky_reflect=.55,
            ground_noise=.32,road_color={.27,.28,.36},road_tolerance=.05,road_detail=.20,road_sheen=.70,road_tone={1.0,1.0,1.0},
            sun_scatter=.45,sun_tint={.62,.72,1.0},sun_exponent=4,
            rim_color={.55,.66,1.0},rim_strength=.30,
            shadow_strength=.42,
        },
        life=require "game.worlds.metal.cathedral_of_ash.life",
        section_energy={intro=.18,verse=.4,chorus=.8,solo=.9,final_chorus=1,outro=.3},
        gain_pulse=.06,
        -- Moonlight: a cool blue-white key high in the north-east, blue-violet shade and fill; torches and braziers give the warm pools.
        lighting={
            key_dir={.38,.62,.68},key_color={.74,.80,.96},shade_color={.22,.23,.34},fill_color={.25,.25,.36},
            haze_warm={.40,.32,.50,0},haze={start=45,finish=340,max=.62},
            rules={
                [KIT.."cath-brazier.glb"]={offset={0,3.4,0},color={1,.72,.32},radius=11,intensity=2.4,priority=1.4,flicker=.03},
                [KIT.."cath-torch.glb"]={offset={0,3.8,0},color={1,.72,.32},radius=8,intensity=1.7,priority=1.0,flicker=.03},
                [KIT.."cath-nave-arch.glb"]={offset={0,21,0},color={1,.68,.34},radius=20,intensity=2.0,priority=1.7,flicker=.1,music={energy=.2,pulse=.1}},
                [KIT.."cath-start-gantry.glb"]={offset={0,7,2},color={1,.64,.32},radius=24,intensity=2.4,priority=3,music={energy=.3,pulse=.2}},
                [KIT.."cath-rose-wall.glb"]={offset={0,12,12},color={1,.70,.46},radius=34,intensity=2.4,priority=3,music={energy=.3,pulse=.15}},
                [KIT.."cath-statue.glb"]={offset={0,26,6},color={1,.74,.40},radius=44,intensity=2.4,priority=2.8,music={energy=.3,pulse=.15}},
                [KIT.."cath-bell-tower.glb"]={offset={0,8,16},color={1,.68,.34},radius=34,intensity=2.2,priority=2.6,music={energy=.3,pulse=.15}},
                [KIT.."cath-cloister-gate.glb"]={offset={0,4,2},color={.50,.76,1},radius=12,intensity=1.2,priority=2.2},
                [KIT.."cath-well.glb"]={offset={0,3,0},color={.42,.70,1},radius=11,intensity=1.7,priority=1.8},
                [KIT.."cath-pit-gantry-entry.glb"]={offset={0,6,1},color={1,.52,.26},radius=15,intensity=2.0,priority=2.6},
                [KIT.."cath-pit-gantry-exit.glb"]={offset={0,6,1},color={.52,1,.64},radius=13,intensity=1.8,priority=2.4},
                [KIT.."cath-pit-lamp.glb"]={offset={0,10,0},color={1,.72,.42},radius=13,intensity=1.5,priority=1.2},
            },
        },
    },
}
