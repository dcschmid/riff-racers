-- Developer controls for the weather (development builds only, while the F1 overlay is on): cycle the forced weather state, lock the road
-- wetness or the snow, roll another weather seed. Nothing here is reachable from a release build, and the weather works without it.
--   Home preset   AUTO -> CLEAR -> LIGHT RAIN -> HEAVY RAIN -> SNOW -> HEAVY SNOW -> WET ROAD -> SNOW ROAD -> SLUSH ROAD -> PACKED SNOW ROAD (only what the track can show) -> AUTO
--   F10 state   AUTO -> the states this track allows, in ladder order       F11 wetness   free -> 0 -> .5 -> 1
--   F12 snow    free -> 0 -> .5 -> 1 (tracks with snow only)               Insert seed   the next weather seed (a new timeline)
-- A preset is only an override (the same one the F10-F12 keys set): it never changes a race seed, and AUTO returns to the seeded timeline.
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
    actions=actions or {[hash("weather_preset")]="preset",[hash("weather_state")]="state",[hash("weather_wetness")]="wetness",[hash("weather_snow")]="snow",[hash("weather_seed")]="seed"}
    local name=actions[id]
    if not name then return nil end
    local text=M.command(session,name)
    if text then print("RIFF_WEATHER_DEBUG "..text) end
    return text or ""
