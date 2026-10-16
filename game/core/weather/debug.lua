-- Developer controls for the weather (development builds only, while the F1 overlay is on): cycle the forced weather state, lock the road
-- wetness or the snow, roll another weather seed. Nothing here is reachable from a release build, and the weather works without it.
--   F10 state   AUTO -> the states this track allows, in ladder order       F11 wetness   free -> 0 -> .5 -> 1
--   F12 snow    free -> 0 -> .5 -> 1 (tracks with snow only)               Insert seed   the next weather seed (a new timeline)
local manager=require "game.core.weather.manager"
local profile=require "game.core.weather.profile"
local M={}
local LOCKS={false,0,.5,1}                  -- false = free (AUTO); an entry that is nil would end the list
local function next_lock(current)
    if current==nil then current=false end
    for i,v in ipairs(LOCKS) do
        if v==current then return LOCKS[i%#LOCKS+1] end
    end
    return false
end
local function nilable(v) if v==false then return nil end return v end
-- The key actions (controls.input_binding) and the command each one runs. Needs the engine's hash(), so it is built on first use.
local actions
-- Handles a key action while the F1 overlay is on in a development build; returns the overlay text when it was a weather key, else nil.
function M.key(session,id)
    if not session.debug or not require("game.core.build_info").is_development() then return nil end
    actions=actions or {[hash("weather_state")]="state",[hash("weather_wetness")]="wetness",[hash("weather_snow")]="snow",[hash("weather_seed")]="seed"}
    local name=actions[id]
    if not name then return nil end
    local text=M.command(session,name)
    if text then print("RIFF_WEATHER_DEBUG "..text) end
    return text or ""
end
-- name: "state" | "wetness" | "snow" | "seed"; returns a short text for the overlay, or nil when nothing could be done.
function M.command(session,name)
    local w=session.weather
    if not w or not w.enabled then return nil end
    local o=w.override or {}
    if name=="state" then
        local list={false}
        for _,state in ipairs(profile.allowed_states(w.profile)) do list[#list+1]=state end
        local at=1
        for i,v in ipairs(list) do if v==(o.state or false) then at=i end end
        local pick=list[at%#list+1]
        manager.set_override(w,nilable(pick),o.wetness,o.snow)
        return "WEATHER "..(pick and string.upper(pick) or "AUTO")
    elseif name=="wetness" then
        local pick=next_lock(o.wetness)
        manager.set_override(w,o.state,nilable(pick),o.snow)
        return "WETNESS "..(pick==false and "FREE" or string.format("%.1f",pick))
    elseif name=="snow" then
        local pick=next_lock(o.snow)
        manager.set_override(w,o.state,o.wetness,nilable(pick))
        return "SNOW "..(pick==false and "FREE" or string.format("%.1f",pick))
    elseif name=="seed" then
        manager.reseed(w,w.seed%999999+1)
        return "WEATHER SEED "..w.seed
    end
end
-- The overlay's weather lines (plain strings, short: the graphics panel covers the right half of the screen).
function M.lines(session)
    local w=session.weather
    if not w or not w.enabled then return "WEATHER off (dry)","","" end
    local o=w.override or {}
    local mode=(o.state and string.upper(o.state)) or "AUTO"
    local next_key=manager.upcoming(w)
    local first=string.format("WEATHER seed %d  %s  race %.2f",w.seed,string.upper(w.scenario),w.race_progress)
    -- transition progress: the ladder position (1 = the first rung) against the rung the timeline is heading for
    local second=string.format("%s > %s  step %.2f/%d  cloud %.2f  rain %.2f  snowfall %.2f",string.upper(w.current_state),string.upper(w.target_state),w.level,w.target,
        w.cloud_amount,w.rain_intensity,w.snow_intensity)
    local third=string.format("wet %.2f  snow %.2f  dark %.2f  grip %.3f  spray %.2f  override %s%s%s%s",w.road_wetness,w.snow_amount,w.ambient_darkness,w.gameplay.grip,w.spray_intensity,
        mode,o.wetness and string.format(" wet=%.1f",o.wetness) or "",o.snow and string.format(" snow=%.1f",o.snow) or "",
        next_key and string.format("  next %s @%.2f",string.upper(next_key.state),next_key.progress) or "")
    return first,second,third
end
return M
