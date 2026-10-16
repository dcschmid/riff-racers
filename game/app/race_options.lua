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
-- The weather of a race. A real race always gets one (a scenario drawn from the track's profile and the race seed). Development builds can
-- steer it: racing.weather=off, racing.weather_seed, racing.weather_state (AUTO or a state of the track), racing.weather_scenario,
-- racing.weather_peak, racing.wetness / racing.snow (0..1, locks the road), racing.weather_log=1 (prints the timeline and every change).
-- Probes stay dry unless they ask for weather explicitly (racing.weather=on or one of the settings above).
local AUTOMATED={"autoplay","smoke","input_probe","polish_probe","foundation_probe","benchmark","profile_dump","graphics_probe","headless_probe","lap_probe","cut_probe","pit_probe","collision_probe","audio_probe"}
local function weather_options(probe)
    local build=require "game.core.build_info"
    local function cfg(key) return build.dev_config("racing."..key,"") end
    -- Any automated run (probes, benchmarks, art captures) is a dry race unless it asks for weather: the recorded baselines stay what they were.
    for _,key in ipairs(AUTOMATED) do local v=cfg(key);if v~="" and v~="0" then probe=true end end
    local explicit=false
    for _,key in ipairs({"weather_seed","weather_state","weather_scenario","wetness","snow"}) do if cfg(key)~="" then explicit=true end end
    local mode=cfg("weather")
    if mode=="off" or (probe and not explicit and mode~="on") then return nil end
    local options={laps=tonumber(cfg("foundation_laps")),seed=tonumber(cfg("weather_seed")),scenario=cfg("weather_scenario")~="" and cfg("weather_scenario") or nil,
        peak=cfg("weather_peak")~="" and cfg("weather_peak") or nil,log=cfg("weather_log")=="1" and print or nil}
    local state=string.lower(cfg("weather_state"))
    if state=="auto" then state="" end
    if state~="" or cfg("wetness")~="" or cfg("snow")~="" then
        options.override={state=state~="" and state or nil,wetness=tonumber(cfg("wetness")),snow=tonumber(cfg("snow"))}
    end
    return options
end
function M.runtime(probe)
    if probe then local weather=weather_options(true);return weather and {weather=weather} or {} end
    local launch=state.launch or {};local override=require("game.core.build_info").dev_config("racing.difficulty","")
    return {difficulty=override~="" and difficulty.get(override).id or launch.difficulty or "headliner",
          assists=launch.assists,seed=launch.seed,mode=launch.mode,humans=launch.humans,
          telemetry=require("game.core.build_info").dev_config("racing.ai_telemetry","0")=="1" or require("game.core.build_info").dev_config("racing.foundation_probe","0")=="1",
          debug_scoring=require("game.core.build_info").dev_config("racing.scoring_debug","0")=="1",weather=weather_options(false)}
end
return M