end
-- The presets: a forced sky and road. `need` is the state a track must allow for the preset to be offered (a rain track has no snow preset).
M.PRESETS={
    {id="auto",label="AUTO"},
    {id="clear",label="FORCE CLEAR",state={"clear","clear_cold"},wetness=0,snow=0},
    {id="light_rain",label="FORCE LIGHT RAIN",state={"light_rain"}},
    {id="heavy_rain",label="FORCE HEAVY RAIN",state={"heavy_rain"}},
    {id="snow",label="FORCE SNOW",state={"snow"}},
    {id="heavy_snow",label="FORCE HEAVY SNOW",state={"heavy_snow"}},
    {id="wet_road",label="FORCE WET ROAD",state={"clear"},wetness=1},
    {id="snow_road",label="FORCE SNOW-COVERED ROAD",state={"clear_cold"},snow=1},
    {id="slush_road",label="FORCE SLUSH ROAD",state={"clear_cold"},snow=.75,wetness=.65},
    {id="no_fog",label="NO FOG",atmosphere="no_fog"},
    {id="light_haze",label="LIGHT HAZE",atmosphere="light_haze"},
    {id="morning_mist",label="MORNING MIST",atmosphere="morning_mist"},
    {id="ground_fog",label="GROUND FOG",atmosphere="ground_fog"},
    {id="dense_fog",label="DENSE FOG",atmosphere="dense_fog"},
    {id="fog_banks",label="FOG BANKS",atmosphere="fog_banks"},
    {id="rain_with_fog",label="RAIN WITH FOG",state={"rain"},atmosphere="rain_with_fog"},
    {id="snow_with_fog",label="SNOW WITH FOG",state={"snow"},atmosphere="snow_with_fog"},
    {id="packed_road",label="FORCE PACKED SNOW ROAD",state={"clear_cold"},snow=.85,packed=.95},
}
-- The presets this weather's track can show, AUTO first.
function M.presets(w)
    local out={}
    for _,preset in ipairs(M.PRESETS) do
        local ok=preset.state==nil
        for _,state in ipairs(preset.state or {}) do if profile.allows(w.profile,state) then ok=true;preset=setmetatable({pick=state},{__index=preset}) end end
        if preset.atmosphere and not require("game.core.weather.atmosphere").allowed(w.profile,preset.atmosphere) then ok=false end
        if ok then out[#out+1]=preset end
    end
    return out
end
-- Applies a preset by id (nil = the next one after the current). Returns its label.
function M.preset(session,id)
    local w=session.weather
    if not w or not w.enabled then return nil end
    local list=M.presets(w)
    local at=1
    for i,p in ipairs(list) do if p.id==(id or w.preset_id or "auto") then at=i end end
    local pick=id and list[at] or list[at%#list+1]
    if id and pick.id~=id then return nil end
    w=manager.set_override(w,pick.pick,pick.wetness,pick.snow,pick.packed,pick.atmosphere or "auto")
    session.weather=w
    w.preset_id=pick.id
    return pick.label
end
-- name: "preset" | "state" | "wetness" | "snow" | "seed"; returns a short text for the overlay, or nil when nothing could be done.
function M.command(session,name)
    local w=session.weather
    if not w or not w.enabled then return nil end
    local o=w.override or {}
    if name=="preset" then
        local label=M.preset(session)
        return label and ("WEATHER "..label)
    elseif name=="state" then
        local list={false}
        for _,state in ipairs(profile.allowed_states(w.profile)) do list[#list+1]=state end
        local at=1
        for i,v in ipairs(list) do if v==(o.state or false) then at=i end end
        local pick=list[at%#list+1]
        manager.set_override(w,nilable(pick),o.wetness,o.snow,o.packed)
        return "WEATHER "..(pick and string.upper(pick) or "AUTO")
    elseif name=="wetness" then
        local pick=next_lock(o.wetness)
        manager.set_override(w,o.state,nilable(pick),o.snow,o.packed)
        return "WETNESS "..(pick==false and "FREE" or string.format("%.1f",pick))
    elseif name=="snow" then
        local pick=next_lock(o.snow)
        manager.set_override(w,o.state,o.wetness,nilable(pick),o.packed)
        return "SNOW "..(pick==false and "FREE" or string.format("%.1f",pick))
    elseif name=="seed" then
        manager.reseed(w,w.seed%999999+1)
        return "WEATHER SEED "..w.seed
    end
end
-- The overlay's weather lines (plain strings, short: the graphics panel covers the right half of the screen).
function M.lines(session)
    local w=session.weather
    if not w or not w.enabled then return "WEATHER off (dry)","","","","" end
    local o=w.override or {}
    local mode=(o.state and string.upper(o.state)) or "AUTO"
    local next_key=manager.upcoming(w)
    local first=string.format("WEATHER seed %d  %s / %s  race %.2f",w.seed,string.upper(w.scenario),string.upper(w.atmosphere.scenario),w.race_progress)
    -- transition progress: the ladder position (1 = the first rung) against the rung the timeline is heading for
    local second=string.format("%s > %s  step %.2f/%d  cloud %.2f  rain %.2f  snowfall %.2f",string.upper(w.current_state),string.upper(w.target_state),w.level,w.target,
        w.cloud_amount,w.rain_intensity,w.snow_intensity)
    local third=string.format("wet %.2f  snow %.2f  packed %.2f  warm %.2f  dark %.2f  grip %.3f  spray %.2f  override %s%s%s%s%s",w.road_wetness,w.snow_amount,w.snow_packed or 0,w.warm or 0,w.ambient_darkness,w.gameplay.grip,w.spray_intensity,
        mode,o.wetness and string.format(" wet=%.1f",o.wetness) or "",o.snow and string.format(" snow=%.1f",o.snow) or "",o.packed and string.format(" packed=%.1f",o.packed) or "",
        next_key and string.format("  next %s @%.2f",string.upper(next_key.state),next_key.progress) or "")
    -- what the weather costs right now: GPU volumes (visible streaks and flakes), karts that throw spray, live splashes, puddles, tyre-mark segments
    local fx=require("game.render.weather_fx").stats(session)
    local fourth=string.format("fx rain %d  snow %d  spray karts %d  splashes %d  puddles %d/%d  marks %d",fx.rain,fx.snow,fx.spray,fx.splashes,fx.puddles_full,fx.puddles,fx.marks)
    local a=w.atmosphere
    local fifth=string.format("FOG %s %s density %.2f start %.0fm end %.0fm height %.1fm vis %.2f",a.fog_density+a.ground_fog_amount>.001 and "ON" or "OFF",
        string.upper(a.type),a.fog_density,a.fog_start_distance,a.fog_end_distance,a.fog_height,a.visibility_factor)
    local sixth=string.format("FOG RGB %.2f %.2f %.2f WIND dir %.2f %.2f speed %.1fm/s gust %.2f duration %.1fs time %.1f",a.fog_color[1],a.fog_color[2],a.fog_color[3],
        a.wind_x,a.wind_z,a.wind_strength,a.wind_gust_intensity,a.wind_gust_duration,a.elapsed)
    return first,second,third,fourth,fifth,sixth
end
return M
