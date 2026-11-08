-- True when the player asked for a calmer interface: REDUCED STAGE FLASHES (lighting/beat pulses) or
-- REDUCED MOTION (slides, springs, sweeps). Decorative ambience (confetti, sweeps, floating lights) checks this.
local prefs=require "game.core.preferences.runtime"
return function() return prefs.get("accessibility.reduced_flashing") or prefs.get("accessibility.reduced_motion") end
