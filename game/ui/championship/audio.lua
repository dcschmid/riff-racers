-- Semantic show events backed by the existing licensed UI bank.
local M={}
local events={ui_navigate="navigate",ui_confirm="confirm",driver_selected="navigate",race_results="challenge_complete",
    championship_points="personal_best",trophy_unlocked="reward_unlock",championship_victory="challenge_complete"}
function M.play(event)
    local cue=events[event]
    if cue then require("game.core.audio.service").play_ui(cue,{gain=.55}) end
end
return M
