-- Per-track art direction of the Rendering 2.0 post chain and world shading, read from the world config
-- (`environment.look`, merged over these defaults by core/overlay.lua). Same technology for every track:
-- Iron Chorus and Razorline Riot differ only in the numbers of their look, never in code.
local M={}
-- Tracks that declare no look (the three not yet upgraded) get this conservative, nearly neutral finish.
M.defaults={
    exposure=1.0,saturation=1.0,contrast=1.0,shoulder=.80,vignette=.06,dither=.004,
    bloom_intensity=.35,bloom_threshold=.14,bloom_knee=.12,bloom_gain=1.0,bloom_tint={1,1,1},
    emissive_gain=1.6,hdr_white=.30,
    shadow_tint={0,0,0,0},highlight_tint={1,1,1,0},
    -- World shading (all neutral: a track without a look renders as before)
    hemi=0,ground_noise=0,road_sheen=0,sun_scatter=0,road_detail=0,road_tolerance=0,shadow_strength=0,
    road_tone={1,1,1},cut_color={0,0,0},cut_tolerance=0,cut_style=1,cut_glow={0,0,0},sky_light={0,0,0},sky_reflect=0,ground_light={0,0,0},road_color={0,0,0},sun_tint={1,.8,.5},sun_exponent=6,rim_color={0,0,0},rim_strength=0,
}
local cache,cached_source
local function vec4(t,w) return vmath.vector4(t[1],t[2],t[3],t[4] or w or 0) end
-- Returns the resolved look with ready vectors; `source` is world.environment.look (may be nil).
function M.resolve(source)
    if cache and cached_source==source then return cache end
    local d=M.defaults
    local out={}
    for k,v in pairs(d) do out[k]=v end
    for k,v in pairs(source or {}) do out[k]=v end
    -- Development only (racing.r2_disable=road,plain,sheen,hemi,rim,zones): switch single shading terms off to measure their cost.
    local off=require("game.core.build_info").dev_config("racing.r2_disable","")
    if off:find("road") then out.road_tolerance=0 end
    if off:find("plain") then out.ground_noise=0 end
    if off:find("sheen") then out.road_sheen=0 end
    if off:find("hemi") then out.hemi=0 end
    if off:find("rim") then out.rim_strength=0 end
    if off:find("zones") then out.zones=nil end
    if off:find("cut") then out.cut_tolerance=0 end
    out.shadow_tint=vec4(out.shadow_tint);out.highlight_tint=vec4(out.highlight_tint);out.bloom_tint=vec4(out.bloom_tint,1)
    out.sky=vec4(out.sky_light,out.sky_reflect);out.ground=vec4(out.ground_light,out.road_detail)
    out.zone_a,out.zone_b,out.zone_c={},{},{}
    for i=1,4 do
        local z=(out.zones or {})[i]
        if z then
            out.zone_a[i]=vmath.vector4(z.x,z.z,math.sin(z.yaw),math.cos(z.yaw))
            out.zone_b[i]=vmath.vector4(z.length/2,z.width/2,z.ymin or -1000,z.ymax or 1000)
            out.zone_c[i]=vmath.vector4(z.style,z.scale or 0,z.warmth or 0,0)
        else
            out.zone_a[i]=vmath.vector4(0,0,0,1);out.zone_b[i]=vmath.vector4(0,0,0,0);out.zone_c[i]=vmath.vector4(0,0,0,0)
        end
    end
    out.road=vec4(out.road_color,out.road_tolerance)
    out.cut=vec4(out.cut_color,out.cut_tolerance)
    out.cut2=vmath.vector4(out.cut_style,out.cut_glow[1],out.cut_glow[2],out.cut_glow[3])
    out.tone=vec4(out.road_tone,1)
    out.sun=vec4(out.sun_tint,out.sun_exponent)
    out.rim=vec4(out.rim_color,out.rim_strength)
    cache,cached_source=out,source
    return out
end
return M
