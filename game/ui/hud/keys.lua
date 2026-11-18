-- The words the HUD uses for a button the person can press (UI sprint 2, package 10). Pure Lua: the bindings table is passed in, so a plain host can test it.
-- The pit button is the only driving action that the HUD asks for: a recommendation without the key that answers it is a riddle. The word is the person's own
-- binding for the device in use (Settings > Controls), the same table the kart input reads (game.core.kart.input_preferences.binding_map), never a fixed "T".
local bindings=require "game.core.preferences.bindings"
local M={FALLBACK="T"}
-- "keyboard" or "gamepad": the device of the first racer. Engine only (reads the live device table); a plain host or a race without a slot reads "keyboard".
function M.device_kind()
    local ok,devices=pcall(require,"game.core.input.devices")
    local slot=ok and devices.slots and devices.slots[1]
    local device=slot and devices.devices and devices.devices[slot.device]
    return device and device.index~=nil and "gamepad" or "keyboard"
end
-- The first source bound to the pit action for that device, in the words of the Controls screen ("T", "BACKSPACE", "LEFT FACE").
-- `map` is the bindings table (defaults when nil); a missing or unknown source falls back to the default word, never to an empty hint.
function M.pit_word(kind,map)
    kind=kind=="gamepad" and "gamepad" or "keyboard"
    map=map or bindings.defaults
    local list=map[kind] and map[kind].pit
    local source=type(list)=="table" and list[1]
    local words=kind=="gamepad" and bindings.buttons or bindings.keys
    return source and words[source] or words[bindings.defaults[kind].pit[1]] or M.FALLBACK
end
-- Every word a binding can produce for the pit action: tests check that each fits its place in the pit corner.
function M.all_words()
    local out={}
    for _,words in ipairs({bindings.keys,bindings.buttons}) do
        for _,word in pairs(words) do out[#out+1]=word end
    end
    table.sort(out)
    return out
end
return M
