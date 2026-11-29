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
-- (S4-31) The finale's own view names its music (`champion` when the player won the title, else `podium`: it knows who won) a few frames after the screen changes. The change of screen itself says
-- nothing: it used to start the plain menu music in between (measured in the engine: menu_main for 0.38 s, then global_champion), and with nothing playing yet (a finale opened as the first screen)
-- the menu music started all the same. So the scene `CHAMPIONSHIP_CEREMONY` leaves the music as it is.
function M.defers(scene)
    return scene=="CHAMPIONSHIP_CEREMONY"
end
return M
