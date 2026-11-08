-- Pure per-driver show facts for the hub and the driver select: identity, role, genre, kart, rival style, colour and what is shown
-- (own 3D rig, or approved concept art). The "style" label is the character's archetype from the foundation personalities; arcade
-- handling is identical for every driver, so no stat bars imply otherwise.
local definitions=require "game.core.racers.definitions"
local bios=require "game.content.driver_bios"
local palette=require "game.ui.presentation.palette"
local M={}
local function label(s) return string.upper((s or ""):gsub("_"," ")) end
function M.info(id)
    local d=definitions.driver(id);if not d then return nil end
    local bio=bios[id] or {}
    local entry=require("game.core.racers.roster").resolve(12,{{driver_id=id}})[1]
    local racers=require "game.content.racers"
    local kart=racers.karts[entry.kart]
    local own_kart=racers.drivers[id] and racers.drivers[id].kart_asset~=nil
    local personality=require("game.content.foundation.personalities")[id] or {}
    return {id=id,name=d.display_name,number=d.roster_index,title=bio.title or "",genre=bio.genre or "",bio=bio.bio or "",
        kart=kart and kart.display_name or "",own_kart=own_kart,style=label(personality.archetype),accent=palette[id] or {.1,.72,1},
        has_model=require("game.ui.presentation.catalog")[id]~=nil,has_concept=require("game.ui.presentation.concept")[id]==true}
end
return M
