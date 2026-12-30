-- Local road state: the racing line and the rest of the asphalt are not the same surface.
-- The road is cut into sections (data pitstop.json `surface`), each with two lateral bands - the racing line
-- (the AI path's own lane offset, the line a pack actually drives) and everything beside it. Every band keeps its
-- own water, snow and packed snow, evolved with the SAME rain/melt/dry formulas as the global surface
-- (weather/surface.lua) but with band rules: the line collects less standing water and dries faster the more
-- karts have driven it (rubber heat, displaced water), the rest dries slower; roofed sections get no rain and
-- dry slowly; on a snow track traffic clears and then packs the line while the sides stay loose; shaded ice
-- spots form in the cold and melt in a thaw. No fluid simulation: ~2 x 4 numbers per section, stepped at 4 Hz.
-- The grip a kart feels is the existing gameplay table (weather/gameplay.lua) computed from ITS band's numbers
-- (blended across the edge of the line, so nothing steps), identical for the player and every driver. Puddles,
-- tyre marks and the HUD read these same numbers, so what is drawn is what grips.
local data=require "game.content.foundation.pitstop"
local weather_data=require "game.content.foundation.weather"
local gameplay=require "game.core.weather.gameplay"
local shelter=require "game.core.weather.shelter"
local S=data.surface
local W=weather_data.surface
local M={}
local LINE,OFF=1,2
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local function smooth(low,high,x)
    local t=(x-low)/(high-low)
    t=t<0 and 0 or t>1 and 1 or t
    return t*t*(3-2*t)
end
-- One surface per track; nil when the local state is switched off. `w` is the race weather (read for the
-- profile's ladder and its starting road), `roofs` the shelter boxes.
function M.build(track,w,roofs)
    if not S.enabled or not w or not w.enabled then return end
    local count=math.max(8,math.floor(track.length/S.section_length))
    local z={count=count,length=track.length,time=0,cold=w.profile and w.profile.ladder=="snow",sec={},karts={}}
    local spots=S.ice.spots[track.id] or {}          -- the ice of a track lies where that track paints it (Frostfire Run: on its frost zones)
    for i=1,count do
        local mid=(i-.5)/count
        local sec={wet={w.road_wetness,w.road_wetness},snow={w.snow_amount,w.snow_amount},packed={w.snow_packed or 0,w.snow_packed or 0},
            traffic=0,roof=0,ice=0,spot=false}
        -- the section's middle in the world decides whether it is roofed (the shelter boxes of the weather data)
        local node=M.node_at(track,mid*track.length)
        local p=track.points[node]
        if roofs and #roofs>0 and p then sec.roof=shelter.factor(roofs,p.x,p.y or 0,p.z) end
        for _,spot in ipairs(spots) do
            if math.abs(mid-spot)<=S.ice.half or math.abs(mid-spot-1)<=S.ice.half then sec.spot=true end
        end
        z.sec[i]=sec
    end
    return z
end
-- The node whose arc distance contains `distance` (binary search; nodes are ordered by distance).
function M.node_at(track,distance)
    local points=track.points
    local low,high=1,#points
    while low<high do
        local mid=math.floor((low+high+1)/2)
        if points[mid].distance<=distance then low=mid else high=mid-1 end
    end
    return low
end
local function section(z,distance)
    local i=math.floor((distance%z.length)/z.length*z.count)+1
    return z.sec[i>z.count and z.count or i],i
end
-- How far the kart is from the racing line in "line half widths" (0 on it, 1 at the edge of the line, up to 2+ beside it).
local function offset(track,node,lateral)
    local p=track.points[node]
    local lane=track.ai_path and track.ai_path[node] and track.ai_path[node].lane or 0
    local half=math.max(.8,S.band*(p.width or track.width)*.5)
    return math.abs(lateral-lane)/half
end
-- Share of the OFF band in what the kart drives on: 0 on the line, 1 beside it, smooth between.
local function share(track,node,lateral) return smooth(1,2.2,offset(track,node,lateral)) end
M.share=share
local function evolve(z,w,dt)
    local lock=w.lock
    local rain_i,snow_i=w.rain_intensity,w.snow_intensity
    local wet_cap,snow_cap=w.wet_cap,w.snow_cap
    local cloud=1-(1-W.wet_dry_cloud)*w.cloud_amount
    local melt_cloud=1-(1-W.snow_melt_cloud)*w.cloud_amount
    local warm=w.warm or 0
    local ice=S.ice
    for _,sec in ipairs(z.sec) do
        local roof=sec.roof
        local rain=rain_i*(1-roof)
        local snowing=snow_i*(1-roof)
        for b=LINE,OFF do
            local line=b==LINE
            local wet=sec.wet[b]
            if lock and lock.wetness then wet=lock.wetness
            elseif wet<wet_cap then wet=math.min(wet_cap,wet+W.wet_gain*rain^W.wet_gain_exponent*(line and S.line_gain or S.off_gain)*dt)
            elseif wet>wet_cap then
                local rate=W.wet_dry_rate*cloud*(1-rain)*(W.wet_dry_floor+(1-W.wet_dry_floor)*wet)
                local multiplier=line and S.line_dry+S.traffic_dry*sec.traffic or S.off_dry
                multiplier=multiplier*(1-roof*(1-S.shelter_dry))
                wet=math.max(wet_cap,wet-rate*multiplier*dt)
            end
            sec.wet[b]=clamp(wet,0,1)
            local snow=sec.snow[b]
            if lock and lock.snow then snow=lock.snow
            else
                if snow<snow_cap then snow=math.min(snow_cap,snow+W.snow_gain*snowing^W.snow_gain_exponent*dt)
                elseif snow>snow_cap then
                    snow=math.max(snow_cap,snow-W.snow_melt_rate*melt_cloud*(1-snowing)*(W.snow_melt_floor+(1-W.snow_melt_floor)*snow)*dt)
                end
                if line and snow>0 and snowing<.05 then snow=snow-S.snow_clear*sec.traffic*dt end        -- the pack clears the line
                if warm>.01 and snow>0 then
                    local gone=math.min(snow,W.thaw_melt*warm*(W.thaw_floor+(1-W.thaw_floor)*snow)*dt)
                    snow=snow-gone
                    if not (lock and lock.wetness) and sec.wet[b]<W.thaw_cap then sec.wet[b]=math.min(W.thaw_cap,sec.wet[b]+gone*W.thaw_water) end
                end
            end
            sec.snow[b]=clamp(snow,0,1)
            local packed=sec.packed[b]
            if lock and lock.packed then packed=lock.packed
            elseif sec.snow[b]<=W.pack_min then packed=packed-W.pack_decay*dt
            elseif snowing>.02 then packed=packed-W.pack_buried*snowing*dt
            else packed=packed+(W.pack_gain+S.pack_gain*sec.traffic*(line and 1 or S.off_pack))*dt end
            sec.packed[b]=clamp(packed,0,1)
        end
        -- ice: shaded spots on a cold track freeze the water or the snow they hold; a thaw (and traffic) melts it
        if sec.spot and z.cold then
            local source=math.max(sec.wet[OFF],sec.snow[OFF]>=ice.needs_snow and sec.snow[OFF] or 0)
            if source>.15 and warm<.1 then sec.ice=math.min(1,sec.ice+ice.gain*dt)
            else sec.ice=math.max(0,sec.ice-ice.melt*(warm+.3*sec.traffic+.05)*dt) end
        end
        sec.traffic=math.max(0,sec.traffic-S.traffic_decay*dt)
    end
end
-- Once per fixed step from the race step. The surface is evolved at S.step seconds, not every tick.
function M.step(z,w,dt)
    if not z then return end
    z.time=z.time+dt
    if z.time<S.step then return end
    local elapsed=z.time
    z.time=0
    evolve(z,w,elapsed)
end
-- A kart that drives a section on the line leaves traffic behind (rubber, heat, displaced water).
function M.touch(z,track,k,dt)
    if not z or not k.grounded or (k.speed or 0)<3 or not k.track_node then return end
    local sec=section(z,k.track_distance or 0)
    local line=1-share(track,k.track_node,k.track_lateral or 0)
    if line>0 then sec.traffic=math.min(1,sec.traffic+S.traffic_rate*line*dt) end
end
-- The local numbers under a kart: wet/snow/packed blended between the line and the side, plus the ice of the spot.
-- Writes into `out` (reused; no allocation) and returns it.
function M.state(z,track,node,distance,lateral,out)
    local sec=section(z,distance)
    local u=share(track,node,lateral)
    out.wet=sec.wet[LINE]+(sec.wet[OFF]-sec.wet[LINE])*u
    out.snow=sec.snow[LINE]+(sec.snow[OFF]-sec.snow[LINE])*u
    out.packed=sec.packed[LINE]+(sec.packed[OFF]-sec.packed[LINE])*u
    out.ice=sec.ice
    out.roof=sec.roof
    out.traffic=sec.traffic
    out.u=u
    return out
end
-- The gameplay table of the road under a kart (computed from the local numbers by the weather's own formulas).
-- A locked road (developer override) and a roofless identical road return the global table itself.
function M.gameplay(z,w,track,k,scratch)
    if not z or w.lock or not k.track_node then return w.gameplay end
    local s=M.state(z,track,k.track_node,k.track_distance or 0,k.track_lateral or 0,scratch.local_state)
    local roof=1-s.roof
    scratch.road_wetness=s.wet
    scratch.snow_amount=math.min(1,s.snow+s.ice*.9)
    scratch.snow_packed=math.max(s.packed,s.ice)
    scratch.rain_intensity=w.rain_intensity*roof
    scratch.snow_intensity=w.snow_intensity*roof
    gameplay.update(scratch)
    return scratch.gameplay
end
-- A reusable per-kart scratch weather (what gameplay.update reads).
function M.scratch()
    return {road_wetness=0,snow_amount=0,snow_packed=0,rain_intensity=0,snow_intensity=0,gameplay=gameplay.new(),local_state={}}
end
-- The standing-water fill of a puddle at (node, lateral): the side band's wetness, so a puddle empties when its
-- part of the road dries and fills when it is rained on (the world shader reads p.fill).
function M.wetness_at(z,track,node,lateral)
    if not z then return nil end
    local sec=section(z,track.points[node].distance)
    local u=share(track,node,lateral)
    return sec.wet[LINE]+(sec.wet[OFF]-sec.wet[LINE])*u
end
-- Words for the HUD: what the kart drives on and what lies beside it, from the same numbers.
local function word(wet,snow,packed,ice)
    if ice>.3 then return "ICE" end
    if snow>.25 then return packed>.55 and "PACKED" or "SNOW" end
    if wet>.6 then return "WET" end
    if wet>.25 then return "DAMP" end
    return "DRY"
end
M.word=word
-- {line=..., side=...} for the section ahead of a kart (the section it is in).
function M.words(z,distance)
    local sec=section(z,distance)
    return word(sec.wet[LINE],sec.snow[LINE],sec.packed[LINE],sec.ice),word(sec.wet[OFF],sec.snow[OFF],sec.packed[OFF],sec.ice)
end
return M
