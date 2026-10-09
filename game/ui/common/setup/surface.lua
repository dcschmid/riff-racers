-- Reuse the main-menu surface generator for every setup component. Cached once per GUI.
local generator=require "game.ui.main_menu.surface"
local T=require "game.ui.common.setup.tokens"
local M={ready=false,names={}}
local SPECS={
    button={h=64,edge=.58},focus={h=64,active=true},primary={h=64,active=true,warm=true},
    row={h=96,edge=.58},row_focus={h=96,active=true},row_selected={h=96,active=true,warm=true},
    panel={h=256,edge=.65},frame={h=288,active=true,warm=true,frame=true,cut=18},
    player_cool={h=288,active=true,wash=.22,edge=.65,color=T.cyan,cut=24},
    player_warm={h=288,active=true,warm=true,wash=.22,edge=.65,cut=24},
    frame_cool={h=288,active=true,frame=true,color=T.cyan,cut=24},
    frame_warm={h=288,active=true,warm=true,frame=true,cut=24},
}
function M.ensure()
    if M.ready then return end
    for kind,o in pairs(SPECS) do
        local name="riff_setup_"..kind
        local w,h,bytes=generator.build(o.active,o)
        local ok,code=gui.new_texture(name,w,h,"rgba",bytes)
        assert(ok or code==gui.RESULT_TEXTURE_ALREADY_EXISTS,"Setup surface unavailable: "..kind)
        M.names[kind]=name
    end
    M.ready=true
end
function M.apply(node,kind) gui.set_texture(node,M.names[kind]) end
return M
