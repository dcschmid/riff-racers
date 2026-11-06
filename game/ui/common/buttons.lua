-- Semantic native buttons. Presentation only; commands, input and state stay with their existing owners.
local view=require "game.ui.common.view"
local core=require "game.ui.common.tokens"
local M={}
M.secondary={box={core.surface.panel,core.surface.raised},label={core.text.secondary,core.text.primary},bar=core.action.focus}
M.danger={box={core.surface.panel,core.surface.raised},label={core.action.danger,core.action.danger},bar=core.action.focus}
M.primary={box={core.action.primary,core.action.primary},label={core.surface.base,core.surface.base},bar=core.surface.base}
M.selection={box={core.surface.raised,core.surface.raised},label={core.text.primary,core.text.primary},bar=core.action.focus}
function M.select(button,on)
    button.selected=on and true or false
    button.palette=button.selected and M.selection or button.base_palette
end
function M.build(self,x,y,w,label,command,o)
    o=o or {}
    local primary=o.primary
    local b=view.button(self,x,y,w,label,command,{h=o.h or core.space.button_h,size=o.size or core.type.button,
        pad=o.pad or 24,dy=o.dy,marker=false,nudge=false,disabled=o.disabled,
        palette=primary and M.primary or o.danger and M.danger or M.secondary,contrast_label=primary and core.surface.base})
    gui.set_outline(b.label,vmath.vector4(0,0,0,0))
    b.base_palette=b.palette
    if o.selected then M.select(b,true) end
    return b
end
return M
