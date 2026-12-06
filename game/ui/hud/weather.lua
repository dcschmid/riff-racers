-- Shared weather words for Solo and Co-op. Reads the live state; owns no simulation or event listeners.
local data=require "game.content.foundation.weather"
local M={}
local KIND={clear="clear",clear_cold="clear",partly_cloudy="partly",cloudy="cloud",drizzle="rain",light_rain="rain",rain="rain",heavy_rain="rain",
    flurries="snow",light_snow="snow",snow="snow",heavy_snow="snow"}
function M.describe(out,w)
    out.show=w and w.enabled and w.current_state and true or false
    if not out.show then out.label,out.road="","";return out end
    out.kind=KIND[w.current_state] or "cloud"
    out.label=(data.states[w.current_state] or {}).label or "WEATHER"
    local a=w.atmosphere
    if a and a.fog_density>.12 then
        out.label=w.precipitation>.05 and (w.snow_intensity>.05 and "SNOW + FOG" or "RAIN + FOG") or string.upper(a.type:gsub("_"," "))
    end
    if w.snow_amount>.18 and w.road_wetness>=.30 then out.road="SLUSH"
    elseif w.snow_amount>.22 then out.road=(w.snow_packed or 0)>=.60 and "PACKED SNOW" or "SNOW ON ROAD"
    -- the road is "wet" from the same 0.25 of water as the band word DAMP (weather/lines.lua word, the tyre panel's road now and the "WET ROAD" announcement): from 0.22 the HUD named a wet road
    -- while the words under the kart still said DRY (S5-13: up to 17 s of a race)
    else out.road=w.road_wetness>.25 and "WET ROAD" or "" end
    return out
end
return M
