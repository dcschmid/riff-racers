-- Iron Chorus color script / practical light rig. Pure data; read by game.render.lighting.
-- Pools are shader-only accents (6 highest-ranked per frame), never Defold light components.
-- A pool sits over the surface its source illuminates (lamps throw light onto the road),
-- with a flat centre and soft anime-style edge. rules: one pool per placed landmark of
-- that asset; offset in the asset's local frame (metres, +Z = asset front).
-- Hierarchy: Main Stage > Wall of Sound > furnaces > Final Riff/finish > Solo > lamps.
-- priority divides ranking distance (focal sources are picked from farther away);
-- music={energy,pulse} breathes with the section energy/beat; flicker = furnace wobble.
return {
    key_dir={-.27,.86,.44},          -- cool high moon from the right of the opening straight
    key_color={.56,.62,.86},
    shade_color={.15,.14,.30},       -- violet-navy stylized shadow
    fill_color={.07,.075,.145},
    haze_warm={.34,.17,.15,.62},     -- matches the painted festival glows (see skybox.py)
    haze={start=26,finish=210,max=.80},
    shadow={half_length=1.25,half_width=.92,ground_offset=-.28},
    focus_ahead=9,
    rules={
        ["assets/processed/metal/track-light.glb"]={offset={0,2.6,9.0},color={1,.62,.30},radius=10,intensity=2.4},
        ["assets/processed/metal/furnace-module.glb"]={offset={0,1.8,3.2},color={1,.34,.10},radius=10,intensity=2.9,priority=1.5,flicker=.12},
        ["assets/processed/metal/final-riff-arch.glb"]={offset={0,2.6,3.5},color={1,.84,.62},radius=11,intensity=2.6,priority=1.5},
        ["assets/processed/metal/solo-route-gate.glb"]={offset={0,2.4,0},color={.95,.22,.74},radius=9,intensity=2.2,priority=1.3,music={energy=.3,pulse=.1}},
        ["assets/processed/metal/wall-of-sound.glb"]={offset={0,3.6,4.2},color={1,.80,.58},radius=12,intensity=3.0,priority=3,music={energy=.25,pulse=.18}},
        ["assets/processed/metal/main-stage.glb"]={offset={0,6,12},color={1,.78,.60},radius=20,intensity=3.0,priority=3.5,music={energy=.4,pulse=.2}},
        ["assets/processed/metal/stage-portal.glb"]={offset={0,9,0},color={.85,.55,1.0},radius=14,intensity=2.4,priority=2.5,music={energy=.5,pulse=.25}},
        ["assets/processed/metal/furnace-gantry.glb"]={offset={0,6,0},color={1,.36,.10},radius=15,intensity=2.8,priority=2,flicker=.1},
        ["assets/processed/metal/amp-tunnel-portal.glb"]={offset={0,5,0},color={1,.80,.48},radius=12,intensity=2.6,priority=2.2,music={energy=.3,pulse=.2}},
        ["assets/processed/metal/maintenance-door.glb"]={offset={0,2.5,1.5},color={1,.62,.18},radius=7,intensity=2.0,priority=1.4},
        ["assets/processed/metal/spotlight-tower.glb"]={offset={0,9,2},color={.80,.60,1.0},radius=10,intensity=1.8,priority=1.2,music={energy=.5,pulse=.3}},
    },
    pools={},   -- explicit pools come from track.light_pools (layout tool)
    boost_pad={color={.20,.78,1.0},height=1.0,radius=6,intensity=2.0},
}
