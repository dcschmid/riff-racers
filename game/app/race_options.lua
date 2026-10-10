local state=require "game.app.state"
local difficulty=require "game.core.race.difficulty"
local M={serial=0}
function M.refresh(preserve_seed)
    M.serial=M.serial+1
    state.launch.race_id=string.format("%010d_%06d_%06d",os.time(),math.floor(socket.gettime()*1000)%1000000,M.serial)
    local override=require("game.core.build_info").dev_config("racing.difficulty","")
    if not state.launch.locked then
        state.launch.difficulty=override~="" and difficulty.get(override).id or state.settings.difficulty
        state.launch.assists={auto_recovery=state.settings.assists.auto_recovery,track_guidance=state.settings.assists.track_guidance}
    end
    state.launch.seed=tonumber(require("game.core.build_info").dev_config("racing.race_seed",""))
        or (preserve_seed and state.launch.seed) or math.floor(socket.gettime()*1000)%2147483646+M.serial
end
function M.runtime(probe)
    if probe then return {} end
    local launch=state.launch or {};local override=require("game.core.build_info").dev_config("racing.difficulty","")
    return {difficulty=override~="" and difficulty.get(override).id or launch.difficulty or "headliner",
          assists=launch.assists,seed=launch.seed,mode=launch.mode,humans=launch.humans,
          telemetry=require("game.core.build_info").dev_config("racing.ai_telemetry","0")=="1" or require("game.core.build_info").dev_config("racing.foundation_probe","0")=="1",
          debug_scoring=require("game.core.build_info").dev_config("racing.scoring_debug","0")=="1"}
end
return M
