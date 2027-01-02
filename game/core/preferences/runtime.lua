local schema=require "game.core.preferences.schema"
local M={profile=nil,focused=true}
function M.get(id) return schema.get(M.profile,id) end
function M.use(profile) M.profile=profile end
function M.desktop()
    local os=sys and sys.get_sys_info().system_name
    return os=="Linux" or os=="Windows" or os=="Darwin"
end
function M.available(d) return not d.hidden and (not d.desktop or M.desktop()) and (not d.itch or require("game.core.build_info").distribution()=="itch")
    and (not d.renderer or require("game.core.preferences.renderer").available()) end
function M.focus(on)
    M.focused=on
    require("game.core.audio.service").focus_gain(on or not M.get("audio.mute_unfocused"))
end
function M.apply(profile)
    M.use(profile);M.focus(M.focused)
    local g=profile.preferences.graphics
    -- Development only (benchmarks): racing.vsync=0 racing.frame_limit=0 measure uncapped frame times.
    local dev=require("game.core.build_info").dev_config
    local vsync=g.vsync
    if dev("racing.vsync","")~="" then vsync=dev("racing.vsync","")=="1" end
    local limit=g.frame_limit
    if dev("racing.frame_limit","")~="" then limit=tonumber(dev("racing.frame_limit","")) or limit end
    if M.desktop() then
        sys.set_vsync_swap_interval(vsync and 1 or 0)
        sys.set_update_frequency(vsync and 0 or limit)
    end
    local choice={};for k,v in pairs(g) do choice[k]=v end
    choice.auto_tier=g.auto_level
    -- Development only (racing.graphics_quality=HIGH): fixed tier for captures and benchmarks.
    if dev("racing.graphics_quality","")~="" then choice.quality=dev("racing.graphics_quality","") end
    if dev("racing.dynamic_resolution","")~="" then choice.dynamic_resolution=dev("racing.dynamic_resolution","") end
    if dev("racing.render_scale","")~="" then choice.render_scale=tonumber(dev("racing.render_scale","")) or 0 end
    require("game.render.quality").configure(choice)
    if dev("racing.quality_override","")~="" then require("game.render.quality").dev_override(dev("racing.quality_override","")) end
    require("game.core.preferences.display").pending=require("game.core.preferences.display").mismatch(profile)
    -- Frame-time target of AUTO: 60 FPS, lower only when the player caps the frame rate below it.
    local target=(not M.desktop() or g.vsync) and 60 or math.min(60,g.frame_limit)
    msg.post("@render:","preferences",{target_fps=target,
        reduced_flashing=M.get("accessibility.reduced_flashing"),reduced_brightness=M.get("accessibility.reduced_brightness")})
end
return M
