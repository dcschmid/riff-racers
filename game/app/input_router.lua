local devices=require "game.core.input.devices"
local navigation=require "game.ui.common.navigation"
local focus=require "game.ui.common.focus"
local hover=require "game.ui.common.hover"
local state=require "game.app.state"
local bridge=require "game.core.session"
local M={}
local confirm={};for _,id in ipairs({"start","pad_start","pad_confirm"}) do confirm[hash(id)]=true end
local back={};for _,id in ipairs({"back","pad_back"}) do back[hash(id)]=true end
local click=hash("click")
local pad_start=hash("pad_start")
local pause={};for _,id in ipairs({"start","pad_start","back"}) do pause[hash(id)]=true end
-- Clock for the Confirm record: the device layer's (tests set it), else the engine's.
local function now()
    if devices.clock then return devices.clock() end
    return socket and socket.gettime and socket.gettime() or os.clock()
end
-- A second Confirm right after the last racer readied is held for this long, so a double-tap cannot skip BAND READY.
local CONTINUE_GUARD=.2
-- The grid's tyre choice (core/pit/choice.lua, drawn by the HUD while the countdown runs) reads the steering of the person at the controls. The countdown
-- below clears every device on every event, so that nothing a player holds is queued up for GO; that also wiped the steering before the choice could
-- read it, and the choice could not be changed by any device (UI sprint 2, package 07, measured on the unchanged build). So the one event is read here,
-- after the device has taken it and before the clear: the steering of that device goes to the choice of the human who plays on it. The clear itself, the
-- blocked held inputs and everything the kart will read at GO are untouched. Each device steers the choice of the human on its own slot (solo: the one panel;
-- co-op: the strip of that viewport, ui/coop/tyres.lua).
local function grid_choice(device,slot)
    local session=bridge.current
    if not session or not session.tyre_pick or not slot or not device or not device.input then return end
    local controls=require("game.core.kart.input").read(device.input,false)
    local choice=require "game.core.pit.choice"
    for id,p in ipairs(session.participants or {}) do
        if p.type=="human" and p.player_slot==slot then choice.input(session,id,controls) end
    end
