-- Genre-neutral roles. Pure data: safe to use from models, layouts and GUI code.
-- Existing screens keep their public palette fields while adopting these roles incrementally.
return {
    brand={cyan={.04,.85,1},pink={1,.06,.65},orange={1,.48,.08},pale={.84,.89,1}},
    text={primary={245/255,247/255,1,1},secondary={184/255,198/255,221/255,1},
        disabled={125/255,138/255,163/255,1}},
    surface={base={12/255,18/255,34/255,1},panel={24/255,36/255,58/255,1},raised={36/255,52/255,77/255,1}},
    action={primary={93/255,228/255,1,1},focus={1,209/255,102/255,1},danger={1,139/255,145/255,1}},
    -- `min` is the smallest text height (canvas units = px at 1280 wide) any shell text may render at.
    -- view.text raises smaller requests to it and controls.fit truncates instead of shrinking below it.
    type={title=56,heading=44,button=24,body=22,caption=18,min=18},
    space={safe=52,gap=12,button_h=56},
    motion={focus=.055,select=.12},
    -- Compatibility palettes preserve the current appearance outside migrated views.
    view={white={.95,.96,1,1},muted={.7,.74,.85,1},accent={.49,.85,1,1},ink={.035,.045,.09,1}},
    setup={white={.96,.98,1},pale={.77,.87,1},muted={.59,.70,.86},locked={.48,.57,.72},
        gold={1,.88,.57},navy={.018,.025,.067},ink={.012,.017,.045}},
}
