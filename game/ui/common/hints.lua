-- Menu hint words derived from the navigation roles instead of typed into every screen (UI sprint 2, package 02).
-- A role is what the player does in a menu (move, confirm, back, resume); each one lists the engine inputs behind it (`bind`, cross-checked
-- against game/main/controls.input_binding by tests/ui_focus.lua, so a hint cannot name an input that does not exist or an action navigation.lua
-- ignores) and the words shown for it. `words(spec)` turns {{role,label},...} into the three keycap lists widgets.help takes.
--
-- Controller face buttons are named by the letters of the layout the target hardware ships (Xbox layout, Steam Deck): confirm is the bottom
-- face button (GAMEPAD_RPAD_DOWN -> pad_confirm), back the right one (GAMEPAD_RPAD_RIGHT -> pad_back). No controller-family detection exists,
-- so on a PlayStation or Nintendo pad these two letters are positions, not labels: the Controls screen draws them by position for that reason.
-- FACE is the single place to change if the project ever prefers positional words or a family glyph set.
local M={FACE={south="A",east="B"}}
M.ROLES={
    move={nav="direction",
        bind={keyboard={KEY_UP="throttle",KEY_DOWN="brake",KEY_LEFT="left",KEY_RIGHT="right",KEY_W="throttle",KEY_S="brake",KEY_A="left",KEY_D="right"},
            gamepad={GAMEPAD_LPAD_UP="menu_up",GAMEPAD_LPAD_DOWN="menu_down",GAMEPAD_LPAD_LEFT="menu_left",GAMEPAD_LPAD_RIGHT="menu_right",
                GAMEPAD_LSTICK_UP="pad_up",GAMEPAD_LSTICK_DOWN="pad_down",GAMEPAD_LSTICK_LEFT="pad_left",GAMEPAD_LSTICK_RIGHT="pad_right"}},
        words={keyboard="ARROWS / WASD",gamepad="D-PAD / STICK",both="ARROWS / WASD / D-PAD"}},
    confirm={nav="confirm",bind={keyboard={KEY_ENTER="start"},gamepad={GAMEPAD_RPAD_DOWN="pad_confirm"}},
        words={keyboard="ENTER",gamepad=M.FACE.south}},
    back={nav="back",bind={keyboard={KEY_ESC="back"},gamepad={GAMEPAD_RPAD_RIGHT="pad_back"}},
        words={keyboard="ESC",gamepad=M.FACE.east}},
    -- Pause: back and Start both resume (input_router.lua `pause` set); the dialog on top treats Start as NO instead.
    resume={bind={keyboard={KEY_ESC="back"},gamepad={GAMEPAD_RPAD_RIGHT="pad_back",GAMEPAD_START="pad_start"}},
        words={keyboard="ESC",gamepad=M.FACE.east.." / START"}},
}
local function word(role,kind)
    local w=role.words
    if kind=="both" then return w.both or (w.keyboard.." / "..w.gamepad) end
    return w[kind]
end
-- spec: {{role,label},...} -> {keyboard={{words,label},...},gamepad=...,both=...}
function M.words(spec)
    local out={keyboard={},gamepad={},both={}}
    for i,item in ipairs(spec) do
        local role=M.ROLES[item[1]]
        if not role then error("unknown hint role: "..tostring(item[1])) end
        for _,kind in ipairs({"keyboard","gamepad","both"}) do out[kind][i]={word(role,kind),item[2]} end
    end
    return out
end
return M
