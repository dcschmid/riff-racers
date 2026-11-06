-- Pause menu view-model: item order, which items ask for confirmation, the confirmation copy, the paused-race info
-- and the pure reducer that turns a key press into "leave" / "open" / "cancel" / "send". No gui calls.
-- Only RESUME ever resumes the race; RETRY, TRACK SELECT and MAIN MENU can destroy it, so they ask first.
local difficulty=require "game.core.race.difficulty"
local dmodel=require "game.ui.difficulty.model"
local M={}
M.ITEMS={
    {label="RESUME",command="resume"},
    {label="SETTINGS",command="pause_settings"},
    {label="RETRY",command="retry",confirm=true},
    {label="TRACK SELECT",command="track_select",confirm=true},
    {label="CONTROLS",command="help"},
    {label="MAIN MENU",command="main_menu",confirm=true},
}
M.INDEX={};for i,item in ipairs(M.ITEMS) do M.INDEX[item.command]=i end
-- Dialog buttons: NO is first and the default focus, so a stray Enter never destroys the race.
M.NO,M.YES=1,2
M.CONFIRM={
    retry={kicker="RETRY",title="RESTART THE RACE?",lines={"You go back to the starting grid.","This attempt will not count."},yes="YES, RESTART"},
    track_select={kicker="TRACK SELECT",title="LEAVE FOR TRACK SELECT?",lines={"The race ends here.","This attempt will not count."},yes="YES, LEAVE"},
    main_menu={kicker="MAIN MENU",title="QUIT TO THE MAIN MENU?",lines={"The race ends here.","This attempt will not count."},yes="YES, QUIT"},
}
M.NO_LABEL="KEEP RACE"
-- Copy for a command, with the co-op tour reassurance appended when the race belongs to a tour.
function M.confirm_copy(command,tour)
    local c=M.CONFIRM[command]
    if not c then return nil end
    local lines={c.lines[1],c.lines[2]}
    if tour then lines[3]="Finished tour legs stay saved." end
    return {kicker=c.kicker,title=c.title,lines=lines,yes=c.yes,no=M.NO_LABEL}
end
-- Paused-race card. launch=state.launch, track/world from the catalog (world.config.name, track.laps).
function M.info(launch,track,world)
    launch=launch or {}
    return {
        mode=launch.championship and "CHAMPIONSHIP" or launch.mode=="coop" and "CO-OP" or "SOLO",
        tour=launch.championship and ("RACE "..launch.championship.race_index.."/5") or launch.tour and ("TOUR LEG "..tostring(launch.tour.leg)) or nil,
        track=string.upper(track and track.name or ""),
        world=string.upper(world and world.config and world.config.name or ""),
        laps=difficulty.get(launch.difficulty).lap_count,
        difficulty=string.upper(difficulty.get(launch.difficulty).name),
        assists=dmodel.assists_line(launch.assists),
    }
end
-- Reducer. c = carry {confirm=<command>|nil, leave_at=<time>|nil}; name = nav name; command = the focused/clicked
-- button's command (dialog buttons use "confirm_no" / "confirm_yes"). Returns action[,argument] or nil (ignore).
function M.act(c,name,command)
    if c.leave_at then return nil end
    if name=="back" or name=="resume" then
        if c.confirm then return "cancel" end
        return "leave"
    end
    if name~="confirm" then return nil end
    if c.confirm then
        if command=="confirm_yes" then return "send",c.confirm end
        return "cancel"
    end
    if command=="resume" then return "leave" end
    local item=M.ITEMS[M.INDEX[command or ""]]
    if item and item.confirm then return "open",command end
    if item then return "send",command end
    return nil
end
-- Keycap words (three cells max).
M.HELP={
    keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","SELECT"},{"ESC","RESUME"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"A","SELECT"},{"B / START","RESUME"}},
    both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","SELECT"},{"ESC / B / START","RESUME"}},
}
M.DIALOG_HELP={
    keyboard={{"ARROWS / WASD","MOVE"},{"ENTER","CONFIRM"},{"ESC","CANCEL"}},
    gamepad={{"D-PAD / STICK","MOVE"},{"A","CONFIRM"},{"B","CANCEL"}},
    both={{"ARROWS / WASD / D-PAD","MOVE"},{"ENTER / A","CONFIRM"},{"ESC / B","CANCEL"}},
}
return M
