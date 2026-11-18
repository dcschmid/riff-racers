-- Small shared presentation bridge. Race logic continues to use core/session.lua.
return {current="BOOT",revision=0,launch=nil,settings=nil,world_index=1,track_index=1,
    track_stage="world",error=nil,debug=false,
    -- Screen that opened Driving Assists ("DIFFICULTY" in the setup flow, "SETTINGS" otherwise); the UI reads it for context.
    assists_return=nil,
    -- True from the moment a race is paused until any screen outside the pause stack is entered (game.app.pause_flow);
    -- settings_return is "PAUSE" while Settings was opened from Pause; pause_focus restores the Pause row afterwards.
    pause_ui=false,settings_return=nil,pause_focus=nil,
    -- Main menu row (its command id) the player chose last; the menu focuses it again on the next visit, then clears it (ui/main_menu/panels.lua).
    menu_return=nil,
    -- Clock time of the last real screen change (flow.enter); view.carried compares it with the double-tap verdict.
    entered_at=nil,
    -- Clock times of the last two fresh Confirm presses (Enter, A, Start) and whether the current one is a double tap; written by input_router,
    -- read by the router's intro skip and, as the nav message field `double`, by screens that drop a double tap (the main menu).
    confirm_prev=nil,confirm_at=nil,confirm_double=false,
    -- Track id unlocked by the race that just finished; the track screen shows it as NEW once.
    new_unlock=nil,
    -- Title presentation: the camera eases to the menu pose once the title starts leaving;
    -- scene_ready is true once the showcase scene is the active camera.
    title_leaving=false,scene_ready=false}
