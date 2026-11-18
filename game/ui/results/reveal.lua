-- Staged page runner of the solo results flow (state.result_page = podium | results | performance | next). Each page has its own
-- reveal: one clock (carry.rt) drives detail animations; there are no tweens, timers or listeners.
-- Every page offers immediate exits after a short entry guard. Before it expires Confirm / Back can only skip.
-- Page clocks reset, while the per-page cue ledger survives revisits; the gameplay dim-in plays once.
local view=require "game.ui.common.view"
local frame=require "game.ui.common.frame"
local glow=require "game.ui.common.glow"
local motion=require "game.ui.common.motion"
local widgets=require "game.ui.common.widgets"
local content=require "game.content.catalog"
local state=require "game.app.state"
local model=require "game.ui.results.model"
local cues=require "game.ui.results.cues"
local L=require "game.ui.results.layout"
local core=require "game.ui.common.tokens"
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
    podium=require "game.ui.results.podium",
    performance=require "game.ui.results.performance",
    next=require "game.ui.results.upnext",
}
function M.is_page(name) return PAGE[name]~=nil end
-- Probe log (racing.menu_probe=1): lets engine tests wait for reveal milestones instead of sleeping.
local function log(text) if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_REVEAL "..text) end end
-- Three dots after the title: which of the pages is on screen.
local function dots(self,x,page)
    local index=({podium=1,results=2,performance=3,next=4})[page]
    local count=state.result and state.result.championship and 2 or #model.PAGES
    for i=1,count do
        local c=i==index and self.accent or {.3,.36,.5,1}
        view.box(self,x+(i-1)*20,672,i==index and 12 or 9,i==index and 12 or 9,c)
    end
end
function M.enter(self)
    local r,page=state.result,state.result_page
    local m=model.build(r,{catalog=content,difficulty=require("game.core.race.difficulty"),profile=state.settings},page)
    m.cues=cues.expand(m.cues)
    local world=content.world(r.world_id) or content.worlds[1]
    local c=self.carry;c.keep_clock=true
    if c.page~=page then
        c.cues_by_page=c.cues_by_page or {}
        -- The podium is pure presentation (nothing is awarded on it), so choosing it again replays the ceremony, cues included.
        local revisited=c.cues_by_page[page]~=nil and page~="podium"
        c.page,c.rt,c.done,c.guard,c.skipped=page,revisited and m.timeline.total+SETTLE or 0,revisited,0,revisited
        c.played=revisited and c.cues_by_page[page] or {};c.cues_by_page[page]=c.played
        -- A championship race has two pages with different buttons (the finish's NEXT RACE / FULL RESULTS / PERFORMANCE, then CHAMPIONSHIP STANDINGS / RESULTS /
        -- MAIN MENU). The focus index the finish left (3 = PERFORMANCE) landed on MAIN MENU here (measured on the unchanged build): a new page opens on its first action.
        -- The Quick Race pages keep the carried index on purpose: their page-turn button sits at the same place on every page.
        if r.championship then self.focus=1 end
    end
    if c.done then log("static") end
    self.m,self.reveal,self.accent,self.f,self.page=m,true,core.action.primary,frame.get(),PAGE[page]
    local track=content.track(r.track_id)
    self.ui_theme=require("game.ui.common.theme").resolve(world,track and track.overlay and track.overlay.environment,self.theme_definitions)
    self.tint=self.ui_theme.background
    glow.ensure()
    view.background(self,.97,self.tint,nil,true)
    local notice=model.save_notice(r)
    if notice then
        view.text(self,L.left,704,notice,18,view.white)
        if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then print("SHELL_RESULT_SAVE_PENDING") end
    end
    local title=view.text(self,L.left,672,m.title,18,self.accent)
    dots(self,L.left+view.text_width(title)+22,page)
    if page~="results" then L.right(view.text(self,1210,672,m.kicker,18,view.muted)) end
    self.content=self.page.build(self,m)
    self.actions=view.group(self);self.into=self.actions
    for i,b in ipairs(m.buttons) do
        local x,y,w=L.button_rect(page,i,#m.buttons)
        local button=view.button(self,x,y,w,b.label,b.command,{h=48,size=18,pad=14,marker=false,nudge=false,contrast_label=i==1 and core.surface.base,
            palette=i==1 and {box={core.action.primary,core.action.primary},label={core.surface.base,core.surface.base},bar=core.surface.base}
                or {box={core.surface.panel,core.surface.raised},label={core.text.secondary,core.text.primary},bar=core.action.focus}})
        if i==1 then gui.set_outline(button.label,vmath.vector4(0,0,0,0)) end
    end
    self.into=nil
    self.custom_footer,self.animated,self.no_pop=true,true,true
    self.help=widgets.help(self,L.left,self.f.y0+frame.FOOTER)
    self.on_device=function(v) v.help.set(view.input_kind(v)) end
    self.help.set(view.input_kind(self));self.help.mode(widgets.SKIP)
    view.finish(self,self.device)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        local commands={};for _,b in ipairs(m.buttons) do commands[#commands+1]=b.command end
        print("SHELL_RESULT_ACTIONS "..table.concat(commands,"|"))
    end
end
local function play_cues(self,c,e)
    cues.step(self.m.cues,c.played,e,c.skipped or c.done,cues.emit,c.page..":")
end
function M.update(self,dt)
    local c,tl=self.carry,self.m.timeline
    local f=frame.get()
    if f.rev~=self.f.rev then self.f=f;view.layout_background(self,f);self.help.move(f.y0+frame.FOOTER) end
    c.t=(c.t or 0)+dt
    c.rt=(c.rt or 0)+dt
    local e=c.rt
    play_cues(self,c,e)
    if not c.done and e>=tl.total then c.done=true;log("done skipped="..tostring(c.skipped==true)) end
    c.guard=(c.guard or 0)+dt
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
        -- Actions are visible immediately after classification; decorative detail reveals never delay them.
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
        view.send(view.target(self,action))
    elseif name=="back" then view.send(state.result.championship and "champ_standings" or "results_tracks") end
end
return M
