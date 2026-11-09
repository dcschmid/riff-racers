local view=require "game.ui.common.view"
local state=require "game.app.state"
local bridge=require "game.core.session"
local C=require "game.core.rewind.config"
local M={}
function M.enter(self)
    self.custom_footer=true;self.no_pop=true
    local mode=state.current
    if mode=="REWIND_PLAY" then
        view.box(self,640,690,1280,60,{.01,.02,.04,.94})
        view.box(self,640,30,1280,60,{.01,.02,.04,.94})
        view.text(self,60,688,"RIFF REWIND",30,view.accent)
        local s=bridge.current
        local track=s and (s.track_name or s.track.id) or ""
        local track_text=view.text(self,1220,688,string.upper(track),20,view.muted);gui.set_pivot(track_text,gui.PIVOT_E)
        self.label=view.text(self,60,110,"RACE HIGHLIGHTS",34)
        self.info=view.text(self,60,78,"",20,view.muted)
        view.text(self,1220,30,"ESC / B  SKIP HIGHLIGHTS",20,view.muted);gui.set_pivot(self.nodes[#self.nodes],gui.PIVOT_E)
        self.intro=view.group(self);self.into=self.intro
        view.box(self,640,360,1280,720,{.01,.015,.035,.95})
        view.box(self,640,405,610,4,view.accent)
        view.text(self,640,360,"RIFF REWIND",72,view.white,true)
        view.text(self,640,290,"RACE HIGHLIGHTS",24,view.accent,true)
        self.into=nil
        self.fade=view.box(self,640,360,1280,720,{0,0,0,0})
    elseif mode=="REWIND_LIBRARY" then
        view.background(self);view.header(self,"RIFF REWIND","SAVED HIGHLIGHTS","Your saved race moments.")
        local list=require("game.core.rewind.storage").list()
        if #list==0 then view.text(self,70,430,"No saved highlights yet.",28) end
        for i,item in ipairs(list) do
            local track=require("game.content.catalog").track(item.track_id)
            local label=(track and track.name or item.track_id).." / "..item.clips.." CLIPS / "..item.date
            local y=535-(i-1)*48
            view.button(self,70,y,890,label,"rewind_load_"..item.slot,{h=40,size=20,disabled=item.invalid or state.rewind_pending})
            view.button(self,990,y,220,"DELETE","rewind_delete_"..item.slot,{h=40,size=20})
        end
        view.button(self,70,82,350,state.rewind_library_return and "BACK TO HIGHLIGHTS" or "BACK","rewind_back")
        view.finish(self,self.device)
    else
        view.background(self,.78)
        local save=mode=="REWIND_SAVE"
        view.header(self,"RIFF REWIND",save and "SAVE THESE HIGHLIGHTS?" or "WATCH RACE HIGHLIGHTS",save and "Keep this encore in your highlight library." or "Your best race moments. One encore.")
        local s=bridge.current
        if s then
            view.text(self,70,390,(s.track_name or s.track.id).." / "..#s.rewind.clips.." HIGHLIGHTS",25,view.accent)
            if not save and state.result then
                view.text(self,70,440,"RESULT / P"..state.result.player_position.." / "..string.format("%.3f s",state.result.total_time),30)
            end
        end
        if save then
            view.button(self,70,260,510,"DISCARD","rewind_discard")
            view.button(self,70,185,510,"SAVE HIGHLIGHTS","rewind_save")
            if state.rewind_error and state.rewind_error:find("library is full",1,true) then
                view.button(self,70,95,510,"MANAGE SAVED HIGHLIGHTS","rewind_library",{size=23})
            end
        else
            view.button(self,70,260,510,"WATCH HIGHLIGHTS","rewind_watch")
            view.button(self,70,185,510,"SKIP","rewind_skip")
        end
        view.finish(self,self.device)
    end
    if state.rewind_error then view.text(self,70,330,state.rewind_error,20,view.accent) end
end
function M.update(self,dt)
    if state.current~="REWIND_PLAY" then return end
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
    end
    local intro=math.max(0,1-math.max(0,p.intro-.85)/.35)
    gui.set_enabled(self.intro,intro>0);gui.set_color(self.intro,vmath.vector4(1,1,1,intro))
    gui.set_color(self.fade,vmath.vector4(0,0,0,p.intro<1.15 and 0 or p.fade*.9))
end
function M.action(self,name,action)
    if state.current=="REWIND_PLAY" then
        if name=="back" or name=="confirm" then view.send("rewind_skip") end
        return
    end
    if view.move(self,name) then return end
    if name=="confirm" then view.send(view.target(self,action))
    elseif name=="back" then view.send(state.current=="REWIND_LIBRARY" and "rewind_back" or state.current=="REWIND_SAVE" and "rewind_discard" or "rewind_skip") end
end
return M
