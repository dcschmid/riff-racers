local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local motion=require "game.ui.common.motion"
local audio=require "game.ui.common.audio"
local glow=require "game.ui.common.glow"
local transition=require "game.ui.common.transition"
local skin=require "game.ui.common.setup.skin"
local surface=require "game.ui.common.setup.surface"
local collection=require "game.ui.garage.collection"
local garage=require "game.core.progression.garage"
local rewards=require "game.core.progression.rewards"
local state=require "game.app.state"
local model=require "game.ui.garage.model"
local L=require "game.ui.garage.layout"
local tabs=require "game.ui.garage.tabs"
local cards=require "game.ui.garage.cards"
local detail=require "game.ui.garage.detail"
local fans=require "game.ui.garage.fans"
local stage=require "game.ui.garage.stage"
local M={}
local TABS=tabs.COUNT
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
function M.enter(self)
    local c=self.carry
    c.keep_clock=true;c.tab=c.tab or "kart";c.offset=c.offset or 0
    if not c.entered then
        c.entered=true
        if #rewards.sync(state.settings)>0 then c.dirty=true end
        c.new={};for _,r in ipairs(rewards.unseen(state.settings)) do c.new[r.id]=true end
        self.focus=TABS+1
    end
    if c.focus_to then self.focus=c.focus_to;c.focus_to=nil end
    surface.ensure()
    self.m=model.build(state.settings,{tab=c.tab,slot=c.slot,new=c.new});c.slot=self.m.slot
    c.offset=math.max(0,math.min(c.offset,#self.m.rows-L.rows.count))
    chrome.begin(self,{kicker="MAKE YOUR MARK",title="GARAGE",header=skin.header,scrim={dim=.03,ramp=.60,ramp_end=440}})
    self.into=self.ui.node
    fans.pill(self,self.m);tabs.build(self,self.m);fans.build(self,self.m)
    self.body=chrome.layer(self,"body",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    self.into=self.body.node;cards.build(self,self.m,c.offset)
    self.panel=chrome.layer(self,"panel",{delay=transition.PANEL_DELAY,dx=transition.PANEL_DX})
    self.into=self.panel.node;detail.build_panel(self)
    local A=L.actions
    self.equip=skin.button(self,A.equip.x,A.y,A.equip.w,"EQUIP","equip",{h=40,size=21,pad=30,nudge=false,primary=true})
    skin.button(self,A.back.x,A.y,A.back.w,"BACK","main_menu",{h=40,size=21,pad=26,nudge=false})
    collection.build(self,self.m)
    if state.error then view.text(self,L.detail.x,76,state.error,16,self.accent) end
    self.pane=chrome.layer(self,"content",{delay=transition.PANEL_DELAY,dx=transition.PANEL_DX})
    self.into=self.pane.node;detail.build(self)
    self.flash=glow.node(self,"glow",L.detail.x+L.detail.w/2,L.detail.top-40,L.detail.w+60,100,{self.accent[1],self.accent[2],self.accent[3],0},true)
    local stage_layer=chrome.layer(self,"stage",{delay=.1})
    self.into=stage_layer.node;stage.build(self,self.m)
    self.into=nil
    self.changed=-10
    chrome.finish(self,model.HELP)
    if c.dirty then view.send("save_settings",true);c.dirty=false end
end
local function focused_row(self)
    local card=self.cards[self.focus-TABS]
    if card then self.item_focus=self.focus;return card.row end
    local last=self.cards[(self.item_focus or TABS+1)-TABS] or self.cards[1]
    return last.row
end
local function retire(self,row)
    local c=self.carry
    if not (row and row.id and c.new[row.id]) then return end
    c.new[row.id]=nil;rewards.mark_seen(state.settings,row.reward);c.dirty=true
    for _,card in ipairs(self.cards) do if card.row==row then cards.clear_new(self,card.index) end end
    collection.refresh_new(self,c.new)
    for _,t in ipairs(self.tabs) do
        local any=false;for _,r in ipairs(rewards.data) do if r.category==t.id and c.new[r.id] then any=true end end
        if not any then tabs.clear_new(self,t.id) end
    end
end
local function show(self,row)
    retire(self,self.shown)
    self.shown=row;self.changed=self.time;self.settled=false
    detail.show(self,row,row.id and self.carry.new[row.id])
    detail.action(self,self.equip,row)
    stage.show(self,row)
    if probe() then print(string.format("SHELL_GARAGE tab=%s row=%s state=%s new=%s",self.carry.tab,row.key,row.state,tostring(row.id and self.carry.new[row.id] or false))) end
end
function M.update(self,dt)
    local c=self.carry
    chrome.update(self,dt)
    local T=self.time
    local row=focused_row(self)
    if row~=self.shown then show(self,row) end
    local kp=motion.seg(T-self.changed,0,.22,motion.outcubic)
    self.pane.x,self.pane.a=(1-kp)*18,kp
    if kp>=1 and not self.settled then self.settled=true;if probe() then print("SHELL_GARAGE_SETTLED") end end
    local ks=c.swap_at and motion.seg(T-c.swap_at,0,.2,motion.outcubic) or 1
    self.body.x,self.body.a=(1-ks)*-26*(c.dir or 1),ks
    detail.bars(self,motion.seg(T-self.changed,.04,.5,motion.outcubic))
    local pop=c.equip_at and 1-motion.seg(T-c.equip_at,0,.45,motion.outcubic) or 0
    local a=self.accent
    gui.set_color(self.flash,vmath.vector4(a[1],a[2],a[3],.4*pop))
    skin.update(self,0);cards.update(self,T);tabs.update(self,T);fans.update(self,T);stage.update(self)
end
local function leave(self)
    local c=self.carry
    retire(self,self.shown)
    if c.dirty then view.send("save_settings",true);c.dirty=false end
    state.garage_preview=nil;state.garage_rotation=nil
end
local function rebuild() state.revision=state.revision+1 end
local function switch_tab(self,id,step)
    local c=self.carry
    if id==c.tab then return end
    retire(self,self.shown)
    c.tab,c.slot,c.offset,c.swap_at,c.dir=id,nil,0,self.time,step
    c.focus_to=self.focus<=TABS and model.tab_index(id) or TABS+1
    rebuild()
end
local function scroll(self,step)
    local c=self.carry
    retire(self,self.shown)
    c.offset=c.offset+step;c.focus_to=self.focus;rebuild()
end
local function equip(self,row)
    local result=model.equip(state.settings,row)
    if result=="equipped" then
        local c=self.carry
        if row.id then c.new[row.id]=nil end
        audio.play("confirm");view.send("save_settings",true)
        c.equip_at=self.time;c.dirty=false;rebuild()
        if probe() then print("SHELL_GARAGE_EQUIP "..row.key) end
    elseif result~="already" then audio.play("disabled") end
end
local function move(self,name)
    local n=#self.cards;local first,last=TABS+1,TABS+n;local equip_i,back_i=last+1,last+2
    local tile0,tileN=back_i+1,#self.buttons
    local f,tab_i=self.focus,model.tab_index(self.carry.tab)
    if name=="down" then
        if f<=TABS then view.focus(self,first)
        elseif f<last then view.focus(self,f+1)
        elseif f==last then if self.carry.offset+n<#self.m.rows then scroll(self,1) else view.focus(self,tile0) end
        elseif f<=back_i then view.focus(self,tile0) else view.focus(self,tab_i) end
    elseif name=="up" then
        if f<=TABS then view.focus(self,tile0)
        elseif f==first then if self.carry.offset>0 then scroll(self,-1) else view.focus(self,tab_i) end
        elseif f<=last then view.focus(self,f-1)
        else view.focus(self,self.item_focus or first) end
    elseif name=="left" or name=="right" then
        if f<=TABS then view.move_row(self,name,1,TABS)
        elseif f<=last then if name=="right" then view.focus(self,equip_i) end
        elseif f==equip_i then view.focus(self,name=="left" and (self.item_focus or first) or back_i)
        elseif f==back_i then if name=="left" then view.focus(self,equip_i) end
        else view.move_row(self,name,tile0,tileN) end
    else return false end
    return true
end
local function switch_slot(self,id)
    local slot=garage.slot(id);if not slot or id==self.carry.slot then return end
    retire(self,self.shown)
    local c=self.carry;c.slot,c.tab,c.offset,c.focus_to=id,slot.category,0,TABS+1
    c.swap_at,c.dir=self.time,1;rebuild()
end
local function switch_kart(self,step)
    local selected=garage.selected(state.settings).kart;local list=garage.roster("kart");local index=1
    for i,k in ipairs(list) do if k.id==selected then index=i end end
    for i=1,#list do local id=list[(index-1+i*step)%#list+1].id
        if garage.choose_kart(state.settings,id) then
            view.send("save_settings",true);audio.play("confirm");rebuild();if probe() then print("SHELL_GARAGE_KART "..id) end;return
        end
    end
end
function M.action(self,name,action)
    local c=self.carry
    if name=="kart_prev" or name=="kart_next" then switch_kart(self,name=="kart_prev" and -1 or 1);return end
    if name=="rotate_left" or name=="rotate_right" then
        state.garage_rotation=(state.garage_rotation or 0)+(name=="rotate_left" and -.35 or .35);return
    end
    if name=="page_prev" or name=="page_next" then
        local step=name=="page_next" and 1 or -1
        switch_tab(self,model.step_tab(c.tab,step),step);return
    end
    if move(self,name) then return end
    if name=="back" then leave(self);view.send("main_menu")
    elseif name=="confirm" then
        local was=self.focus
        local command,why=view.target(self,action)
        if why=="disabled" then audio.play("disabled");return end
        local tab,item=command and command:match("^tab:(.+)"),command and command:match("^item:(%d+)")
        local slot=command and command:match("^slot:(.+)")
        if slot then switch_slot(self,slot)
        elseif tab then switch_tab(self,tab,model.tab_index(tab)>model.tab_index(c.tab) and 1 or -1)
        elseif item then
            if action.x and was~=self.focus then return end
            equip(self,self.cards[tonumber(item)-c.offset].row)
        elseif command=="equip" then equip(self,self.shown)
        elseif command=="main_menu" then leave(self);view.send("main_menu") end
    end
end
return M
