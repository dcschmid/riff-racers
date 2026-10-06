-- KART / PROFILE / COLLECTION tabs: three ordinary buttons (focus 1-3, command "tab:<id>"). The active tab uses the primary
-- palette and an accent underline; a breathing diamond marks a tab that holds rewards not viewed yet.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local motion=require "game.ui.common.motion"
local L=require "game.ui.garage.layout"
local M={COUNT=3}
function M.build(self,m)
    local T=L.tabs
    self.tabs={}
    for i,tab in ipairs(m.tabs) do
        local active=tab.id==m.tab
        local b=view.button(self,T.x[i],T.y,T.w[i],tab.label,"tab:"..tab.id,
            {h=T.h,size=18,pad=14,marker=false,nudge=false,palette=active and chrome.primary(self.accent) or nil})
        local mark
        if tab.new>0 then
            mark=view.box(self,T.x[i]+T.w[i]-14,T.y+T.h/2-8,9,9,self.accent);gui.set_rotation(mark,vmath.vector3(0,0,45))
        end
        if active then view.box(self,T.x[i]+T.w[i]/2,T.y-T.h/2-3,T.w[i],3,self.accent) end
        self.tabs[i]={button=b,mark=mark,id=tab.id}
    end
end
-- Hides the NEW diamond of the tab that no longer holds unseen rewards.
function M.clear_new(self,tab_id)
    for _,t in ipairs(self.tabs) do if t.id==tab_id and t.mark then gui.set_enabled(t.mark,false);t.mark=nil end end
end
function M.update(self,T)
    for _,t in ipairs(self.tabs) do
        if t.mark then local s=.85+.3*motion.pulse(T,.9);gui.set_scale(t.mark,vmath.vector3(s,s,1)) end
    end
end
return M
