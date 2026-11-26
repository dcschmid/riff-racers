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
    if state.launch.championship then
        local run=require("game.core.championship.manager").active(state.settings,state.launch.world_id)
        state.launch.race_id=require("game.core.championship.manager").race_id(run)
    end
    state.launch.seed=tonumber(require("game.core.build_info").dev_config("racing.race_seed",""))
        or (preserve_seed and state.launch.seed) or math.floor(socket.gettime()*1000)%2147483646+M.serial
end
-- The weather of a race. A real race always gets one (a scenario drawn from the track's profile and the race seed). Development builds can
-- steer it: racing.weather=off, racing.weather_seed, racing.weather_state (AUTO or a state of the track), racing.weather_scenario,
-- racing.weather_peak, racing.weather_thaw=1 (a warm spell after a snow event), racing.wetness / racing.snow / racing.snow_packed (0..1, locks the road),
-- racing.weather_preset=<clear|light_rain|heavy_rain|snow|heavy_snow|wet_road|snow_road|slush_road|packed_road>,
-- racing.weather_log=1 (prints the timeline and every change).
-- Probes stay dry unless they ask for weather explicitly (racing.weather=on or one of the settings above).
local AUTOMATED={"autoplay","smoke","input_probe","polish_probe","foundation_probe","benchmark","profile_dump","graphics_probe","headless_probe","lap_probe","cut_probe","pit_probe","collision_probe","audio_probe"}
local PRESETS={clear={state="clear",wetness=0,snow=0},light_rain={state="light_rain"},heavy_rain={state="heavy_rain"},snow={state="snow"},heavy_snow={state="heavy_snow"},
    wet_road={state="clear",wetness=1},snow_road={state="clear_cold",snow=1},slush_road={state="clear_cold",snow=.75,wetness=.65},packed_road={state="clear_cold",snow=.85,packed=.95}}
local function weather_options(probe)
    local build=require "game.core.build_info"
    local function cfg(key) return build.dev_config("racing."..key,"") end
    -- Any automated run (probes, benchmarks, art captures) is a dry race unless it asks for weather: the recorded baselines stay what they were.
    for _,key in ipairs(AUTOMATED) do local v=cfg(key);if v~="" and v~="0" then probe=true end end
    local explicit=false
    for _,key in ipairs({"weather_seed","weather_state","weather_scenario","weather_thaw","wetness","snow","snow_packed","weather_preset","atmosphere","atmosphere_force"}) do if cfg(key)~="" then explicit=true end end
    local mode=cfg("weather")
    if mode=="off" or (probe and not explicit and mode~="on") then return nil end
    local options={laps=tonumber(cfg("foundation_laps")),seed=tonumber(cfg("weather_seed")),scenario=cfg("weather_scenario")~="" and cfg("weather_scenario") or nil,
        peak=cfg("weather_peak")~="" and cfg("weather_peak") or nil,thaw=cfg("weather_thaw")=="1" or nil,log=cfg("weather_log")=="1" and print or nil}
    options.atmosphere=string.lower(cfg("atmosphere"))
    options.force_atmosphere=cfg("atmosphere_force")=="1"
    local state=string.lower(cfg("weather_state"))
    if state=="auto" then state="" end
    if state~="" or cfg("wetness")~="" or cfg("snow")~="" or cfg("snow_packed")~="" then
        options.override={state=state~="" and state or nil,wetness=tonumber(cfg("wetness")),snow=tonumber(cfg("snow")),packed=tonumber(cfg("snow_packed"))}
    end
    -- racing.weather_preset=clear|light_rain|heavy_rain|snow|heavy_snow|wet_road|snow_road: the developer presets of the F-key overlay (weather/debug.lua), from the start
    local preset=PRESETS[string.lower(cfg("weather_preset"))]
    if preset then options.override={state=preset.state,wetness=preset.wetness,snow=preset.snow,packed=preset.packed} end
    for _,p in ipairs(require("game.core.weather.debug").PRESETS) do
        if p.id==string.lower(cfg("weather_preset")) and p.atmosphere then
            options.atmosphere=p.atmosphere
            if p.state then options.override={state=p.state[1]} end
        end
    end
    return options
end
-- The opening cinematic decision (Settings > Gameplay > Race Intro): "show" runs the presenter,
-- "skip" goes straight to countdown (never marked seen), nil is used by isolated probes.
-- First Time per Track: shown until one ends on its own; a skipped or interrupted opening never counts.
function M.intro_mode()
    local launch=state.launch or {}
    if not state.settings then return nil end
    local mode=require("game.core.preferences.schema").get(state.settings,"gameplay.race_intro")
    if mode=="ALWAYS SKIP" then return "skip" end
    local seen=state.settings.seen_intros
    if mode=="FIRST TIME PER TRACK" and type(seen)=="table" and seen[launch.track_id] then return "skip" end
    return "show"
end
-- What the person picked on the grid, kept for a RETRY of the same race (UI sprint 2, package 07 follow-up). A retry keeps the race seed (refresh(true)), so the
-- forecast is the same one and the pick still means what it meant; a new race has a new seed and ignores it (pit/choice.lua init compares the seeds).
function M.remember_tyres(session)
    local launch=state.launch
    if not launch then return end
    launch.tyre_picks=nil
    if not session or not session.tyre_pick or session.seed~=launch.seed then return end
    local picks={}
    for id,compound in pairs(session.tyre_pick) do picks[id]=compound end
    launch.tyre_picks={seed=launch.seed,picks=picks}
end
function M.runtime(probe)
    -- A probe is a dry race unless it asks for weather. One that does needs a RACE SEED like a real race has one: the tyre choice of the grid reads `session.seed` for the pit forecast, and without it
    -- game/core/pit/forecast.lua:40 ("table index is nil") stopped every lap, race and pit probe with weather at its start (found in S4-25, named exception S4-E6, 2026-11-26). The seed is racing.race_seed if
    -- the probe gives one, else 1. A probe without weather keeps `{}`: its recorded baselines do not move, and a real race (probe false) never comes here.
    if probe then
        local weather=weather_options(true)
        return weather and {weather=weather,seed=tonumber(require("game.core.build_info").dev_config("racing.race_seed",""))or 1} or {}
    end
    local launch=state.launch or {};local override=require("game.core.build_info").dev_config("racing.difficulty","")
    return {intro=M.intro_mode(),
          difficulty=launch.locked and launch.difficulty or (override~="" and difficulty.get(override).id or launch.difficulty or "headliner"),
          assists=launch.assists,seed=launch.seed,mode=launch.mode,humans=launch.humans,tyre_picks=launch.tyre_picks,
          telemetry=require("game.core.build_info").dev_config("racing.ai_telemetry","0")=="1" or require("game.core.build_info").dev_config("racing.foundation_probe","0")=="1",
          debug_scoring=require("game.core.build_info").dev_config("racing.scoring_debug","0")=="1",weather=weather_options(false),
          rivalry_preset=require("game.core.build_info").dev_config("racing.rivalry_preset","")}
end
return M
