local profile=require "game.core.progression.profile"
local M={}
function M.defaults() return profile.sanitize({}) end
M.sanitize=profile.sanitize
M.path=profile.path
M.load=profile.load
M.save=profile.save
function M.apply(data)
    local audio=require "game.core.audio.service"
    for _,category in ipairs({"master","music","sfx","ambience","ui"}) do
        audio.set_category_volume(category,data[category] or 1)
    end
    require("game.core.preferences.runtime").apply(data)
end
return M
