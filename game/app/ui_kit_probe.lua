-- Probe-only fixture (racing.menu_probe=1 plus racing.boot_mode=help | help_warning | ui_kit): opens the Controls screen (the pilot of
-- UI sprint 2, package 01) or the design-system sheet without flying a race first. Never active in normal play.
--   help          Controls as the player sees it
--   help_warning  Controls with an unmapped controller (the status line the screen shows for it)
--   ui_kit        the QA sheet game/ui/common/kit_sheet.lua (development builds only)
--   screen        any shell screen named by racing.boot_screen (MAIN_MENU, SETTINGS, DIFFICULTY ...), for the layout audit (package 03)
-- It also samples the Lua cost of the screen's update(): one UI_KIT_FRAME line per 240 frames (average and worst, microseconds).
-- help_warning raises the unmapped-controller state from inside the screen's update (frame 60), because the input router clears it on the
-- first device event of the machine (a laptop keyboard module registers as a joystick), which happens after init(); the fixture prints
-- UI_KIT_WARNING when it applied it and bumps the view revision, so the screen is rebuilt with the status.
local state=require "game.app.state"
local M={}
local function sample(module,name,warn_at)
    if module.sampled then return end
    module.sampled=true
    local update,n,sum,worst,calls=module.update,0,0,0,0
    module.update=function(view,dt)
        local started=socket.gettime()
        update(view,dt)
        local us=(socket.gettime()-started)*1e6
        calls=calls+1
        if warn_at and calls==warn_at then
            state.controller_error=true;state.revision=state.revision+1;print("UI_KIT_WARNING applied")
        end
        n=n+1;sum=sum+us;if us>worst then worst=us end
        if n==240 then print(string.format("UI_KIT_FRAME %s frames=%d avg_us=%.1f max_us=%.1f",name,n,sum/n,worst));n,sum,worst=0,0,0 end
    end
end
function M.boot(self,flow,mode)
    if mode=="screen" then
        -- Layout audit (package 03): open any shell screen that needs no race behind it, with the world showcase as its backdrop.
        flow.showcase(self,require("game.core.build_info").dev_config("racing.boot_screen","MAIN_MENU"))
    elseif mode=="ui_kit" then
        sample(require "game.ui.common.kit_sheet","UI_KIT")
        flow.enter(self,"UI_KIT")
    else
        sample(require "game.ui.controls.screen","HELP",mode=="help_warning" and 60 or nil)
        flow.enter(self,"HELP")
    end
end
return M
