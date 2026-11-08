-- Confirmation card: a panel with an accent bar, kicker, title, up to three body lines and a NO / YES button pair
-- (NO first = default focus). Builds into the current group (self.into) and returns the two buttons; it owns no state.
local view=require "game.ui.common.view"
local controls=require "game.ui.common.controls"
local chrome=require "game.ui.common.chrome"
local buttons=require "game.ui.common.buttons"
local core=require "game.ui.common.tokens"
local M={x=70,w=470,top=515,bottom=245}
function M.build(self,copy,no_command,yes_command)
    local x,w,top,bottom=M.x,M.w,M.top,M.bottom
    local cy=(top+bottom)/2
    view.box(self,x+w/2,cy,w,top-bottom,self.core_style and core.surface.panel or {.05,.065,.11,.93})
    view.box(self,x+2,cy,4,top-bottom,self.accent)
    view.text(self,x+24,top-28,copy.kicker,18,self.accent)
    local title=view.text(self,x+24,top-75,copy.title,34)
    controls.fit(title,w-48)
    for i,line in ipairs(copy.lines) do view.text(self,x+24,top-123-(i-1)*26,line,18,i==1 and view.white or view.muted) end
    local y=bottom+45
    if self.core_style then
        return buttons.build(self,x+24,y,208,copy.no,no_command,{size=22,pad=18,primary=true}),
            buttons.build(self,x+244,y,202,copy.yes,yes_command,{size=22,pad=18,danger=true})
    end
    local no=view.button(self,x+24,y,208,copy.no,no_command,{size=22,pad=18,nudge=false,marker=false,palette=chrome.primary(self.accent)})
    local yes=view.button(self,x+244,y,202,copy.yes,yes_command,{size=22,pad=18,nudge=false,marker=false,palette=chrome.WARM})
    return no,yes
end
return M
