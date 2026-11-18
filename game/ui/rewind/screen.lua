local view=require "game.ui.common.view"
local state=require "game.app.state"
local bridge=require "game.core.session"
local C=require "game.core.rewind.config"
local model=require "game.ui.rewind.model"
local M={}
-- Layout (canvas 1280 x 720): the decision screens keep the old left column (the two choices) and show the edit on the right, so the player sees what
-- WATCH would play and what SKIP would throw away before choosing. The playback screen keeps the old two letterbox bars and puts the controls in the lower one.
local PANEL={x=640,w=570,top=520,row=54}
local DELETE_ARM=4.0      -- seconds a DELETE press stays armed in the library
local function clock() return require("game.core.input.devices").clock() end
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
local W=model.WORDS
local function footer(self,mode)
    view.footer(self,self.device,model.prompt(mode,self.device))
    self.on_device=function(v,device) gui.set_text(v.footer,model.prompt(mode,device)) end
end
-- The edit as a list: what the player is about to watch (offer) or to keep (save question).
local function panel(self,rows,title)
    local n=#rows
    local height=64+n*PANEL.row
    view.box(self,PANEL.x+PANEL.w/2,PANEL.top-height/2+22,PANEL.w,height,{.045,.06,.11,.82})
    view.box(self,PANEL.x+3,PANEL.top-height/2+22,6,height,view.accent)
    view.text(self,PANEL.x+26,PANEL.top-8,title,18,view.accent)
    local total=view.text(self,PANEL.x+PANEL.w-24,PANEL.top-8,model.about(model.estimate(rows)),18,view.muted);gui.set_pivot(total,gui.PIVOT_E)
    for i,r in ipairs(rows) do
        local y=PANEL.top-50-(i-1)*PANEL.row
        if i>1 then view.box(self,PANEL.x+PANEL.w/2,y+PANEL.row/2,PANEL.w-52,1,{.5,.6,.85,.16}) end
        view.text(self,PANEL.x+26,y,tostring(r.n),28,view.accent)
        view.text(self,PANEL.x+70,y+9,r.label,24)
        view.text(self,PANEL.x+70,y-14,r.who.." / LAP "..r.lap,18,view.muted)
        local sec=view.text(self,PANEL.x+PANEL.w-24,y+9,model.short(r.seconds),22,view.muted);gui.set_pivot(sec,gui.PIVOT_E)
    end
end
-- How many of the eight library slots are taken: a file-exists check, so the save question does not decode every saved set (the library screen does, once).
local function used_slots()
    local storage=require "game.core.rewind.storage"
    local n=0
    for slot=1,storage.slots do local f=io.open(storage.path(slot),"rb");if f then f:close();n=n+1 end end
    return n,storage.slots