end
-- A click during the grid's choice: a compound card selects it, START RACE (while the grid waits) ends the wait. Returns true when the click was for the panel.
-- The geometry is the widget's own (ui/hud/tyre_layout.lua) for the real window and the saved HUD SCALE.
local function grid_click(self,flow,action,waiting)
    local session=bridge.current
    if not session or session.mode=="coop" or not action or not action.x or not session.tyre_pick then return false end
    local choice=require "game.core.pit.choice"
    local geometry=require "game.ui.hud.tyre_layout"
    local id
    for i,p in ipairs(session.participants or {}) do if p.type=="human" then id=i;break end end
    local view=id and choice.view(session,id)
    if not view then return false end
    local part=geometry.hit(require("game.ui.common.frame").get(),require("game.ui.hud.layout").hud_scale(),#view.options,view.hold~=nil,action.x,action.y)
    if part=="start" and waiting then flow.command(self,"grid_start");return true end
    if type(part)=="number" and view.options[part] then choice.select(session,id,view.options[part].id);return true end
    return false
end
local function reconnect(self,flow)
    if not devices.missing() or not bridge.current then return end
    if state.current~="RECONNECT" then self.reconnect_return=state.current;self.reconnect_owner=self.pause_owner;self.reconnect_was_paused=bridge.current.race.paused and not bridge.current.rewind_player end
    flow.pause(self);flow.enter(self,"RECONNECT")
end
-- Local co-op lobby: one device per racer. Confirm joins (or claims a lost slot), again readies, and again continues once
-- everyone is ready; Back unreadies, then leaves, then (with no slot) gives up a lost slot or exits the lobby.
local function lobby(self,flow,device,slot,id)
    if confirm[id] then
        if not slot then
            local missing=devices.missing()
            local joined
            if missing then joined=devices.claim(missing,device) else joined=devices.join(device) end
            if not joined then state.lobby_notice={reason=devices.refusal(device) or "full",at=devices.clock()} end
        elseif devices.ready() then
            if devices.clock()-devices.ready_at>=CONTINUE_GUARD then flow.enter(self,"COOP_SELECT") end
        else devices.toggle_ready(slot) end
    elseif back[id] then
        if slot then devices.leave(slot)
        elseif devices.missing() then devices.release(devices.missing())
        else flow.command(self,"main_menu") end
    end
end
function M.handle(self,id,action,flow,dispatch)
    local device,event=devices.handle(id,action)
    if event then
        if event=="disconnected" and state.settings_binding then state.settings_binding=nil;if state.settings_ui then state.settings_ui.dialog=nil end end
        navigation.event(self.nav,id,action)
        state.revision=state.revision+1
        -- Connecting an unmapped HID is not a problem by itself (laptop keyboard modules and mice register as joysticks): the footer warning
        -- appears only when that device is actually used (below), and Settings > Controls still lists it (UI sprint 2, A-04).
        state.controller_error=nil
        if event=="disconnected" and devices.missing() then reconnect(self,flow) end
        return true
    end
    if device.unknown then
        -- Only a deliberate button press counts: axis jitter and releases of a raw, unmapped HID (laptop keyboard modules expose a "System
        -- Control" joystick) must not raise the footer warning (UI sprint 2, A-04).
        if action.pressed then
            state.controller_error=(device.name or device.label)..": controller mapping unavailable"
            state.revision=state.revision+1
        end
        return true
    end
    -- A mapped device (or the keyboard) is in use: a warning about another, unmapped device is stale.
    if state.controller_error and action.pressed then state.controller_error=nil;state.revision=state.revision+1 end
    if action.pressed then self.last_device=device end
    local fresh=navigation.press(self.nav,id,action,confirm[id] and "confirm" or back[id] and "back")
    -- The times of the last two Confirms (a fresh Enter / A / Start press, or a mouse click / touch), and whether this one is the second half of a
    -- double tap (ui/common/focus.lua double_tap). Every event resets the verdict, so Space, which is no recorded Confirm, is never judged by an older one.
    state.confirm_double=false
    if (fresh and confirm[id]) or (id==click and action.pressed) then
        state.confirm_prev,state.confirm_at=state.confirm_at,now()
        state.confirm_double=focus.double_tap(state.confirm_prev,state.confirm_at)
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
            print(string.format("SHELL_CONFIRM_GAP %.3f %s",state.confirm_prev and state.confirm_at-state.confirm_prev or -1,tostring(state.confirm_double)))
        end
    end
    local slot=devices.slot_for(device)
    if state.current=="COOP_LOBBY" then
        -- The second half of a double tap on CO-OP in the main menu must not join a racer the player has not seen yet.
        if fresh and not focus.carried(state.confirm_double,state.entered_at,now()) then
            state.lobby_input_kind=device.index~=nil and "gamepad" or "keyboard"
            lobby(self,flow,device,slot,id);state.revision=state.revision+1
        end
        return true
    end
    -- Co-op Select is a shared menu, but a controller that never joined cannot drive it; it can only reclaim a lost slot.
    if state.current=="COOP_SELECT" and device.index~=nil and not slot then
        if action.pressed and confirm[id] and devices.missing() and devices.claim(devices.missing(),device) then state.revision=state.revision+1 end
        return true
    end
    if state.current=="RECONNECT" then
        if state.reconnect_exit_confirm then
            local name=navigation.event(self.nav,id,action)
            if not ((confirm[id] or back[id]) and not fresh) then dispatch(self,name,action) end
        elseif fresh and confirm[id] then
            local missing=devices.missing()
            if missing then
                  local old=devices.slots[missing].device
                  if devices.claim(missing,device) and self.reconnect_owner==old then self.reconnect_owner=device.id end
                  state.revision=state.revision+1
            else
                if self.reconnect_return=="PAUSE" or self.reconnect_return=="HELP" or self.reconnect_was_paused then
                    self.pause_owner=self.reconnect_owner;flow.enter(self,self.reconnect_return)
                else flow.resume(self,self.reconnect_return or "RACE") end
            end
        elseif fresh and back[id] then
            state.reconnect_exit_confirm=true;navigation.clear(self.nav);state.revision=state.revision+1
        end
        return true
    end
    -- The pause owner's device alone drives Pause, Controls, Settings and Driving Assists while the race is paused.
    if state.pause_ui and self.pause_owner and device.id~=self.pause_owner then return true end
    -- A pointer moving over one of the screens in ui/common/hover.lua focuses the button under it; every other screen ignores pointer motion, as before.
    -- (Behind the pause owner's check above: a pointer cannot act in a pause that a controller opened, just like a click cannot.)
    if id==nil and action.x and hover.enabled(state.current) and ((action.dx or 0)~=0 or (action.dy or 0)~=0) then
        dispatch(self,"hover",action);return true
    end
    if state.current=="SETTINGS" and state.settings_binding then
        -- W / A / S / D and the arrows are menu directions too. The key that ends the capture is still down when the swap dialog (or the list) comes back, and its
        -- OS repeats would count as a new press and move the dialog's focus off KEEP BINDINGS. Observing it first makes `clear` block it until it is released (F-09).
        navigation.observe(self.nav,id,action)
        navigation.clear(self.nav)
        if action.pressed then
            if id==hash("back") or id==hash("pad_start") then dispatch(self,"back",action)
            elseif id==hash("click") then dispatch(self,"confirm",action)
            else
                local sources=require "game.core.kart.input_preferences"
                local source=sources.physical[id] or sources.buttons[id]
                if source then dispatch(self,"binding:"..source,action) end
            end
        end
        return true
    end
    -- Start resumes through the Pause screen so its short fade plays (a dialog treats it as NO).
    if state.current=="PAUSE" and action.pressed and id==hash("pad_start") then
        navigation.event(self.nav,id,action);dispatch(self,"resume",action);return true
    end
    if state.current=="REWIND_PLAY" then
        navigation.observe(self.nav,id,action)
        if fresh and id==hash("pad_start") then flow.pause(self)
        -- Space pauses the replay (the keyboard had no pause key: package 14); Enter / A is NEXT HIGHLIGHT, Esc / B ends the edit, a click picks a button of the lower bar.
        elseif action.pressed and id==hash("drift") then flow.pause(self)
        else
            local name=navigation.event(self.nav,id,action)
            dispatch(self,name,action)
        end
        return true
    end
    if state.current=="RACE_INTRO" then
        devices.clear()
        navigation.observe(self.nav,id,action)
        -- The Confirm that started this race (YES in the Pause dialog, Race Again) is often tapped twice; measured on the unchanged build: the second
        -- tap skipped the intro that had only just begun (focus-gamepad-smoke P9). Back still skips at any time. A click skips like Enter / A (a double
        -- click on the button that started the race is one intention and does not). Every skip is recorded: the keys that follow it within the double-tap
        -- window belong to it, they must not open Pause in the countdown (below).
        if (fresh and confirm[id] and not state.confirm_double) or (fresh and back[id]) or (id==click and action.pressed and not state.confirm_double) then
            state.skip_at=now();flow.command(self,"skip_reveal")
        end
        return true
    end
    if state.current=="RACE" then
        navigation.observe(self.nav,id,action)
        if self.boot=="race" then return false end
        local race=bridge.current and bridge.current.race
        -- the grid waits for the person (race.hold, core/race/manager.lua) or the countdown runs: steering picks the compound, a pointer picks a card or START RACE,
        -- Enter / A / Start ends the wait; nothing the player holds is queued up for GO. A pointer works whichever device is racing.
        local waiting=race and race.phase=="ready" and race.hold~=nil
        if id==click and action.pressed and race and (race.phase=="countdown" or waiting) and grid_click(self,flow,action,waiting) then return true end
        if not slot then return true end
        local counting=race and race.phase=="countdown"
        if counting or waiting then
            grid_choice(device,slot)
            devices.clear()
            -- A second tap of the Confirm that began the race must not start it (the same guard as the opening's skip).
            if waiting and fresh and confirm[id] and not state.confirm_double then flow.command(self,"grid_start");return true end
            -- Repeated Skip presses cannot open Pause or queue gameplay actions. The controller's Start is the exception while the countdown runs (the grid's
            -- wait is where it means START RACE): it paused the race from GO on only, so a pad had no way to pause in the countdown (measured, package 11).
            if confirm[id] and not (counting and id==pad_start) then return true end
        end
        if action.pressed then
            if pause[id] then
                -- Esc / B / Start pressed again right after the skip that began the countdown are the rest of a mashed skip, not a request for Pause (measured on the
                -- unchanged build: mashing Esc to skip the opening opened Pause 0.2 s into the countdown). The window follows the last such press, so a steady
                -- mash is swallowed whole; a press after a pause in the rhythm is deliberate.
                local at=now()
                if focus.double_tap(state.skip_at,at) then state.skip_at=at
                else self.pause_owner=device.id;flow.pause(self) end
            elseif id==hash("restart") then flow.command(self,"retry")
              elseif id==hash("debug") and require("game.core.build_info").is_development() then bridge.current.debug=not bridge.current.debug
              else require("game.core.weather.debug").key(bridge.current,id) end
        end
        return true
    end
      if action.pressed and id==hash("debug") and require("game.core.build_info").is_development() then state.debug=not state.debug;state.revision=state.revision+1;return true end
    self.nav.paging=state.current=="CREDITS" or state.current=="SETTINGS" or state.current=="CHAMPIONSHIP_SETUP" or state.current=="CHAMPIONSHIP_CEREMONY" or state.current=="RESULTS" and state.result and state.result.championship~=nil
    self.nav.groups=state.current=="CHAMPIONSHIP_SETUP"
    -- Tab and Y open the optional tables of the finale and of the race finish (the 3D podium is up), as their footers say; they did nothing (R-07).
    self.nav.tabs=state.current=="CHAMPIONSHIP_CEREMONY" or state.current=="RESULTS" and state.podium~=nil
    self.nav.credits=state.current=="CREDITS"
    self.nav.settings=state.current=="SETTINGS"
    local name=navigation.event(self.nav,id,action)
    dispatch(self,name,action)
    return true
end
function M.ready(self,flow)
    if devices.missing() then reconnect(self,flow) end
end
return M
