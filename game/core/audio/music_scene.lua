-- Pure UI routing: existing settings/help inherit the current bed.
local M={}
function M.cue(world,scene,step)
    if scene=="CHAMPIONSHIP_SETUP" then
        return step=="driver" and world.garage_music or world.championship_music
    elseif scene=="CHAMPIONSHIP_STANDINGS" then return world.championship_music
    elseif scene=="COOP_SELECT" then return world.garage_music
    elseif scene=="podium" then return world.podium_music
    elseif scene=="champion" then return world.champion_music
    elseif scene=="rewind" then return world.rewind_music end
    return world.menu_music
end
function M.menu_setting(mode,scene)
    return mode=="preview" or mode=="menu" and scene~="podium" and scene~="champion" and scene~="rewind"
end
function M.inherits(scene)
    return scene=="SETTINGS" or scene=="ASSISTS" or scene=="CONTROLS" or scene=="HELP" or scene=="CREDITS"
end
return M
