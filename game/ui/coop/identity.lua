-- Player identity colours of the co-op shell screens (one place, so the split-screen HUD can adopt them later).
-- Reuse the title/setup cyan and orange; Player 2's clipped surfaces graduate into magenta.
-- Colour never carries meaning alone: "PLAYER n", a state word and a check mark always say the same thing.
-- Slots past the table wrap, so more local racers need no change here.
local tokens=require "game.ui.common.setup.tokens"
local M={colors={tokens.cyan,tokens.orange}}
function M.color(number) return M.colors[(number-1)%#M.colors+1] end
return M
