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
    -- A thaw (a warm spell the timeline planned after a snow event): the cover melts faster and the melt wets the road, so for a while there is snow and water
    -- together, which is slush. Once the snow is gone the water dries like any other.
    local warm=w.warm or 0
    if warm>.01 and w.snow_amount>0 and not (lock and lock.snow) then
        local melt=math.min(w.snow_amount,S.thaw_melt*warm*(S.thaw_floor+(1-S.thaw_floor)*w.snow_amount)*dt)
        w.snow_amount=w.snow_amount-melt
        if not (lock and lock.wetness) and w.road_wetness<S.thaw_cap then w.road_wetness=math.min(S.thaw_cap,w.road_wetness+melt*S.thaw_water) end       -- melt water wets the road, it does not flood it
    end
    -- Packed snow: left alone, a snow cover is driven flat. While it is not snowing the traffic packs it (slowly); fresh snow buries it again; without snow there
    -- is nothing to pack. One value for the whole road: the surface is the same under every kart, only its look differs along the racing line (the tyre marks).
    if lock and lock.packed then w.snow_packed=lock.packed
    else
        local packed=w.snow_packed or 0
        if w.snow_amount<=S.pack_min then packed=packed-S.pack_decay*dt
        elseif w.snow_intensity>.02 then packed=packed-S.pack_buried*w.snow_intensity*dt
        else packed=packed+S.pack_gain*dt end
        w.snow_packed=clamp(packed,0,1)
    end
    -- spray potential: what a tyre can throw up at speed (wet asphalt, slush); the visual layer scales it by speed and slip
    w.spray_intensity=math.max(w.road_wetness,w.snow_amount*.7)
end
return M
