-- CATHEDRAL OF ASH: per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    music={bpm=74,beats_per_section=8,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=6},
    groove={routes={crypt_drop=24}},
    audio=overlay.replace(require "game.content.audio.worlds.cathedral_of_ash"),
    environment={
        sky={.04,.03,.035},
        accent={.92,.32,.06},
        life=require "game.worlds.metal.cathedral_of_ash.life",
        section_energy={intro=.18,verse=.4,chorus=.8,solo=.9,final_chorus=1,outro=.3},
        gain_pulse=.06,
        -- Furnace ember: a dim warm key from below the vault, ash-violet shadows, brazier pools.
        lighting={
            key_dir={.05,.62,.78},key_color={.92,.66,.50},shade_color={.22,.14,.16},fill_color={.15,.11,.13},
            haze_warm={.55,.16,.06,0},haze={start=30,finish=200,max=.7},
            rules={
                [KIT.."fire-brazier.glb"]={offset={0,3.4,0},color={1,.44,.12},radius=10,intensity=2.7,priority=1.4,flicker=.2},
                [KIT.."crypt-ledge.glb"]={offset={0,6.5,1},color={1,.42,.10},radius=12,intensity=2.5,priority=2.2,flicker=.1,music={energy=.3,pulse=.2}},
                [KIT.."rose-window.glb"]={offset={0,12,7},color={1,.46,.14},radius=24,intensity=3.0,priority=3,music={energy=.3,pulse=.15}},
                [KIT.."doom-gate-bay.glb"]={offset={0,10,1.5},color={1,.36,.08},radius=14,intensity=2.3,priority=2,music={energy=.3,pulse=.2}},
                [KIT.."chain-gantry.glb"]={offset={0,4,0},color={1,.40,.12},radius=8,intensity=1.6,priority=1.1},
            },
        },
    },
}
