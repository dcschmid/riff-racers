local view=require "game.ui.common.view"
local P=require "game.ui.championship.presentation"
local C=require "game.ui.championship.common"
local state=require "game.app.state"
local difficulty=require "game.core.race.difficulty"
local overview=require "game.ui.career.overview"
local M={}
local function filters(self)
    local list={{id="all",name="All Difficulties"}}
    for _,d in ipairs(difficulty.data) do list[#list+1]={id=d.id,name=d.name} end
    for i,d in ipairs(list) do
        local b=P.button(self,60+(i-1)*194,558,184,d.name,"career_filter:"..d.id,false,{h=34,size=18,pad=14,row=true})
        b.selected=(state.career_filter or "all")==d.id
    end
end
function M.enter(self)
    if state.career_trophy then require("game.ui.career.trophy_preview").build(self);return end
    local worlds=require("game.core.championship.worlds").available()
    local w=state.career_world and require("game.core.championship.worlds").get(state.career_world)
    P.begin(self,w and "MY RACING CAREER / WORLD RECORDS" or "RIFFCHARGED RACING / YOUR STAGE. YOUR LEGACY.",w and w.name or "MY RACING CAREER",w and w.world_id or #worlds==1 and worlds[1].world_id)
    P.text(self,942,662,w and "YOUR PERSONAL BESTS" or "THE WORLD TOUR",18,P.cyan)
    P.text(self,942,636,w and string.upper(w.genre or w.world_name) or #worlds.." "..(#worlds==1 and "WORLD" or "WORLDS").." AVAILABLE",18,P.muted,270)
    filters(self)
    if w then require("game.ui.career.detail").build(self,state.settings,w,state.career_filter)
    else overview.build(self,state.settings,state.career_filter) end
    self.first_record=not w and #worlds>0 and 7 or nil
    self.first_action=7+(w and 0 or #worlds)
    local page=w and w.world_id or "overview"
    if self.carry.career_page~=page then
        self.focus=self.first_record or (state.career_filter and difficulty.index(state.career_filter)+1 or 1)
        self.carry.career_page=page
    end
    P.finish(self)
end
function M.update(self,dt) P.update(self,dt);overview.update(self) end
function M.action(self,name,action)
    if state.career_trophy then return C.action(self,name,action,"career_trophy_back") end
    if name=="up" or name=="down" then
        local filter=state.career_filter and difficulty.index(state.career_filter)+1 or 1
        local f=self.focus;local target
        if f<=6 then target=name=="down" and (self.first_record or self.first_action) or self.first_action
        elseif self.first_record and f<self.first_action then target=name=="up" and filter or self.first_action
        else target=name=="up" and (self.first_record or filter) or filter end
        view.focus(self,target);return
    end
    C.action(self,name,action,state.career_world and "career_overview" or "main_menu")
end
return M
