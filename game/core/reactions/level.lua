-- How much character animation is allowed right now. One number, 0..3, from the player's setting (gameplay.character_reactions) and the graphics tier
-- (render/quality_presets `reactions`), so there is no second quality configuration. 0 off | 1 essential (collisions, finishes) | 2 + passes, duels, start
-- | 3 everything. REDUCED MOTION caps FULL at REDUCED. `racing.reactions=OFF|REDUCED|FULL` is the development override (captures, A/B performance runs).
local data=require "game.content.foundation.reactions"
local M={}
-- Pure: setting name + reduced-motion flag + tier value -> level.
function M.resolve(mode,reduced_motion,tier_value)
    if data.enabled==0 then return 0 end
    mode=type(mode)=="string" and mode:upper() or "FULL"
    if mode=="FULL" and reduced_motion then mode="REDUCED" end
    local cap=data.limits.modes[mode] or 0
    return math.max(0,math.min(cap,tier_value or 3))
end
-- Engine glue: reads the live preferences, the dev override and the current graphics tier.
function M.current()
    local prefs=require "game.core.preferences.runtime"
    local dev=require("game.core.build_info").dev_config("racing.reactions","")
    local mode=dev~="" and dev or prefs.get("gameplay.character_reactions")
    local quality=require("game.render.quality").current()
    return M.resolve(mode,prefs.get("accessibility.reduced_motion"),quality.reactions)
end
return M
