-- Geometry and tier tones for the Race Difficulty screen (1280 x 720 canvas, y up). Tone = typography and
-- colour emphasis only (no art): soft Warm-Up -> core Headliner -> elite Legendary Set.
local view=require "game.ui.common.view"
local L={
    col=70,
    card={x=70,y=476,w=500,h=60,pitch=64},
    panel={x=600,y=192,w=636,h=313},          -- detail panel; same vertical extent as the card list
    pill={y=540,h=28},
    note_y=232,                               -- centre of the description strip at the panel's foot
    bar_y=112,                                -- action buttons centre line
    buttons={start={x=600,w=220},assists={x=833,w=270},back={x=1116,w=120}},
    gold={1,.82,.46,1},bright={.84,.88,.96,1},
}
function L.card_y(i) return L.card.y-(i-1)*L.card.pitch end
-- Setup screens continue Track Select's world accent (same clamp as track_select/screen.lua).
function L.accent(world)
    local env=world and world.config and world.config.environment and world.config.environment.accent
    if not env then return view.accent end
    return {math.max(.4,env[1]),math.max(.5,env[2]),math.max(.15,env[3]),1}
end
-- Per-tone name size, name colours {idle,focused}, box colours {idle,focused}, caption and Fans colours.
L.TONES={
    soft={size=24,label={{.52,.57,.7,1},{.82,.86,.95,1}},box={{.06,.075,.12,.82},{.17,.24,.37,1}},caption={.46,.51,.63,1},fans={.58,.63,.76,1}},
    standard={size=26,label={view.muted,view.white},box={{.07,.09,.15,.86},{.2,.29,.43,1}},caption={.6,.65,.78,1},fans=view.accent},
    core={size=30,label={{.93,.96,1,1},{1,1,1,1}},box={{.09,.12,.2,.94},{.22,.32,.47,1}},caption=nil,fans=view.white},
    hard={size=28,label={{.88,.89,.97,1},view.white},box={{.08,.1,.17,.9},{.21,.3,.45,1}},caption={.66,.7,.82,1},fans={1,.78,.5,1}},
    elite={size=30,label={{1,.84,.5,1},{1,.93,.72,1}},box={{.1,.1,.13,.94},{.26,.27,.3,1}},caption={1,.82,.46,1},fans={1,.82,.46,1}},
}
-- Colour of the card's focus bar: the accent, gold for the elite tier.
function L.bar_color(tone,accent) return tone=="elite" and L.gold or accent end
return L
