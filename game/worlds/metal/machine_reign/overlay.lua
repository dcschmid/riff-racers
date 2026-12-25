-- THUNDERFORGE (track id machine_reign): per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    -- Authored birds-eye zoom into the actual starting straight; world-space metres.
    intro={grid_side=7.2,paths={{{position={12,140,-32},target={0,0,-24},fov=70},{position={-3,14,-45},target={0,3,-4},fov=58}},{{position={-12,150,-36},target={0,0,-24},fov=70},{position={3,14,-46},target={0,3,-4},fov=58}}},fog_path={{position={0,38,-16},target={0,0,-12},fov=58},{position={3,11,-35},target={0,2,-10},fov=58}}},

    audio=overlay.replace(require "game.content.audio.worlds.machine_reign"),
    music={bpm=120,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=6},
    groove={routes={bridge=22,furnace=14,tunnel=14}},
    environment={
        sky={.12,.14,.24},
        accent={1.0,.50,.15},
        -- Rendering 2.0 look: a thunderstorm over a mountain forge. Cold blue storm light and wet anthracite asphalt against dark steel, with the warm orange of the forge as the only fire:
        -- lifted blue-black shadows (never pure black), a hemisphere that is blue from above and orange from the lava below, a strong wet-road sheen (the shader's reflection picks up the
        -- glow of the pools) and bloom that tints toward the forge. Same technology as the other tracks, different numbers.
        look={
            exposure=1.12,saturation=.96,contrast=1.14,shoulder=.80,vignette=.20,
            bloom_intensity=.85,bloom_threshold=.09,bloom_knee=.13,bloom_gain=1.40,bloom_tint={1.0,.80,.62},
            emissive_gain=2.3,hdr_white=.30,
            shadow_tint={.03,.03,.07,1},highlight_tint={.86,.88,.96,.26},
            hemi=.27,sky_light={.18,.21,.33},ground_light={.54,.26,.12},sky_reflect=.45,
            ground_noise=.30,road_color={.20,.21,.25},road_tolerance=.05,road_detail=.18,road_sheen=.88,road_tone={1.03,1.0,.96},
            sun_scatter=.55,sun_tint={.60,.72,1.0},sun_exponent=4,
            rim_color={.55,.70,1.0},rim_strength=.34,
            shadow_strength=.46,
        },
        life=require "game.worlds.metal.machine_reign.life",
        section_energy={intro=.25,verse=.5,chorus=.85,solo=.95,final_chorus=1,outro=.35},
        gain_pulse=.08,
        -- A light but steady rain around the kart (the quality tier decides how many of the emitters run; PERFORMANCE has none).
        weather={rain=1.0},
        -- Storm light: a cold blue-white key high in the north-east (lightning-lit cloud), blue shade and a violet fill; forge and lava give the warm pools.
        lighting={
            key_dir={.30,.60,.74},key_color={.72,.78,.95},shade_color={.20,.21,.31},fill_color={.27,.23,.27},
            haze_warm={.60,.25,.10,0},haze={start=60,finish=420,max=.60},
            rules={
                [KIT.."tf-start-gate.glb"]={offset={0,8,-3},color={1,.62,.28},radius=28,intensity=2.6,priority=3,music={energy=.3,pulse=.2}},
                [KIT.."tf-forge-portal.glb"]={offset={0,22,-4},color={1,.50,.20},radius=24,intensity=1.0,priority=3,music={energy=.35,pulse=.25}},
                [KIT.."tf-crucible.glb"]={offset={0,38,0},color={1,.48,.14},radius=20,intensity=.5,priority=3.2,flicker=.15,music={energy=.35,pulse=.25}},
                [KIT.."tf-forge-rib.glb"]={offset={0,14,0},color={1,.60,.26},radius=18,intensity=.7,priority=1.6,music={energy=.3,pulse=.2}},
                [KIT.."tf-cut-gate.glb"]={offset={0,4,-2},color={1,.58,.24},radius=15,intensity=.7,priority=2.4},
                -- the bend board of the Anvil Passage (Sprint 6 T04-T05): steady, on the arrows and the floor in front of them, so that the bend reads in dense fog
                [KIT.."tf-anvil.glb"]={offset={0,4,7},color={1,.66,.32},radius=15,intensity=.9,priority=1.6},
                [KIT.."tf-lava-pool-a.glb"]={offset={0,3,0},color={1,.34,.10},radius=34,intensity=2.0,priority=1.6,flicker=.12},
                [KIT.."tf-lava-pool-b.glb"]={offset={0,3,0},color={1,.34,.10},radius=34,intensity=2.0,priority=1.6,flicker=.12},
                [KIT.."tf-lava-fall.glb"]={offset={0,24,-4},color={1,.42,.14},radius=30,intensity=1.8,priority=1.3},
                -- no light on tf-hammer-gantry, the gate of the Anvil Hop (Sprint 6 T04-T08): its letters light themselves; the old one (2.0 with the music pulse) washed the boards out and lay as a
                -- white patch on the wet road in front of the jump. The service platform behind the lip of the risk ramp has a warm forge light on the anvil
                [KIT.."tf-anvil-hop.glb"]={offset={-3.7,7.5,-3.5},color={1,.62,.28},radius=11,intensity=1.0,priority=1.9},
                [KIT.."tf-tunnel-portal.glb"]={offset={0,8,-6},color={1,.60,.26},radius=14,intensity=1.0,priority=2.5},
                -- the landing of the Thunder Drop (Sprint 6 T04-T07): storm blue on the landing field, the red light of the lip stays behind; steady, in the slot of the old far truss
                [KIT.."tf-thunder-landing.glb"]={offset={0,4,-4},color={.42,.64,1},radius=15,intensity=1.15,priority=2.2},
                [KIT.."tf-bridge-broken-b.glb"]={offset={0,3,0},color={1,.40,.20},radius=13,intensity=1.7,priority=2.2},
                [KIT.."tf-pit-gantry-entry.glb"]={offset={0,9,-1},color={1,.52,.26},radius=16,intensity=2.0,priority=2.6},
                [KIT.."tf-pit-gantry-exit.glb"]={offset={0,9,-1},color={.52,1,.64},radius=14,intensity=1.8,priority=2.4},
                [KIT.."tf-pit-lamp.glb"]={offset={0,11,0},color={1,.88,.62},radius=16,intensity=1.6,priority=1.2},
                [KIT.."tf-lamp-post.glb"]={offset={0,9,-2},color={1,.70,.38},radius=14,intensity=1.4,priority=1.0},
                [KIT.."tf-beacon.glb"]={offset={0,1.6,0},color={1,.55,.18},radius=7,intensity=1.4,priority=.9},
                [KIT.."tf-stack-a.glb"]={offset={0,70,0},color={1,.40,.12},radius=40,intensity=1.6,priority=1.1,flicker=.2},
                -- the light axes (Sprint 6 T04-T02): gold in front of the hammer, storm blue in front of the shield; steady light, no music entry
                [KIT.."tf-axis-hammer.glb"]={offset={0,5,5},color={1,.70,.30},radius=20,intensity=1.0,priority=1.8},
                [KIT.."tf-axis-shield.glb"]={offset={0,9,4},color={.42,.64,1},radius=20,intensity=1.2,priority=1.8},
                -- the Forge Stage (Sprint 6 T04-T03): gold on the hammer and the band, storm blue on the coils; steady light, far from the road; the low
                -- priorities keep the shader's six slots for the beacons of the jump and the tunnel mouth (T04_T03_evidence/light_slots.py)
                [KIT.."tf-forge-stage.glb"]={offset={0,24,20},color={1,.70,.30},radius=34,intensity=1.2,priority=1.3},
                [KIT.."tf-storm-coil.glb"]={offset={0,26,8},color={.42,.64,1},radius=24,intensity=1.2,priority=.7},
                -- the works: floodlights over the yards, orange work light at the warehouses and tanks, the flare and the cooling tower glow in the valley
                [KIT.."tf-floodlight-tower.glb"]={offset={0,22,-3},color={.72,.84,1},radius=30,intensity=2.2,priority=1.8},
                [KIT.."tf-warehouse.glb"]={offset={0,5,-9},color={1,.62,.28},radius=22,intensity=1.6,priority=1.1},
                [KIT.."tf-tank-farm.glb"]={offset={0,6,-6},color={1,.58,.24},radius=20,intensity=1.4,priority=1.0},
                [KIT.."tf-flare-stack.glb"]={offset={0,36,0},color={1,.46,.16},radius=44,intensity=2.4,priority=1.5,flicker=.22},
                [KIT.."tf-cooling-tower.glb"]={offset={0,6,-18},color={1,.54,.22},radius=36,intensity=1.6,priority=1.2},
            },
        },
    },
}
