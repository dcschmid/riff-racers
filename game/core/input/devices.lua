local input=require "game.core.kart.input"
-- SLOTS is the number of local racers the lobby/data layer supports; gameplay, results and the HUD still assume two.
local M={devices={},pads={},slots={},revision=0,inputs={},SLOTS=2,ready_at=0,was_ready=false}
local connected,disconnected,raw=hash("pad_connected"),hash("pad_disconnected"),hash("pad_raw")
local idle={throttle=0,brake=0,steer=0,drift=false,boost=false,recover=false}
-- Overridable clock (tests set it); the lobby stamps the moment every racer became ready.
function M.clock() return socket and socket.gettime and socket.gettime() or os.clock() end
local function missing()
    for number=1,M.SLOTS do if M.slots[number] and M.slots[number].lost then return number end end
end
local function all_ready()
    for number=1,M.SLOTS do if not (M.slots[number] and M.slots[number].ready) then return false end end
    return not missing()
end
local function changed()
    M.revision=M.revision+1
    local ok=all_ready()
    if ok and not M.was_ready then M.ready_at=M.clock() end
    M.was_ready=ok
end
local function keyboard()
    M.devices.keyboard={id="keyboard",label="Keyboard",connected=true,input=input.new(true)}
end
function M.reset()
    M.devices={};M.pads={};M.slots={};M.inputs={};keyboard();changed()
end
M.reset()
function M.handle(id,action)
    local device=M.devices.keyboard
    if action.gamepad~=nil then
        device=M.pads[action.gamepad]
        if id==connected or not device then
            if not device or not device.connected then
                local generation=device and device.generation+1 or 1
                device={id="gamepad:"..action.gamepad..":"..generation,index=action.gamepad,generation=generation,
                    label="Controller "..(action.gamepad+1),connected=true,input=input.new(true)}
                M.pads[action.gamepad]=device;M.devices[device.id]=device
            end
            device.name=action.gamepad_name or device.name
            device.guid=action.gamepad_guid or device.guid
            device.unknown=action.gamepad_unknown==true;changed()
            if sys and require("game.core.build_info").dev_config("racing.input_debug","0")=="1" then
                print("RIFF_DEVICE index="..device.index.." name="..tostring(device.name).." unknown="..tostring(device.unknown))
            end
        end
        if id==disconnected then
            device.connected=false;input.clear(device.input,true)
            for _,slot in pairs(M.slots) do if slot.device==device.id then slot.lost=true;slot.ready=false end end
            changed();return device,"disconnected"
        end
        if action.gamepad_unknown then device.unknown=true end
    end
    if id~=connected and id~=raw and device.connected and not device.unknown then input.event(device.input,id,action) end
    return device,id==connected and "connected" or nil
end
function M.slot_for(device)
    for number,slot in pairs(M.slots) do if slot.device==device.id then return number end end
end
-- The slot a joining device would get: the keyboard only ever plays Player 1, a controller takes the lowest free slot.
function M.next_slot(device)
    if device and device.id=="keyboard" then return not M.slots[1] and 1 or nil end
    for number=1,M.SLOTS do if not M.slots[number] then return number end end
end
function M.join(device)
    if not device or not device.connected or device.unknown or M.slot_for(device) then return end
    local number=M.next_slot(device)
    if not number then return end
    M.slots[number]={device=device.id,ready=false,lost=false};input.clear(device.input,true);changed()
    return number
end
-- Why a join was refused (nil when it would succeed): "keyboard_taken" or "full".
function M.refusal(device)
    if M.next_slot(device) then return end
    if device and device.id=="keyboard" and M.next_slot({id="pad"}) then return "keyboard_taken" end
    return "full"
end
function M.solo(device)
    M.slots={};M.join(device)
    if not M.slots[1] then M.join(M.devices.keyboard) end
    M.slots[1].ready=true
end
function M.lobby()
    M.slots={};M.clear();changed()
end
function M.toggle_ready(number)
    local slot=M.slots[number]
    if slot and not slot.lost then slot.ready=not slot.ready;changed() end
end
function M.leave(number)
    local slot=M.slots[number]
    if slot and slot.ready then slot.ready=false else M.slots[number]=nil end
    changed()
end
M.ready,M.missing=all_ready,missing
-- A lost slot (its controller vanished) can be given up; a live slot is left with M.leave.
function M.release(number)
    local slot=M.slots[number]
    if not slot or not slot.lost then return false end
    M.slots[number]=nil;changed();return true
end
function M.claim(number,device)
    local slot=M.slots[number]
    if not slot or not slot.lost or not device or not device.connected or device.unknown or M.slot_for(device) then return false end
    slot.device=device.id;slot.lost=false;slot.ready=true;input.clear(device.input,true);changed();return true
end
function M.clear()
    for _,device in pairs(M.devices) do input.clear(device.input,true) end
end
function M.read()
    for number=1,M.SLOTS do
        local slot=M.slots[number];local device=slot and M.devices[slot.device]
        M.inputs[number]=device and device.connected and not slot.lost and input.read(device.input,true) or idle
    end
    return M.inputs
end
function M.description(number)
    local slot=M.slots[number];local device=slot and M.devices[slot.device]
    return device and device.label or "Not joined"
end
-- One lobby card's facts: status "empty" | "joined" | "ready" | "lost", plus the device kind, label and detected name.
function M.card(number)
    local slot=M.slots[number];local device=slot and M.devices[slot.device]
    local card={number=number,status=not slot and "empty" or slot.lost and "lost" or slot.ready and "ready" or "joined"}
    if device then card.kind=device.id=="keyboard" and "keyboard" or "gamepad";card.label=device.label;card.name=device.name end
    return card
end
return M
