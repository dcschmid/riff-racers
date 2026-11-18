-- Championship setup screens: the hub (default), the driver select, the world picker and the replace-confirmation dialog.
local view=require "game.ui.common.view"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local model=require "game.ui.championship.hub_model"
local M={}
local function world_selection(self) require("game.ui.championship.world_cards").build(self) end
function M.enter(self)
    local m=model.build(state,state.settings)
    self.page=nil
    if not m.world then
        C.begin(self,"WORLD CHAMPIONSHIP","NO INSTALLED WORLDS");C.button(self,70,89,260,"Main Menu","main_menu");self.focus=1;C.finish(self)
    elseif state.champ_step=="world" then
        self.focus=1;world_selection(self);require("game.ui.championship.presentation").finish(self)
    elseif state.champ_step=="confirm" then
        self.focus=1;C.begin(self,m.world.name,"START A NEW SET?","Your career records and trophies stay yours.",m.world.world_id)
        -- A damaged save (the loader keeps it as recovery data) and a series that cannot be continued say so in the question: the player never
        -- confirms the replacement of something the screen did not name. Choosing "Keep" changes nothing in the profile (package 08).
        local copy={kicker="NEW CHAMPIONSHIP",title="Replace active progress?",
            lines={"Only this world's current run is replaced.","Your new driver and difficulty start at zero points.","Completed career records stay saved."},no="Keep Progress",yes="Start New"}
        if m.recovery then
            copy.title="Replace damaged progress?"
            copy.lines={"The saved series for this world can't be read.","Your new driver and difficulty start at zero points.","Your career records and trophies stay saved."}
            copy.no="Keep It"
        elseif m.blocked then
            copy.title="Replace saved progress?"
            copy.lines={"This series can't be continued any more.","Your new driver and difficulty start at zero points.","Your career records and trophies stay saved."}
            copy.no="Keep It"
        end
        require("game.ui.common.dialog").build(self,copy,"champ_cancel","champ_restart")
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_CHAMP_CONFIRM "..(copy.title:gsub("%s","_"))) end
        C.finish(self)
    elseif state.champ_step=="driver" then
        self.page=require "game.ui.championship.driver_select";self.page.enter(self)
    else
        self.page=require "game.ui.championship.hub";self.page.enter(self)
    end
end
function M.update(self,dt)
    if self.page then return self.page.update(self,dt) end
    if state.champ_step=="world" then require("game.ui.championship.presentation").update(self,dt or 0) end
end
function M.action(self,name,action)
    if self.page then return self.page.action(self,name,action) end
    return C.action(self,name,action,state.champ_step=="confirm" and "champ_cancel" or "champ_back")
end
return M