end
local function report(name,rows)
    if not probe() then return end
    local labels={};for i,r in ipairs(rows) do labels[i]=r.label end
    print(string.format("SHELL_REWIND_VIEW %s rows=%d|labels=%s|estimate=%.1f|total=%.1f",name,#rows,table.concat(labels,","),model.estimate(rows),model.total(rows)))
end
local function playback(self,s)
    -- the cuts dim the picture, never the controls: the dim layer is the first thing built, the bars and the controls come after it
    self.fade=view.box(self,640,360,1280,720,{0,0,0,0})
    view.box(self,640,690,1280,60,{.01,.02,.04,.94})
    view.box(self,640,30,1280,60,{.01,.02,.04,.94})
    view.text(self,60,688,"RIFF REWIND",30,view.accent)
    local track=s and (s.track_name or s.track.id) or ""
    local track_text=view.text(self,1220,688,string.upper(track),20,view.muted);gui.set_pivot(track_text,gui.PIVOT_E)
    self.label=view.text(self,60,128,"RACE HIGHLIGHTS",34)
    self.info=view.text(self,60,96,"",20,view.muted)
    -- one segment per highlight: finished ones full, the running one fills with the clip
    self.seg={}
    local clips=s and s.rewind and s.rewind.clips or {}
    for i,g in ipairs(model.segments(#clips,60,1160,6)) do
        view.box(self,g.x+g.w/2,68,g.w,6,{.2,.26,.4,.6})
        local fill=view.box(self,g.x,68,0,6,view.accent);gui.set_pivot(fill,gui.PIVOT_W)
        self.seg[i]={node=fill,w=g.w,shown=0}
    end
    -- the buttons stay 23 units from the window's lower edge (frame.MIN_MARGIN is 21.6): 36 high, centred at 41 inside the 60 unit bar
    view.button(self,60,41,230,W.next,"rewind_next",{h=36,size=20,pad=16,marker=false})
    view.button(self,300,41,130,W.pause,"rewind_pause",{h=36,size=20,pad=16,marker=false})
    view.button(self,440,41,230,W.stop,"rewind_skip",{h=36,size=20,pad=16,marker=false})
    self.hint=view.text(self,1220,41,model.hint(self.device),18,view.muted);gui.set_pivot(self.hint,gui.PIVOT_E)
    self.on_device=function(v,device) gui.set_text(v.hint,model.hint(device)) end
    -- the title card of the edit sits over everything for the first moment
    self.intro=view.group(self);self.into=self.intro
    view.box(self,640,360,1280,720,{.01,.015,.035,.95})
    view.box(self,640,405,610,4,view.accent)
    view.text(self,640,360,"RIFF REWIND",72,view.white,true)
    view.text(self,640,290,"RACE HIGHLIGHTS",24,view.accent,true)
    self.into=nil
end
local function library(self)
    view.background(self);view.header(self,"RIFF REWIND","SAVED HIGHLIGHTS","Your saved race moments.")
    local list=require("game.core.rewind.storage").list()
    if #list==0 then
        view.text(self,70,430,W.empty,28)
        view.text(self,70,388,W.empty_note,22,view.muted)
    end
    for i,item in ipairs(list) do
        local track=require("game.content.catalog").track(item.track_id)
        local label=(track and track.name or item.track_id).." / "..item.clips.." CLIPS / "..item.date
        local y=470-(i-1)*44      -- below the subtitle (y 535): the first row used to start at the subtitle's own height and overlapped it
        view.button(self,70,y,890,label,"rewind_load_"..item.slot,{h=40,size=20,disabled=item.invalid or state.rewind_pending})
        view.button(self,990,y,220,W.delete,"rewind_delete_"..item.slot,{h=40,size=20})
    end
    view.button(self,70,82,350,state.rewind_library_return=="RESULTS" and "BACK TO RESULTS" or state.rewind_library_return and "BACK TO HIGHLIGHTS" or "BACK","rewind_back")
    view.finish(self,self.device)
    local armed=self.carry.armed
    if armed then
        for i,b in ipairs(self.buttons) do if b.command==armed.command then M.arm(self,i,true) end end
    end
end
function M.enter(self)
    self.custom_footer=true;self.no_pop=true
    local mode=state.current
    local s=bridge.current
    if mode=="REWIND_PLAY" then
        playback(self,s)
        report("REWIND_PLAY",model.rows(s))
        view.finish(self,self.device)
    elseif mode=="REWIND_LIBRARY" then
        library(self);footer(self,mode)
    else
        view.background(self,.78)
        local save=mode=="REWIND_SAVE"
        view.header(self,"RIFF REWIND",save and "SAVE THESE HIGHLIGHTS?" or "WATCH RACE HIGHLIGHTS",save and "Keep this encore in your highlight library." or "Your best race moments. One encore.")
        local rows=model.rows(s)
        local track=s and (s.track_name or s.track.id) or ""
        if s then
            if not save and state.result then
                view.text(self,70,470,"RESULT / P"..state.result.player_position.." / "..string.format("%.3f s",state.result.total_time),30)
            end
            view.text(self,70,save and 470 or 424,string.upper(track).." / "..model.count(#rows),save and 25 or 22,view.accent)
        end
        panel(self,rows,save and "WHAT WILL BE SAVED" or "THE EDIT")
        if save then
            local used,slots=used_slots()
            local full=used>=slots
            view.text(self,70,424,string.format("SAVED SETS  %d OF %d",used,slots),20,full and view.accent or view.muted)
            view.button(self,70,330,510,"DISCARD","rewind_discard")
            view.button(self,70,255,510,"SAVE HIGHLIGHTS","rewind_save")
            if full or (state.rewind_error and state.rewind_error:find("library is full",1,true)) then
                view.button(self,70,180,510,"MANAGE SAVED HIGHLIGHTS","rewind_library",{size=23})
            end
        else
            view.button(self,70,330,510,"WATCH HIGHLIGHTS","rewind_watch")
            view.button(self,70,255,510,"SKIP","rewind_skip")
            view.text(self,70,190,W.skip_note,18,view.muted)
            view.text(self,70,164,W.save_note,18,view.muted)
        end
        report(mode,rows)
        footer(self,mode)
        view.finish(self,self.device)
    end
    if state.rewind_error then view.text(self,70,mode=="REWIND_SAVE" and 392 or mode=="REWIND_LIBRARY" and 125 or 140,state.rewind_error,20,view.accent) end
end
-- The player's progress through the edit, drawn into the segment strip; the caption names the highlight that is running.
function M.update(self,dt)
    local mode=state.current
    if mode=="REWIND_LIBRARY" then
        -- an armed DELETE disarms by itself
        local armed=self.carry.armed
        if armed and self.time-armed.at>DELETE_ARM then M.arm(self,nil) end
        return
    end
    if mode~="REWIND_PLAY" then return end
    local p=bridge.current and bridge.current.rewind_player
    if not p or not p.clip then return end
    local c=p.clip
    local key=p.index*4+(p.speed<.8 and 2 or 0)+(p.intro<1.25 and 1 or 0)
    if self.caption_key~=key then
        self.caption_key=key
        local title=C.labels[c.kind] or "RACE HIGHLIGHTS"
        if p.intro<1.25 then title="RACE HIGHLIGHTS" end
        gui.set_text(self.label,title)
        local entry=p.scene.entries[c.driver]
        local name=entry and entry.display_name or ""
        local other=c.other and p.scene.entries[c.other]
        if other then name=name.." / "..other.display_name end
        local info=name.." / LAP "..math.min(p.scene.track.laps,c.lap or 1).." / "..p.index.." OF "..#p.clips
        if p.speed<.8 then info=info.." / SLOW MOTION" end
        gui.set_text(self.info,info)
        -- the last highlight's NEXT ends the edit: say so
        local next_button=self.buttons[1]
        local text=p.index>=#p.clips and W.finish or W.next
        if next_button and next_button.text~=text then next_button.text=text;view.focus(self,self.focus) end
    end
    local at=model.progress(p)
    if at then
        for i,g in ipairs(self.seg) do
            local width=i<at.index and g.w or i==at.index and g.w*at.fraction or 0
            width=math.floor(width+.5)
            if g.shown~=width then g.shown=width;gui.set_size(g.node,vmath.vector3(width,6,0)) end
        end
    end
    local card,cut=model.dims(p,require("game.ui.common.motion").reduced)
    gui.set_enabled(self.intro,card>0);gui.set_color(self.intro,vmath.vector4(1,1,1,card))
    gui.set_color(self.fade,vmath.vector4(0,0,0,cut))
end
-- Library: the focus order is the screen's grid, load | DELETE in a row, one row per saved set, BACK last. Up/down keep the column, left/right switch it.
function M.grid_move(self,name)
    local n=#self.buttons
    if n<3 then return false end
    local rows=(n-1)/2
    local at=self.focus
    local to
    if at==n then
        if name=="up" then to=(rows-1)*2+1 elseif name=="down" then to=1 end
    else
        local row,col=math.floor((at-1)/2),(at-1)%2
        if name=="left" then to=row*2+1
        elseif name=="right" then to=row*2+2
        elseif name=="up" then to=row==0 and n or (row-1)*2+col+1
        elseif name=="down" then to=row==rows-1 and n or (row+1)*2+col+1 end
    end
    if to and to~=at then view.focus(self,to) end
    return name=="up" or name=="down" or name=="left" or name=="right"
end
-- DELETE needs a second press: the first one arms the button ("CONFIRM DELETE"), pressing again deletes, anything else (moving away, 4 seconds) disarms.
function M.arm(self,index,keep)
    local armed=self.carry.armed
    if armed then
        for _,b in ipairs(self.buttons) do if b.command==armed.command then b.text=W.delete end end
    end
    self.carry.armed=nil
    if index then
        local b=self.buttons[index]
        b.text=W.arm
        self.carry.armed={command=b.command,at=keep and armed and armed.at or self.time}
    end
    view.focus(self,self.focus)
    if probe() then
        local b=self.buttons[index or self.focus]
        print("SHELL_REWIND_ARM "..(self.carry.armed and self.carry.armed.command or "none").." label="..(b and gui.get_text(b.label) or "-"))
    end
end
function M.action(self,name,action)
    local mode=state.current
    if name=="hover" then view.hover(self,action.x,action.y);return end
    local guarded=not (action and action.x) and model.swallow(self.carry,state.entered_at,clock())
    if mode=="REWIND_PLAY" then
        if name=="left" or name=="right" then view.move_row(self,name,1,#self.buttons);return end
        if name=="back" then view.send("rewind_skip");return end
        if name=="confirm" then
            -- the first half second of the playback ignores a Confirm that is still the one that started it (a double tap, a hammered Enter)
            if guarded or view.carried(action) then return end
            view.send(view.target(self,action))
        end
        return
    end
    if mode=="REWIND_LIBRARY" then
        local before=self.focus
        if M.grid_move(self,name) then
            if self.focus~=before and self.carry.armed then M.arm(self,nil) end
            return
        end
        if name=="confirm" then
            if view.carried(action) then return end
            local command=view.target(self,action)
            if command and command:match("^rewind_delete_") then
                if self.carry.armed and self.carry.armed.command==command then self.carry.armed=nil;view.send(command)
                else M.arm(self,self.focus) end
            elseif command then
                if self.carry.armed then M.arm(self,nil) end
                view.send(command)
            end
        elseif name=="back" then
            if self.carry.armed then M.arm(self,nil);return end
            view.send("rewind_back")
        end
        return
    end
    if view.move(self,name) then return end
    if name=="confirm" then
        if guarded then return end
        if view.carried(action) then return end      -- the second half of a double tap on SAVED HIGHLIGHTS pressed BACK in the library at once
        view.send(view.target(self,action))
    elseif name=="back" then
        if guarded then return end
        view.send(mode=="REWIND_SAVE" and "rewind_discard" or "rewind_skip")
    end
end
return M
