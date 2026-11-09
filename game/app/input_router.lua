local devices=require "game.core.input.devices"
local navigation=require "game.ui.common.navigation"
local state=require "game.app.state"
local bridge=require "game.core.session"
local M={}
local confirm={};for _,id in ipairs({"start","pad_start","pad_confirm"}) do confirm[hash(id)]=true end
local back={};for _,id in ipairs({"back","pad_back"}) do back[hash(id)]=true end
local pause={};for _,id in ipairs({"start","pad_start","back"}) do pause[hash(id)]=true end
-- A second Confirm right after the last racer readied is held for this long, so a double-tap cannot skip BAND READY.
local CONTINUE_GUARD=.2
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
        state.controller_error=nil
        for _,pad in pairs(devices.pads) do
            if pad.connected and pad.unknown then state.controller_error=(pad.name or pad.label)..": controller mapping unavailable";break end
        end
        if event=="disconnected" and devices.missing() then reconnect(self,flow) end
        return true
    end
    if device.unknown then
        state.controller_error=(device.name or device.label)..": controller mapping unavailable"
        if action.pressed then state.revision=state.revision+1 end
        return true
    end
    if action.pressed then self.last_device=device end
    local fresh=navigation.press(self.nav,id,action,confirm[id] and "confirm" or back[id] and "back")
    local slot=devices.slot_for(device)
    if state.current=="COOP_LOBBY" then
        if fresh then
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
    if state.current=="SETTINGS" and state.settings_binding then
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
        else
            local name=navigation.event(self.nav,id,action)
            dispatch(self,name,action)
        end
        return true
    end
    if state.current=="RACE_INTRO" then
        devices.clear()
        navigation.observe(self.nav,id,action)
        if fresh and confirm[id] then flow.command(self,"skip_reveal")
        elseif fresh and back[id] then flow.command(self,"skip_reveal") end
        return true
    end
    if state.current=="RACE" then
        navigation.observe(self.nav,id,action)
        if self.boot=="race" then return false end
        if not slot then return true end
        if bridge.current and bridge.current.race.phase=="countdown" then
            devices.clear()
            -- Repeated Skip presses cannot open Pause or queue gameplay actions.
            if confirm[id] then return true end
        end
        if action.pressed then
            if pause[id] then self.pause_owner=device.id;flow.pause(self)
            elseif id==hash("restart") then flow.command(self,"retry")
              elseif id==hash("debug") and require("game.core.build_info").is_development() then bridge.current.debug=not bridge.current.debug
              else require("game.core.weather.debug").key(bridge.current,id) end
        end
        return true
    end
      if action.pressed and id==hash("debug") and require("game.core.build_info").is_development() then state.debug=not state.debug;state.revision=state.revision+1;return true end
    self.nav.paging=state.current=="CREDITS" or state.current=="SETTINGS" or state.current=="CHAMPIONSHIP_SETUP" or state.current=="RESULTS" and state.result and state.result.championship~=nil
    self.nav.groups=state.current=="CHAMPIONSHIP_SETUP"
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
