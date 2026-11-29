-- Which click sound a shell command makes (used by view.send). Pure data so tests can pin it down.
local M={}
local BACK={back=true,main_menu=true,resume=true,setup_back=true,assists_back=true,help_back=true,settings_back=true,confirm_no=true,coop_back=true,coop_select=true,
    champ_back=true,champ_driver_cancel=true,career_trophy_back=true,rewind_back=true}       -- (S4-32) the Back buttons of the championship setup, the driver select, the trophy room and the Riff Rewind library made the confirmation sound
function M.sound(command)
    if command=="save_settings" then return "navigate" end
    return BACK[command] and "back" or "confirm"
end
return M
