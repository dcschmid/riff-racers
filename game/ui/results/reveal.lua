-- Staged page runner of the solo results flow (state.result_page = results | performance | next). Each page has its own
-- reveal: one clock (carry.rt) drives everything; there are no tweens, timers or listeners, so a rebuild (controller change,
-- resize) or a skip leaves nothing running. Confirm / Back skip the reveal; buttons ignore input until it ends plus model.GUARD
-- seconds, so a mashed Confirm can never trigger an action. The clock, guard and cue ledger restart on every page; the dim-in of
-- the gameplay layer (carry.t) belongs to the whole flow and plays once.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local widgets=require "game.ui.common.widgets"
local chrome=require "game.ui.common.chrome"
local content=require "game.content.catalog"
local state=require "game.app.state"
local model=require "game.ui.results.model"
local cues=require "game.ui.results.cues"
local L=require "game.ui.results.layout"
local hero=require "game.ui.results.hero"
local panels=require "game.ui.results.panels"
local field=require "game.ui.results.field"
local M={}
local SETTLE=2
-- Page 1 is composed here from its parts; the other pages are modules with the same build / update pair.
local PAGE={
    results={
        build=function(self,m) return {hero=hero.build(self,m),stats=panels.build(self,m),field=field.build(self,m)} end,
        update=function(P,_,e,tl) hero.update(P.hero,e,tl);panels.update(P.stats,e,tl);field.update(P.field,e,tl) end},
    performance=require "game.ui.results.performance",
    next=require "game.ui.results.upnext",
}
function M.is_page(name) return PAGE[name]~=nil end
-- Probe log (racing.menu_probe=1): lets engine tests wait for reveal milestones instead of sleeping.
local function log(text) if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_REVEAL "..text) end end
local function accent(world)
    local env=world.config.environment.accent
    return {math.max(.4,env[1]),math.max(.5,env[2]),math.max(.15,env[3]),1}
end
-- Three dots after the title: which of the pages is on screen.
local function dots(self,x,page)
    local index=({results=1,performance=2,next=3})[page]
    for i=1,#model.PAGES do
        local c=i==index and self.accent or {.3,.36,.5,1}
        view.box(self,x+(i-1)*20,672,i==index and 12 or 9,i==index and 12 or 9,c)
    end
end
function M.enter(self)
    local r,page=state.result,state.result_page
    local m=model.build(r,{catalog=content,difficulty=require("game.core.race.difficulty"),profile=state.settings},page)
    local world=content.world(r.world_id) or content.worlds[1]
    local c=self.carry;c.keep_clock=true
    if c.page~=page then c.page,c.rt,c.done,c.guard,c.skipped,c.played=page,0,false,nil,nil,{} end
    if c.done then log("static") end
    self.m,self.reveal,self.accent,self.f,self.page=m,true,accent(world),frame.get(),PAGE[page]
    self.tint=world.menu_background or world.config.environment.sky
    glow.ensure()
    view.background(self,.97,self.tint,nil,true)
    local title=view.text(self,L.left,672,m.title,18,self.accent)
    dots(self,L.left+view.text_width(title)+22,page)
    if page~="results" then L.right(view.text(self,1210,672,m.kicker,16,view.muted)) end
    self.content=self.page.build(self,m)
    self.actions=view.group(self);self.into=self.actions
    for i,b in ipairs(m.buttons) do
        local x,y,w=L.button_rect(page,i)
        -- On the last page the way forward (NEXT TRACK / CONTINUE) wears the primary look; page 1 and 2 only have CONTINUE.
        local primary=i==1 and (page~="next" or b.command=="next_track" or b.command=="results_world")
        view.button(self,x,y,w,b.label,b.command,primary and {palette=chrome.primary(self.accent)} or nil)
    end
    self.into=nil
    self.custom_footer,self.animated,self.no_pop=true,true,true
    self.help=widgets.help(self,L.left,self.f.y0+30)
    self.on_device=function(v) v.help.set(view.input_kind(v)) end
    self.help.set(view.input_kind(self));self.help.mode(widgets.SKIP)
    view.finish(self,self.device)
end
local function play_cues(self,c,e)
    for _,cue in ipairs(self.m.cues) do
        local key=c.page..":"..cue.name..":"..cue.t
        if not c.played[key] and (c.done or e>=cue.t) then
            c.played[key]=true
            -- Skipping or revisiting a page never replays sounds for steps the player did not wait for.
            if not c.skipped and not c.done then cues.play(cue.name) end
        end
    end
end
function M.update(self,dt)
    local c,tl=self.carry,self.m.timeline
    local f=frame.get()
    if f.rev~=self.f.rev then self.f=f;view.layout_background(self,f);self.help.move(f.y0+30) end
    c.t=(c.t or 0)+dt
    c.rt=(c.rt or 0)+dt
    local e=c.rt
    play_cues(self,c,e)
    if not c.done and e>=tl.total then c.done=true;log("done skipped="..tostring(c.skipped==true)) end
    if c.done then c.guard=(c.guard or 0)+dt end
    local ready=model.gate("confirm",c.done,c.guard)=="pass"
    if ready~=self.ready then
        self.ready=ready;self.help.mode(not ready and widgets.SKIP or nil)
        if ready then log("ready buttons="..#self.m.buttons.." focus="..self.focus) end
    end
    -- Gameplay dims in over the first 0.28 s of the flow; later pages start fully dimmed and never fade out.
    local t=self.tint
    gui.set_color(self.backdrop.back,vmath.vector4(t[1],t[2],t[3],.97*motion.seg(c.t,tl.dim[1],tl.dim[2],motion.outquad)))
    if not self.settled then
        self.page.update(self.content,self.m,e,tl)
        local k=L.stage(e,tl.buttons,motion.outcubic)
        gui.set_position(self.actions,vmath.vector3(0,(1-k)*-12,0));gui.set_color(self.actions,vmath.vector4(1,1,1,k))
        -- The clock keeps running after the last stage so every reaction envelope fades out before drawing stops.
        self.settled=e>=tl.total+SETTLE
    end
    view.animate_buttons(self,dt)
end
function M.action(self,name,action)
    local c=self.carry
    if not state.results_final then return end
    local verdict=model.gate(name,c.done,c.guard)
    if verdict~="pass" then
        -- Blocked: Confirm / Back only accelerate the reveal; nothing else reaches the buttons.
        -- A skip jumps past every stage and reaction, straight to the settled final state.
        if verdict=="skip" then c.rt=self.m.timeline.total+SETTLE;c.skipped=true;log("skip") else log("blocked "..tostring(name)) end
        return
    end
    if name=="left" or name=="up" then view.focus(self,self.focus-1)
    elseif name=="right" or name=="down" then view.focus(self,self.focus+1)
    elseif name=="confirm" then
        local command
        if action.x then command=view.hit(self,action.x,action.y) else command=view.command(self) end
        view.send(command)
    elseif name=="back" then view.send("results_tracks") end
end
return M
