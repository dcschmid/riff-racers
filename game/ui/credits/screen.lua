-- Credits ("PEOPLE / TOOLS / LICENSES"): a calm liner-notes reader. The generated credits (game/content/credits.lua, built
-- from the license sources by tools/asset_import/credits_parse.py) are paginated once at runtime (credits/paginate.lua)
-- into fixed pages of entry cards, so long values wrap and no page overflows. Left / right (or LB / RB, PageUp / PageDown,
-- PREVIOUS / NEXT, a click on the contents list) turn pages with a short slide; the ends clamp. Only the page group is
-- rebuilt on a turn: focus, buttons and the rail stay put. Up / down still move between PREVIOUS, NEXT and BACK.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local audio=require "game.ui.common.audio"
local motion=require "game.ui.common.motion"
local transition=require "game.ui.common.transition"
local L=require "game.ui.credits.layout"
local model=require "game.ui.credits.model"
local measure=require "game.ui.credits.measure"
local page_view=require "game.ui.credits.page"
local rail=require "game.ui.credits.rail"
local M={}
local SHIFT=26
local HELP={
    keyboard={{"LEFT / RIGHT","PAGE"},{"ENTER","SELECT"},{"ESC","BACK"}},
    gamepad={{"LB / RB","PAGE"},{"A","SELECT"},{"B","BACK"}},
    both={{"LEFT / RIGHT / LB / RB","PAGE"},{"ENTER / A","SELECT"},{"ESC / B","BACK"}},
}
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
-- Builds page `index` as the current group; the previous one becomes the outgoing group until the slide ends.
local function show(self,index,dir)
    local p=self.carry
    if self.turn and self.turn.out then gui.delete_node(self.turn.out) end
    local old=self.cur
    local group,made,overflow=page_view.build(self,self.book,index,probe())
    self.cur,self.page,p.page=group,index,index
    self.turn=dir~=0 and {out=old,at=self.time,dir=dir} or nil
    if dir==0 and old then gui.delete_node(old) end
    rail.show(self.rail,self.book,index)
    self.buttons[1].disabled=index<=1 or nil
    self.buttons[2].disabled=index>=self.book.total or nil
    if probe() then
        print(string.format("SHELL_CREDITS %d/%d %s nodes=%d overflow=%d",index,self.book.total,self.book.chapters[self.book.pages[index].chapter].id,made,overflow))
    end
end
function M.enter(self)
    local c=self.carry
    self.book=model.get(measure.new())
    chrome.begin(self,{opacity=.86,kicker="PEOPLE / TOOLS / LICENSES",title="CREDITS"})
    local body=chrome.layer(self,"body",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    self.into=body.node
    local P=L.panel
    view.box(self,P.x+P.w/2,P.y+P.h/2,P.w,P.h,L.color.panel)
    view.box(self,P.x+2,P.y+P.h/2,4,P.h,self.accent)
    self.into=nil
    local side=chrome.layer(self,"rail",{delay=transition.PANEL_DELAY,dx=transition.PANEL_DX})
    self.into=side.node
    self.rail=rail.build(self,self.book)
    self.into=nil
    if not c.entered then c.entered=true;self.focus=2 end
    self.page=math.max(1,math.min(self.book.total,c.page or 1))
    chrome.finish(self,HELP)
    self.cur=nil
    show(self,self.page,0)
end
function M.update(self,dt)
    chrome.update(self,dt)
    local T=self.time
    local enter=transition.enter(T,transition.PANEL_DELAY)
    local base=(1-enter)*transition.PANEL_DX
    local t=self.turn
    if t then
        local k=motion.seg(T-t.at,0,transition.PAGE,motion.outcubic)
        gui.set_position(self.cur,vmath.vector3(base+(1-k)*t.dir*SHIFT,0,0));gui.set_color(self.cur,vmath.vector4(1,1,1,k*enter))
        if t.out then
            gui.set_position(t.out,vmath.vector3(base-k*t.dir*SHIFT,0,0));gui.set_color(t.out,vmath.vector4(1,1,1,(1-k)*enter))
        end
        if k>=1 then if t.out then gui.delete_node(t.out) end;self.turn=nil end
    else
        gui.set_position(self.cur,vmath.vector3(base,0,0));gui.set_color(self.cur,vmath.vector4(1,1,1,enter))
    end
    rail.update(self.rail,dt)
end
local function turn(self,delta)
    local to,moved=model.step(self.book.total,self.page,delta)
    if not moved then audio.play("disabled");return end
    audio.cue()
    show(self,to,delta)
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    if name=="left" or name=="page_prev" then turn(self,-1);return end
    if name=="right" or name=="page_next" then turn(self,1);return end
    if name=="back" then view.send("credits_back");return end
    if name~="confirm" then return end
    if action.x then
        local chapter=rail.hit(self.rail,action.x,action.y)
        if chapter then
            local first=self.book.chapters[chapter].first
            if first~=self.page then audio.cue();show(self,first,first>self.page and 1 or -1) end
            return
        end
    end
    local command,why=view.target(self,action)
    if why=="disabled" then audio.play("disabled")
    elseif command=="previous" then turn(self,-1)
    elseif command=="next" then turn(self,1)
    else view.send(command=="main_menu" and "credits_back" or command) end
end
return M
