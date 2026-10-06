-- Co-op shell screens: COOP_LOBBY and COOP_SELECT share this registration in ui/shell.gui_script and are told apart
-- by state.current. The lobby takes no nav messages (app/input_router.lua owns its input), so it has no action.
local state=require "game.app.state"
local lobby=require "game.ui.coop.lobby"
local picker=require "game.ui.coop.select"
local M={}
local function screen() return state.current=="COOP_LOBBY" and lobby or picker end
function M.enter(self) screen().enter(self) end
function M.update(self,dt) screen().update(self,dt) end
function M.action(self,name,action) local s=screen();if s.action then s.action(self,name,action) end end
return M
