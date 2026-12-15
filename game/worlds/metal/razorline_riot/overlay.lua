-- RAZORLINE RIOT: per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    -- Authored birds-eye zoom into the actual starting straight; world-space metres.
    intro={grid_side=7.2,paths={{{position={10,105,-20},target={0,0,-12},fov=70},{position={-3,12,-40},target={0,3,-4},fov=58}},{{position={-12,115,-24},target={0,0,-12},fov=70},{position={3,13,-42},target={0,3,-4},fov=58}}},fog_path={{position={0,38,-16},target={0,0,-12},fov=58},{position={3,11,-35},target={0,2,-10},fov=58}}},

    music={bpm=176,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=4},
    groove={routes={catwalk_cut=18,cutline=14}},
    audio=overlay.replace(require "game.content.audio.worlds.razorline_riot"),
    environment={
        sky={.30,.12,.28},
        accent={.95,.07,.12},
        -- Rendering 2.0 look: thrash / punk industrial night. Same technology as Iron Chorus, different numbers.
        look={
            exposure=.95,saturation=1.04,contrast=1.20,shoulder=.78,vignette=.22,
            bloom_intensity=.78,bloom_threshold=.08,bloom_knee=.12,bloom_gain=1.35,bloom_tint={1,.62,.50},
            emissive_gain=2.3,hdr_white=.30,
            shadow_tint={.05,0,.09,1},highlight_tint={1.0,.80,.70,.40},
            hemi=.14,sky_light={.30,.13,.34},ground_light={.45,.14,.10},sky_reflect=.45,
            ground_noise=.30,road_color={.27,.27,.32},road_tolerance=.05,road_detail=.16,road_sheen=.55,road_tone={.95,.92,1.0},
            sun_scatter=.5,sun_tint={1,.35,.25},sun_exponent=4,
            rim_color={1,.25,.20},rim_strength=.32,
            shadow_strength=.55,
        },
        life=require "game.worlds.metal.razorline_riot.life",
        section_energy={intro=.2,verse=.45,chorus=.9,solo=1,final_chorus=1,outro=.35},
        solo_energy={intro=.65,verse=.6,chorus=.8,solo=1.2,final_chorus=1,outro=.6},
        gain_pulse=.09,
        -- Riot dusk: rose-magenta key from the setting sun behind the arena, violet shade, plum fill and a hot fire glow.
        lighting={
            key_dir={.30,.66,.62},key_color={1.0,.78,.70},shade_color={.60,.42,.68},fill_color={.36,.27,.43},
            haze_warm={.70,.22,.24,0},haze={start=70,finish=520,max=.55},
            rules={
                [KIT.."riot-gantry.glb"]={offset={0,6,9},color={1,.52,.40},radius=22,intensity=1.9,priority=3.2,music={energy=.4,pulse=.25}},
                [KIT.."riot-stand-e.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-f.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-e-b.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-e-c.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-f-b.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-f-c.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-e-d.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."riot-stand-f-d.glb"]={offset={0,3.5,-3},color={1,.62,.36},radius=15,intensity=1.5,priority=1.4},
                [KIT.."razor-bridge-gate.glb"]={offset={0,12,-3},color={1,.45,.40},radius=22,intensity=1.7,priority=2.6,music={energy=.4,pulse=.25}},
                [KIT.."riot-core-wall-furnace.glb"]={offset={0,3.2,-3.5},color={1,.50,.20},radius=15,intensity=1.9,priority=2.3,music={energy=.35,pulse=.2}},
                [KIT.."riot-core-rig.glb"]={offset={0,6.0,0},color={1,.82,.56},radius=13,intensity=1.3,priority=1.5},
                [KIT.."riot-lamp-post.glb"]={offset={0,12,-2},color={1,.80,.58},radius=16,intensity=1.4,priority=1.2},
                [KIT.."riot-stage-tower.glb"]={offset={0,12,-4},color={.95,.35,.80},radius=24,intensity=1.4,priority=1.0},
            },
        },
    },
}
