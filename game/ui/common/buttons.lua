-- Semantic native buttons. Presentation only; commands, input and state stay with their existing owners.
-- Roles: primary (one per screen, the action the screen exists for), secondary (default), danger (destructive: YES in a dialog),
-- selection (a chosen option that is not the focus), back (secondary, shell-sized) and, with o.disabled, the Core disabled state
-- (tokens.state.disabled: dimmed, still focusable, never returns a command); o.skip makes a disabled button unfocusable, o.hidden hides it (common/focus.lua).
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
        pad=o.pad or 24,dy=o.dy,marker=false,nudge=false,disabled=o.disabled,skip=o.skip,hidden=o.hidden,
        palette=primary and M.primary or o.danger and M.danger or M.secondary,contrast_label=primary and core.surface.base})
    gui.set_outline(b.label,vmath.vector4(0,0,0,0))
    b.base_palette=b.palette
    if o.selected then M.select(b,true) end
    return b
end
-- Back / cancel: the secondary look at the size every BACK button in the shell uses (24 units, 22 padding).
function M.back(self,x,y,w,label,command,o)
    o=o or {}
    return M.build(self,x,y,w,label or "BACK",command,{size=o.size or 24,pad=o.pad or 22,h=o.h,disabled=o.disabled})
end
return M
