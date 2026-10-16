-- Road surface state: how wet the asphalt is and how much snow lies on it. Precipitation (what falls now) and the
-- surface (what the road still carries) are separate on purpose: rain starts fast and the road soaks slowly, and
-- when the rain stops the road stays wet (or white) and dries (melts) slowly. Grip follows the surface, not the sky.
local data=require "game.content.foundation.weather"
local M={}
local S=data.surface
local function clamp(v,low,high) return v<low and low or v>high and high or v end
-- w: weather state; reads w.rain_intensity, w.snow_intensity, w.cloud_amount and the interpolated caps.
function M.step(w,dt)
    local lock=w.lock
    if lock and lock.wetness then w.road_wetness=lock.wetness
    else
        local wet,cap=w.road_wetness,w.wet_cap
        if wet<cap then
            wet=math.min(cap,wet+S.wet_gain*w.rain_intensity^S.wet_gain_exponent*dt)
        elseif wet>cap then
            -- drying: slower under cloud, slower while it still rains, slow in the last damp traces
            local cloud=1-(1-S.wet_dry_cloud)*w.cloud_amount
            local rate=S.wet_dry_rate*cloud*(1-w.rain_intensity)*(S.wet_dry_floor+(1-S.wet_dry_floor)*wet)
            wet=math.max(cap,wet-rate*dt)
        end
        w.road_wetness=clamp(wet,0,1)
    end
    if lock and lock.snow then w.snow_amount=lock.snow
    else
        local snow,cap=w.snow_amount,w.snow_cap
        if snow<cap then
            snow=math.min(cap,snow+S.snow_gain*w.snow_intensity^S.snow_gain_exponent*dt)
        elseif snow>cap then
            local cloud=1-(1-S.snow_melt_cloud)*w.cloud_amount
            local rate=S.snow_melt_rate*cloud*(1-w.snow_intensity)*(S.snow_melt_floor+(1-S.snow_melt_floor)*snow)
            snow=math.max(cap,snow-rate*dt)
        end
        w.snow_amount=clamp(snow,0,1)
    end
    -- spray potential: what a tyre can throw up at speed (wet asphalt, slush); the visual layer scales it by speed and slip
    w.spray_intensity=math.max(w.road_wetness,w.snow_amount*.7)
end
return M
