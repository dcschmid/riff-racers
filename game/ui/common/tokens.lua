-- Genre-neutral roles. Pure data: safe to use from models, layouts and GUI code.
-- Existing screens keep their public palette fields while adopting these roles incrementally.
-- World variants never live here: a world only decorates through game/content/ui_themes.lua (accent, secondary, background, motif);
-- focus, status, action, state, type and layout below are Core-owned and identical in every world (tests/ui_kit.lua checks that).
local text={primary={245/255,247/255,1,1},secondary={184/255,198/255,221/255,1},
    disabled={146/255,158/255,184/255,1}}   -- 4.66:1 on raised, 5.77:1 on panel (was 125/138/163: 3.61:1 on raised); tests/ui_contrast.lua
local surface={base={12/255,18/255,34/255,1},panel={24/255,36/255,58/255,1},raised={36/255,52/255,77/255,1}}
local action={primary={93/255,228/255,1,1},focus={1,209/255,102/255,1},danger={1,139/255,145/255,1}}
local brand={cyan={.04,.85,1},pink={1,.06,.65},orange={1,.48,.08},pale={.84,.89,1}}
local view={white={.95,.96,1,1},muted={.7,.74,.85,1},accent={.49,.85,1,1},ink={.035,.045,.09,1}}
return {
    brand=brand,text=text,surface=surface,action=action,
    -- `min` is the smallest text height (canvas units = px at 1280 wide) any shell text may render at.
    -- view.text raises smaller requests to it and controls.fit truncates instead of shrinking below it.
    -- Hierarchy = this scale plus the text roles (primary > secondary > disabled) and the surfaces (base < panel < raised).
    type={title=56,heading=44,button=24,body=22,caption=18,min=18},
    space={safe=52,gap=12,button_h=56},
    motion={focus=.055,select=.12},
    -- Interactive element states (idle at easing 0, focused at easing 1): box fill, label colour, focus-bar colour. Buttons take their
    -- look from here (button_style.lua); a palette passed to view.button replaces idle/focused, never the disabled look. Values are the
    -- literals button_style.lua carried before UI sprint 2 package 01, so no screen changed when they moved here.
    state={
        idle={box={{.07,.09,.15,.86},{.2,.29,.43,1}},label={view.muted,view.white}},
        disabled={box={{.06,.07,.11,.8},{.11,.13,.19,.95}},label={{.46,.5,.6,1},{.5,.54,.64,1}},bar={.4,.44,.54,1}},     -- idle label 4.70:1 (was 3.79:1, C-04): readable, still dimmer than any enabled button
    },
    -- Status roles for banners and notices. Colour is never the only cue: every kind also has its own kicker word.
    -- success = the HUD's "improved time" green (hud/tokens.lua reads it from here); warning is the brand orange so it cannot be
    -- mistaken for the amber focus colour; danger and info reuse the action roles.
    status={
        info={color=action.primary,word="NOTICE"},
        success={color={.5,.95,.65,1},word="DONE"},
        warning={color=brand.orange,word="WARNING"},
        danger={color=action.danger,word="PROBLEM"},
    },
    -- Translucent panel fills over a live background. They stay four values because their alphas differ on purpose (a dialog sits over a scrim).
    fill={glass={.05,.065,.11,.9},card={.07,.09,.15,.92},dialog={.05,.065,.11,.93},strip={.06,.1,.14,.92}},
    -- Line widths in canvas units: the accent edge on cards, dialogs, banners and tip strips.
    line={edge=4},
    -- Compatibility palettes preserve the current appearance outside migrated views.
    view=view,
    setup={white={.96,.98,1},pale={.77,.87,1},muted={.59,.70,.86},locked={.48,.57,.72},
        gold={1,.88,.57},navy={.018,.025,.067},ink={.012,.017,.045}},
}
