-- Compatibility vocabulary, now sourced from pure core roles rather than the title view.
local core=require "game.ui.common.tokens"
local frame=require "game.ui.common.frame"
local hud,S=core.brand,core.setup
local M={
    cyan=hud.cyan,magenta=hud.pink,orange=hud.orange,white=S.white,
    pale=S.pale,muted=S.muted,locked=S.locked,gold=S.gold,
    navy=S.navy,ink=S.ink,
    motion={focus=.055,switch=.05,enter=.28,stagger=.045,leave=.20,swap=.18,stats=.28},
    safe=frame.MARGIN.setup.l,footer=frame.FOOTER,button_h=48,title_size=64,body_size=18,   -- 52 and 35: the setup tier and the help bar height of common/frame.lua
}
M.neutral=setmetatable({cyan=core.action.primary,orange=core.action.focus,gold=core.action.focus,
    white=core.text.primary,pale=core.text.secondary,muted=core.text.secondary,locked=core.text.disabled,
    navy=core.surface.panel,raised=core.surface.raised,ink=core.surface.base},{__index=M})
return M
