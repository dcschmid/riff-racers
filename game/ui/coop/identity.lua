-- Player identity colours of the co-op shell screens (one place, so the split-screen HUD can adopt them later).
-- P1 is the shell cyan; P2 is a warm ember from the chrome.WARM family: a pair that differs in hue and lightness.
-- Colour never carries meaning alone: "PLAYER n", a state word and a check mark always say the same thing.
-- Slots past the table wrap, so more local racers need no change here.
local view=require "game.ui.common.view"
local M={colors={view.accent,{1,.56,.34,1}}}
function M.color(number) return M.colors[(number-1)%#M.colors+1] end
function M.dim(number,k) local c=M.color(number);return {c[1]*k,c[2]*k,c[3]*k,1} end
return M
