-- Setup uses the title palette, existing fonts and one timing vocabulary.
local hud=require "game.ui.title.hud"
return {
    cyan=hud.cyan,magenta=hud.pink,orange=hud.orange,white={.96,.98,1},
    pale={.77,.87,1},muted={.59,.70,.86},locked={.48,.57,.72},gold={1,.88,.57},
    navy={.018,.025,.067},ink={.012,.017,.045},
    motion={focus=.055,switch=.05,enter=.28,stagger=.045,leave=.20,swap=.18,stats=.28},
    safe=52,footer=30,button_h=48,title_size=64,body_size=18,
}
