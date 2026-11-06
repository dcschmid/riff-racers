-- All four screens share a centred, uniformly scaled FIT canvas; footer/atmosphere use visible bounds.
local T=require "game.ui.common.setup.tokens"
local L={col=T.safe,card={x=T.safe,y=493,w=512,h=58,pitch=66},panel={x=590,y=173,w=638,h=358},
    pill={y=545,h=28},note_y=210,bar_y=105,
    buttons={start={x=590,w=235},assists={x=840,w=248},back={x=1103,w=125}}}
function L.card_y(i) return L.card.y-(i-1)*L.card.pitch end
-- The assist screen still uses the legacy panel geometry above. Difficulty has its own compact row.
L.tiers={x=T.safe,y=484,w=224,h=96,gap=14}
L.detail={x=T.safe,y=188,w=748,h=228}
L.preview={x=1028,y=302,w=376,h=212}
L.actions={y=112,h=56,start={x=850,w=378},assists={x=272,w=300},back={x=T.safe,w=198}}
function L.tier_x(i) return L.tiers.x+(i-1)*(L.tiers.w+L.tiers.gap) end
L.TONES={
    soft={size=27,label={T.pale,T.white},caption=T.pale,fans=T.cyan},
    standard={size=27,label={T.pale,T.white},caption=T.pale,fans=T.cyan},
    core={size=29,label={T.white,T.white},caption=T.pale,fans=T.white},
    hard={size=29,label={T.white,T.white},caption=T.pale,fans={1,.73,.38}},
    elite={size=30,label={T.gold,T.gold},caption=T.gold,fans=T.gold},
}
return L
