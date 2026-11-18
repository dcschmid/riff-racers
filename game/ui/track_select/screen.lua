-- One input/state path for World and Track Select. All presentation comes from the shared setup system.
local view=require "game.ui.common.view"
local audio=require "game.ui.common.audio"
local content=require "game.content.catalog"
local state=require "game.app.state"
local setup=require "game.ui.common.setup.flow"
local motion=require "game.ui.common.motion"
local T=require "game.ui.common.setup.tokens"
local model=require "game.ui.track_select.model"
local stages={world=require "game.ui.track_select.world",track=require "game.ui.track_select.track"}
local M={}
local function wrap_index(i,delta,n) return (i-1+delta)%n+1 end
function M.enter(self)
    local c=self.carry
    local m=model.build(state,state.settings,content,model.unlock_all())
    local stage=state.track_stage
    if stage=="track" then
        state.track_memory=state.track_memory or {};state.track_memory[m.world.id]=m.index
    end
    self.m,self.stage,self.stage_mod=m,stage,stages[stage]
    self.dir,self.prev_index=c.dir or 0,c.prev;c.prev=nil
    if c.stage~=stage then self.focus=1;self.dir=0;self.prev_index=nil;c.stage=stage end
    if stage=="track" and state.new_unlock then c.new_id=state.new_unlock;state.new_unlock=nil end
    setup.begin(self,{identity=stage..":"..m.world.id..":"..m.index,core=true,world=m.world,
        environment=stage=="track" and m.row.track.overlay and m.row.track.overlay.environment})
    self.stage_mod.build(self,m)
    self.cardg=setup.layer(self,T.motion.stagger,32);self.into=self.cardg
    self.stage_mod.build_card(self,m)
    if stage=="track" then
        view.button(self,900,620,290,"SAVED HIGHLIGHTS","rewind_library",{h=40,size=20})
        -- BACK for the pointer (UI sprint 2, package 06 follow-up): before, the way out with the mouse was CHANGE WORLD and then BACK; Esc / B are unchanged
        local b=require("game.ui.track_select.layout").back
        view.button(self,b.x,b.y,b.w,"BACK",model.back_command(state),{h=b.h,size=20})
    end
    setup.finish(self)
    if stage=="track" then audio.on_track_highlighted(m.row.track) else audio.on_world_highlighted(m.world) end
    if self.rail and require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local tiles={}
        for i,tile in ipairs(self.rail.tiles or {}) do tiles[i]=tile.id..":"..tostring(gui.get_flipbook(tile.image)):gsub("[^%w_%-:%[%]]","")..":"..(tile.locked and "locked" or "open") end
        local names={}
        for i,tile in ipairs(self.rail.tiles or {}) do
            local lines={}
            for k,node in ipairs(tile.names or {}) do lines[k]=gui.get_text(node):gsub(" ","_") end
            names[i]=table.concat(lines,"~")
        end
        print(string.format("SHELL_TRACK_RAIL stage=%s selected=%s tiles=%s names=%s",stage,tostring(self.rail.selected),table.concat(tiles,"|"),table.concat(names,"|")))
    end
    if stage=="track" and require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local row=m.row
        print(string.format("SHELL_TRACK id=%s name=%s index=%d count=%d status=%s best=%s trophy=%s laps=%s texture=%s focus=%d hint=%s buttons=%s",row.track.id,row.track.name:gsub(" ","_"),
            m.index,#m.tracks,row.status,tostring(row.best),tostring(row.trophy),gui.get_text(self.laps_line):gsub(" ","_"),row.track.texture,self.focus,row.detail:gsub(" ","_"),
            table.concat((function() local t={} for i,b in ipairs(self.buttons) do t[i]=tostring(b.command)..":"..b.text:gsub(" ","_") end return t end)(),"|")))
    end
end
local function complete(self,command)
    if command=="select_world" or command=="change_world" then
        state.track_stage=command=="select_world" and "track" or "world"
        if command=="select_world" then state.track_index=model.entry_index(self.m,state.track_memory and state.track_memory[self.m.world.id]) end
        setup.swap(self,command=="select_world" and 1 or -1);state.revision=state.revision+1
        if command=="select_world" then view.send("world_showcase",true) end
    else view.send(command,true) end
end
function M.update(self,dt)
    local command=setup.update(self,dt)
    self.stage_mod.update(self,self.time-self.enter_at,self.time)
    local c=self.carry
    if c.shake_at then
        local e=self.time-c.shake_at
        local pos=gui.get_position(self.ui)
        pos.x=pos.x+require("game.ui.common.transition").shake(e,5,.3);gui.set_position(self.ui,pos)
        if e>=.3 then c.shake_at=nil end
    end
    if command then complete(self,command) end
end
function M.action(self,name,action)
    if setup.blocked(self) then return end
    local m,c=self.m,self.carry
    if name=="confirm" and action and action.x then
        for i,node in ipairs(self.chevrons or {}) do if gui.pick_node(node,action.x,action.y) then
            local revision=state.revision
            M.action(self,i==1 and "left" or "right")
            if state.revision~=revision then audio.cue() end
            return
        end end
        if self.stage=="track" then for i,node in ipairs(self.rail.nodes) do if gui.pick_node(node,action.x,action.y) then
            if i~=m.index then
                c.prev=m.index;state.track_index=i;setup.swap(self,i>m.index and 1 or -1)
                state.revision=state.revision+1;audio.cue()
            end
            return
        end end end
    end
    if name=="left" or name=="right" then
        local delta=name=="left" and -1 or 1
        if self.stage=="world" then
            if m.world_count<2 then return end
            state.world_index=wrap_index(state.world_index,delta,m.world_count);state.track_index=1
        else
            if #m.tracks<2 then return end
            c.prev=m.index;state.track_index=wrap_index(m.index,delta,#m.tracks)
        end
        setup.swap(self,delta);state.revision=state.revision+1
    elseif view.move(self,name) then return
    elseif name=="confirm" then
        if view.carried(action) then return end      -- the second half of a double tap that brought the player here (QUICK RACE, YES in Pause)
        local command,why=view.target(self,action)
        if why=="disabled" then
            audio.play("disabled");c.shake_at=self.time
            if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_LOCKED "..m.row.track.id) end
            return
        end
        setup.leave(self,command,command=="change_world" or command==model.back_command(state))
    elseif name=="back" then
        setup.leave(self,model.back_command(state),true)
    end
end
return M
