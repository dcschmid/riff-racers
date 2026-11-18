-- Five compact choices. Selection is persistent; the focus bar remains a separate cue. Each card carries three lines (UI sprint 2, package 06): the
-- tier name, its lap count (with SELECTED) and the tier's own character word from difficulties.json (FORGIVING ... RELENTLESS; the default tier says RECOMMENDED).
local view=require "game.ui.common.view"
local core=require "game.ui.common.tokens"
local L=require "game.ui.difficulty.layout"
local M={}
local function palette(selected)
    return {box={selected and core.surface.raised or core.surface.panel,core.surface.raised},
        label={selected and core.text.primary or core.text.secondary,core.text.primary},bar=core.action.focus}
end
function M.build(self,m)
    self.cards={}
    local c=L.tiers
    for i,row in ipairs(m.rows) do
        local x=L.tier_x(i)
        local b=view.button(self,x,c.y,c.w,row.name,"difficulty:"..row.id,
            {h=c.h,size=23,pad=16,dy=25,marker=false,nudge=false,palette=palette(i==m.committed)})
        local label=view.extra(b,view.text(self,x+16,c.y-4,"",18,core.text.secondary),x+16,c.y-4)
        local feel=view.extra(b,view.text(self,x+16,c.y-29,row.feel,18,row.recommended and core.action.primary or core.text.secondary),x+16,c.y-29)
        local line=view.extra(b,view.box(self,x+c.w/2,c.y-c.h/2+3,c.w,3,core.action.focus),x+c.w/2,c.y-c.h/2+3)
        self.cards[i]={button=b,caption=label,feel=feel,line=line,row=row}
    end
end
function M.mark(self,selected)
    for i,c in ipairs(self.cards) do
        local on=i==selected
        c.button.palette=palette(on)
        gui.set_text(c.caption,c.row.laps.." LAPS"..(on and "  /  SELECTED" or ""))
        gui.set_color(c.caption,vmath.vector4(unpack(on and core.action.focus or core.text.secondary)))
        gui.set_enabled(c.line,on)
    end
    M.update(self)
end
function M.update(self)
    local feedback=require "game.ui.common.feedback"
    for _,c in ipairs(self.cards) do
        local pulse=feedback.value(self,c.button.command)
        gui.set_size(c.line,vmath.vector3(L.tiers.w,3+3*pulse,0))
    end
end
return M
