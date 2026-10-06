-- World / track select. One screen, two stages (state.track_stage): the world card with a progress hub,
-- then the track card with status, trophy and a rail of every track in the world. Layout lives in
-- world.lua / track.lua, data in model.lua (pure), unlock rules in core/progression/campaign.lua.
-- Every rebuild (state.revision) restarts the entrance slide/fade; all motion derives from view.time.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local widgets=require "game.ui.common.widgets"
local audio=require "game.ui.common.audio"
local content=require "game.content.catalog"
local state=require "game.app.state"
local model=require "game.ui.track_select.model"
local stages={world=require "game.ui.track_select.world",track=require "game.ui.track_select.track"}
local M={}
local function wrap_index(i,delta,n) return (i-1+delta)%n+1 end
function M.enter(self)
    local c=self.carry;c.keep_clock=true
    local m=model.build(state,state.settings,content,model.unlock_all())
    local stage=state.track_stage
    local env=m.world.config.environment.accent
    self.accent={math.max(.4,env[1]),math.max(.5,env[2]),math.max(.15,env[3]),1}
    self.m,self.stage,self.stage_mod=m,stage,stages[stage]
    self.f=frame.get();self.t0=socket.gettime()-self.started
    self.dir,self.prev_index=c.dir or 0,c.prev;c.dir,c.prev=nil,nil
    -- A stage change starts fresh: focus on the primary action, content rises instead of sliding sideways.
    if c.stage~=stage then self.focus=1;self.dir=0;self.prev_index=nil;c.stage=stage end
    if stage=="track" and state.new_unlock then c.new_id=state.new_unlock;state.new_unlock=nil end
    glow.ensure()
    local sky=m.world.menu_background or m.world.config.environment.sky
    view.background(self,.97,sky,m.world.motif,true)
    self.ui=view.group(self);self.into=self.ui
    self.stage_mod.build(self,m)
    self.cardg=view.group(self);self.into=self.cardg
    self.stage_mod.build_card(self,m)
    self.into=nil
    -- Help bar: outside the sliding groups, rewritten in place when the active device changes.
    self.custom_footer=true;self.animated=true;self.no_pop=true
    self.help=widgets.help(self,70,self.f.y0+30)
    self.help.set(view.input_kind(self))
    self.on_device=function(v) v.help.set(view.input_kind(v)) end
    view.finish(self,self.device)
    if stage=="track" then audio.on_track_highlighted(m.row.track)
    else audio.on_world_highlighted(m.world) end
end
function M.update(self,dt)
    local f=frame.get()
    if f.rev~=self.f.rev then self.f=f;view.layout_background(self,f);self.help.move(f.y0+30) end
    local T=self.time;local e=T-self.t0;local dir,c=self.dir,self.carry
    local k,k2=motion.seg(e,0,.34,motion.outcubic),motion.seg(e,.06,.42,motion.outcubic)
    local shake=0
    if c.shake_at then
        local ts=T-c.shake_at
        if ts<.4 then shake=math.sin(ts*70)*7*(1-ts/.4) else c.shake_at=nil end
    end
    gui.set_position(self.ui,vmath.vector3((1-k)*36*dir+shake,(1-k)*(dir==0 and -14 or 0),0));gui.set_color(self.ui,vmath.vector4(1,1,1,k))
    gui.set_position(self.cardg,vmath.vector3((1-k2)*60*dir,(1-k2)*(dir==0 and -10 or 0),0));gui.set_color(self.cardg,vmath.vector4(1,1,1,k2))
    self.stage_mod.update(self,e,T)
    view.animate_buttons(self,dt)
end
function M.action(self,name,action)
    local m,c=self.m,self.carry
    if name=="left" or name=="right" then
        local delta=name=="left" and -1 or 1
        if self.stage=="world" then
            if m.world_count<2 then return end
            state.world_index=wrap_index(state.world_index,delta,m.world_count);state.track_index=1
        else
            if #m.tracks<2 then return end
            c.prev=m.index;state.track_index=wrap_index(m.index,delta,#m.tracks)
        end
        c.dir=delta;state.revision=state.revision+1
    elseif view.move(self,name) then return
    elseif name=="confirm" then
        local command,why
        if action.x then command,why=view.hit(self,action.x,action.y) else command,why=view.command(self) end
        if why=="disabled" then
            audio.play("disabled");c.shake_at=self.time
            if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_LOCKED "..m.row.track.id) end
            return
        end
        if command=="select_world" then
            audio.play("confirm");state.track_stage="track";state.track_index=m.suggested;state.revision=state.revision+1
        elseif command=="change_world" then
            audio.play("back");state.track_stage="world";state.revision=state.revision+1
        else view.send(command) end
    elseif name=="back" then
        if self.stage=="track" then audio.play("back");state.track_stage="world";state.revision=state.revision+1
        else view.send(model.back_command(state)) end
    end
end
return M
