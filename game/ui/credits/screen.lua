-- Six player sections; a reusable, on-demand license reader. No page book or animation timers.
local view=require "game.ui.common.view"
local flow=require "game.ui.common.setup.flow"
local skin=require "game.ui.common.setup.skin"
local T=require "game.ui.common.setup.tokens"
local prefs=require "game.core.preferences.runtime"
local audio=require "game.ui.common.audio"
local motion=require "game.ui.common.motion"
local icons=require "game.ui.credits.icons"
local content=require "game.ui.credits.content"
local measure=require "game.ui.credits.measure"
local model=require "game.ui.credits.model"
local data=require "game.content.credits"
local L=require "game.ui.credits.layout"
local M={}
local HELP={keyboard={{"ARROWS / WASD","NAVIGATE"},{"ENTER","SELECT"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","NAVIGATE"},{"A","SELECT"},{"B","BACK"}},
    both={{"ARROWS / D-PAD","NAVIGATE"},{"ENTER / A","SELECT"},{"ESC / B","BACK"}}}
local READER={keyboard={{"UP / DOWN","SCROLL"},{"PGUP / PGDN","PAGE"},{"ESC","BACK"}},
    gamepad={{"D-PAD / STICK","SCROLL"},{"LEFT / RIGHT","NOTICE"},{"B","BACK"}},
    both={{"UP / DOWN","SCROLL"},{"LEFT / RIGHT","NOTICE"},{"ESC / B","BACK"}}}
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
local function rebuild(self)
    self.carry.changed_at=self.time
    require("game.app.state").revision=require("game.app.state").revision+1
end
function M.enter(self)
    local c=self.carry;c.section=c.section or 1;c.mode=c.mode or "sections";c.item=c.item or 1;c.scroll=c.scroll or 1;c.file=c.file or 1
    flow.begin(self,{identity="credits"});self.accent=T.cyan;self.measure=measure.new()
    gui.set_color(self.atmosphere.base,vmath.vector4(T.ink[1],T.ink[2],T.ink[3],.66))
    skin.header(self,"PEOPLE / TOOLS / LICENSES  /  "..require("game.core.build_info").label():upper(),"CREDITS")
    self.content_group=flow.layer(self,.08,18);self.into=self.content_group
    skin.panel(self,L.panel.x,L.panel.y,L.panel.w,L.panel.h)
    view.box(self,55,L.panel.y,4,L.panel.h,T.cyan)
    self.into=self.ui
    skin.text(self,768,554,"CONTENTS",18,T.cyan)
    for i,s in ipairs(data.sections) do
        local y=L.rail.top-(i-1)*L.rail.pitch
        local b=skin.button(self,L.rail.x,y,L.rail.w,s.title,"section:"..i,{row=true,h=53,size=22,pad=66,dy=9,nudge=false})
        b.category_selected=i==c.section
        local start=#self.nodes;icons.draw(self,s.icon,799,y,27,i==c.section and T.cyan or T.pale)
        for j=start+1,#self.nodes do local node=self.nodes[j];local p=gui.get_position(node);view.extra(b,node,p.x+640,p.y+360) end
        view.extra(b,skin.text(self,834,y-15,s.subtitle,18,T.pale),834,y-15)
        if i==c.section then view.extra(b,skin.display(self,1200,y,">",20,T.cyan),1200,y) end
    end
    skin.text(self,768,118,"SECTION",18,T.pale)
    skin.display(self,768,87,string.format("%02d",c.section),40,T.cyan)
    skin.text(self,823,84,"/ "..string.format("%02d",#data.sections),21,T.pale)
    skin.button(self,1088,102,140,"BACK","back",{size=23,h=43})
    self.focus=c.mode=="sections" and (c.rail_focus or c.section) or c.section
    self.into=self.content_group
    local content_first=#self.nodes+1
    local s=data.sections[c.section]
    if c.mode=="sections" then content.normal(self,s.id=="licenses" and {id=s.id,title=s.title,subtitle=s.subtitle,icon=s.icon,
        headline="CONTENT & LEGAL NOTICES",role=#data.third_party.." THIRD-PARTY ENTRIES",description=s.description,
        note=s.note} or s)
    elseif c.mode=="list" then content.list(self,data.third_party,s)
    else
        local e=data.third_party[c.item]
        local files=e.files or {}
        content.header(self,s,e.name,c.mode=="license" and "EXACT LICENSE / NOTICE" or e.type)
        self.reader_lines=c.mode=="license" and files[c.file] and content.legal_lines(self,files[c.file].path) or content.detail_lines(self,e)
        c.scroll=model.clamp(#self.reader_lines-L.visible+1,c.scroll)
        content.scrollbar(self,#self.reader_lines);content.populate(self)
        if c.mode=="detail" then
            skin.button(self,L.x,104,276,"READ LICENSE / NOTICES","license",{h=39,size=20,disabled=#files==0})
            skin.text(self,386,104,#files.." file"..(#files==1 and "" or "s"),18,T.pale)
        else
            skin.button(self,L.x,104,59,"<","file_prev",{row=true,h=39,size=20,pad=24,disabled=c.file==1})
            skin.button(self,146,104,59,">","file_next",{row=true,h=39,size=20,pad=24,disabled=c.file>=#files})
            local file=files[c.file] and files[c.file].path:match("[^/]+$") or ""
            skin.text(self,220,104,c.file.." / "..#files.."   "..file,18,T.pale,480)
        end
        self.focus=c.mode=="license" and #files>1 and 9 or 8
    end
    local content_last=#self.nodes
    flow.finish(self,c.mode=="license" and READER or HELP,nil,3)
    if probe() then
        local overflow=0
        for i=content_first,content_last do
            local node=self.nodes[i]
            if gui.get_type(node)==gui.TYPE_TEXT then
                local p=gui.get_position(node)
                if p.x+640+view.text_width(node)>725 or p.y+360<84 then overflow=overflow+1 end
            end
        end
        print(string.format("SHELL_CREDITS %d/%d %s nodes=%d overflow=%d",c.section,#data.sections,s.id,#self.nodes,overflow))
        print("SHELL_CREDITS_MODE "..c.mode.." item="..c.item.." file="..c.file.." lines="..(self.reader_lines and #self.reader_lines or 0))
    end
end
function M.update(self,dt)
    local command=flow.update(self,dt);if command then view.send(command,true) end
    local c=self.carry
    if c.changed_at then
        local k=motion.seg(self.time-c.changed_at,0,.18)       -- REDUCED MOTION: an 80 ms fade without the slide
        gui.set_position(self.content_group,vmath.vector3(motion.travel((1-k)*14),0,0));gui.set_color(self.content_group,vmath.vector4(1,1,1,k))
        if probe() then print(string.format("SHELL_CREDITS_SLIDE age=%.3f x=%.2f a=%.2f",self.time-c.changed_at,motion.travel((1-k)*14),k)) end
        if k>=1 then c.changed_at=nil end
    end
    local reduced=require("game.ui.common.calm")()
    require("game.ui.main_menu.ambience").update(self,reduced and 0 or self.time,.35)       -- REDUCED BRIGHT EFFECTS is applied inside ambience.update for every screen (.35 * .5 = the .18 Credits used to pass)
    if reduced then
        for _,node in ipairs(self.atmosphere.eq) do gui.set_size(node,vmath.vector3(2,16,0)) end
    end
    if prefs.get("accessibility.high_contrast") then
        gui.set_color(self.atmosphere.base,vmath.vector4(T.ink[1],T.ink[2],T.ink[3],.90))
    end
end
local function scroll(self,delta)
    model.scroll(self.carry,#self.reader_lines,L.visible,delta);content.populate(self)
    if probe() then print("SHELL_CREDITS_SCROLL "..self.carry.scroll) end
end
local function section(self,delta)
    model.section(self.carry,#data.sections,delta);self.carry.rail_focus=self.carry.section;audio.cue();rebuild(self)
end
local function back(self)
    local command=model.back(self.carry)
    if command then flow.leave(self,command,true) else audio.play("back");rebuild(self) end
end
function M.action(self,name,action)
    if flow.blocked(self) then return end
    local c=self.carry
    if name=="back" then back(self);return end
    if name=="section_prev" or name=="section_next" then section(self,name=="section_prev" and -1 or 1);return end
    if self.reader_lines and (name=="up" or name=="down" or name=="page_prev" or name=="page_next" or name=="wheel_up" or name=="wheel_down") then
        scroll(self,(name=="up" or name=="page_prev" or name=="wheel_up") and -(name=="page_prev" and L.visible or 1) or (name=="page_next" and L.visible or 1));return
    end
    if c.mode=="license" and (name=="left" or name=="right") then
        c.file=model.clamp(#(data.third_party[c.item].files or {}),c.file+(name=="left" and -1 or 1));c.scroll=1;rebuild(self);return
    end
    if c.mode=="list" then
        if name=="left" then c.mode="sections";rebuild(self);return end
        if name=="up" or name=="down" or name=="page_prev" or name=="page_next" or name=="wheel_up" or name=="wheel_down" then
            local d=(name=="up" or name=="page_prev" or name=="wheel_up") and -1 or 1
            c.item=model.clamp(#data.third_party,c.item+d*((name=="page_prev" or name=="page_next") and L.list_visible or 1));rebuild(self);audio.cue();return
        end
    elseif c.mode=="sections" then
        if name=="up" or name=="down" then
            local target=model.clamp(#data.sections+1,self.focus+(name=="up" and -1 or 1))
            if target<=#data.sections then c.section=target;c.rail_focus=target;rebuild(self) else c.rail_focus=target;view.focus(self,target) end
            audio.cue();return
        end
        if name=="left" or name=="right" or name=="page_prev" or name=="page_next" then section(self,(name=="left" or name=="page_prev") and -1 or 1);return end
    end
    if name~="confirm" then return end
    if view.carried(action) then return end      -- the second half of a double tap on CREDITS re-selected the first section
    local command=view.target(self,action)
    if not command then return end
    local index=command:match("^section:(%d+)$")
    if index then
        index=tonumber(index)
        if index==c.section and data.sections[index].id=="licenses" then c.mode="list"
        else c.section=index;c.mode="sections" end
        c.rail_focus=c.section;c.scroll=1;rebuild(self);audio.cue();return
    end
    local item=command:match("^item:(%d+)$")
    if item then c.item=tonumber(item);c.mode,c.scroll,c.file="detail",1,1;rebuild(self);audio.cue()
    elseif command=="license" then c.mode,c.scroll="license",1;rebuild(self);audio.cue()
    elseif command=="file_prev" or command=="file_next" then
        c.file=model.clamp(#(data.third_party[c.item].files or {}),c.file+(command=="file_prev" and -1 or 1));c.scroll=1;rebuild(self)
    elseif command=="back" then back(self) end
end
return M
