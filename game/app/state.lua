-- Small shared presentation bridge. Race logic continues to use core/session.lua.
return {current="BOOT",revision=0,launch=nil,settings=nil,world_index=1,track_index=1,
    track_stage="world",error=nil,debug=false,
    -- Screen that opened Driving Assists ("DIFFICULTY" in the setup flow, "SETTINGS" otherwise); the UI reads it for context.
    assists_return=nil,
    -- True from the moment a race is paused until any screen outside the pause stack is entered (game.app.pause_flow);
    -- settings_return is "PAUSE" while Settings was opened from Pause; pause_focus restores the Pause row afterwards.
    pause_ui=false,settings_return=nil,pause_focus=nil,
    -- Track id unlocked by the race that just finished; the track screen shows it as NEW once.
    new_unlock=nil,
    -- Title presentation: the camera eases to the menu pose once the title starts leaving;
    -- scene_ready is true once the showcase scene is the active camera.
    title_leaving=false,scene_ready=false,
    -- Garage preview read by the showcase stage while GARAGE is current: {paint={r,g,b}|nil,trail={r,g,b}|nil,show=bool}.
    garage_preview=nil}
