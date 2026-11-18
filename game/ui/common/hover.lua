-- Screens on which a moving pointer focuses the button under it (view.hover). Pure data, so the router and the tests share one list.
-- Hover only moves the focus; choosing stays the click. A screen is listed only when moving its focus has no side effect: these three keep one flat
-- button list whose focus changes nothing else. Left out on purpose (their focus drives something that a sweeping pointer would trigger over and over):
-- TRACK_SELECT and CHAMPIONSHIP_SETUP (the 3D showcase and the driver change with the focus), DIFFICULTY (the shown tier), SETTINGS and CREDITS (the panel
-- scrolls to the focus and the category follows it), HELP (one button, nothing to move to), RESULTS, CAREER, the co-op screens and the HUD.
-- The four Rewind screens (offer, playback controls, save question, library) are listed since package 14: their focus moves nothing else.
local M={SCREENS={MAIN_MENU=true,PAUSE=true,ASSISTS=true,REWIND_OFFER=true,REWIND_PLAY=true,REWIND_SAVE=true,REWIND_LIBRARY=true}}
function M.enabled(screen) return M.SCREENS[screen]==true end
return M
