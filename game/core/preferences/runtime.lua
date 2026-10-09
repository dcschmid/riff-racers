local schema=require "game.core.preferences.schema"
local M={profile=nil,focused=true}
function M.get(id) return schema.get(M.profile,id) end
function M.use(profile) M.profile=profile end
function M.desktop()
    local os=sys and sys.get_sys_info().system_name
    return os=="Linux" or os=="Windows" or os=="Darwin"
end
function M.available(d) return not d.desktop or M.desktop() end
function M.focus(on)
    M.focused=on
    require("game.core.audio.service").focus_gain(on or not M.get("audio.mute_unfocused"))
end
function M.apply(profile)
    M.use(profile);M.focus(M.focused)
    local g=profile.preferences.graphics
    if M.desktop() then
        sys.set_vsync_swap_interval(g.vsync and 1 or 0)
        sys.set_update_frequency(g.vsync and 0 or g.frame_limit)
    end
    msg.post("@render:","preferences",{render_scale=g.render_scale/100,surface_detail=g.surface_detail,color_grade=g.color_grade,bloom=g.bloom,
        reduced_flashing=M.get("accessibility.reduced_flashing"),reduced_brightness=M.get("accessibility.reduced_brightness")})
end
return M
