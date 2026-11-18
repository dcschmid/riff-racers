-- Controls screen view-model: the control rows for keyboard and controller, which device is shown first and the
-- gameplay tips. Pure Lua. Every row lists the engine bindings it documents (`bind`), and tests/controls_model.lua
-- cross-checks them against game/main/controls.input_binding so this screen cannot drift from the real controls.
--
-- Cell tokens: {cap=...} keycap, {word=...} controller word chip, {face=south|east|west|north,text=...} face button
-- drawn by position (no controller-family detection exists, so no Xbox/PlayStation letters), {sep=true} the "/"
-- between alternatives, {note=...} muted remark.
local M={}
local function cap(t) return {cap=t} end
local function word(t) return {word=t} end
local function face(at,text) return {face=at,text=text} end
local SEP={sep=true}
M.ROWS={
    {id="steer",label="STEER",
        keyboard={cap"A",cap"D",SEP,cap"LEFT",cap"RIGHT"},gamepad={word"LEFT STICK",SEP,word"D-PAD"},
        bind={keyboard={KEY_A="left",KEY_D="right",KEY_LEFT="left",KEY_RIGHT="right"},gamepad={GAMEPAD_LSTICK_LEFT="pad_left",GAMEPAD_LSTICK_RIGHT="pad_right",GAMEPAD_LPAD_LEFT="menu_left",GAMEPAD_LPAD_RIGHT="menu_right"}}},
    {id="accelerate",label="ACCELERATE",
        keyboard={cap"W",SEP,cap"UP"},gamepad={word"R TRIGGER"},
        bind={keyboard={KEY_W="throttle",KEY_UP="throttle"},gamepad={GAMEPAD_RTRIGGER="pad_throttle"}}},
    {id="brake",label="BRAKE",
        keyboard={cap"S",SEP,cap"DOWN"},gamepad={word"L TRIGGER"},
        bind={keyboard={KEY_S="brake",KEY_DOWN="brake"},gamepad={GAMEPAD_LTRIGGER="pad_brake"}}},
    {id="drift",label="DRIFT",
        keyboard={cap"SPACE"},gamepad={word"R BUMPER",SEP,face("east","RIGHT")},
        bind={keyboard={KEY_SPACE="drift"},gamepad={GAMEPAD_RSHOULDER="pad_drift",GAMEPAD_RPAD_RIGHT="pad_back"}}},
    {id="amplify",label="AMPLIFY",
        keyboard={cap"Q"},gamepad={face("south","BOTTOM"),SEP,word"L BUMPER"},
        bind={keyboard={KEY_Q="remix"},gamepad={GAMEPAD_RPAD_DOWN="pad_confirm",GAMEPAD_LSHOULDER="pad_remix"}}},
    {id="recover",label="RECOVER",
        keyboard={cap"BACKSPACE"},gamepad={face("north","TOP")},
        bind={keyboard={KEY_BACKSPACE="recover"},gamepad={GAMEPAD_RPAD_UP="pad_recover"}}},
    {id="restart",label="RESTART",
        keyboard={cap"R"},gamepad={{note="KEYBOARD ONLY"}},
        bind={keyboard={KEY_R="restart"},gamepad={}}},
    {id="pause",label="PAUSE",
        keyboard={cap"ESC",SEP,cap"ENTER"},gamepad={word"START"},
        bind={keyboard={KEY_ESC="back",KEY_ENTER="start"},gamepad={GAMEPAD_START="pad_start"}}},
}
-- The existing explanations, kept verbatim, shown in a compact tip area.
M.TIPS={"Build Groove with drifts, jumps and special routes.","Spend Groove on Amplify for a burst of speed."}
M.LEGEND="FACE BUTTONS BY POSITION: BOTTOM = A / CROSS"
M.COLUMN_TITLE={keyboard="KEYBOARD",gamepad="CONTROLLER"}
-- Keep the help table truthful after a driving binding changes.
function M.rows(profile)
    local bindings=require "game.core.preferences.bindings"
    local map=profile and profile.preferences and profile.preferences.controls.bindings or bindings.defaults
    local out={};local action={accelerate="throttle",brake="brake",drift="drift",amplify="remix",recover="recover"}
    local faces={pad_confirm="south",pad_back="east",pad_recover="north",pad_west="west"}
    local function cell(kind,ids)
        local tokens={}
        for _,id in ipairs(ids) do for _,key in ipairs(map[kind][id]) do
            if #tokens>0 then tokens[#tokens+1]=SEP end
            tokens[#tokens+1]=kind=="keyboard" and cap(bindings.keys[key]) or faces[key] and face(faces[key],bindings.buttons[key]:gsub(" FACE","")) or word(bindings.buttons[key])
        end end
        return tokens
    end
    for _,row in ipairs(M.ROWS) do
        local copy={};for k,v in pairs(row) do copy[k]=v end
        if row.id=="steer" then copy.keyboard=cell("keyboard",{"left","right"})
        elseif action[row.id] then copy.keyboard=cell("keyboard",{action[row.id]}) end
        if row.id=="drift" or row.id=="amplify" or row.id=="recover" then copy.gamepad=cell("gamepad",{action[row.id]}) end
        out[#out+1]=copy
    end
    return out
end
M.HELP={keyboard={{"ESC / ENTER","BACK"}},gamepad={{"B / A","BACK"}},both={{"ESC / ENTER / B / A","BACK"}}}
-- Which device column leads and how strongly each is shown. `both` (no input seen yet, a pad is connected) keeps
-- the keyboard first and neither dimmed. The other device's column is dimmed to DIM, not further: its words are information (the controller bindings while the keyboard
-- is in use) and must stay at 4.5:1; at 0.55 the muted words measured 3.7:1, at 0.72 they measure 5.4:1 (UI sprint 2, package 03 follow-up; active column 9.2:1).
M.DIM=.72
function M.layout(kind)
    if kind=="gamepad" then return {first="gamepad",second="keyboard",alpha={gamepad=1,keyboard=M.DIM},active="gamepad"} end
    if kind=="both" then return {first="keyboard",second="gamepad",alpha={keyboard=1,gamepad=1},active=nil} end
    return {first="keyboard",second="gamepad",alpha={keyboard=1,gamepad=M.DIM},active="keyboard"}
end
-- Crossfade swap: progress p 0..1 -> alpha (dips to 0 at the midpoint) and whether the columns have flipped yet.
function M.swap(p)
    p=math.max(0,math.min(1,p))
    return math.abs(2*p-1),p>=.5
end
function M.context(kind)
    local name=kind=="gamepad" and "CONTROLLER" or kind=="both" and "KEYBOARD / CONTROLLER" or "KEYBOARD"
    return {name,"LAST USED DEVICE"}
end
return M
