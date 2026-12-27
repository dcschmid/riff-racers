-- FROSTFIRE RUN: per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    -- Authored birds-eye zoom into the actual starting straight; world-space metres.
    intro={grid_side=7.2,paths={{{position={-12,145,-24},target={0,0,-16},fov=70},{position={4,16,-48},target={0,3,-4},fov=58}},{{position={12,155,-28},target={0,0,-16},fov=70},{position={-4,16,-50},target={0,3,-4},fov=58}}},fog_path={{position={0,38,-16},target={0,0,-12},fov=58},{position={3,11,-35},target={0,2,-10},fov=58}}},

    music={bpm=140,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=6},
    groove={routes={high_road=20,leap=26,glacier=18,vents=18}},
    audio=overlay.replace(require "game.content.audio.worlds.frostfire_run"),
    environment={
        sky={.20,.17,.30},
        accent={.28,.62,1},
        -- Rendering 2.0 look: ice meets fire at dusk. A cold violet-blue twilight with an aurora over the frozen north-west and the glow of the volcanoes in the south-east. The road is a lit slate with an icy
        -- sheen (never a black area), the hemisphere is blue from above and ember-orange from below (lava and braziers), blue shadows, bloom that picks up cyan ice and orange fire alike.
        look={
            exposure=1.16,saturation=1.06,contrast=1.10,shoulder=.80,vignette=.18,
            bloom_intensity=.82,bloom_threshold=.09,bloom_knee=.13,bloom_gain=1.40,bloom_tint={.96,.90,.88},
            emissive_gain=2.4,hdr_white=.30,
            shadow_tint={.04,.05,.12,1},highlight_tint={.90,.92,1.0,.22},
            hemi=.32,sky_light={.30,.37,.60},ground_light={.56,.30,.20},sky_reflect=.52,
            ground_noise=.26,road_color={.19,.21,.27},road_tolerance=.05,road_detail=.15,road_sheen=.90,road_tone={.98,1.0,1.04},
            sun_scatter=.58,sun_tint={.78,.84,1.0},sun_exponent=4,
            rim_color={.55,.76,1.0},rim_strength=.36,
            shadow_strength=.48,
        },
        life=require "game.worlds.metal.frostfire_run.life",
        section_energy={intro=.25,verse=.5,chorus=.85,solo=.95,final_chorus=1,outro=.35},
        gain_pulse=.07,
        -- Soft snow around the kart (the quality tier decides how many of the emitters run; PERFORMANCE has none).
        weather={snow=1.0},
        -- Twilight: a cold moon key high in the north-west, blue shade and a warm fill from the lava; braziers, lava and the gate give the practical pools.
        lighting={
            key_dir={-.45,.62,.52},key_color={.62,.72,.98},shade_color={.17,.19,.34},fill_color={.32,.22,.22},
            haze_warm={.55,.24,.12,0},haze={start=70,finish=440,max=.64},
            rules={
                -- F05-T02: the start gate and the Gates of Valhalla have no wide warm light of their own any more (it turned the road pink from edge to edge): cyan on the left and ember on the right
                -- stand beside the road as light pools of track.json (tracks/frostfire_run_dress_horns.py story_pools), steady, without the music
                [KIT.."ff-horn-frost.glb"]={offset={4.4,13,4},color={.42,.76,1},radius=18,intensity=1.3,priority=1.8},
                [KIT.."ff-horn-fire.glb"]={offset={-4.4,13,4},color={1,.46,.18},radius=18,intensity=1.3,priority=1.8},
                [KIT.."ff-ember-wave.glb"]={offset={0,3.5,3},color={1,.42,.14},radius=15,intensity=1.3,priority=1.6},
                [KIT.."ff-brazier-big.glb"]={offset={0,10,0},color={1,.52,.20},radius=24,intensity=2.4,priority=2.6,flicker=.18,music={energy=.3,pulse=.2}},
                [KIT.."ff-dragon-maw.glb"]={offset={0,9,-8},color={1,.46,.18},radius=32,intensity=1.5,priority=3.0,flicker=.12,music={energy=.35,pulse=.25}},
                [KIT.."ff-valhalla-hall.glb"]={offset={0,18,22},color={1,.66,.34},radius=64,intensity=2.8,priority=3.0,music={energy=.3,pulse=.15}},
                [KIT.."ff-icefall-grand.glb"]={offset={0,22,16},color={.50,.78,1},radius=62,intensity=2.0,priority=2.2,music={energy=.25,pulse=.12}},
                [KIT.."ff-lava-pool-a.glb"]={offset={0,3,0},color={1,.36,.12},radius=38,intensity=2.2,priority=2.0,flicker=.12},
                [KIT.."ff-lava-pool-b.glb"]={offset={0,3,0},color={1,.36,.12},radius=38,intensity=2.2,priority=2.0,flicker=.12},
                [KIT.."ff-lava-pool-c.glb"]={offset={0,3,0},color={1,.36,.12},radius=30,intensity=1.9,priority=1.8,flicker=.12},
                [KIT.."ff-lavafall-a.glb"]={offset={0,22,3},color={1,.42,.14},radius=34,intensity=1.9,priority=1.5},
                [KIT.."ff-lavafall-b.glb"]={offset={0,18,3},color={1,.42,.14},radius=30,intensity=1.8,priority=1.4},
                [KIT.."ff-leap-gate.glb"]={offset={0,13,-1},color={1,.46,.16},radius=30,intensity=2.6,priority=3.0,music={energy=.35,pulse=.25}},
                [KIT.."ff-leap-torch.glb"]={offset={0,7,0},color={1,.50,.18},radius=14,intensity=1.8,priority=1.8,flicker=.2},
                [KIT.."ff-glacier-gate.glb"]={offset={.4,5.6,0},color={.46,.80,1},radius=30,intensity=1.9,priority=2.6},          -- F05-T05: the ice tunnel, lit from inside its bend
                [KIT.."ff-crystal-a.glb"]={offset={0,4,0},color={.42,.76,1},radius=12,intensity=1.6,priority=1.2},
                [KIT.."ff-crystal-b.glb"]={offset={0,5,0},color={.42,.76,1},radius=12,intensity=1.6,priority=1.2},
                [KIT.."ff-crystal-c.glb"]={offset={0,6,0},color={.55,.52,1},radius=14,intensity=1.7,priority=1.3},
                [KIT.."ff-iceglow-wall-a.glb"]={offset={0,12,0},color={1,.50,.22},radius=22,intensity=1.4,priority=1.1},
                [KIT.."ff-iceglow-wall-b.glb"]={offset={0,12,0},color={1,.50,.22},radius=22,intensity=1.4,priority=1.1},
                [KIT.."ff-high-portal.glb"]={offset={0,9,-1},color={.46,.80,1},radius=18,intensity=2.0,priority=2.4},
                [KIT.."ff-stand-a.glb"]={offset={0,8,2},color={.60,.76,1},radius=18,intensity=1.2,priority=1.0},
                [KIT.."ff-stand-b.glb"]={offset={0,8,2},color={1,.58,.30},radius=18,intensity=1.2,priority=1.0},
                [KIT.."ff-hall-a.glb"]={offset={0,8,1},color={.58,.78,1},radius=21,intensity=1.25,priority=1.0},      -- the Thermal Hall: every second vault lights its people and its neighbour's
                [KIT.."ff-lookout.glb"]={offset={0,4.4,1},color={1,.56,.28},radius=15,intensity=1.1,priority=.9},
                [KIT.."ff-pit-gantry-entry.glb"]={offset={0,9,-1},color={1,.52,.26},radius=16,intensity=2.0,priority=2.6},
                [KIT.."ff-pit-gantry-exit.glb"]={offset={0,9,-1},color={.52,1,.64},radius=14,intensity=1.8,priority=2.4},
                [KIT.."ff-pit-lamp.glb"]={offset={0,11,0},color={1,.88,.62},radius=16,intensity=1.6,priority=1.2},
                [KIT.."ff-torch-post.glb"]={offset={0,7.6,3},color={1,.62,.30},radius=14,intensity=1.5,priority=1.0,flicker=.16},
                [KIT.."ff-beacon.glb"]={offset={0,1.8,0},color={1,.55,.18},radius=7,intensity=1.4,priority=.9},
                -- the Frostfire Leap (F05-T07) leaves from fire and lands on frost: the lava lights the front of the take-off, a cold light the edge a driver aims at; the vents and the ice shelves light their own ground
                [KIT.."ff-leap-takeoff.glb"]={offset={0,-2.5,12},color={1,.46,.16},radius=24,intensity=2.3,priority=2.6,flicker=.12,music={energy=.3,pulse=.2}},
                [KIT.."ff-leap-landing.glb"]={offset={0,-1.5,-2.5},color={.42,.76,1},radius=20,intensity=1.7,priority=2.4},
                [KIT.."ff-shelf-crevasse.glb"]={offset={11.8,-2.2,15},color={.36,.72,1},radius=20,intensity=2.0,priority=2.4},      -- F05-T08: the Glacier Shelf Hop, light out of the depth of the crevasse
                [KIT.."ff-vent-grate.glb"]={offset={0,.8,0},color={1,.50,.16},radius=13,intensity=2.0,priority=1.8,flicker=.16},
                [KIT.."ff-steam-grate.glb"]={offset={0,.8,0},color={.85,.80,.95},radius=12,intensity=1.7,priority=1.5},
                [KIT.."ff-ice-ledge.glb"]={offset={0,7,4},color={.50,.80,1},radius=17,intensity=1.7,priority=1.6},
                [KIT.."ff-rune-post-a.glb"]={offset={0,2.0,0},color={.45,.80,1},radius=8,intensity=1.2,priority=.8},
                [KIT.."ff-rune-post-b.glb"]={offset={0,2.0,0},color={1,.50,.20},radius=8,intensity=1.2,priority=.8},
            },
        },
    },
}
