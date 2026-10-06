-- Track 01 lighting only; other Metal tracks keep the shared world defaults.
return {
    environment={
        sky={.055,.065,.13},
        lighting={
            key_color={.52,.59,.79},shade_color={.10,.12,.23},fill_color={.065,.075,.13},
            haze_warm={.34,.19,.10,.62},
            rules={
                ["assets/processed/metal/stage-portal.glb"]={offset={0,7,0},color={1,.78,.42},radius=18,intensity=2.8,priority=3,music={energy=.4,pulse=.18}},
                ["assets/processed/metal/spotlight-tower.glb"]={offset={0,9,2},color={.62,.74,.95},radius=10,intensity=1.7,priority=1.1},
                ["assets/processed/metal/maintenance-door.glb"]={offset={0,2.5,1.5},color={.3,.72,.9},radius=8,intensity=2,priority=1.5},
            },
        },
    },
}
