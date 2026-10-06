-- RAZORLINE RIOT: per-track overrides over the shared Metal world (see game/core/overlay.lua).
local overlay=require "game.core.overlay"
local KIT="assets/processed/metal/"
return {
    music={bpm=176,beats_per_section=16,
        sections={"intro","verse","chorus","solo","final_chorus","outro"}},
    camera={snap_distance=30,jump_follow=4},
    groove={routes={pit_dive=18}},
    audio=overlay.replace(require "game.content.audio.worlds.razorline_riot"),
    environment={
        sky={.085,.035,.06},
        accent={.95,.07,.12},
        life=require "game.worlds.metal.razorline_riot.life",
        section_energy={intro=.2,verse=.45,chorus=.9,solo=1,final_chorus=1,outro=.35},
        solo_energy={intro=.65,verse=.6,chorus=.8,solo=1.2,final_chorus=1,outro=.6},
        gain_pulse=.09,
        -- Thrash dusk: hot magenta key from the horizon glow, maroon shadows, no directional warm haze.
        lighting={
            key_dir={.30,.74,.60},key_color={.66,.46,.62},shade_color={.22,.08,.17},fill_color={.10,.05,.11},
            haze_warm={.55,.12,.10,0},
            rules={
                [KIT.."razor-blade-arch.glb"]={offset={0,5.5,3.5},color={1,.30,.32},radius=15,intensity=2.8,priority=2.2,music={energy=.35,pulse=.2}},
                [KIT.."gate-gantry.glb"]={offset={0,5.2,2},color={1,.10,.16},radius=13,intensity=2.4,priority=1.8,music={energy=.4,pulse=.3}},
                [KIT.."maintenance-block.glb"]={offset={0,4,8},color={1,.5,.2},radius=11,intensity=1.8,priority=1.3},
            },
        },
    },
}
