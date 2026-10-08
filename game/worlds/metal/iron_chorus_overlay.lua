-- IRON CHORUS: per-track overrides over the shared Metal world (see game/core/overlay.lua).
-- Bright stylized daylight: warm sun from behind the start grid, cool violet-blue shadows and a pale warm haze.
-- Practical light pools are shader-only accents; the hottest sources (stage, gate, presses, furnaces) rank highest.
local KIT="assets/processed/metal/"
return {
    groove={routes={backstage=16,amp=8}},
    camera={snap_distance=25},                      -- recovery teleports (off-track watchdog, falls) cut instead of gliding
    environment={
        sky={.90,.80,.74},
        accent={1,.30,.08},
        lighting={
            key_dir={-.30,.78,-.55},key_color={1.0,.93,.80},shade_color={.52,.54,.76},fill_color={.20,.22,.30},
            haze_warm={.95,.78,.60,0},haze={start=110,finish=640,max=.46},
            rules={
                [KIT.."main-stage-led.glb"]={offset={0,10,16},color={1,.52,.30},radius=44,intensity=3.2,priority=3.5,music={energy=.4,pulse=.2}},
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
