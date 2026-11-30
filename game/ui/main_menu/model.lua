-- Pure model of the main menu's action list (UI sprint 2, package 04). No gui, no vmath, no engine globals: a plain Lua host can test it.
--
-- The seven core rows are the modes and places the game really has; each command has a handler in game/app (pinned by tests/ui_main_menu.lua).
-- CONTINUE CHAMPIONSHIP is added as the first row only when pressing it would really resume a race: it takes the default focus, so a refusal
-- that nobody sees (the menu draws no message line) would make the primary action a silent dead end.
local M={}
M.CORE={{"QUICK RACE","play"},{"WORLD CHAMPIONSHIP","championship"},{"MY RACING CAREER","career"},
    {"CO-OP","coop_lobby"},{"SETTINGS","settings"},{"CREDITS","credits"},{"QUIT","quit"}}
-- Whether the saved series `run` of `world` (the installed championship definition of its world, or nil) can be resumed now: true, or false and
-- why ("none", "world", "tracks", "roster"). These are the refusals game/app/championship_flow.lua continue() makes before it launches a race
-- (a world that is not installed, a changed track list, a driver that left the roster); a failing save cannot be predicted and is not one of them.
-- continue() stays the authority: tests/ui_main_menu.lua runs both against the same runs.
function M.resumable(run,world,driver_available)
    if type(run)~="table" or run.completed then return false,"none" end
    if not world then return false,"world" end
    for i,id in ipairs(world.track_ids) do if id~=run.track_ids[i] then return false,"tracks" end end
    for _,id in ipairs(run.driver_ids) do if not driver_available(id) then return false,"roster" end end
    return true
end
-- The world id whose running series comes first on the menu: the first installed world with a series that can be resumed.
function M.resume_world(profile,worlds,driver_available)
    for _,world in ipairs(worlds) do
        if M.resumable(profile.championships.active[world.world_id],world,driver_available) then return world.world_id end
    end
end
-- A command that was sent and whose screen is still here was refused by the flow, which keeps the screen and writes its reason to state.error.
-- `age`: seconds since the command was sent (nil: none sent). The menu comes back after RETURN_REFUSED when the flow left a message and after
-- RETURN_SILENT when it left none (no screen change within that time is the only sign); until then it stays out, as it does for a command that works.
M.RETURN_REFUSED,M.RETURN_SILENT=.2,1.5
function M.returns(age,has_message)
    return age~=nil and age>=(has_message and M.RETURN_REFUSED or M.RETURN_SILENT)
end
-- QUIT closes the game at once, and a stray Enter, a pointer that drifted onto the last row or Up from the first row (the list wraps) must not do that:
-- it asks first, NO focused (dialog buttons quit_no / quit_yes; the pause menu uses the same card, ui/common/dialog.lua).
M.NO,M.YES=1,2
M.QUIT_COPY={kicker="QUIT",title="QUIT RIFF RACERS?",lines={"The game closes and you return to the desktop."},no="STAY",yes="YES, QUIT"}
-- Reducer. confirm = "quit" while that question is open, else nil; name = the navigation name; command = the focused or clicked button's command.
-- Returns "ask" (open the QUIT question), "close" (leave it, focus back on QUIT), "leave",<command> (fade out, then send the command) or nil.
function M.act(confirm,name,command)
    if confirm then
        if name=="back" then return "close" end
        if name~="confirm" then return nil end
        if command=="quit_yes" then return "leave","quit" end
        return "close"
    end
    if name=="back" then return "leave","title" end
    if name~="confirm" or not command then return nil end
    if command==M.UPDATE_OPEN or command==M.UPDATE_LATER then return "update",command end     -- the update notice never leaves the menu
    if command=="quit" then return "ask" end
    return "leave",command
end
-- The update notice (ALPHA-14, game/core/update_check.lua): a small card beside the list with two buttons. They are the last buttons of the screen, so Down from QUIT reaches
-- them and Left/Right moves between them; the default focus stays on the first row, the notice never takes it.
M.UPDATE_OPEN,M.UPDATE_LATER="update_open","update_later"
function M.update_items() return {{"VISIT DOWNLOAD PAGE",M.UPDATE_OPEN},{"LATER",M.UPDATE_LATER}} end
function M.update_copy(notice) return "UPDATE AVAILABLE",notice.new.." is out. You have "..notice.current.."." end
-- {label, command} rows, top to bottom. CONTINUE CHAMPIONSHIP first when `resume_world` is given.
function M.items(resume_world)
    local items={}
    if resume_world then items[1]={"CONTINUE CHAMPIONSHIP","champ_resume:"..resume_world} end
    for _,item in ipairs(M.CORE) do items[#items+1]=item end
    return items
end
return M
