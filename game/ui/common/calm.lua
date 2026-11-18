-- The two reduction options of the screens, kept apart (UI sprint 2, package 17):
--   calm.flashes()  REDUCED STAGE FLASHES: things that only change in brightness - a flash, a beat, a breathing glow, a pulsing warning
--   calm.motion()   REDUCED MOTION:        things that only move - slides, glides, wobble (most of them go through motion.travel / motion.reduced)
--   calm()          either option:         things that do both - a light sweep, beating bars, drifting haze, confetti, spotlights, the podium and its stage
-- A player who asks for fewer flashes keeps the slides; a player who asks for less motion keeps the glows. Gameplay is never touched.
local prefs=require "game.core.preferences.runtime"
local M={}
function M.flashes() return prefs.get("accessibility.reduced_flashing") end
function M.motion() return prefs.get("accessibility.reduced_motion") end
return setmetatable(M,{__call=function(self) return self.flashes() or self.motion() end})
