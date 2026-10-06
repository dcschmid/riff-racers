-- MACHINE REIGN: per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    audio=overlay.replace(require "game.content.audio.worlds.machine_reign"),
    music={bpm=120,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=4},
    groove={routes={conveyor=18}},
    environment={
        sky={.08,.07,.07},
        accent={.95,.52,.08},
        life=require "game.worlds.metal.machine_reign.life",
        section_energy={intro=.25,verse=.5,chorus=.85,solo=.95,final_chorus=1,outro=.35},
        gain_pulse=.08,
        -- Foundry sodium: warm key, teal fill, soot shadows.
        lighting={
            key_dir={.22,.82,.52},key_color={.70,.52,.34},shade_color={.12,.13,.17},fill_color={.07,.09,.10},
            haze_warm={.5,.28,.12,0},
            rules={
                [KIT.."machine-arch.glb"]={offset={0,6.5,3.5},color={1,.7,.38},radius=16,intensity=2.8,priority=2.2,music={energy=.3,pulse=.2}},
                [KIT.."press-frame.glb"]={offset={0,5.5,3},color={.30,1.0,.92},radius=11,intensity=2.2,priority=1.8,music={energy=.4,pulse=.3}},
                [KIT.."gate-gantry.glb"]={offset={0,5.2,2},color={.30,1.0,.92},radius=13,intensity=2.2,priority=1.8,music={energy=.4,pulse=.3}},
                [KIT.."steam-vent-stack.glb"]={offset={0,4,2},color={1,.55,.2},radius=8,intensity=1.7,priority=1.2,flicker=.1},
                [KIT.."maintenance-block.glb"]={offset={0,4,8},color={1,.55,.2},radius=11,intensity=1.8,priority=1.3},
            },
        },
    },
}
