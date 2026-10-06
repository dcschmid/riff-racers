-- FROSTFIRE RUN: per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    music={bpm=140,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=5},
    groove={routes={high_road=20}},
    audio=overlay.replace(require "game.content.audio.worlds.frostfire_run"),
    environment={
        sky={.03,.055,.12},
        accent={.28,.62,1},
        life=require "game.worlds.metal.frostfire_run.life",
        section_energy={intro=.25,verse=.5,chorus=.85,solo=.95,final_chorus=1,outro=.35},
        gain_pulse=.07,
        -- Mountain night: a cold blue moon key, deep indigo shadows, ember-orange fire pools and an ice-blue haze.
        lighting={
            key_dir={-.36,.58,.72},key_color={.46,.58,.82},shade_color={.07,.10,.20},fill_color={.05,.075,.14},
            haze_warm={.14,.30,.62,0},haze={start=30,finish=240,max=.82},
            rules={
                [KIT.."fire-brazier.glb"]={offset={0,3.4,0},color={1,.48,.14},radius=11,intensity=2.6,priority=1.4,flicker=.2},
                [KIT.."frostfire-arch.glb"]={offset={0,8.5,2.5},color={1,.56,.24},radius=18,intensity=2.8,priority=2.6,music={energy=.35,pulse=.2}},
                [KIT.."timber-bridge-span.glb"]={offset={0,4.4,1},color={1,.5,.18},radius=10,intensity=2.0,priority=1.8,music={energy=.3,pulse=.2}},
                [KIT.."frost-crystal-cluster.glb"]={offset={0,3.8,0},color={.46,.76,1},radius=10,intensity=2.1,priority=1.5,music={energy=.25,pulse=.15}},
                [KIT.."watchfire-hall.glb"]={offset={0,5,16},color={1,.62,.30},radius=40,intensity=3.0,priority=3,music={energy=.3,pulse=.1}},
            },
        },
    },
}
